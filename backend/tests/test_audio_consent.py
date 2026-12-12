"""Phase 0 privacy regressions. Provider calls are simulated, never live evidence."""
import asyncio
import io
import os
import wave
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import UploadFile
from fastapi.testclient import TestClient

from app import models
from app.api import transcription
from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.main import app

init_db()
client = TestClient(app)


def _wav() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(b"\x00\x00" * 16000)
    return buf.getvalue()


def _auth(email: str):
    r = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _session(h):
    r = client.post("/api/v1/audio/sessions", json={"title": "consent"}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_denied_granted_and_revoked_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    h = _auth("consent-storage@test.app")
    sid = _session(h)
    url = f"/api/v1/audio/sessions/{sid}/audio"
    denied = client.post(url, content=_wav(), headers={**h, "Content-Type": "audio/wav"})
    assert denied.status_code == 403
    assert list(tmp_path.iterdir()) == []

    granted = client.post(url, content=_wav(), headers={**h, "Content-Type": "audio/wav",
                          "X-Audio-Storage-Consent": "true"})
    assert granted.status_code == 200, granted.text
    aid = granted.json()["audio_id"]
    with SessionLocal() as db:
        asset = db.get(models.AudioAsset, aid)
        assert asset.consent_stored is True
        original = asset.file_path
    assert os.path.exists(original)
    normalized = client.post(f"{url}/{aid}/normalize", headers=h)
    assert normalized.status_code == 200, normalized.text
    assert len(list(tmp_path.iterdir())) == 2
    manual = client.post("/api/v1/transcription/manual", params={"audio_id": aid,
        "manual_transcript": "my words"}, headers=h)
    assert manual.status_code == 200, manual.text

    revoked = client.delete(f"{url}/{aid}/storage", headers=h)
    assert revoked.status_code == 200, revoked.text
    assert list(tmp_path.iterdir()) == []
    assert client.get(f"{url}/{aid}", headers=h).status_code == 410
    detail = client.get(f"/api/v1/sessions/{sid}", headers=h).json()
    assert detail["items"][0]["original"] == "my words"
    assert detail["stored_audio"] == []
    with SessionLocal() as db:
        assert db.get(models.AudioAsset, aid).consent_stored is False


def test_transient_audio_has_no_retained_file_and_provider_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "META_API_KEY", "")
    h = _auth("consent-transient@test.app")
    sid = _session(h)

    async def recognized(*_args, **_kwargs):
        return {"transcript": {"text_original": "hello", "language": "en", "provider": "simulated-asr",
                               "model_version": "test", "evidence": {}},
                "response": {"text_original": "hello", "language": "en", "provider": "simulated-asr",
                             "model_version": "test", "detection": {}, "fallback": False, "uncertainty": []}}

    monkeypatch.setattr(transcription, "_recognize", recognized)
    r = client.post("/api/v1/transcription/file", params={"session_id": sid},
                    files={"file": ("test.wav", _wav(), "audio/wav")}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["audio_retained"] is False
    with SessionLocal() as db:
        t = db.get(models.Transcript, r.json()["transcript_id"])
        assert t.text_original == "hello"
        assert t.audio.file_path == "" and t.audio.consent_stored is False
    assert list(tmp_path.iterdir()) == []

    monkeypatch.undo()
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "META_API_KEY", "")
    async def failed(*_args, **_kwargs):
        raise RuntimeError("provider down")
    monkeypatch.setattr(transcription.meta_asr_service, "transcribe_multi", failed)
    before = len(client.get(f"/api/v1/sessions/{sid}", headers=h).json()["items"])
    r = client.post("/api/v1/transcription/file", params={"session_id": sid},
                    files={"file": ("test.wav", _wav(), "audio/wav")}, headers=h)
    assert r.status_code == 502
    assert r.json()["detail"]["code"] == "ASR_PROVIDER_UNAVAILABLE"
    assert len(client.get(f"/api/v1/sessions/{sid}", headers=h).json()["items"]) == before
    assert list(tmp_path.iterdir()) == []


