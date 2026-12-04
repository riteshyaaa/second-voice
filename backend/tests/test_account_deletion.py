"""Account removal is owner-scoped and preserves unrelated users."""
import io
import wave

from fastapi.testclient import TestClient

from app import models
from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.main import app
from app.services import audio_service

init_db()
client = TestClient(app)


def _auth(email):
    response = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _wav():
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(b"\0\0" * 16000)
    return data.getvalue()


def _stored(h):
    sid = client.post("/api/v1/audio/sessions", json={"title": "test"}, headers=h).json()["id"]
    result = client.post(f"/api/v1/audio/sessions/{sid}/audio", content=_wav(), headers={
        **h, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"})
    assert result.status_code == 200, result.text
    return sid, result.json()["audio_id"]


def test_delete_account_clears_owned_rows_files_and_token_only(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    mine = _auth("delete-one@test.app")
    other = _auth("delete-other@test.app")
    my_id = client.get("/api/v1/auth/me", headers=mine).json()["id"]
    other_id = client.get("/api/v1/auth/me", headers=other).json()["id"]
    _, my_audio = _stored(mine)
    _, other_audio = _stored(other)
    with SessionLocal() as db:
        mine_asset = db.get(models.AudioAsset, my_audio)
        other_asset = db.get(models.AudioAsset, other_audio)
        my_path, other_path = mine_asset.file_path, other_asset.file_path
        db.add_all([
            models.CalibrationClip(user_id=my_id, audio_id=my_audio, prompt_text="synthetic", consent_granted=True),
            models.RestorationJob(audio_id=my_audio, checkpoint="test"),
            models.VocabularyEntry(user_id=my_id, term="test", normalized="test"),
            models.CommMemory(user_id=my_id, content="synthetic"),
            models.ProfileRevision(user_id=my_id, entity="vocab", entity_id=1, snapshot={}),
            models.LearningEvent(user_id=my_id, kind="vocab", detail={}),
            models.Correction(user_id=my_id, original_text="synthetic", corrected_text="synthetic"),
            models.CommCard(user_id=my_id, label="test", phrase="synthetic"),
        ])
        db.commit()
    assert client.delete("/api/v1/account/data", headers=mine).json() == {"deleted": True}
    with SessionLocal() as db:
        assert db.get(models.User, my_id) is None
        assert db.get(models.User, other_id) is not None
        assert db.get(models.AudioAsset, my_audio) is None
        assert db.get(models.AudioAsset, other_audio) is not None
        assert db.query(models.CalibrationClip).filter_by(user_id=my_id).count() == 0
        assert db.query(models.RestorationJob).filter_by(audio_id=my_audio).count() == 0
        for model in (models.VocabularyEntry, models.CommMemory, models.ProfileRevision,
                      models.LearningEvent, models.Correction, models.CommCard, models.UserPreference):
            assert db.query(model).filter_by(user_id=my_id).count() == 0
    assert not __import__("pathlib").Path(my_path).exists()
    assert __import__("pathlib").Path(other_path).exists()
    assert client.get("/api/v1/auth/me", headers=mine).status_code == 401
    assert client.get("/api/v1/auth/me", headers=other).status_code == 200


def test_shared_file_blocks_deletion_and_preserves_both_accounts(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    mine = _auth("delete-shared-one@test.app")
    other = _auth("delete-shared-other@test.app")
    _, my_audio = _stored(mine)
    _, other_audio = _stored(other)
    with SessionLocal() as db:
        my_path = db.get(models.AudioAsset, my_audio).file_path
        db.get(models.AudioAsset, other_audio).file_path = my_path
        db.commit()
    response = client.delete("/api/v1/account/data", headers=mine)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "ACCOUNT_FILE_OWNERSHIP_CONFLICT"
    assert __import__("pathlib").Path(my_path).exists()
    assert client.get("/api/v1/auth/me", headers=mine).status_code == 200
    assert client.get("/api/v1/auth/me", headers=other).status_code == 200


def test_file_failure_keeps_rows_for_retry(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    mine = _auth("delete-retry@test.app")
    _, audio_id = _stored(mine)
    original = audio_service.revoke_audio
    def fail(_path):
        raise OSError("synthetic failure")
    monkeypatch.setattr(audio_service, "revoke_audio", fail)
    assert client.delete("/api/v1/account/data", headers=mine).status_code == 500
    with SessionLocal() as db:
        assert db.get(models.AudioAsset, audio_id) is not None
    monkeypatch.setattr(audio_service, "revoke_audio", original)
    assert client.delete("/api/v1/account/data", headers=mine).status_code == 200
