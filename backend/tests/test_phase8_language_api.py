"""Phase 8 language boundaries: preferences, cloud permission and capability honesty."""
from fastapi.testclient import TestClient

from app.core.database import init_db
from app.main import app
from app.api import languages
from app.middleware.rate_limit import reset as reset_auth_rate_limit


init_db()
client = TestClient(app)


def _headers(email: str) -> dict[str, str]:
    reset_auth_rate_limit()
    response = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    if response.status_code == 409:
        response = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_preferences_validation_and_owner_isolation():
    a, b = _headers("phase8-a@test.app"), _headers("phase8-b@test.app")
    assert client.patch("/api/v1/preferences", headers=a, json={"preferred_language": "auto", "script": "mixed"}).status_code == 200
    assert client.get("/api/v1/preferences", headers=a).json()["preferred_language"] == "auto"
    assert client.get("/api/v1/preferences", headers=b).json()["preferred_language"] != "auto"
    assert client.patch("/api/v1/preferences", headers=a, json={"preferred_language": "xx"}).status_code == 422


def test_translation_requires_request_permission_for_cloud(monkeypatch):
    a = _headers("phase8-cloud@test.app")
    calls = []
    monkeypatch.setattr(languages, "meta_available", lambda _: True)

    async def fake_translate(text, target):
        calls.append((text, target))
        raise RuntimeError("provider failed")

    monkeypatch.setattr(languages.muse_spark_service, "translate", fake_translate)
    body = {"text": "मुझे मदद चाहिए", "target": "en"}
    local = client.post("/api/v1/languages/translate", headers=a, json=body)
    assert local.status_code == 200 and local.json()["provider"] == "phrasebook"
    assert calls == []
    cloud = client.post("/api/v1/languages/translate", headers=a,
                        json={**body, "allow_external_processing": True})
    assert cloud.status_code == 502 and cloud.json()["detail"]["code"] == "TRANSLATION_PROVIDER_FAILED"
    assert len(calls) == 1


def test_capabilities_do_not_claim_code_switching():
    data = client.get("/api/v1/languages").json()
    assert data["verified_communication_languages"] == []
    assert data["tts"]["mixed_language_pronunciation_verified"] is False
    local = next(p for p in data["capabilities"] if p["provider"] == "local-whisper")
    assert local["chunked_incremental_batch"] is True
    assert local["streaming"] is False
    assert local["code_switching"] == "unverified"
    assert local["automatic_language_detection"] is True
    assert local["transliteration"] == "none"


def test_transliteration_preview_requires_auth_and_keeps_source():
    body = {"text": "मुझे मदद चाहिए", "target_script": "roman"}
    assert client.post("/api/v1/languages/transliterate", json=body).status_code == 401
    result = client.post("/api/v1/languages/transliterate", headers=_headers("phase8-translit@test.app"), json=body)
    assert result.status_code == 200
    assert result.json()["original"] == body["text"]
    assert result.json()["preview"] == "mujhe madad chahiye"
