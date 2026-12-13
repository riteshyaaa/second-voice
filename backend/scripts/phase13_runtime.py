"""Disposable Phase 13 Linux Compose only. Run as a module from backend."""
import base64
from concurrent.futures import ThreadPoolExecutor
import io
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import wave

import httpx
from websockets.sync.client import connect
from websockets.exceptions import ConnectionClosed

from app.services.audio_service import normalize_to_wav16k

clock = time.perf_counter
client = httpx.Client(trust_env=False, timeout=100)
root = Path(__file__).resolve().parents[2]
revision = "sha256:3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb"


def fixture(lang):
    refs = json.loads((root/"infrastructure/bench-clips/refs.jsonl").read_text(encoding="utf8"))
    path = (root/next(r["file"] for r in refs if r["language"] == lang)).resolve()
    assert path.is_relative_to(root/"infrastructure/bench-clips")
    return path.read_bytes()


def base(i):
    return f"http://127.0.0.1:{18000+i}"


class Account:
    def __init__(self):
        self.headers = {}
        self.creds = dict(email=secrets.token_hex(10)+"@example.com", password=secrets.token_hex(16))
        self.login("register")
        self.sid = self.api(1,"audio/sessions",dict(title="runtime fixture"))["id"]
        self.path = f"audio/sessions/{self.sid}"

    def login(self, action="login"):
        token = self.api(0,"auth/"+action,self.creds)["access_token"]
        self.headers = {"Authorization":"Bearer "+token}

    def api(self, i, route, body=None, method=None, status=200, **kwargs):
        response = client.request(method or ("POST" if body is not None else "GET"),
                                  base(i)+"/api/v1/"+route,headers=self.headers,json=body,**kwargs)
        assert response.status_code == status, (route, response.status_code, status)
        return response.json()

    def detail(self):
        return self.api(1,f"sessions/{self.sid}")

    def batch(self, i=0, lang="hi"):
        return client.post(base(i)+"/api/v1/transcription/file",headers=self.headers,
                           params=dict(session_id=self.sid,language_hint=lang),
                           files={"file":("fixture.wav",fixture(lang),"audio/wav")})

    def delete(self):
        self.api(1,"account/data",method="DELETE")