def test_invalid_audio_and_manual_typing_without_audio(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    h = _auth("consent-manual@test.app")
    sid = _session(h)
    bad = client.post("/api/v1/transcription/file", params={"session_id": sid},
                      files={"file": ("bad.wav", b"not audio", "audio/wav")}, headers=h)
    assert bad.status_code == 415
    assert list(tmp_path.iterdir()) == []
    manual = client.post("/api/v1/transcription/manual", params={"session_id": sid,
        "manual_transcript": "I need help", "language": "en"}, headers=h)
    assert manual.status_code == 200, manual.text
    with SessionLocal() as db:
        t = db.get(models.Transcript, manual.json()["transcript_id"])
        assert t.provider == "manual-entry"
        assert t.audio.file_path == ""


def test_cancelled_processing_closes_upload_and_writes_no_asset(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    h = _auth("consent-cancel@test.app")
    sid = _session(h)
    user_id = client.get("/api/v1/auth/me", headers=h).json()["id"]
    async def cancelled(*_args, **_kwargs):
        raise asyncio.CancelledError()
    monkeypatch.setattr(transcription, "_recognize", cancelled)
    upload = UploadFile(filename="test.wav", file=io.BytesIO(_wav()), headers={"content-type": "audio/wav"})
    class Form(dict):
        async def close(self):
            await upload.close()
    class Request:
        async def form(self, **_kwargs):
            return Form(file=upload)
    with SessionLocal() as db:
        user = db.get(models.User, user_id)
        with pytest.raises(asyncio.CancelledError):
            asyncio.run(transcription.transcribe_file(Request(), sid, user=user, db=db))
        assert db.query(models.AudioAsset).filter(models.AudioAsset.session_id == sid).count() == 0
    assert upload.file.closed
    assert list(tmp_path.iterdir()) == []


def test_persistent_upload_failure_removes_file(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    h = _auth("consent-error@test.app")
    sid = _session(h)
    def failed(*_args, **_kwargs):
        raise RuntimeError("analysis failed")
    from app.api import sessions
    monkeypatch.setattr(sessions.audio_intelligence, "analyze_wav16k", failed)
    with pytest.raises(RuntimeError):
        client.post(f"/api/v1/audio/sessions/{sid}/audio", content=_wav(),
                    headers={**h, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"})
    assert list(tmp_path.iterdir()) == []


def test_unconsented_legacy_audio_is_inaccessible_but_not_auto_deleted(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    h = _auth("consent-legacy@test.app")
    sid = _session(h)
    path = tmp_path / "legacy.wav"
    path.write_bytes(_wav())
    with SessionLocal() as db:
        asset = models.AudioAsset(session_id=sid, file_path=str(path), mime="audio/wav",
                                  duration_s=1, quality={}, consent_stored=False)
        db.add(asset)
        db.commit()
        aid = asset.id
    assert client.get(f"/api/v1/audio/sessions/{sid}/audio/{aid}", headers=h).status_code == 410
    assert path.exists()  # historical files need an authorized remediation decision


def test_tts_temp_file_removed_after_success_and_failure(tmp_path, monkeypatch):
    from app.api import speech

    import tempfile
    original_temp = tempfile.NamedTemporaryFile
    monkeypatch.setattr(tempfile, "NamedTemporaryFile",
                        lambda **kw: original_temp(dir=tmp_path, **kw))
    monkeypatch.setattr(settings, "TTS_PROVIDER", "webspeech-fallback")
    h = _auth("consent-tts@test.app")
    sid = _session(h)
    manual = client.post("/api/v1/transcription/manual", params={"session_id": sid,
        "manual_transcript": "hello", "language": "en"}, headers=h).json()
    confirmed = client.post("/api/v1/confirmation", json={"transcript_id": manual["transcript_id"],
        "final_text": "hello", "language": "en"}, headers=h)
    assert confirmed.status_code == 200, confirmed.text
    mid = confirmed.json()["approved_message_id"]
    good = client.post("/api/v1/speech/synthesize", json={"approved_message_id": mid}, headers=h)
    assert good.status_code == 200, good.text
    assert good.json()["fallback"] is True and good.json()["audio_url"] == ""
    assert list(tmp_path.iterdir()) == []

    async def partial_failure(_text, _language, _voice, _speed, path):
        path.write(b"partial")
        raise RuntimeError("provider unavailable")
    monkeypatch.setattr(speech.tts_service, "synthesize", partial_failure)
    monkeypatch.setattr(settings, "TTS_PROVIDER", "google")
    failed = client.post("/api/v1/speech/synthesize", json={"approved_message_id": mid, "allow_external_processing": True}, headers=h)
    assert failed.status_code == 502 and failed.json()["detail"]["code"] == "TTS_ERROR"
    assert list(tmp_path.iterdir()) == []

    monkeypatch.setattr(settings, "TTS_PROVIDER", "google")
    denied = client.post("/api/v1/speech/synthesize", json={"approved_message_id": mid}, headers=h)
    assert denied.status_code == 403
    assert denied.json()["detail"]["code"] == "EXTERNAL_PROCESSING_CONSENT_REQUIRED"


def test_cloud_asr_requires_separate_request_permission(monkeypatch):
    from fastapi import HTTPException

    monkeypatch.setattr(settings, "META_API_KEY", "test-key-never-sent")
    h = _auth("consent-cloud@test.app")
    user_id = client.get("/api/v1/auth/me", headers=h).json()["id"]
    calls = []

    async def simulated(*_args, **_kwargs):
        calls.append(1)
        return {"primary": {"text": "hello", "language": "en", "provider": "simulated-asr",
                            "model_version": "test", "fallback": False},
                "comparison": {"verdict": "single"}, "secondary": None,
                "evidence_package": {"providers": []}}

    monkeypatch.setattr(transcription.meta_asr_service, "transcribe_multi", simulated)
    with SessionLocal() as db:
        user = db.get(models.User, user_id)
        with pytest.raises(HTTPException) as exc:
            asyncio.run(transcription._recognize(_wav(), "audio/wav", {}, "en", [], False, user, db))
        assert exc.value.status_code == 403 and calls == []
        out = asyncio.run(transcription._recognize(_wav(), "audio/wav", {}, "en", [], True, user, db))
        assert out["transcript"]["text_original"] == "hello" and len(calls) == 1


def test_cloud_reconstruction_denied_without_permission(monkeypatch):
    h = _auth("consent-reconstruction@test.app")
    sid = _session(h)
    manual = client.post("/api/v1/transcription/manual", params={"session_id": sid,
        "manual_transcript": "I need water"}, headers=h).json()
    monkeypatch.setattr(settings, "META_API_KEY", "test-key-never-sent")
    denied = client.post("/api/v1/reconstruction", json={"transcript_id": manual["transcript_id"]}, headers=h)
    assert denied.status_code == 403
    assert denied.json()["detail"]["code"] == "EXTERNAL_PROCESSING_CONSENT_REQUIRED"


def test_derivative_failure_leaves_only_authorized_original(tmp_path, monkeypatch):
    from app.services import audio_intelligence, audio_service

    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    h = _auth("consent-derivative@test.app")
    sid = _session(h)
    up = client.post(f"/api/v1/audio/sessions/{sid}/audio", content=_wav(),
                     headers={**h, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"})
    assert up.status_code == 200
    aid = up.json()["audio_id"]

    def failed(_wav):
        raise RuntimeError("quality failure")

    monkeypatch.setattr(audio_intelligence, "analyze_wav16k", failed)
    with SessionLocal() as db:
        asset = db.get(models.AudioAsset, aid)
        with pytest.raises(RuntimeError, match="quality failure"):
            audio_service.derive_normalized(db, asset)
        assert db.query(models.AudioDerivative).filter(models.AudioDerivative.parent_asset_id == aid).count() == 0
    assert len(list(tmp_path.iterdir())) == 1


def test_retention_purge_removes_expired_original_and_derivative(tmp_path, monkeypatch):
    from app.services import audio_service

    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    h = _auth("consent-retention@test.app")
    sid = _session(h)
    up = client.post(f"/api/v1/audio/sessions/{sid}/audio", content=_wav(),
                     headers={**h, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"})
    aid = up.json()["audio_id"]
    normalized = client.post(f"/api/v1/audio/sessions/{sid}/audio/{aid}/normalize", headers=h)
    assert normalized.status_code == 200
    derivative_id = normalized.json()["derivative_id"]
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        asset = db.get(models.AudioAsset, aid)
        asset.created_at = now - timedelta(days=31)
        db.commit()
        assert client.get(f"/api/v1/audio/sessions/{sid}/audio/{aid}/derivatives/{derivative_id}", headers=h).status_code == 410
        assert client.post(f"/api/v1/audio/sessions/{sid}/audio/{aid}/normalize", headers=h).status_code == 410
        assert audio_service.purge_expired_audio(db, now=now) == 1
        db.refresh(asset)
        assert asset.file_path == "" and asset.consent_stored is False
        assert asset.derivatives[0].file_path == "" and asset.derivatives[0].status == "expired"
    assert list(tmp_path.iterdir()) == []


def test_card_uses_confirmed_device_speech_without_cloud_permission(monkeypatch):
    from app.api import speech

    monkeypatch.setattr(settings, "TTS_PROVIDER", "google")
    async def forbidden(*_args, **_kwargs):
        raise AssertionError("cloud TTS must not be called")
    monkeypatch.setattr(speech.tts_service, "synthesize", forbidden)
    h = _auth("consent-card@test.app")
    card = client.get("/api/v1/cards", headers=h).json()[0]
    spoken = client.post(f"/api/v1/cards/{card['id']}/speak", headers=h, json={k: card[k] for k in ("phrase", "language")})
    assert spoken.status_code == 200
    assert spoken.json()["fallback"] is True
    assert spoken.json()["confirmed_text"] == card["phrase"]
