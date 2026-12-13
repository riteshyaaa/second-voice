"""Single synthetic recording recovery. No arbitrary archive, DB or production restore path."""

import base64
import hashlib
import json
from functools import partial
import secrets
import subprocess
import time

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.research.lifecycle import BUNDLE, BASELINE
from test_audio_utils import valid_wav
from .stage import URL

PG = "sv18-postgres:pg16-18a1"
INVENTORY = """
from pathlib import Path
import json,base64
root=Path('/data/audio')
entries=list(root.rglob('*'))
assert not any(p.is_symlink() for p in entries)
files=[p for p in entries if not p.is_dir()]
assert len(files)==1
p=files[0]
assert p.is_file() and not p.is_symlink() and p.stat().st_size<=16000000
print(json.dumps([str(p),base64.b64encode(p.read_bytes()).decode()]))
"""


def snapshot(stage, key):
    stage.dc("stop", "proxy")
    stage.dc("stop", "api1", "api2")
    stamp = time.time()
    dump = stage.dc("exec", "-T", "db", "pg_dump", "-U", "sv", "-Fc", "sv13")
    if len(dump) > 32_000_000:
        raise ValueError("Outside synthetic scope")
    path, content = json.loads(stage.dc("run", "--rm", "--no-deps", "api1", "python", "-c", INVENTORY))
    archive = dict(
        created=stamp,
        db=base64.b64encode(dump).decode(),
        path=path,
        data=content,
        checksum=hashlib.sha256(base64.b64decode(content)).hexdigest(),
        model=BUNDLE,
        baseline=BASELINE.model_dump(mode="json"),
    )
    nonce = secrets.token_bytes(12)
    return nonce + AESGCM(key).encrypt(nonce, json.dumps(archive).encode(), stage.project.encode())


def restore(stage, key, sealed, ttl=900):
    run = partial(subprocess.run, env=stage.env)
    output = partial(subprocess.check_output, env=stage.env)
    checked = partial(subprocess.check_call, env=stage.env)
    start = time.monotonic()
    if not 1 <= ttl <= 3600:
        raise ValueError("Invalid retention")
    raw = AESGCM(key).decrypt(sealed[:12], sealed[12:], stage.project.encode())
    archive = json.loads(raw)
    age = time.time() - archive["created"]
    if (
        not 0 <= age <= ttl
        or archive["model"] != BUNDLE
        or archive["baseline"] != BASELINE.model_dump(mode="json")
    ):
        raise ValueError("Expired or unexpected model")
    data = base64.b64decode(archive["data"], validate=True)
    assert hashlib.sha256(data).hexdigest() == archive["checksum"]
    # Only a new networkless tmpfs database can receive historical rows.
    container = (
        subprocess.check_output(
            [
                "docker",
                "run",
                "-d",
                "--rm",
                "--pull=never",
                "--network=none",
                "--memory=512m",
                "--cpus=1",
                "--tmpfs=/recovery:size=24m,mode=0700,uid=70,gid=70",
                "--tmpfs=/var/lib/postgresql/data:size=256m,uid=70,gid=70,mode=0700",
                "-e",
                "POSTGRES_PASSWORD",
                PG,
            ],
            env=dict(stage.env, POSTGRES_PASSWORD=secrets.token_hex(24)),
            timeout=30,
        )
        .decode()
        .strip()
    )
    try:
        cmd = ["docker", "exec", "-i", container]
        run(cmd + ["sh", "-ec", "umask 077; cat > /recovery/clip"], input=data, timeout=10, check=True)
        digest = output(cmd + ["sha256sum", "/recovery/clip"], timeout=10)
        assert digest.split()[0].decode() == archive["checksum"]
        while run(
            cmd + ["pg_isready", "-h", "127.0.0.1", "-U", "postgres"], stdout=subprocess.PIPE, timeout=6
        ).returncode:
            if time.monotonic() - start > 45:
                raise TimeoutError
            time.sleep(0.5)
        run(
            cmd
            + [
                "pg_restore",
                "--exit-on-error",
                "--no-owner",
                "--no-acl",
                "-U",
                "postgres",
                "-d",
                "postgres",
            ],
            input=base64.b64decode(archive["db"]),
            timeout=45,
            check=True,
        )
        sql = cmd + ["psql", "-U", "postgres", "-At", "-v", "ON_ERROR_STOP=1", "-c"]
        revision = output(sql + ["SELECT version_num FROM alembic_version"], timeout=10)
        assert revision.strip() == b"0019_coordination"
        rows = output(
            sql
            + [
                "SELECT a.file_path,c.checksum FROM audio_assets a "
                "JOIN calibration_clips c ON a.id=c.audio_id "
                "WHERE c.training_consent AND a.consent_stored"
            ],
            timeout=10,
        )
        assert rows.decode().strip() == archive["path"] + "|" + archive["checksum"]
        # No authoritative external tombstone feed. Discard every private row and session.
        checked(cmd + ["rm", "/recovery/clip"], timeout=10)
        checked(sql + ["TRUNCATE users, sv_coord CASCADE"], timeout=15, stderr=subprocess.PIPE)
        assert (
            output(
                sql
                + [
                    "SELECT (SELECT count(*) FROM users)+"
                    "(SELECT count(*) FROM calibration_clips)+"
                    "(SELECT count(*) FROM audio_assets)+(SELECT count(*) FROM sv_coord)"
                ],
                timeout=10,
            ).strip()
            == b"0"
        )
        print(
            "quarantine restore, matching clip and purge passed; age and restore seconds",
            round(age, 2),
            round(time.monotonic() - start, 2),
            flush=True,
        )
    finally:
        run(["docker", "stop", container], check=True, timeout=25, stdout=subprocess.PIPE)


def drill(stage, probe):
    a = probe.Account()
    response = probe.client.post(
        URL + "/api/v1/" + a.path + "/audio",
        content=valid_wav(),
        headers={**a.headers, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"},
    )
    clip = a.api(
        1,
        "calibration",
        dict(
            audio_id=response.json()["audio_id"],
            prompt_text="Please wait",
            reference_text="Please wait",
            storage_consent=True,
            reference_confirmed=True,
            training_consent=True,
        ),
    )
    key = AESGCM.generate_key(bit_length=256)
    sealed = snapshot(stage, key)
    stage.deploy()
    a.api(0, f"calibration/{clip['id']}/training-consent", {"granted": False}, method="PATCH")
    a.delete()
    try:
        restore(stage, key, sealed[:-1] + bytes([sealed[-1] ^ 1]))
    except InvalidTag:
        print("tampering rejected", flush=True)
    else:
        raise AssertionError
    restore(stage, key, sealed, stage.retention_seconds)
    a.api(0, "auth/login", a.creds, status=401)
