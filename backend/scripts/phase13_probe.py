"""Run from backend via python -m scripts.phase13_probe on disposable loopback PostgreSQL."""
import base64
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

import httpx
from sqlalchemy.engine import make_url
from websockets.sync.client import connect
from websockets.exceptions import InvalidStatus, ConnectionClosed

url = make_url(os.environ["DATABASE_URL"])
if url.host != "127.0.0.1" or url.database != "sv13_test" or url.query or not url.drivername.startswith("postgresql"):
    raise SystemExit("Requires disposable sv13_test")
origin = "http://localhost:13000"
ports = (18000, 18001)
workers = {}
clock = time.perf_counter
client = httpx.Client(trust_env=False, timeout=8)


def root(i):
    return f"http://127.0.0.1:{ports[i]}"


def launch(i):
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(ports[i]),
                             "--no-access-log", "--ws-max-size", "45000"])
    workers[i] = proc
    for _ in range(120):
        time.sleep(.15)
        assert proc.poll() is None
        try:
            if client.get(root(i)+"/readyz").is_success:
                return
        except httpx.HTTPError:
            pass
    raise TimeoutError()


def api(i, path, headers=None, body=None, status=200, method=None):
    r = client.request(method or ("GET" if body is None else "POST"), root(i)+"/api/v1/"+path,
                       headers=headers, json=body)
    assert r.status_code == status, (path, r.status_code)
    return r.json()


def ticket(row):
    auth, path = row
    return api(0, path+"-ticket", auth, {})["ticket"]


def open_ws(i, row, value):
    try:
        return connect(root(i).replace("http:", "ws:")+"/api/v1/"+row[1],
                       subprotocols=["sv-stream-v1", "ticket."+value], origin=origin, proxy=None)
    except InvalidStatus as exc:
        assert exc.response.status_code == 403
        return None


