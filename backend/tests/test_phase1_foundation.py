"""Phase 1 partial-failure and public error-contract regressions (SQLite test database)."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.orm import Session

from app import models
from app.core.config import Settings
from app.core.database import SessionLocal, init_db
from app.main import app
from test_audio_utils import valid_wav

init_db()
client = TestClient(app, raise_server_exceptions=False)


def _register():
    email = f"phase1-{uuid4().hex}@example.com"
    response = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert response.status_code == 200
    return email, {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_registration_rolls_back_user_when_preferences_fail():
    email = f"phase1-{uuid4().hex}@example.com"

    def fail_preferences(session, flush_context, instances):
        if any(isinstance(obj, models.UserPreference) for obj in session.new):
            raise RuntimeError("synthetic preference write failure")

    event.listen(Session, "before_flush", fail_preferences)
    try:
        response = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    finally:
        event.remove(Session, "before_flush", fail_preferences)
    assert response.status_code == 500
    assert response.json()["error"]["request_id"]
    with SessionLocal() as db:
        assert db.query(models.User).filter_by(email=email).first() is None


def test_confirmation_rolls_back_message_and_status_when_event_fails():
    _, headers = _register()
    session = client.post("/api/v1/audio/sessions", json={"title": "atomic"}, headers=headers).json()
    transcript = client.post("/api/v1/transcription/manual", params={
        "session_id": session["id"], "manual_transcript": "Please help", "language": "en"}, headers=headers).json()

    def fail_event(session, flush_context, instances):
        if any(isinstance(obj, models.ConfirmationEvent) for obj in session.new):
            raise RuntimeError("synthetic confirmation event failure")

    event.listen(Session, "before_flush", fail_event)
    try:
        response = client.post("/api/v1/confirmation", json={"transcript_id": transcript["transcript_id"],
            "final_text": "Please help", "language": "en"}, headers=headers)
    finally:
        event.remove(Session, "before_flush", fail_event)
    assert response.status_code == 500
    with SessionLocal() as db:
        assert db.query(models.ApprovedMessage).filter_by(transcript_id=transcript["transcript_id"]).count() == 0


def test_error_envelope_auth_validation_and_request_correlation():
    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401
    assert unauth.headers["Cache-Control"] == "no-store"
    assert unauth.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"
    assert unauth.json()["error"]["request_id"] == unauth.headers["X-Request-Id"]
    assert unauth.headers["X-Trace-Id"] == unauth.headers["X-Request-Id"]
    secret = "secret-marker-that-must-not-return"
    invalid = client.post("/api/v1/auth/register", json={"email": secret, "password": "short"})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"
    assert secret not in invalid.text
    assert invalid.json()["error"]["details"]


def test_feedback_learning_cannot_read_another_users_transcript():
    _, first = _register()
    _, second = _register()
    session = client.post("/api/v1/audio/sessions", json={"title": "private"}, headers=first).json()
    transcript = client.post("/api/v1/transcription/manual", params={
        "session_id": session["id"], "manual_transcript": "Private words"}, headers=first).json()
    response = client.post("/api/v1/feedback", json={"transcript_id": transcript["transcript_id"],
        "kind": "edit", "final_text": "Private words", "save": True}, headers=second)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_readiness_reports_database_and_disabled_research_inference():
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json()["database"] == "available"
    assert response.json()["research_inference_enabled"] is False


def test_provider_failure_has_safe_envelope_and_no_transient_asset(monkeypatch):
    from app.api import transcription

    _, headers = _register()
    session = client.post("/api/v1/audio/sessions", json={"title": "provider"}, headers=headers).json()

    async def fail_provider(*args, **kwargs):
        raise RuntimeError("private-provider-response-marker")

    monkeypatch.setattr(transcription.meta_asr_service, "transcribe_multi", fail_provider)
    response = client.post(f"/api/v1/transcription/file?session_id={session['id']}",
        files={"file": ("recording.wav", valid_wav(), "audio/wav")}, headers=headers)
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "ASR_PROVIDER_UNAVAILABLE"
    assert response.json()["error"]["retryable"] is True
    assert "private-provider-response-marker" not in response.text
    with SessionLocal() as db:
        assert db.query(models.AudioAsset).filter_by(session_id=session["id"]).count() == 0


def test_production_config_rejects_development_defaults():
    with pytest.raises(ValueError):
        Settings(_env_file=None, APP_ENV="production")
    production = Settings(_env_file=None, APP_ENV="production", STORAGE_DIR="/data/audio",
        DATABASE_URL="postgresql://user:synthetic-db-pass-18@db/app", JWT_SECRET="synthetic-test-key" * 3,
        CORS_ORIGINS="https://example.test")
    assert production.APP_ENV == "production"


@pytest.mark.parametrize("change", [
    {"JWT_SECRET": "dev-only-secret-change-me-32-chars-minimum"},
    {"JWT_SECRET": "x" * 40},
    {"DATABASE_URL": "postgresql://user@db/app"},
    {"DATABASE_URL": "postgresql://user:secondvoice@db/app"},
    {"STORAGE_DIR": "/data/../etc"},
    {"STORAGE_DIR": "relative/path"},
    {"TRUSTED_HOSTS": "*"},
    {"LOG_LEVEL": "DEBUG"},
])
def test_production_rejects_unsafe_override(change):
    safe = dict(APP_ENV="production", STORAGE_DIR="/data/audio",
                DATABASE_URL="postgresql://user:synthetic-db-pass-18@db/app",
                JWT_SECRET="synthetic-test-key" * 3, CORS_ORIGINS="https://example.test")
    with pytest.raises(ValueError) as error:
        Settings(_env_file=None, **(safe | change))
    assert "synthetic-db-pass-18" not in str(error.value)
