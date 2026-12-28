"""Explicit, text-only providers. Credentials and endpoints never come from a transcript."""
import asyncio
import json
from contextlib import aclosing

import httpx
from fastapi import HTTPException

from ..core.config import settings
from ..core.providers import ProviderStatus
from .muse_spark_service import SparkSuggestion, _extract_text
from .prompts import RECONSTRUCTION_SYSTEM


_LIMIT = asyncio.Semaphore(2)
_MAX_BYTES = 64 * 1024
_SYSTEM = RECONSTRUCTION_SYSTEM + """
Keep the speaker's language, including code switching. Offer at most three distinct
readings grounded in a specific recognition difference or approved correction.
Use [] when no alternative is supported. Do not add polite filler or stock requests.
If uncertain, keep the transcript as proposed_text and request clarification.
Never label a model inference as acoustic evidence."""


async def _post(url: str, headers: dict, payload: dict) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode()
    if len(data) > _MAX_BYTES:
        raise ValueError("Request too large")
    headers.update({"Content-Type": "application/json", "Accept-Encoding": "identity"})
    async with httpx.AsyncClient(timeout=25, follow_redirects=False, trust_env=False) as client:
        async with client.stream("POST", url, headers=headers, content=data) as response:
            response.raise_for_status()
            buffer = bytearray()
            async with aclosing(response.aiter_raw()) as chunks:
                async for chunk in chunks:
                    if len(buffer) + len(chunk) > _MAX_BYTES:
                        raise ValueError("Response too large")
                    buffer.extend(chunk)
    return json.loads(buffer)


async def reconstruct(provider: str, transcript: str, language: str, request: str,
                      context: dict) -> tuple[SparkSuggestion, ProviderStatus]:
    if provider == "openai":
        key, model = settings.OPENAI_API_KEY, settings.OPENAI_TEXT_MODEL
    elif provider == "anthropic":
        key, model = settings.ANTHROPIC_API_KEY, settings.ANTHROPIC_MODEL
    else:
        raise HTTPException(422, "Unsupported text provider")
    if not key.strip() or not model.strip() or len(model) > 80:
        raise HTTPException(503, {"code": "TEXT_MODEL_UNAVAILABLE",
                                  "message": "Selected text model is unavailable."})
    # Context was filtered for this owner and cloud consent by the API.
    # Do not serialize the entire context, local alias map or audit records.
    prompt = json.dumps({
        "asr_interpretation": transcript,
        "secondary_transcript": context.get("secondary_text"),
        "language_preference": language,
        "user_request": request[:2000],
        "approved_vocabulary": context.get("spark_vocabulary", [])[:50],
        "correction_patterns": context.get("pattern_hints", [])[:5],
        "communication_history": context.get("history", [])[-5:],
        "uncertainty_indicators": [item.get("kind") for item in context.get("uncertainty", [])[:20]],
    }, ensure_ascii=False)
    async with asyncio.timeout(30), _LIMIT:
        if provider == "openai":
            body = await _post("https://api.openai.com/v1/responses",
                               {"Authorization": f"Bearer {key}"},
                               {"model": model, "instructions": _SYSTEM, "store": False,
                                "input": prompt, "max_output_tokens": 2500})
            if body.get("status") != "completed":
                raise ValueError("Incomplete response")
            content = _extract_text(body)
        else:
            body = await _post("https://api.anthropic.com/v1/messages",
                               {"x-api-key": key, "anthropic-version": "2023-06-01"},
                               {"model": model, "system": _SYSTEM, "max_tokens": 2500,
                                "messages": [{"role": "user", "content": prompt}]})
            if body.get("stop_reason") != "end_turn":
                raise ValueError("Incomplete response")
            content = "".join(item["text"] for item in body["content"] if item["type"] == "text")
    suggestion = SparkSuggestion.model_validate_json(content)
    if not suggestion.proposed_text.strip():
        raise ValueError("Missing proposal")
    return suggestion, ProviderStatus(provider, model, True, "live")
