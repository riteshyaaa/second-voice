"""End-to-end safety: TTS rejects unconfirmed text; confirmation authorizes it."""
from test_audio_utils import valid_wav
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_confirm.db")
if os.path.exists("./test_confirm.db"):
    os.remove("./test_confirm.db")

from fastapi.testclient import TestClient

from app.core.database import SessionLocal, init_db
from app.main import app
from app import models

init_db()
client = TestClient(app)


def _auth():
    r = client.post("/api/v1/auth/register", json={"email": "confirm@test.app", "password": "password123"})
    assert r.status_code in (200, 409)
    if r.status_code == 409:
        r = client.post("/api/v1/auth/login", json={"email": "confirm@test.app", "password": "password123"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_unconfirmed_tts_rejected():
    h = _auth()
    s = client.post("/api/v1/audio/sessions", json={"title": "t", "language": "en"}, headers=h).json()
    up = client.post(f"/api/v1/audio/sessions/{s['id']}/audio", content=valid_wav(), headers={**h, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"}).json()
    t = client.post("/api/v1/transcription/manual", params={"audio_id": up["audio_id"], "manual_transcript": "I need help", "language": "en"}, headers=h).json()
    sg = client.post("/api/v1/reconstruction", json={"transcript_id": t["transcript_id"]}, headers=h).json()
    # An unknown ID cannot authorize speech.
    r = client.post("/api/v1/speech/synthesize", json={"approved_message_id": 999999}, headers=h)
    assert r.status_code in (404, 409)
    # now the real flow: confirm → speak works
    c = client.post("/api/v1/confirmation", json={"suggestion_id": sg["suggestion_id"], "final_text": "I need help.", "language": "en"}, headers=h).json()
    r2 = client.post("/api/v1/speech/synthesize", json={"approved_message_id": c["approved_message_id"]}, headers=h).json()
    assert "audio_url" in r2
    assert r2["confirmed_text"] == "I need help."
    assert r2["confirmed_language"] == "en"


def test_existing_message_without_confirmation_event_is_rejected():
    h = _auth()
    user_id = client.get("/api/v1/auth/me", headers=h).json()["id"]
    with SessionLocal() as db:
        msg = models.ApprovedMessage(user_id=user_id, final_text="Do not speak this", language="en", source="edited")
        db.add(msg)
        db.commit()
        db.refresh(msg)
        message_id = msg.id
    response = client.post("/api/v1/speech/synthesize", json={"approved_message_id": message_id}, headers=h)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "UNCONFIRMED"
