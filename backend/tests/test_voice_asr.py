"""Synthetic API and provider boundary checks. No remote calls or model required."""
import base64
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app import models
from app.api import transcription
from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.main import app
from app.services import asr_orchestration as orch, asr_providers
from test_audio_utils import valid_wav
from test_phase7_streaming import _connect, _send, _user


@pytest.fixture
def account(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "META_API_KEY", "")
    init_db()
    client = TestClient(app)
    headers = _user(client)
    sid = client.post("/api/v1/audio/sessions", headers=headers, json={}).json()["id"]
    return client, headers, sid


def readings(text="Please wait"):
    primary = {"provider": "first", "text": " ", "language": "en"}
    other = {"provider": "second", "text": text, "language": "en"}
    return {"primary": primary, "secondary": other, "comparison": orch.compare_transcripts(primary, other),
            "evidence_package": orch.evidence_package(primary, other, {}, "primary-empty")}


@pytest.mark.asyncio
async def test_exact_silence_skips_decoder_but_one_bit_still_reaches_model(monkeypatch):
    provider = asr_providers.LocalWhisperProvider("fixture")
    monkeypatch.setattr(provider, "_artifact_error", lambda: None)
    monkeypatch.setattr(provider, "_import", lambda: None)
    monkeypatch.setattr(provider, "_initialize", Mock())
    provider._model = Mock()
    provider._model.transcribe.return_value = ([SimpleNamespace(text="Wait")], SimpleNamespace(language="en"))
    silent = await provider.transcribe(valid_wav(), "audio/wav", "en", ["Water"])
    assert silent["text"] == "" and silent["inference_skipped"] == "digital_silence"
    provider._initialize.assert_not_called()
    provider._model.transcribe.assert_not_called()
    quiet = await provider.transcribe(valid_wav()[:-2] + b"\x01\x00", "audio/wav")
    assert quiet["text"] == "Wait"
    provider._model.transcribe.assert_called_once()


@pytest.mark.asyncio
async def test_runtime_loader_error_is_not_reported_ready(monkeypatch):
    provider = asr_providers.LocalWhisperProvider("fixture")
    monkeypatch.setattr(provider, "_artifact_error", lambda: None)
    monkeypatch.setattr(provider, "_import", Mock(side_effect=OSError("private DLL path")))
    status = await provider.readiness()
    assert not status["model_ready"] and "private" not in status["detail"]
    assert provider.provider_metadata()["live"] is False


@pytest.mark.parametrize("bad", [{"text": "x" * 5001}, {"text": "null\x00byte"},
                                  {"confidence": float("nan")}, {"language": "a" * 17},
                                  {"timestamps": ["x" * 530000]}])
def test_unsafe_provider_results_fail_before_comparison(bad):
    with pytest.raises(asr_providers.ASRFailure) as exc:
        orch._validate_result({"provider": "fixture", "text": "Wait", **bad})
    assert exc.value.code == "ASR_PROVIDER_RESPONSE"


def test_final_secondary_keeps_engine_order_and_no_self_comparison(account, monkeypatch):
    client, headers, sid = account

    async def second(*args, **kwargs):
        return readings()

    monkeypatch.setattr(transcription.meta_asr_service, "transcribe_multi", second)
    with _connect(client, sid, headers) as ws:
        ready = ws.receive_json()
        _send(ws, ready, "start", format="pcm_s16le", sample_rate=16000, language="en")
        assert ws.receive_json()["state"] == "RECORDING"
        _send(ws, ready, "audio_chunk", seq=1, data=base64.b64encode(b"\x01\x02" * 16000).decode())
        assert ws.receive_json()["type"] == "chunk_ack"
        _send(ws, ready, "finalize")
        assert ws.receive_json()["state"] == "FINALIZING"
        result = ws.receive_json()
        assert result["selected_candidate"] == "secondary" and result["provider"] == "second"
        assert {i["kind"] for i in result["uncertainty"] if i["severity"] == "risk"} >= {"secondary_only"}
    detail = client.get(f"/api/v1/sessions/{sid}", headers=headers).json()
    evidence = detail["items"][0]["evidence"]
    assert evidence["secondary_text"] is None and evidence["selected_candidate"] == "secondary"
    assert [c["text"] for c in evidence["candidates"]] == [" ", "Please wait"]


def test_two_empty_candidates_do_not_create_a_transcript(account, monkeypatch):
    client, headers, sid = account

    async def empty(*args, **kwargs):
        return readings("")

    monkeypatch.setattr(transcription.meta_asr_service, "transcribe_multi", empty)
    result = client.post("/api/v1/transcription/file", params={"session_id": sid}, headers=headers,
                         files={"file": ("audio.wav", valid_wav(), "audio/wav")})
    assert result.status_code == 409 and result.json()["error"]["code"] == "ASR_ABSTAINED"
    assert client.get(f"/api/v1/sessions/{sid}", headers=headers).json()["items"] == []


@pytest.mark.parametrize("endpoint", ["/transcription", "/transcription/compare"])
def test_audio_expiring_during_inference_is_not_published(account, monkeypatch, endpoint):
    client, headers, sid = account
    upload = client.post(f"/api/v1/audio/sessions/{sid}/audio", content=valid_wav(),
                         headers={**headers, "Content-Type": "audio/wav", "X-Audio-Storage-Consent": "true"})
    aid = upload.json()["audio_id"]

    async def expire(*args, **kwargs):
        with SessionLocal() as db:
            db.get(models.AudioAsset, aid).created_at = datetime.now(timezone.utc) - timedelta(days=400)
            db.commit()
        return readings()

    monkeypatch.setattr(transcription.meta_asr_service, "transcribe_multi", expire)
    result = client.post("/api/v1" + endpoint, json={"audio_id": aid}, headers=headers)
    assert result.status_code == 410 and "Please wait" not in result.text
    with SessionLocal() as db:
        assert not db.query(models.Transcript).filter_by(audio_id=aid).count()
