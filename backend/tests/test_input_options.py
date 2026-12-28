"""Synthetic PCM and mocked vendor responses only."""
import hashlib
import io
import struct
import wave

import httpx
import pytest

from app.core.config import settings
from app.services import asr_orchestration as pipeline
from app.services.asr_providers import ASRFailure
from app.services.speech_input import adjust_level


def recording(level=500, seconds=1):
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(struct.pack("<hh", level, -level) * (8000 * seconds))
    return out.getvalue()


@pytest.fixture(autouse=True)
def isolate(monkeypatch):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-only")
    monkeypatch.setattr(settings, "OPENAI_ASR_MODEL", "gpt-transcribe")
    monkeypatch.setattr(settings, "SARVAM_API_KEY", "test-only")
    monkeypatch.setattr(settings, "SARVAM_ASR_MODEL", "saaras:v4")
    monkeypatch.setattr(settings, "LOCAL_FALLBACK_ENABLED", True)
    for state in ("_failures", "_successes", "_slots"):
        monkeypatch.setattr(pipeline, state, {})
    client = httpx.AsyncClient
    def install(handler):
        monkeypatch.setattr(httpx, "AsyncClient",
                            lambda **kw: client(transport=httpx.MockTransport(handler), **kw))
    install(lambda request: pytest.fail("Unexpected network request"))
    return install


def test_level_adjustment():
    for level in (0, 1, 32767):
        original = recording(level)
        copy, info = adjust_level(original)
        assert copy == original and not info["applied"]
    boosted, info = adjust_level(recording())
    assert 0 < info["gain_db"] <= 9
    assert 500 < struct.unpack_from("<h", boosted, 44)[0] <= 23170


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["sarvam", "openai"])
async def test_selected_cloud_only(name, isolate, monkeypatch):
    original = recording()
    adjusted, info = adjust_level(original)
    calls = []
    monkeypatch.setattr(pipeline.asr_providers, "second_available", lambda: pytest.fail("secondary"))

    def reply(request):
        calls.append(str(request.url))
        assert adjusted in request.content and original not in request.content
        assert b"Amrit" in request.content
        if name == "sarvam":
            assert calls == ["https://api.sarvam.ai/speech-to-text"]
            assert b"codemix" in request.content and b"keyterms" in request.content
            assert request.headers["api-subscription-key"] == "test-only"
            return httpx.Response(200, json={"transcript": "Amrit", "language_code": "hi-IN"})
        assert calls == ["https://api.openai.com/v1/audio/transcriptions"]
        assert request.headers["Authorization"] == "Bearer test-only"
        assert request.content.count(b"languages[]") == 2
        return httpx.Response(200, json={"text": "Amrit"})

    isolate(reply)
    result = await pipeline.orchestrate(original, "audio/wav", "hinglish", ["Amrit"],
                                        force_secondary=True, allow_external_processing=True,
                                        asr_provider=name, enhance_audio=True)
    assert len(calls) == 1 and result["secondary"] is None
    assert result["primary"]["text"] == "Amrit"
    evidence = result["evidence_package"]
    assert evidence["source_audio_sha256"] == hashlib.sha256(original).hexdigest()
    assert evidence["processing"] == info
    assert evidence["audio_representation"]["provider_input"] == "enhanced"


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["meta-asr", "openai", "sarvam"])
async def test_permission_and_config_required(name, monkeypatch):
    with pytest.raises(ASRFailure) as denied:
        await pipeline.orchestrate(recording(), "audio/wav", asr_provider=name)
    assert denied.value.code == "EXTERNAL_PROCESSING_CONSENT_REQUIRED"
    monkeypatch.setattr(settings, name.split("-")[0].upper() + "_API_KEY", "")
    with pytest.raises(ASRFailure) as missing:
        await pipeline.orchestrate(recording(), "audio/wav", asr_provider=name, allow_external_processing=True)
    assert missing.value.code == "ASR_CONFIGURATION"


@pytest.mark.asyncio
async def test_silence_and_sarvam_limit():
    opts = dict(asr_provider="sarvam", allow_external_processing=True, enhance_audio=True)
    silent = await pipeline.orchestrate(recording(0), "audio/wav", **opts)
    assert silent["primary"]["inference_skipped"] == "digital_silence"
    with pytest.raises(ASRFailure) as long:
        await pipeline.orchestrate(recording(seconds=31), "audio/wav", **opts)
    assert long.value.code == "ASR_DURATION_LIMIT"


@pytest.mark.asyncio
@pytest.mark.parametrize("code", ["ASR_PROVIDER_RESPONSE", "ASR_ERROR", "ASR_TIMEOUT"])
async def test_quiet_audio_sent_and_errors_redacted(code, isolate):
    def reply(request):
        assert recording(1) in request.content
        if code == "ASR_TIMEOUT":
            raise httpx.ReadTimeout("private")
        if code == "ASR_ERROR":
            return httpx.Response(503, text="private")
        return httpx.Response(200, json={"text": "private", "extra": "x" * 131072})

    isolate(reply)
    with pytest.raises(ASRFailure) as failure:
        await pipeline.orchestrate(recording(1), "audio/wav", asr_provider="openai",
                                   allow_external_processing=True, enhance_audio=True)
    assert failure.value.code == code and "private" not in str(failure.value)
