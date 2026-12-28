import asyncio

import pytest

from app.core.config import settings
from app.services import asr_orchestration as orch
from app.services import asr_providers
from app.services import uncertainty_service


class Fake(asr_providers.ASRProvider):
    def __init__(self, name="fake", text="I need 2 pills", delay=0, fail=False):
        self.name, self.text, self.delay, self.fail = name, text, delay, fail
        self.active = self.peak = self.calls = 0

    async def transcribe(self, data, mime, language_hint="auto", keywords=None):
        self.calls += 1
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            await asyncio.sleep(self.delay)
            if self.fail:
                raise asr_providers.ASRFailure("ASR_PROVIDER_FAILED", "unavailable")
            return {"text": self.text, "provider": self.name, "model_version": "fixture-1",
                    "language": language_hint, "confidence": None, "timestamps": None}
        finally:
            self.active -= 1

    def supported_languages(self):
        return ["auto", "en", "hi"]

    def supported_formats(self):
        return ["audio/wav"]

    async def health_check(self):
        return {"ok": True, "live": True, "detail": "fixture"}

    def provider_metadata(self):
        return {"name": self.name, "model_version": "fixture-1", "live": True}

    def capabilities(self):
        return asr_providers.ASRCapabilities(self.name, "fixture-1", None,
                                             ("auto", "en", "hi"), ("audio/wav",), device="cpu")


@pytest.fixture(autouse=True)
def reset_runtime(monkeypatch):
    orch._failures.clear()
    orch._slots.clear()
    monkeypatch.setattr(settings, "ASR_MAX_CONCURRENT", 1)
    monkeypatch.setattr(settings, "ASR_CIRCUIT_FAILURES", 2)
    monkeypatch.setattr(settings, "SECOND_ASR_ENABLED", False)
    monkeypatch.setattr(settings, "LOCAL_FALLBACK_ENABLED", False)
    monkeypatch.setattr(settings, "PRIMARY_ASR_PROVIDER", "meta-asr")


@pytest.mark.asyncio
async def test_local_readiness_missing_artifact():
    provider = asr_providers.LocalWhisperProvider("missing-model")
    ready = await provider.readiness()
    assert ready["configured"] and not ready["model_ready"]
    cap = provider.capabilities()
    assert cap.device == "cpu" and cap.word_timestamps and cap.log_probabilities
    assert not cap.streaming and cap.batch and cap.chunked_incremental_batch and not cap.n_best
    assert cap.model_artifact_bytes is None
    with pytest.raises(asr_providers.ASRFailure, match="model directory missing"):
        await provider.transcribe(b"bytes", "audio/wav")


@pytest.mark.asyncio
async def test_provider_concurrency_and_circuit(monkeypatch):
    provider = Fake(delay=.05)
    await asyncio.gather(*(orch._execute(provider, b"x", "audio/wav", "en", []) for _ in range(3)))
    assert provider.peak == 1
    provider.fail = True
    for _ in range(2):
        with pytest.raises(asr_providers.ASRFailure, match="unavailable"):
            await orch._execute(provider, b"x", "audio/wav", "en", [])
    assert orch.provider_health()["fake"]["circuit_open"]
    with pytest.raises(asr_providers.ASRFailure) as exc:
        await orch._execute(provider, b"x", "audio/wav", "en", [])
    assert exc.value.code == "ASR_CIRCUIT_OPEN" and provider.calls == 5


@pytest.mark.asyncio
async def test_timeout_and_cancellation(monkeypatch):
    provider = Fake(delay=2)
    monkeypatch.setattr(settings, "ASR_TIMEOUT_S", 1.0)
    with pytest.raises(asr_providers.ASRFailure) as exc:
        await orch._execute(provider, b"x", "audio/wav", "en", [])
    assert exc.value.code == "ASR_TIMEOUT" and provider.active == 0
    task = asyncio.create_task(orch._execute(provider, b"x", "audio/wav", "en", []))
    await asyncio.sleep(.01)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert provider.active == 0


@pytest.mark.asyncio
async def test_local_routing_and_cloud_permission(monkeypatch):
    local = Fake(name="local-whisper", text="मुझे पानी चाहिए")
    monkeypatch.setattr(asr_providers, "local_provider", lambda: local)
    monkeypatch.setattr(settings, "PRIMARY_ASR_PROVIDER", "local-whisper")
    monkeypatch.setattr(settings, "META_API_KEY", "configured-fixture-key")
    out = await orch.orchestrate(b"x", "audio/wav", "hi", allow_external_processing=False)
    assert out["primary"]["provider"] == "local-whisper"
    assert out["evidence_package"]["routing_decisions"][0]["reason"] == "configured_primary"
    assert len(out["evidence_package"]["source_audio_sha256"]) == 64
    monkeypatch.setattr(settings, "PRIMARY_ASR_PROVIDER", "meta-asr")
    with pytest.raises(asr_providers.ASRFailure) as exc:
        await orch.orchestrate(b"x", "audio/wav", "hi", allow_external_processing=False)
    assert exc.value.code == "EXTERNAL_PROCESSING_CONSENT_REQUIRED"
    monkeypatch.setattr(settings, "LOCAL_FALLBACK_ENABLED", True)
    out = await orch.orchestrate(b"x", "audio/wav", "hi", allow_external_processing=False)
    assert out["primary"]["provider"] == "local-whisper"
    assert out["evidence_package"]["routing_decisions"][0]["reason"] == "cloud_permission_absent"


def test_evidence_and_abstention():
    first = {"text": "I need 2 pills", "language": "en", "provider": "a", "model_version": "r1"}
    second = {"text": "I need no pills", "language": "en", "provider": "b", "model_version": "r2"}
    comparison = orch.compare_transcripts(first, second)
    assert comparison["number_disagreement"] and comparison["negation_disagreement"]
    assert orch.compare_transcripts({**first, "text": "two pills"},
                                    {**second, "text": "three pills"})["number_disagreement"]
    package = orch.evidence_package(first, second, None, "test")
    assert [c["text"] for c in package["candidates"]] == [first["text"], second["text"]]
    assert package["model_confidence"] is None
    indicators = uncertainty_service.summarize({**first, "text": ""}, comparison, None)
    assert any(x["kind"] == "empty_output" for x in indicators)
    assert uncertainty_service.calibration_status()["calibrated"] is False


@pytest.mark.asyncio
async def test_empty_primary_abstains_before_persistence(monkeypatch):
    from fastapi import HTTPException
    from app.api import transcription

    class Db:
        def query(self, _model):
            return self
        def filter(self, _condition):
            return self
        def all(self):
            return []
        def rollback(self):
            pass

    async def empty(*_args, **_kwargs):
        return {"primary": {"text": "", "provider": "local-whisper", "language": "hi"},
                "secondary": None, "comparison": {"verdict": "single"}, "evidence_package": {}}

    monkeypatch.setattr(transcription.meta_asr_service, "transcribe_multi", empty)
    # This unit checks abstention; Phase 5A tests exercise real profile queries.
    monkeypatch.setattr(transcription.personalization_service, "asr_vocabulary",
                        lambda *_args, local_hints=False: [])
    monkeypatch.setattr(settings, "PRIMARY_ASR_PROVIDER", "local-whisper")
    with pytest.raises(HTTPException) as exc:
        await transcription._recognize(b"x", "audio/wav", {}, "hi", [], False,
                                       type("User", (), {"id": 1})(), Db())
    assert exc.value.status_code == 409 and exc.value.detail["code"] == "ASR_ABSTAINED"
