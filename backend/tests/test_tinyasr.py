from unittest.mock import AsyncMock

import pytest

from app.api.streaming import StreamSession, _wav
from app.core.config import settings
from app.services import asr_orchestration as orch, tinyasr
from app.services.asr_providers import ASRFailure

pytestmark = pytest.mark.asyncio


@pytest.mark.parametrize("hint,explicit,expected", [
    ("hi", None, "local-tinyasr"), ("en", None, "local-whisper"),
    ("auto", None, "local-whisper"), ("hinglish", None, "local-whisper"),
    ("hi", "local-whisper", "local-whisper"), ("hi", "local-tinyasr", "local-tinyasr"),
])
async def test_local_routing(monkeypatch, hint, explicit, expected):
    monkeypatch.setattr(settings, "LOCAL_TINYASR_DIR", "pack")
    monkeypatch.setattr(settings, "LOCAL_ASR_MODEL", "whisper")
    monkeypatch.setattr(settings, "PRIMARY_ASR_PROVIDER", "local-whisper")
    monkeypatch.setattr(settings, "SECOND_ASR_ENABLED", False)

    async def fake(provider, *args):
        return {"provider": provider.name, "text": "test", "language": hint}

    monkeypatch.setattr(orch, "_execute", fake)
    result = await orch.orchestrate(b"test", "audio/wav", hint, asr_provider=explicit)
    assert result["primary"]["provider"] == expected


async def test_unavailable_and_invalid_language(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "LOCAL_TINYASR_DIR", str(tmp_path))
    for hint, code in (("hi", "ASR_MODEL_UNAVAILABLE"), ("en", "ASR_UNSUPPORTED_LANGUAGE")):
        with pytest.raises(ASRFailure) as error:
            await orch.orchestrate(b"test", "audio/wav", hint, asr_provider="local-tinyasr")
        assert error.value.code == code


async def test_silence(monkeypatch):
    engine = tinyasr.TinyASR()
    monkeypatch.setattr(engine, "health_check", AsyncMock(return_value={"live": True}))
    monkeypatch.setattr(tinyasr, "_infer", lambda _: pytest.fail("silence reached model"))
    result = await engine.transcribe(_wav(bytes(32000)), "audio/wav", "hi")
    assert result["abstained"] and result["text"] == "" and result["timestamps"] is None


async def test_hindi_stream_without_cloud_permission(monkeypatch):
    session = StreamSession(AsyncMock(), 1, 2, "test", "test")
    monkeypatch.setattr(session, "emit", AsyncMock())
    await session.handle({"type": "start", "session_id": session.id, "generation": session.generation,
                          "format": "pcm_s16le", "sample_rate": 16000,
                          "language": "hi", "asr_provider": "local-tinyasr"})
    assert session.tiny_hindi and not session.allow_external
    assert session.emit.await_args.kwargs["incremental_provider"] == "local-tinyasr"
