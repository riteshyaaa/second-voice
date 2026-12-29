"""Reproduce stats 500 on accumulated data (throwaway probe)."""
import json
import secrets
import time
import urllib.request

API = "http://127.0.0.1:8001"


def call(method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Content-Type": "application/json",
                                          **({"Authorization": f"Bearer {token}"} if token else {})})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, r.read()


email = f"probe{int(time.time())}@t.app"
st, out = call("POST", "/api/v1/auth/register", {"email": email, "password": secrets.token_urlsafe(24)})
token = json.loads(out)["access_token"]
st, out = call("POST", "/api/v1/audio/sessions", {"title": "p"}, token)
sid = json.loads(out)["id"]
st, out = call("POST", f"/api/v1/audio/sessions/{sid}/audio", token=token,
               body=None) if False else (None, None)
# raw upload
req = urllib.request.Request(f"{API}/api/v1/audio/sessions/{sid}/audio", data=b"RIFF....",
                             method="POST", headers={"Content-Type": "audio/wav",
                                                     "Authorization": f"Bearer {token}"})
with urllib.request.urlopen(req, timeout=20) as r:
    audio_id = json.loads(r.read())["audio_id"]
st, out = call("POST", f"/api/v1/transcription/manual?audio_id={audio_id}&manual_transcript=Arav+is+here&language=en", token=token)
tid = json.loads(out)["transcript_id"]
st, out = call("POST", "/api/v1/reconstruction", {"transcript_id": tid}, token)
sug = json.loads(out)
st, out = call("POST", "/api/v1/confirmation", {"suggestion_id": sug["suggestion_id"],
               "final_text": "Aarav is here.", "language": "en", "save_as_learning": True}, token)
print("confirm", st)
st, out = call("GET", "/api/v1/feedback/stats", token=token)
print("stats", st, out[:300])