def report(name, values):
    ordered = sorted(values)
    n = len(values)
    print(name, n, "ms", {q: round(1000*ordered[(n*q-1)//100], 2)
                           for q in (50, 95, 99) if n*q <= (n-1)*100}, "max", round(1000*max(values), 2))


def jobs(auth, other):
    from test_audio_utils import valid_wav
    from app.core.database import SessionLocal
    from app.services.adaptation import renew
    from sqlalchemy import text

    ids = []
    for i, phrase in enumerate(("Please wait", "I need water", "Call my friend"), 1):
        sid = api(0, "audio/sessions", auth, {"title":"synthetic"})["id"]
        path = f"audio/sessions/{sid}/audio"
        response = client.post(root(1)+"/api/v1/"+path, content=valid_wav()[:-2]+bytes([i,0]),
            headers={**auth, "Content-Type":"audio/wav", "X-Audio-Storage-Consent":"true"})
        assert response.status_code == 200, response.status_code
        aid = response.json()["audio_id"]
        api(0, path+f"/{aid}", other, status=404)
        clip = api(0, "calibration", auth, dict(audio_id=aid,prompt_text=phrase,reference_text=phrase,
                   storage_consent=True,reference_confirmed=True,training_consent=True))
        ids.append(clip["id"])
    dataset = api(1,"adaptation/datasets",auth,dict(train=ids[:1], validation=ids[1:2],final_test=ids[2:]))
    config = dict(base=dict(identity="bohraanuj23/whisper-small-hindi", revision="fixture",
        artifact_sha256="a"*64, format="native_safetensors", license_status="unverified"),
        dataset_id=dataset["id"],dataset_revision=dataset["revision"],seed=7,steps=20)
    path = "adaptation/jobs"
    keyed = dict(auth, **{"Idempotency-Key":secrets.token_hex(16)})
    jid = api(0,path,keyed,config)["id"]
    api(1,path,keyed,dict(config,seed=8),409)
    job = path+f"/{jid}"
    api(1,job+"/execute",auth,{})
    for _ in range(80):
        row = api(0,job,auth)
        if row["status"]=="running":
            break
        time.sleep(.08)
    assert row["status"]=="running", row
    with SessionLocal() as db:
        db.execute(text("UPDATE adaptation_jobs SET lease_until=clock_timestamp() WHERE id=:id"),dict(id=jid))
        db.commit()
        assert not renew(db,jid,1)
    for _ in range(100):
        time.sleep(.15)
        row = api(1,job,auth)
        if row["status"] not in ("running","queued"):
            break
    assert row["status"]=="completed_test_only" and row["attempt"]==2, row
    api(0,f"calibration/{ids[0]}/training-consent",auth,{"granted":False},method="PATCH")
    with SessionLocal() as db:
        assert db.scalar(text("SELECT status FROM adaptation_models WHERE job_id=:id"),dict(id=jid))=="revoked"
    print("lost lease, retry, synthetic publication and withdrawal passed")
    if sys.platform == "win32":
        path = next(Path(os.environ["STORAGE_DIR"]).glob("u*_s*.wav"))
        with path.open("rb"):
            api(1,"account/data",auth,status=500,method="DELETE")
            api(0,"auth/me",auth,status=401)
        print("interrupted unlink denied access before retry")
    api(0,"account/data",auth,method="DELETE")


def exercise():
    accounts = []
    for i in range(5):
        body = dict(email=secrets.token_hex(8)+"@example.com", password=secrets.token_hex(14))
        token = api(i%2, "auth/register", body=body)["access_token"]
        headers = {"Authorization": "Bearer "+token}
        sid = api(1-i%2, "audio/sessions", headers, {"title":"synthetic"})["id"]
        accounts.append((headers, f"audio/sessions/{sid}/stream"))
    auth = accounts[0][0]
    # Browser cookie secret and digest must travel together across replicas.
    browser = {"Origin":origin, "X-SV-Browser":"1"}
    response = client.post(root(0)+"/api/v1/auth/login", headers=browser, json=body)
    assert response.status_code == 200
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    signed = dict(browser, **{"X-SV-Session":response.json()["access_token"]})
    api(1,"auth/me",signed)
    api(1,"auth/me",browser,status=401)
    api(1,"auth/logout",signed,{})
    api(0,"auth/me",signed,status=401)
    api(1, "auth/me", dict(auth, Origin="https://invalid.example"), status=403)
    value = ticket(accounts[0])
    api(1, "auth/me", {"Authorization":"Bearer "+value}, status=401)
    with ThreadPoolExecutor(2) as executor:
        pair = list(executor.map(lambda i: open_ws(i, accounts[0], value), range(2)))
    assert sum(bool(ws) for ws in pair) == 1
    winner = next(ws for ws in pair if ws)
    winner.recv(3)
    winner.close()
    time.sleep(.25)
    assert not open_ws(1, accounts[0], value)
    assert not open_ws(1, accounts[0], "invalid")
    from sqlalchemy import text
    from app.core.database import engine
    from app.core.security import marker
    expired = ticket(accounts[0])
    with engine.begin() as conn:
        conn.execute(text("UPDATE sv_coord SET expires=clock_timestamp() WHERE scope='ticket' AND token=:token"),
                     dict(token=marker(expired)))
    assert not open_ws(1, accounts[0], expired)
    timings = []
    for i in range(100):
        t = clock()
        api(i%2, "auth/me", auth)
        timings.append(clock()-t)
    report("me", timings)
    print("sequential requests/s", round(100/sum(timings), 1))
    streams, setup, ack = [], [], []
    for i, row in enumerate(accounts):
        value = ticket(row)
        t = clock()
        ws = open_ws(i%2, row, value)
        if i == 4:
            assert ws is None
            print("admission 4/5")
            break
        ready = json.loads(ws.recv(4))
        setup.append(clock()-t)
        msg = {key:ready[key] for key in ("v","generation","session_id")}
        ws.send(json.dumps(dict(msg,type="start",format="pcm_s16le",sample_rate=16000)))
        assert json.loads(ws.recv(3))["state"] == "RECORDING"
        streams.append((ws,msg))
    report("setup", setup)
    for seq in range(1,26):
        for ws,msg in streams:
            t = clock()
            ws.send(json.dumps(dict(msg,type="audio_chunk",seq=seq,data=base64.b64encode(bytes(3200)).decode())))
            assert json.loads(ws.recv(4))["type"] == "chunk_ack"
            ack.append(clock()-t)
    report("ack", ack)
    from app.core import security
    with engine.connect() as conn:
        print("database connections incl observer",conn.scalar(text(
            "SELECT count(*) FROM pg_stat_activity WHERE datname=current_database()")))
        print("coord rows by scope",conn.execute(text(
            "SELECT scope,count(*) FROM sv_coord GROUP BY scope ORDER BY scope")).all())
    samples = []
    for _ in range(100):
        start = clock()
        assert security.identity(security.marker(auth["Authorization"][7:]))
        samples.append(clock()-start)
    report("coord lookup",samples)
    if sys.platform == "win32":
        pids = ",".join(str(worker.pid) for worker in workers.values())
        subprocess.run(["powershell.exe","-NoProfile","-Command",
                        f"$parents=@({pids}); Get-CimInstance Win32_Process | "
                        "Where-Object { $_.ParentProcessId -in $parents -and $_.Name -eq 'python.exe' } | "
                        "ForEach-Object { Get-Process -Id $_.ProcessId } | Select-Object Id,WorkingSet64,CPU"],check=True)
    revoked = ticket(accounts[0])
    t = clock()
    api(1,"auth/logout", auth, {})
    try:
        streams[0][0].recv(5)
        raise AssertionError()
    except ConnectionClosed:
        print("logout to close ms", round(1000*(clock()-t)))
    api(0,"auth/me",auth,status=401)
    assert not open_ws(0, accounts[0], revoked)
    t = clock()
    workers[1].kill()
    workers[1].wait()
    launch(1)
    api(1,"auth/me",accounts[1][0])
    print("restart ms", round(1000*(clock()-t)))
    assert not open_ws(0,accounts[1],ticket(accounts[1]))
    time.sleep(12.2)
    ws = open_ws(0,accounts[1],ticket(accounts[1]))
    assert ws
    ws.close()
    for ws,_ in streams:
        ws.close()
    speech = dict(language="en", final_text="Keep these exact words.", confirm=True)
    keyed = dict(accounts[1][0], **{"Idempotency-Key":secrets.token_hex(16)})
    assert api(0,"speech/authored",keyed,speech)["confirmed_text"] == speech["final_text"]
    api(1,"speech/authored",keyed,speech,409)
    api(0,"account/data",accounts[1][0],method="DELETE")
    api(1,"auth/me",accounts[1][0],status=401)
    jobs(accounts[2][0],accounts[3][0])
    for i in range(5):
        api(i%2,"account/data",accounts[3][0],{})
    api(1,"account/data",accounts[3][0],{},429)
    with engine.begin() as conn:
        conn.execute(text("UPDATE sv_coord SET expires=clock_timestamp() WHERE scope='session' AND token=:key"),
                     dict(key=marker(accounts[3][0]["Authorization"][7:])))
    api(1,"auth/me",accounts[3][0],status=401)
    with engine.begin() as conn:
        conn.execute(text("LOCK TABLE sv_coord IN ACCESS EXCLUSIVE MODE"))
        api(0,"auth/me",accounts[4][0],status=503)
    api(1,"auth/me",accounts[4][0])
    if "--outage" in sys.argv:
        # Explicit test-only maintenance connection. All clients to the disposable DB disconnect.
        from sqlalchemy import create_engine
        admin = create_engine(url.set(database="postgres"),isolation_level="AUTOCOMMIT")
        with admin.connect() as conn:
            try:
                conn.execute(text("ALTER DATABASE sv13_test ALLOW_CONNECTIONS false"))
                conn.execute(text("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='sv13_test'"))
                api(0,"auth/me",accounts[4][0],status=503)
                assert client.get(root(1)+"/readyz").status_code == 503
            finally:
                conn.execute(text("ALTER DATABASE sv13_test ALLOW_CONNECTIONS true"))
        api(0,"auth/me",accounts[4][0])
        print("database unavailable and restored")
    uid = api(0,"auth/me",accounts[4][0])["id"]
    with engine.begin() as conn:
        conn.execute(text("UPDATE users SET password_hash=:hash WHERE id=:id"),
                     dict(hash=security.hash_password(secrets.token_hex(16)),id=uid))
    api(1,"auth/me",accounts[4][0],status=401)
    # Invalid bodies still count toward the IP budget and skip bcrypt.
    with engine.connect() as conn:
        used = conn.scalar(text("SELECT count(*) FROM sv_coord WHERE scope='auth' AND expires>clock_timestamp()"))
    for i in range(120-used):
        api(i%2,"auth/login",body={},status=422)
    for i in range(2):
        api(i,"auth/login",body={},status=429)
    print("PASS")


with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(STORAGE_DIR=tmp, CORS_ORIGINS=origin, JWT_SECRET=secrets.token_hex(32),
                      APP_ENV="development", LOCAL_ASR_MODEL="", META_API_KEY="", TTS_PROVIDER="webspeech-fallback",
                      PRIMARY_ASR_PROVIDER="meta-asr", RATE_LIMIT_PER_MINUTE="120")
    os.environ["PHASE5A_BROWSER"] = "1"
    try:
        launch(0)
        if "--browser" in sys.argv:
            front = Path("../frontend")
            workers[2] = subprocess.Popen(["node","node_modules/next/dist/bin/next","start","-H","127.0.0.1",
                                           "-p","13000"],cwd=front)
            time.sleep(3)
            for phase in ("0-gate-a","8","9","11"):
                subprocess.run(["node",f"tests/phase{phase}-browser.cjs"],cwd=front,timeout=150,check=True)
                print("passed", phase)
        else:
            launch(1)
            if "--jobs" in sys.argv:
                headers = []
                for i in range(2):
                    body = dict(email=secrets.token_hex(8)+"@example.com", password=secrets.token_hex(14))
                    headers.append({"Authorization":"Bearer "+api(i,"auth/register",body=body)["access_token"]})
                jobs(*headers)
            else:
                exercise()
    finally:
        for worker in workers.values():
            worker.terminate()
            worker.wait(10)
