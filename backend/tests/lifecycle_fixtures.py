"""Synthetic API fixtures required by the committed lifecycle suite."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import models
from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.main import app
from test_audio_utils import valid_wav

init_db()
client = TestClient(app)


@pytest.fixture
def user(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "APP_ENV", "test")
    email = f"p5b-{uuid4().hex}@example.com"
    result = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert result.status_code == 200, result.text
    with SessionLocal() as db:
        uid = db.query(models.User).filter_by(email=email).one().id
    return {"Authorization": f"Bearer {result.json()['access_token']}"}, uid


def sample(headers, number, reference):
    sid = client.post("/api/v1/audio/sessions", json={"title": f"Session {number}"}, headers=headers).json()["id"]
    content = valid_wav()[:-2] + bytes([number, 0])
    upload = client.post(f"/api/v1/audio/sessions/{sid}/audio", content=content,
        headers={**headers, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"})
    assert upload.status_code == 200, upload.text
    clip = client.post("/api/v1/calibration", headers=headers, json={"audio_id": upload.json()["audio_id"],
        "prompt_text": reference, "reference_text": reference, "storage_consent": True,
        "reference_confirmed": True, "training_consent": True})
    assert clip.status_code == 200, clip.text
    return clip.json()["id"]


def dataset(headers):
    ids = [sample(headers, i, phrase) for i, phrase in enumerate(("Please wait", "I need water", "Call my friend"), 1)]
    result = client.post("/api/v1/adaptation/datasets", headers=headers,
        json={"train": [ids[0]], "validation": [ids[1]], "final_test": [ids[2]]})
    assert result.status_code == 200, result.text
    return result.json(), ids


def config(data):
    return {"base": {"identity": "bohraanuj23/whisper-small-hindi", "revision": "fixture",
        "artifact_sha256": "a" * 64, "format": "native_safetensors", "license_status": "unverified"},
        "dataset_id": data["id"], "dataset_revision": data["revision"], "seed": 7}