def stream(i, lang, mode="normal", *, record=None, account=None):
    a = account or Account()
    path = a.path+"/stream"
    ticket = a.api(1-i,path+"-ticket",{})["ticket"]
    with connect(base(i).replace("http:", "ws:")+"/api/v1/"+path,origin="http://localhost:13000",
                 subprotocols=["sv-stream-v1","ticket."+ticket],proxy=None) as ws:
        ready = json.loads(ws.recv(5))
        keys = {k:ready[k] for k in ("v","session_id","generation")}
        event = ready["event_seq"]

        def send(kind, **fields):
            ws.send(json.dumps({**keys,"type":kind,**fields}))

        def receive():
            nonlocal event
            msg = json.loads(ws.recv(60))
            event += 1
            assert all(msg[k]==v for k,v in keys.items()) and msg["event_seq"]==event
            assert "error" not in msg["type"], msg.get("code")
            return msg

        send("start",language=lang,format="pcm_s16le",sample_rate=16000)
        assert receive()["state"]=="RECORDING"
        with wave.open(io.BytesIO(normalize_to_wav16k(fixture(lang),"audio/wav"))) as reader:
            pcm = reader.readframes(reader.getnframes())
        start = clock()
        for seq,offset in enumerate(range(0,len(pcm),32000),1):
            sent = clock()
            send("audio_chunk",seq=seq,data=base64.b64encode(pcm[offset:offset+32000]).decode())
            ack = receive()
            assert ack["type"]=="chunk_ack" and ack["seq"]==seq
            if record:
                record("ack", clock()-sent)
            if mode == "ingest" and seq == 1:
                send("cancel")
                assert receive()["type"] == "cancelled"
                return
            if seq == 2 and mode == "normal":
                part = receive()
                assert part["type"]=="provisional_transcript" and part["text"] and part["segment_id"]
                if record:
                    record("partial", clock()-start)
                print(lang,"first provisional s",round(clock()-start,3),flush=True)
        before = starts() if mode in ("lease", "remote") else None
        end = clock()
        send("finalize")
        assert receive()["state"]=="FINALIZING"
        if mode == "remote":
            until = clock()+12
            while starts() == before:
                assert clock() < until
                time.sleep(.05)
            other = Account()
            body = dict(generation=keys["generation"])
            other.api(1-i, path+"-cancel", body, status=404)
            other.delete()
            assert a.api(1-i, path+"-cancel", body)["lease_released"]
            a.api(1-i, path+"-cancel", body, status=404)
            try:
                while True:
                    assert json.loads(ws.recv(8))["type"] != "final_transcript"
            except ConnectionClosed:
                pass
            assert not a.detail()["items"]
            a.delete()
            print("cross-account rejection and remote lease cancellation passed")
            return
        if mode=="lease":
            until = clock()+12
            while starts()==before:
                assert clock()<until
            project = os.environ["SV13_PROJECT"]
            replica = project+"-api1-1"
            meta = json.loads(subprocess.check_output(["docker","inspect",replica]))[0]
            assert i==0 and meta["Config"]["Labels"]["com.docker.compose.project"]==project
            subprocess.run(["docker","pause",meta["Id"]],check=True,stdout=subprocess.DEVNULL)
            try:
                time.sleep(13)
                new_ticket = a.api(1,path+"-ticket",{})["ticket"]
                with connect(base(1).replace("http:", "ws:")+"/api/v1/"+path,
                             origin="http://localhost:13000",proxy=None,
                             subprotocols=["sv-stream-v1","ticket."+new_ticket]) as second:
                    new = json.loads(second.recv(5))
                    assert new["generation"]!=keys["generation"]
                    second.send(json.dumps(dict(keys,type="cancel")))
                    assert json.loads(second.recv(5))["code"]=="STALE_SESSION"
            finally:
                subprocess.run(["docker","unpause",meta["Id"]],check=True,stdout=subprocess.DEVNULL)
            try:
                while True:
                    assert json.loads(ws.recv(8))["type"]!="final_transcript"
            except ConnectionClosed:
                pass
            assert not a.detail()["items"]
            print("expired lease, generation rollover and stale publication rejection passed")
            a.delete()
            return
        if mode == "cancel":
            send("cancel")
            assert receive()["type"]=="cancelled"
            print("cancel ack s",round(clock()-end,3))
            time.sleep(4)
            assert not a.detail()["items"]
            a.delete()
            return
        final = receive()
        assert final["type"]=="final_transcript" and final["provider"]=="local-whisper"
        assert final["text"] and not final["audio_retained"] and final["revision"]>part["revision"]
        if record:
            record("final", clock()-end)
        print(lang,"audio s",len(pcm)/32000,"final s",round(clock()-end,3),flush=True)
        assert receive()["state"]=="REVIEW_REQUIRED"
    detail = a.detail()
    assert len(detail["items"])==1 and not detail["approved"] and not detail["stored_audio"]
    row = detail["items"][0]
    evidence = row["evidence"]["candidates"][0]
    assert row["original"]==final["text"]==evidence["text"]
    assert evidence["model_revision"]==revision and evidence["word_timestamps"]
    a.api(1-i,"speech/synthesize",dict(approved_message_id=2147483647,provider="device"),status=404)
    exact = "Please wait." if lang=="en" else "\u0915\u0943\u092a\u092f\u093e \u0930\u0941\u0915\u0947\u0902\u0964"
    confirmed = a.api(i,"confirmation",dict(transcript_id=row["transcript_id"],final_text=exact,
                                              language=lang,force=True))
    speech = a.api(1-i,"speech/synthesize",dict(approved_message_id=confirmed["approved_message_id"],
                                              provider="device"))
    assert speech["confirmed_text"]==exact and a.detail()["items"][0]["original"]==final["text"]
    print(lang,"evidence and exact confirmation passed")
    if account is None:
        a.delete()


