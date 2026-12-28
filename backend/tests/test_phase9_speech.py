import asyncio
import io
import uuid
import wave

import pytest
from fastapi.testclient import TestClient

from app import models
from app.api import speech
from app.core.config import settings
from app.core.database import init_db, SessionLocal
from app.main import app
from app.services import tts_service as tts

init_db()
client = TestClient(app)
base = "/api/v1/speech/"


@pytest.fixture
def auth():
    r = client.post("/api/v1/auth/register", json={"email": f"{uuid.uuid4()}@example.org", "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def approved(auth):
    data = {"final_text": "  Riya, do not take 15 mg आज. ", "confirm": True, "language": "hinglish"}
    r = client.post(base + "authored", headers=auth, json=data)
    assert r.json()["confirmed_text"] == data["final_text"]
    assert "no-store" in r.headers["cache-control"]
    with SessionLocal() as db:
        return db.get(models.TTSRequest, r.json()["tts_request_id"]).approved_message_id


def test_binding_and_limits(auth):
    url = base + "synthesize"
    mid = approved(auth)
    body = {"approved_message_id": mid}
    for change in ({"text": "substitute"}, {"pitch": 4}, {"allow_external_processing": "true"}):
        assert client.post(url, headers=auth, json={**body, **change}).status_code == 422
    with SessionLocal() as db:
        row = db.get(models.ApprovedMessage, mid)
        with speech.admission(row.user_id):
            assert client.post(url, headers=auth, json=body).status_code == 429
        row.final_text = "substitute"
        db.commit()
    assert client.post(url, headers=auth, json=body).status_code == 409
    assert client.delete("/api/v1/account/data", headers=auth).status_code == 200
    assert client.post(url, headers=auth, json=body).status_code == 401


def test_local_voice_requires_bound_message_and_can_use_browser(auth, monkeypatch):
    mid = approved(auth)
    calls = []
    monkeypatch.setattr(speech.hindi_speech, "available", lambda lang: lang == "hinglish")
    def render(text, speed):
        calls.append((text, speed))
        output = io.BytesIO()
        with wave.open(output, "wb") as stream:
            stream.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            stream.writeframes(b"\x01\x00" * 16000)
        return output.getvalue()
    monkeypatch.setattr(speech.hindi_speech, "synthesize", render)
    def send(**extra):
        return client.post(base + "synthesize", headers=auth, json={
            "approved_message_id": mid, "provider": "device", "speed": 1.2, **extra})
    assert send(approved_message_id=99999999).status_code == 404
    assert send(prefer_browser=True).json()["fallback"]
    assert not calls
    response = send()
    result = response.json()
    assert result["provider"] == "local-piper" and not result["fallback"]
    assert result["audio_url"].startswith("data:audio/wav;base64,")
    assert calls == [(result["confirmed_text"], 1.2)]
    assert "no-store" in response.headers["cache-control"]


def test_options(auth):
    for options in ({"tts_pitch": 3}, {"tts_speed": 0}, {"tts_volume": -1},
                    {"tts_provider": "remote"}, {"tts_voice": "<voice>"}):
        assert client.patch("/api/v1/preferences", headers=auth, json=options).status_code == 422
    assert client.post(base+"preview", headers=auth, json={"language": "mr"}).status_code == 422
    assert client.post(base+"authored", headers=auth, json={
        "confirm": False, "language": "en", "final_text": "no"}).status_code == 422
    assert client.post(base+"authored", headers=auth, json={
        "confirm": True, "language": "en", "final_text": "x"*1001}).status_code == 422
    device = client.get(base+"voices", headers=auth).json()["registry"][0]
    assert not device["external"] and not device["verified_languages"] and not device["streaming"]


def test_timeout_and_revocation(auth, monkeypatch):
    mid = approved(auth)
    monkeypatch.setattr(settings, "TTS_PROVIDER", "google")
    assert client.post(base+"preview", headers=auth, json={}).status_code == 403
    assert client.post(base+"preview", headers=auth, json={
        "expected_provider": "azure", "allow_external_processing": True}).status_code == 409
    monkeypatch.setattr(speech, "TIMEOUT", 0.01)
    async def slow(*args):
        await asyncio.sleep(1)
    monkeypatch.setattr(tts, "synthesize", slow)
    body = {"approved_message_id": mid, "allow_external_processing": True}
    assert client.post(base+"synthesize", headers=auth, json=body).status_code == 504

    async def revoke(*args):
        with SessionLocal() as db:
            db.query(models.ConfirmationEvent).filter_by(approved_message_id=mid).delete()
            db.commit()
        args[-1].write(wav())
        return dict(provider="google", voice="test", fallback=False)
    monkeypatch.setattr(speech, "TIMEOUT", 1)
    monkeypatch.setattr(tts, "synthesize", revoke)
    assert client.post(base+"synthesize", headers=auth, json=body).status_code == 409


def wav():
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        w.writeframes(bytes(range(256)))
    return out.getvalue()


def test_audio_and_markup(monkeypatch):
    tts.validate_audio(wav())
    for data in (b"", b"ID3", wav()[:-2], wav()+b"xx", bytes(tts.MAX_AUDIO+2),
                 wav()[:44]+bytes(256), wav().replace(b"WAVE", b"fake")):
        with pytest.raises(ValueError):
            tts.validate_audio(data)
    monkeypatch.setattr(settings, "TTS_PROVIDER", "azure")
    monkeypatch.setattr(settings, "AZURE_SPEECH_KEY", "mock")
    monkeypatch.setattr(settings, "AZURE_SPEECH_REGION", "mock")
    async def capture(*args, content):
        assert b"&lt;audio&gt;&amp;" in content and b"<audio>" not in content
        return wav()
    monkeypatch.setattr(tts, "_request", capture)
    asyncio.run(tts.synthesize("<audio>&", "en", "", 1, io.BytesIO()))


def test_sqlite_migration(tmp_path):
    from scripts.migrate_phase9_sqlite import upgrade
    import sqlite3
    path = tmp_path / "test.db"
    with sqlite3.connect(path) as conn:
        conn.executescript("CREATE TABLE user_preferences(tts_speed FLOAT);"
                           "INSERT INTO user_preferences VALUES(1.2);"
                           "CREATE TABLE confirmation_events(approved_message_id INTEGER);")
        assert upgrade(path).startswith("upgraded")
        assert upgrade(path) == "already upgraded"
        assert conn.execute("SELECT * FROM user_preferences").fetchone() == (1.2, 1, 1, "device")


def test_access_purpose_and_id_reuse(auth):
    session = client.post("/api/v1/audio/sessions", headers=auth, json={"title": "test"}).json()
    ticket = client.post(f"/api/v1/audio/sessions/{session['id']}/stream-ticket", headers=auth).json()["ticket"]
    assert client.get(base+"voices", headers={"Authorization": "Bearer " + ticket}).status_code == 401
    assert client.post(base+"preview", content=b"x"*65537, headers=auth).status_code == 413
    uid = client.get("/api/v1/auth/me", headers=auth).json()["id"]
    assert client.delete("/api/v1/account/data", headers=auth).status_code == 200
    with SessionLocal() as db:
        db.add(models.User(id=uid, email=f"{uuid.uuid4()}@example.org", password_hash="different"))
        db.commit()
    assert client.get(base+"voices", headers=auth).status_code == 401


def test_spelling_punctuation():
    from app.services.language_service import transliterate_preview
    assert transliterate_preview("मुझे मदद चाहिए।", "roman")["preview"] == "mujhe madad chahiye।"


def test_stale_card_review(auth):
    card = client.get("/api/v1/cards", headers=auth).json()[0]
    response = client.post(f"/api/v1/cards/{card['id']}/speak", headers=auth,
                           json={"phrase": "different", "language": card["language"]})
    assert response.status_code == 409


@pytest.mark.parametrize("route", ["synthesize", "preview"])
def test_revocation_during_render_returns_no_speech(auth, monkeypatch, route):
    from app.core import security

    mid = approved(auth)
    key = security.marker(auth["Authorization"].split()[1])

    async def revoke_before_return(*args):
        security.revoke(key)
        return dict(provider="synthetic", voice="", fallback=False, audio_url="must-not-leak")

    monkeypatch.setattr(speech, "render", revoke_before_return)
    body = {"approved_message_id": mid} if route == "synthesize" else {"language": "en"}
    response = client.post(base + route, headers=auth, json=body)
    assert response.status_code == 401 and "must-not-leak" not in response.text
    with SessionLocal() as db:
        assert db.query(models.TTSRequest).filter_by(approved_message_id=mid).count() == 1
