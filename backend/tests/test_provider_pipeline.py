"""API boundary tests. Synthetic audio and intercepted provider requests."""
import hashlib

import httpx
import pytest

from app.core.config import settings
from app.services import intent_models
from test_input_options import recording
from test_voice_journey import api, client, manual, owner


def test_config_only(owner, monkeypatch):
    url = api + "/speech/options"
    assert client.get(url).status_code == 401
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "private-marker")
    monkeypatch.setattr(settings, "OPENAI_TEXT_MODEL", "")
    monkeypatch.setattr(settings, "LOCAL_ASR_MODEL", "private-path")
    res = client.get(url, headers=owner)
    assert res.status_code == 200 and "private-" not in res.text
    assert next(o for o in res.json()["asr"] if o["id"] == "openai")["configured"]
    assert not next(o for o in res.json()["reasoning"] if o["id"] == "openai")["configured"]


def test_meta_launcher_is_opt_in_and_uses_only_speech_settings(tmp_path, owner, monkeypatch):
    from scripts.local_voice import local_env, meta_env
    path = tmp_path / ".env"
    path.write_text("META_API_KEY=private-marker\nMETA_BASE_URL=https://invalid.example\n"
                    "OPENAI_API_KEY=ignored\nDATABASE_URL=ignored\n", encoding="utf8")
    config = local_env(tmp_path, 3000, tmp_path)
    assert not config["META_API_KEY"] and config["PRIMARY_ASR_PROVIDER"] == "local-whisper"
    selected = meta_env(path)
    assert selected["META_BASE_URL"] == "https://api.meta.ai/v1"
    assert "DATABASE_URL" not in selected and "OPENAI_API_KEY" not in selected
    for key, value in selected.items():
        monkeypatch.setattr(settings, key, value == "true" if key == "PREFER_META_SUGGESTIONS" else value)
    response = client.get(api + "/speech/options", headers=owner)
    assert response.json()["default_asr"] == "meta-asr"
    assert response.json()["default_reasoning"] == "meta"
    assert "private-marker" not in response.text
    path.write_text("META_API_KEY=\n", encoding="utf8")
    with pytest.raises(ValueError):
        meta_env(path)


def test_adjusted_audio_is_separate(owner, monkeypatch):
    original = recording()
    sid = client.post(api + "/audio/sessions", headers=owner, json={}).json()["id"]
    path = api + f"/audio/sessions/{sid}/audio"
    upload = client.post(path, content=original,
                         headers={**owner, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"})
    aid = upload.json()["audio_id"]
    params = dict(audio_id=aid, asr_provider="openai", enhance_audio=True)
    for action in ("/transcription", "/transcription/compare"):
        assert client.post(api + action, headers=owner, json=params).status_code == 403
    assert client.post(api + "/transcription/file", headers=owner,
                       params=dict(session_id=sid, asr_provider="sarvam"),
                       files={"file": ("quiet.wav", original, "audio/wav")}).status_code == 403
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test")
    calls = []

    def reply(request):
        assert original not in request.content
        calls.append(request.url.host)
        return httpx.Response(200, json={"text": "Please wait"})

    real = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(reply), **kw))
    result = client.post(api + "/transcription", headers=owner,
                         json={**params, "allow_external_processing": True})
    assert result.status_code == 200, result.text
    assert calls == ["api.openai.com"]
    assert result.json()["processing"]["applied"]
    assert client.get(path + f"/{aid}", headers=owner).content == original
    item = client.get(api + f"/sessions/{sid}", headers=owner).json()["items"][0]
    assert item["evidence"]["source_audio_sha256"] == hashlib.sha256(original).hexdigest()


@pytest.mark.parametrize("provider", ["anthropic", "openai", "meta"])
def test_explicit_choice_no_silent_substitution(owner, provider, monkeypatch):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    monkeypatch.setattr(settings, "ANTHROPIC_API_KEY", "")
    body = dict(transcript_id=manual(owner, "Call Maya"), reasoning_provider=provider)
    def submit(**extra):
        return client.post(api + "/reconstruction", headers=owner, json={**body, **extra})
    assert submit().status_code == 403
    assert submit(allow_external_processing="true").status_code == 422
    assert submit(local_only=True).status_code == 422
    assert submit(allow_external_processing=True).status_code == 503
    assert submit(reasoning_provider="local-rules").json()["provider"] == "local-rules"


def test_no_profile_in_cloud_request_by_default(owner, monkeypatch):
    client.post(api + "/vocabulary", headers=owner, json={"term": "Aarav", "aliases": ["Arav"]})
    seen = []
    async def intercept(provider, transcript, language, request, context):
        seen.append(context)
        raise ValueError("synthetic upstream failure")
    monkeypatch.setattr(intent_models, "reconstruct", intercept)
    res = client.post(api + "/reconstruction", headers=owner, json={
        "transcript_id": manual(owner, "Call Arav"), "reasoning_provider": "openai",
        "allow_external_processing": True})
    assert res.status_code == 502
    assert len(seen) == 1 and not seen[0]["spark_vocabulary"] and not seen[0]["history"]


def test_repeated_spelling_local_hint_is_revocable(owner, monkeypatch):
    from app.services import asr_providers
    from test_voice_journey import correct
    sid = client.post(api + "/audio/sessions", headers=owner, json={}).json()["id"]
    seen = []

    async def capture(self, data, mime, language_hint, keywords):
        seen.append(keywords)
        return {"text": "Meet Arav", "provider": "local-whisper", "language": "en",
                "model_version": "synthetic"}

    monkeypatch.setattr(asr_providers.LocalWhisperProvider, "transcribe", capture)
    monkeypatch.setattr(asr_providers.LocalWhisperProvider, "_artifact_error", lambda self: None)
    monkeypatch.setattr(asr_providers.LocalWhisperProvider, "_import", staticmethod(lambda: None))
    monkeypatch.setattr(settings, "LOCAL_ASR_MODEL", "synthetic")
    def hints():
        res = client.post(api + "/transcription/file", headers=owner,
                          params=dict(session_id=sid, asr_provider="local-whisper"),
                          files={"file": ("quiet.wav", recording(), "audio/wav")})
        assert res.status_code == 200, res.text
        assert res.json()["text_original"] == "Meet Arav"
        return seen[-1]

    correct(owner, "Call Arav", "Call Aarav")
    assert not hints()
    cid = correct(owner, "Ask Arav", "Ask Aarav")
    assert hints() == ["Aarav"]
    assert client.delete(api + f"/personalization/corrections/{cid}", headers=owner).status_code == 200
    assert not hints()