def worker():
    project = os.environ["SV13_PROJECT"]
    if not __debug__ or not project.startswith("sv13focus") or not project.isalnum():
        raise SystemExit("Use a fresh sv13focus project and enable Python assertions")
    for index in range(2):
        replica = f"{project}-api{index+1}-1"
        api = json.loads(subprocess.check_output(["docker","inspect",replica]))[0]
        assert api["Config"]["Labels"]["com.docker.compose.project"]==project
        assert api["NetworkSettings"]["Ports"]["8000/tcp"]==[
            {"HostIp":"127.0.0.1","HostPort":str(18000+index)}]
    name = project+"-asr-1"
    meta = json.loads(subprocess.check_output(["docker","inspect",name]))[0]
    config = meta["Config"]
    assert config["Labels"]["com.docker.compose.project"] == project
    assert config["Labels"]["com.docker.compose.service"] == "asr"
    assert "SV13_LOCAL_TIMINGS=1" in config["Env"]
    return meta["Id"]


def starts():
    lines = subprocess.check_output(["docker","logs",target],stderr=subprocess.STDOUT)
    return lines.count(b"worker start n=")


def active(previous, future):
    until = clock()+10
    while clock()<until:
        if starts()>previous:
            assert not future.done(), "missed active window"
            return
        time.sleep(.08)
    raise AssertionError("no inference start")


def stored(a):
    r = client.post(base(0)+"/api/v1/"+a.path+"/audio",content=fixture("hi"),
                    headers={**a.headers,"Content-Type":"audio/wav","X-Audio-Storage-Consent":"true"})
    assert r.status_code==200, r.status_code
    return r.json()["audio_id"]


def privacy():
    for case in ("logout","revoke","delete"):
        a = Account()
        aid = stored(a)
        path = a.path+f"/audio/{aid}"
        assert client.get(base(1)+"/api/v1/"+path,headers=a.headers).content==fixture("hi")
        other = Account()
        other.api(1,path,status=404)
        other.delete()
        before = starts()
        future = pool.submit(client.post,base(0)+"/api/v1/transcription",headers=a.headers,
                             json=dict(audio_id=aid,language_hint="hi"))
        active(before,future)
        start = clock()
        if case=="logout":
            a.api(1,"auth/logout",{})
        elif case=="revoke":
            a.api(1,path+"/storage",method="DELETE")
        else:
            a.delete()
        print(case,"control ms",round(1000*(clock()-start)), "inflight",not future.done())
        r = future.result()
        print("result",r.status_code)
        assert r.status_code in (401,410)
        if case=="delete":
            a.api(0,"auth/me",status=401)
            continue
        if case=="logout":
            a.api(0,"auth/me",status=401)
            a.login()
        else:
            a.api(0,path,status=410)
        assert not a.detail()["items"]
        a.delete()


def parallel():
    users = [Account(),Account()]
    begin = clock()
    tasks = [pool.submit(a.batch,i,"en") for i,a in enumerate(users)]
    for a,task in zip(users,tasks):
        r = task.result()
        print("parallel",r.status_code,round(r.elapsed.total_seconds(),3))
        assert r.status_code==200 and len(a.detail()["items"])==1
    print("pair wall",round(clock()-begin,3))
    for a in users:
        a.delete()


def crash():
    a,b = Account(),Account()
    before = starts()
    running = pool.submit(a.batch)
    active(before,running)
    queued = pool.submit(b.batch,1,"en")
    time.sleep(.3)
    assert not running.done() and not queued.done()
    subprocess.run(["docker","kill",target],check=True,stdout=subprocess.DEVNULL)
    start = clock()
    for f,u in ((running,a),(queued,b)):
        r = f.result()
        print("interrupted",r.status_code)
        assert r.status_code==503 and not u.detail()["items"]
    assert not client.get(base(1)+"/healthz").json()["asr_live"]
    subprocess.run(["docker","start",target],check=True,stdout=subprocess.DEVNULL)
    while not client.get(base(1)+"/healthz").json()["asr_live"]:
        assert clock()-start<90
        time.sleep(.25)
    print("restart to provider ready s",round(clock()-start,3))
    r = b.batch(1,"en")
    print("restart to valid s",round(clock()-start,3),r.status_code)
    assert r.status_code==200 and len(b.detail()["items"])==1 and not a.detail()["items"]
    a.delete()
    b.delete()


def drain():
    a = Account()
    previous = starts()
    running = pool.submit(a.batch)
    active(previous,running)
    start = clock()
    subprocess.run(["docker","stop","--time","100",target],check=True,stdout=subprocess.DEVNULL)
    r = running.result()
    print("drain s",round(clock()-start,3),r.status_code)
    assert r.status_code==200 and len(a.detail()["items"])==1
    a.delete()


