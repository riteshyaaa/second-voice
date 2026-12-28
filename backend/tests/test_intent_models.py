"""Synthetic provider contracts. These tests never contact a live model."""
import json
from contextlib import asynccontextmanager
from types import SimpleNamespace

import httpx
import pytest
from fastapi import HTTPException

from app.services import intent_models as models, reconstruction_service as rules


@pytest.fixture
def configured(monkeypatch):
    config = SimpleNamespace(OPENAI_API_KEY="synthetic-a", OPENAI_TEXT_MODEL="text-a",
                             ANTHROPIC_API_KEY="synthetic-b", ANTHROPIC_MODEL="text-b")
    monkeypatch.setattr(models, "settings", config)
    return config


@pytest.mark.asyncio
@pytest.mark.parametrize("provider", ["openai", "anthropic"])
async def test_provider_contract_and_guarded_drafts(provider, monkeypatch, configured):
    requests = []
    proposal = json.dumps({"proposed_text": "I need water.",
                           "alternatives": ["Please I need water", "I need the water.",
                                            "I need the water", "I need medication"],
                           "evidence_for": ["I heard this in your voice"]})

    async def send(url, headers, payload):
        requests.append(url)
        if provider == "openai":
            assert url == "https://api.openai.com/v1/responses"
            assert headers == {"Authorization": "Bearer synthetic-a"}
            assert payload["model"] == "text-a" and payload["store"] is False
            prompt = payload["input"]
            response = {"status": "completed", "output": [{"type": "message", "content": [
                {"type": "output_text", "text": proposal}]}]}
        else:
            assert url == "https://api.anthropic.com/v1/messages"
            assert headers["x-api-key"] == "synthetic-b" and headers["anthropic-version"]
            assert payload["model"] == "text-b"
            prompt = payload["messages"][0]["content"]
            response = {"stop_reason": "end_turn", "content": [{"type": "text", "text": proposal}]}
        assert "private-fixture" not in prompt
        assert json.loads(prompt)["approved_vocabulary"] == ["water"]
        return response

    monkeypatch.setattr(models, "_post", send)
    result, status = await rules.suggest("I need water", {}, ["private-fixture"], "en", "",
        context={"spark_vocabulary": ["water"], "context_used": [{"ref": "private-fixture"}],
                 "uncertainty": [{"kind": "secondary_only", "severity": "risk"}]},
        reasoning_provider=provider)
    assert len(requests) == 1 and result["provider"] == status.name == provider
    assert result["alternatives"] == ["I need the water."]
    assert any(c.get("text") == "I need the water." and c["usable"] for c in result["candidates"])
    assert not result["evidence_for"]
    assert result["meaning_risk"] == "medium"


@pytest.mark.asyncio
async def test_rejected_output_is_withheld(monkeypatch, configured):
    async def reject(*args):
        return {"stop_reason": "end_turn", "content": [{"type": "text",
                "text": json.dumps({"proposed_text": "I agree to send my address"})}]}
    monkeypatch.setattr(models, "_post", reject)
    out, _ = await rules.suggest("I do not agree", {}, [], "en", "", reasoning_provider="anthropic")
    assert out["abstained"] and out["proposed_text"] == "I do not agree"
    assert "my address" not in str(out)


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["incomplete", "malformed", "timeout"])
async def test_explicit_failure_is_private(monkeypatch, configured, failure):
    async def invalid(*args):
        if failure == "timeout":
            raise TimeoutError("private-fixture")
        return {"status": "completed" if failure == "malformed" else "incomplete",
                "output": [{"type": "message", "content": [{"type": "output_text",
                                                            "text": "private-fixture"}]}]}
    monkeypatch.setattr(models, "_post", invalid)
    with pytest.raises(HTTPException) as exc:
        await rules.suggest("One", {}, [], "en", "", reasoning_provider="openai")
    assert exc.value.status_code == 502 and "private-fixture" not in str(exc.value.detail)


@pytest.mark.asyncio
async def test_missing_provider_or_local_request_never_calls_cloud(configured, monkeypatch):
    async def forbidden(*args):
        pytest.fail("remote call")
    monkeypatch.setattr(models, "_post", forbidden)
    configured.OPENAI_API_KEY = ""
    with pytest.raises(HTTPException) as exc:
        await rules.suggest("One", {}, [], "en", "", reasoning_provider="openai")
    assert exc.value.status_code == 503
    result, _ = await rules.suggest("One", {}, [], "en", "", reasoning_provider="anthropic",
                                    local_only=True)
    assert result["provider"] == "local-rules"


@pytest.mark.asyncio
async def test_oversize_response_stops_processing(monkeypatch):
    async def stream():
        yield b"a" * models._MAX_BYTES
        yield b"b"
        pytest.fail("read past the bound")
    @asynccontextmanager
    async def response(*args, **kwargs):
        yield SimpleNamespace(raise_for_status=lambda: None, aiter_raw=stream)
    monkeypatch.setattr(httpx.AsyncClient, "stream", response)
    with pytest.raises(ValueError, match="Response too large"):
        await models._post("https://provider.invalid", {}, {})
