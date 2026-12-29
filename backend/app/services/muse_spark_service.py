"""Muse Spark — contextual reconstruction layer (structured JSON, validated).

Sends clearly separated inputs; returns structured suggestions. Malformed
model output → one retry → rules-only fallback (labelled, never faked).
"""
import json
import asyncio

from pydantic import BaseModel, ConfigDict, Field

from ..core.config import settings
from ..core.providers import ProviderStatus, meta_available
from . import prompts


class SparkSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    proposed_text: str = Field(default="", max_length=5000)
    explanation: str = Field(default="", max_length=1000)
    changed_words: list[dict] = Field(default_factory=list, max_length=30)
    alternatives: list[str] = Field(default_factory=list, max_length=4)
    needs_clarification: bool = False
    clarification_question: str = Field(default="", max_length=240)
    meaning_risk: str = Field(default="low", pattern="^(low|medium|high)$")
    evidence_for: list[str] = Field(default_factory=list, max_length=12)
    evidence_missing: list[str] = Field(default_factory=list, max_length=12)
    uncertainty_reasons: list[str] = Field(default_factory=list, max_length=12)


# Per-process cap; queued calls remain cancellable. Deployment-wide capacity
# still depends on worker count and needs operational measurement at Gate C.
_SPARK_LIMIT = asyncio.Semaphore(2)


def _endpoint() -> str:
    # Responses API: Meta's recommended surface; lets us cap reasoning effort
    # so thinking tokens can't starve the structured answer (verified live).
    return settings.META_BASE_URL.rstrip("/") + "/responses"


def _payload(system: str, user_obj: dict, max_tokens: int = 2500, effort: str = "low") -> dict:
    encoded = json.dumps(user_obj, ensure_ascii=False)
    if len(encoded.encode("utf-8")) > 32_768:
        raise ValueError("provider request exceeds limit")
    return {
        "model": settings.META_SPARK_MODEL,
        "instructions": system,
        "input": encoded,
        "reasoning": {"effort": effort},
        "max_output_tokens": max_tokens,
        "temperature": 0.2,
    }


def _extract_text(body: dict) -> str:
    parts: list[str] = []
    output = body.get("output", [])
    if not isinstance(output, list) or len(output) > 16:
        raise ValueError("invalid provider output")
    for item in output:
        if not isinstance(item, dict):
            raise ValueError("invalid provider message")
        if item.get("type") != "message":
            continue
        content = item.get("content", [])
        if not isinstance(content, list) or len(content) > 16:
            raise ValueError("invalid provider content")
        for block in content:
            if not isinstance(block, dict):
                raise ValueError("invalid provider content block")
            if block.get("type") in ("output_text", "text"):
                value = block.get("text")
                if not isinstance(value, str):
                    raise ValueError("invalid provider text")
                parts.append(value)
    return "".join(parts)


async def _call(payload: dict) -> dict:
    from .meta_http import MetaHTTPError, MetaResponseTooLarge, meta_post

    headers = {"Authorization": f"Bearer {settings.META_API_KEY}", "Content-Type": "application/json"}
    try:
        resp = await meta_post(_endpoint(), label="spark", model=settings.META_SPARK_MODEL,
                               headers=headers, timeout_s=settings.META_TIMEOUT_S,
                               content={"json": payload}, max_response_bytes=32_768)
    except MetaHTTPError as exc:
        if exc.status == 401:
            raise RuntimeError("Meta API key rejected (401).")
        if exc.status == 429:
            raise RuntimeError("Meta rate limit (429).")
        raise RuntimeError(f"Meta Spark error {exc.status}.") from exc
    except MetaResponseTooLarge as exc:
        raise RuntimeError("Meta Spark response exceeded the configured limit.") from exc
    if len(resp.content) > 32_768:
        raise ValueError("provider response too large")
    body = resp.json()
    if not isinstance(body, dict):
        raise ValueError("provider response must be an object")
    if body.get("status") not in ("completed", None):
        raise ValueError(f"response {body.get('status')}: {(body.get('incomplete_details') or {})}")
    content = _extract_text(body)
    if not content.strip():
        raise ValueError("empty content (reasoning consumed the token budget?)")
    return json.loads(content)


async def reconstruct(
    transcript: str,
    asr_note: str,
    vocabulary: list[str],
    history: list[str],
    language: str,
    user_request: str,
    reliability: str = "",
    pattern_hints: list[str] | None = None,
    secondary_transcript: str | None = None,
    uncertainty_indicators: list[dict] | None = None,
    language_spans: list[dict] | None = None,
) -> tuple[SparkSuggestion, ProviderStatus]:
    """Returns (suggestion, status). Raises RuntimeError when Meta fails."""
    if not meta_available(settings.META_API_KEY):
        raise RuntimeError("META_API_KEY not configured")
    user_obj = {
        "asr_transcript": transcript[:5000],
        "asr_interpretation": "ASR interpretation (imperfect)" if not asr_note else asr_note[:160],
        "transcript_reliability": (reliability or "No word-level confidence available; treat as uncertain.")[:1200],
        "approved_vocabulary": [str(v)[:200] for v in vocabulary[:8]],
        "correction_patterns": [str(v)[:300] for v in (pattern_hints or [])[:5]],
        "uncertainty_indicators": (uncertainty_indicators or [])[:20],
        "language_spans": (language_spans or [])[:20],
        "language_preference": language,
        "user_request": user_request[:2000],
    }
    if secondary_transcript and secondary_transcript.strip() and (
            secondary_transcript.split() != transcript.split()):
        user_obj["secondary_transcript"] = secondary_transcript[:5000]
    last_err: Exception | None = None
    for _ in range(2):  # one retry for malformed JSON
        try:
            async with _SPARK_LIMIT:
                async with asyncio.timeout(min(90.0, settings.META_TIMEOUT_S * 2 + 5)):
                    raw = await _call(_payload(prompts.RECONSTRUCTION_SYSTEM, user_obj))
            return SparkSuggestion(**raw), ProviderStatus("meta-spark", settings.META_SPARK_MODEL, True, "live")
        except (json.JSONDecodeError, KeyError, ValueError, TypeError) as exc:
            last_err = exc
    raise RuntimeError(f"Spark returned malformed output twice: {last_err}")


async def translate(text: str, target: str) -> tuple[str, ProviderStatus]:
    if not meta_available(settings.META_API_KEY):
        raise RuntimeError("META_API_KEY not configured")
    raw = await _call(_payload(prompts.TRANSLATION_SYSTEM, {"text": text, "target": target},
                                max_tokens=1500))
    return raw.get("translated_text", text), ProviderStatus("meta-spark", settings.META_SPARK_MODEL, True, "live")