def cancel_job():
    from test_audio_utils import valid_wav
    a = Account()
    ids = []
    for i, phrase in enumerate(("Please wait", "I need water", "Call my friend"), 1):
        sid = a.api(0,"audio/sessions",dict(title="synthetic"))["id"]
        r = client.post(base(0)+f"/api/v1/audio/sessions/{sid}/audio",
                        content=valid_wav()[:-2]+bytes([i,0]),
                        headers={**a.headers,"Content-Type":"audio/wav","X-Audio-Storage-Consent":"true"})
        clip = a.api(1,"calibration",dict(audio_id=r.json()["audio_id"],prompt_text=phrase,
                     reference_text=phrase,storage_consent=True,reference_confirmed=True,training_consent=True))
        ids.append(clip["id"])
    dataset = a.api(1,"adaptation/datasets",dict(train=ids[:1],validation=ids[1:2],final_test=ids[2:]))
    config = dict(base=dict(identity="bohraanuj23/whisper-small-hindi",revision="fixture",
                            artifact_sha256="a"*64,format="native_safetensors",license_status="unverified"),
                  dataset_id=dataset["id"],dataset_revision=dataset["revision"],seed=7,steps=20)
    job = a.api(0,"adaptation/jobs",config)
    path = "adaptation/jobs/"+str(job["id"])
    a.api(0,path+"/execute",{})
    deadline = clock()+8
    while a.api(0,path)["status"]!="running":
        assert clock()<deadline
        time.sleep(.05)
    assert a.api(1,path+"/cancel",{})["status"]=="cancelled"
    time.sleep(1)
    result = a.api(0,path)
    assert result["status"]=="cancelled" and not result["artifact_id"]
    a.delete()
    print("cross-replica synthetic job cancellation passed")


def retry_cleanup():
    a = Account()
    uid = a.api(0,"auth/me")["id"]
    stored(a)
    replica = os.environ["SV13_PROJECT"]+"-api1-1"
    meta = json.loads(subprocess.check_output(["docker","inspect",replica]))[0]
    assert meta["Config"]["Labels"]["com.docker.compose.project"]==os.environ["SV13_PROJECT"]
    blocker = f"/data/audio/adaptation/u{int(uid)}/fixture-{secrets.token_hex(12)}"
    def inject(operation):
        subprocess.run(["docker","exec",meta["Id"],"python","-c",
                        "from pathlib import Path; p=Path("+repr(blocker)+"); "+operation],check=True)
    inject("p.parent.mkdir(parents=True,exist_ok=True); p.touch(exist_ok=False)")
    try:
        a.api(0,"account/data",method="DELETE",status=409)
        a.api(1,"auth/me",status=401)
    finally:
        inject("p.unlink()")
    a.delete()
    a.api(0,"account/data",method="DELETE",status=401)
    print("cleanup denial, retry and stale duplicate passed")


if __name__=="__main__":
    target = worker()
    with ThreadPoolExecutor(max_workers=2) as pool:
        if sys.argv[1]=="streams":
            stream(0,"en")
            stream(1,"hi")
        elif sys.argv[1]=="privacy":
            privacy()
            stream(1,"hi","cancel")
        elif sys.argv[1]=="parallel":
            parallel()
        elif sys.argv[1]=="crash":
            crash()
        elif sys.argv[1]=="remote":
            stream(0, "hi", "remote")
        elif sys.argv[1]=="lease":
            stream(0,"hi","lease")
        elif sys.argv[1]=="drain":
            drain()
        elif sys.argv[1]=="job":
            cancel_job()
        elif sys.argv[1]=="cleanup":
            retry_cleanup()
        elif sys.argv[1]=="timeout":
            a = Account()
            start = clock()
            response = a.batch(1)
            assert response.status_code==503 and response.json()["error"]["code"]=="ASR_TIMEOUT"
            print("timeout response s", round(clock()-start,3))
            time.sleep(5)
            assert not a.detail()["items"]
            a.delete()
        else:
            raise SystemExit("use streams, privacy, parallel, crash, remote, lease, job, timeout, cleanup or drain")
