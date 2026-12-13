"""Local synthetic rehearsal. No arbitrary project, URL, mount or database inputs."""

import argparse
import os
from pathlib import Path
import re
import secrets
import ssl
import subprocess
import tempfile
import time

import httpx

ROOT = Path(__file__).resolve().parents[2]
URL = "https://127.0.0.1:18443"


class Stage:
    def __init__(self, tls, release):
        model = Path(os.environ.get("SV18_MODEL_DIR", ROOT / "models" / "whisper-small-hindi-ct2"))
        if (not (model / "model.bin").is_file() or model.resolve() != model
                or any(entry.is_symlink() for entry in model.iterdir())):
            raise RuntimeError("Existing local baseline directory required")
        self.project = "sv18" + secrets.token_hex(8)
        self.env = {
            k: v
            for k, v in os.environ.items()
            if not k.upper().startswith(("SV", "COMPOSE", "DOCKER", "POSTGRES", "DATABASE", "JWT"))
        }
        endpoint = subprocess.check_output(
            ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
            env=self.env,
            text=True,
            timeout=10,
        ).strip()
        if not endpoint.startswith(("unix://", "npipe://")):
            raise RuntimeError("Local Docker socket required")
        self.env.update(
            SV13_PASSWORD=secrets.token_hex(24),
            SV13_SECRET=secrets.token_hex(32),
            SV_OPS_KEY=secrets.token_hex(32),
            SV13_PROVIDER="local-whisper",
            SV13_MODEL="/models/whisper-small-hindi-ct2",
            TLS_DIR=str(tls),
            SV18_MODEL_DIR=str(model),
            RELEASE=release,
        )
        self.cmd = [
            "docker",
            "compose",
            "--env-file",
            str(tls / "empty"),
            "-p",
            self.project,
            "-f",
            "docker-compose.phase13.yml",
            "-f",
            "docker-compose.stage.yml",
            "--profile",
            "local-asr",
        ]
        (tls / "empty").touch()
        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-days",
                "1",
                "-subj",
                "/CN=127.0.0.1",
                "-addext",
                "subjectAltName=IP:127.0.0.1",
                "-keyout",
                "key.pem",
                "-out",
                "cert.pem",
            ],
            cwd=tls,
            check=True,
            stderr=subprocess.PIPE,
            timeout=20,
        )
        # Parent directory is private. Only nginx receives the read-only bind.
        (tls / "key.pem").chmod(0o644)
        self.ssl = ssl.create_default_context(cafile=str(tls / "cert.pem"))
        print(self.project, flush=True)

    def dc(self, *args, data=b"", fail=False):
        result = subprocess.run(
            self.cmd + list(args),
            env=self.env,
            cwd=ROOT,
            input=data,
            stdout=subprocess.PIPE,
            timeout=300,
        )
        if fail:
            if not result.returncode:
                raise RuntimeError("Expected rejection")
        else:
            result.check_returncode()
        return result.stdout

    def up(self, *names):
        self.dc("up", "-d", "--no-build", "--pull", "never", "--wait", "--wait-timeout", "250", *names)

    def verify(self):
        with httpx.Client(verify=self.ssl, trust_env=False, timeout=6) as client:
            for path in ("/", "/readyz", "/healthz"):
                response = client.get(URL + path)
                response.raise_for_status()
            assert response.json()["asr_model_ready"]
            assert URL in client.get(URL + "/write").raise_for_status().text
            assert URL in client.get(URL + "/sw.js").raise_for_status().text
            assert client.get(URL + "/ops").status_code == 403
            assert client.get(
                URL + "/ops", headers={"Authorization": "Bearer " + self.env["SV_OPS_KEY"]}
            ).is_success
            assert client.get(URL + "/api/v1/auth/me").status_code == 401
            assert client.get("http://127.0.0.1:18080/").status_code == 308
            print("TLS, redirect, readiness, protected diagnostics passed", flush=True)

    def deploy(self):
        started = time.monotonic()
        self.up()
        self.verify()
        print("healthy seconds", round(time.monotonic() - started, 2), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("release", type=version)
    parser.add_argument("--hold", action="store_true")
    checks = parser.add_mutually_exclusive_group()
    checks.add_argument("--exercise", action="store_true")
    checks.add_argument("--recovery", action="store_true")
    parser.add_argument("--retention-seconds", type=int, default=900)
    parser.add_argument("--candidate", type=version)
    args = parser.parse_args()
    if not 1 <= args.retention_seconds <= 3600:
        parser.error("Retention must be between 1 and 3600 seconds")
    if not __debug__:
        raise SystemExit("Assertions required")
    with tempfile.TemporaryDirectory() as tmp:
        stage = Stage(Path(tmp), args.release)
        stage.retention_seconds = args.retention_seconds
        try:
            stage.deploy()
            if args.recovery:
                from unittest.mock import patch
                from . import phase13_runtime as probe
                from .stage_recovery import drill

                with (
                    httpx.Client(verify=stage.ssl, trust_env=False, timeout=60) as client,
                    patch.multiple(probe, base=lambda i: URL, client=client),
                ):
                    drill(stage, probe)
            if args.exercise:
                from .stage_checks import exercise

                exercise(stage)
            if args.candidate:
                from .stage_checks import rollout

                rollout(stage, args.candidate)
            if args.hold:
                print("Temporary trust anchor", Path(tmp) / "cert.pem")
                input("Disposable staging ready. Enter to destroy this project. ")
        finally:
            stage.dc("down", "--volumes", "--timeout", "35")


def version(value):
    if not re.fullmatch("[a-z0-9][a-z0-9.-]{0,39}", value) or value == "latest":
        raise argparse.ArgumentTypeError("Version tag required")
    return value


if __name__ == "__main__":
    main()
