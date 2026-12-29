"""Multi-engine ASR orchestration (Phase 2).

Flow: quality assessment → language/segmentation strategy (Phase 3 will
expand this) → primary ASR → CONDITIONAL secondary ASR → comparison →
evidence package.

Cost/latency rules (never call every engine every time):
- Secondary runs only when configured (SECOND_ASR_ENABLED + a registered,
  benchmarked provider) AND justified: explicit request, empty primary
  transcript, or usable/poor recording quality.
- Agreement is recorded, never treated as proof: both engines can share
  the same bias (verified live: short-Hindi English-default).
- Individual provider transcripts are always preserved; nothing is
  silently replaced. Provider + model versions go in the evidence package.
"""
from . import asr_providers
from .audio_service import NORMALIZE_VERSION, normalize_async
from .reconstruction_service import diff_words, violates_guards
from typing import Literal, TypedDict
import re
from difflib import SequenceMatcher
import asyncio
import time
import hashlib
import json
import math
from fastapi import HTTPException
from ..core.config import settings


_slots: dict[str, asyncio.Semaphore] = {}
_failures: dict[str, tuple[int, float]] = {}
_successes: dict[str, int] = {}


def _failure(exc: Exception) -> asr_providers.ASRFailure:
    if isinstance(exc, asr_providers.ASRFailure):
        return exc
    if isinstance(exc, HTTPException):
        detail = exc.detail if isinstance(exc.detail, dict) else {}
        return asr_providers.ASRFailure(detail.get("code", "ASR_PROVIDER_FAILED"),
                                        detail.get("message", "Speech recognition failed."),
                                        retryable=bool(detail.get("retryable")))
    if isinstance(exc, TimeoutError):
        return asr_providers.ASRFailure("ASR_TIMEOUT", "Speech recognition timed out.", retryable=True)
    return asr_providers.ASRFailure("ASR_PROVIDER_FAILED", "Speech recognition failed.")


async def _execute(provider: asr_providers.ASRProvider, data: bytes, mime: str,
                   language_hint: str, keywords: list[str] | None) -> dict:
    from ..core import coordination
    if not coordination.shared:
        return await _run_provider(provider, data, mime, language_hint, keywords)
    try:
        token = coordination.reserve("asr", None, None, int(settings.ASR_TIMEOUT_S)+15, 5)
    except HTTPException as exc:
        raise asr_providers.ASRFailure("ASR_BUSY", "Recognition unavailable. Retry or type.",
                                       retryable=True) from exc
    try:
        return await _run_provider(provider, data, mime, language_hint, keywords)
    finally:
        coordination.release("asr", token)


def _validate_result(out: dict) -> None:
    """Reject unusable output before alignment, storage or review. Never truncate speech."""
    failure = asr_providers.ASRFailure("ASR_PROVIDER_RESPONSE", "Provider returned an invalid transcript.")
    if not isinstance(out, dict) or not isinstance(out.get("text"), str) or len(out["text"]) > 5000:
        raise failure
    for field, bound in (("provider", 40), ("language", 16), ("model_version", 80)):
        value = out.get(field, "")
        if not isinstance(value, str) or len(value) > bound or (field == "provider" and not value):
            raise failure
    score = out.get("confidence")
    if score is not None and (type(score) not in (float, int) or abs(score) > 1e308 or not math.isfinite(score)):
        raise failure
    try:
        encoded = json.dumps(out, allow_nan=False, ensure_ascii=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError) as exc:
        raise failure from exc
    if len(encoded) > 512 * 1024 or b"\\u0000" in encoded:
        raise failure


async def _run_provider(provider, data, mime, language_hint, keywords):
    name = provider.name
    count, until = _failures.get(name, (0, 0.0))
    if count >= settings.ASR_CIRCUIT_FAILURES and time.monotonic() < until:
        raise asr_providers.ASRFailure("ASR_CIRCUIT_OPEN", "Speech provider is temporarily unavailable.")
    if language_hint not in provider.supported_languages() and not (
            language_hint == "hinglish" and name in {"local-whisper", "meta-asr"}):
        raise asr_providers.ASRFailure("ASR_UNSUPPORTED_LANGUAGE", "Provider does not support the selected language hint.")
    try:
        readiness = await asyncio.wait_for(provider.readiness(), timeout=settings.ASR_TIMEOUT_S)
    except TimeoutError as exc:
        raise _failure(exc) from exc
    if not readiness["model_ready"] and name in {"local-whisper", "local-tinyasr"}:
        raise asr_providers.ASRFailure("ASR_MODEL_UNAVAILABLE", readiness["detail"])
    slots = _slots.setdefault(name, asyncio.Semaphore(settings.ASR_MAX_CONCURRENT))
    try:
        await asyncio.wait_for(slots.acquire(), timeout=min(settings.ASR_TIMEOUT_S, 5.0))
    except TimeoutError as exc:
        raise asr_providers.ASRFailure("ASR_BUSY", "Speech provider is busy.", retryable=True) from exc
    try:
        try:
            out = await asyncio.wait_for(provider.transcribe(data, mime, language_hint, keywords),
                                         timeout=settings.ASR_TIMEOUT_S)
            _validate_result(out)
            _failures.pop(name, None)
            if not out.get("fallback") and not out.get("inference_skipped"):
                _successes[name] = _successes.get(name, 0) + 1
            return out
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            failure = _failure(exc)
            from ..core.telemetry import observe
            observe("transcribe", {"ASR_TIMEOUT": "timeout", "ASR_BUSY": "busy"}.get(
                failure.code, "rejected"), event=True)
            if failure.code not in {"ASR_UNSUPPORTED_LANGUAGE", "ASR_DECODE", "ASR_MODEL_UNAVAILABLE",
                                    "ASR_DURATION_LIMIT", "ASR_CONFIGURATION"}:
                count, _ = _failures.get(name, (0, 0.0))
                _failures[name] = (count + 1, time.monotonic() + settings.ASR_CIRCUIT_RESET_S)
            raise failure from exc
    finally:
        slots.release()


def provider_health() -> dict:
    """Process-local circuit state; readiness is checked separately by providers."""
    now = time.monotonic()
    return {name: {"failures": _failures.get(name, (0, 0))[0],
                   "circuit_open": _failures.get(name, (0, 0))[0] >= settings.ASR_CIRCUIT_FAILURES
                   and now < _failures.get(name, (0, 0))[1],
                   "inference_successes_since_start": _successes.get(name, 0)}
            for name in _failures.keys() | _successes.keys()}


RepresentationKind = Literal["original", "normalized", "enhanced", "segmented", "restored"]


class ASRRepresentation(TypedDict):
    source: RepresentationKind
    provider_input: Literal["normalized", "enhanced", "none", "unknown"]
    processing_version: str | None
    segmentation_applied: bool
    enhancement_applied: bool
    restored_audio_used: bool

# Quality issues that mean "nothing worth re-recognizing" — a second engine
# on silence or a 0.1 s clip wastes cost for zero information.
_UNUSABLE_QUALITY = {"mostly_silence"}  # a brief utterance can be complete


def should_run_secondary(primary_text: str, quality: dict | None, force: bool = False) -> tuple[bool, str]:
    """Decide + explain. Pure function (offline-testable)."""
    ok, detail = asr_providers.second_available()
    if not ok:
        return False, f"single-engine: {detail}"
    if force:
        return True, "explicit-request"
    if not (primary_text or "").strip():
        return False if _quality_says_unusable(quality) else True, \
            "audio-unusable" if _quality_says_unusable(quality) else "primary-empty"
    issues = set((quality or {}).get("issues", []))
    if issues & _UNUSABLE_QUALITY:
        return False, "audio-unusable"
    if issues:
        return True, f"quality-{sorted(issues)[0]}"
    return False, "no-trigger"


def _quality_says_unusable(quality: dict | None) -> bool:
    return bool(set((quality or {}).get("issues", [])) & _UNUSABLE_QUALITY)


def compare_transcripts(primary: dict, secondary: dict | None) -> dict:
    """Pure comparison of two provider result dicts. No network, no models."""
    p_text = (primary.get("text") or "").strip()
    if secondary is None:
        return {"verdict": "single",
                "note": "One engine ran; nothing to agree or disagree with.",
                "primary_empty": not p_text, "secondary_empty": None,
                "language_match": None, "word_diffs": [],
                "meaning_divergence": violates_guards(p_text, p_text),
                "missing_words": [], "missing_from_primary": [], "missing_from_secondary": [],
                "number_disagreement": False,
                "name_disagreement": False, "negation_disagreement": False}
    s_text = (secondary.get("text") or "").strip()
    out = {
        "primary_empty": not p_text,
        "secondary_empty": not s_text,
        "language_match": (primary.get("language") == secondary.get("language")),
        "word_diffs": [],
        "meaning_divergence": violates_guards(p_text, s_text),
        "missing_words": [], "missing_from_primary": [], "missing_from_secondary": [],
        "number_disagreement": False,
        "name_disagreement": False, "negation_disagreement": False,
    }
    p_words, s_words = p_text.split(), s_text.split()
    opcodes = SequenceMatcher(None, [w.casefold() for w in p_words],
                              [w.casefold() for w in s_words]).get_opcodes()
    out["missing_from_secondary"] = [p_words[i:j] for tag, i, j, _, _ in opcodes if tag == "delete"]
    out["missing_from_primary"] = [s_words[k:l] for tag, _, _, k, l in opcodes if tag == "insert"]
    out["missing_words"] = out["missing_from_secondary"]
    number_words = {"zero", "one", "two", "three", "four", "five", "six", "seven",
                    "eight", "nine", "ten", "शून्य", "एक", "दो", "तीन", "चार", "पांच",
                    "पाँच", "छह", "सात", "आठ", "नौ", "दस"}
    numbers = lambda words: [w for w in words if re.search(r"\d", w) or w.casefold().strip(".,।") in number_words]
    names = lambda words: [w for w in words if w[:1].isupper() and w.casefold() not in {"i"}]
    negatives = {"no", "not", "never", "don't", "can't", "won't", "नहीं", "मत"}
    out["number_disagreement"] = numbers(p_words) != numbers(s_words)
    out["name_disagreement"] = names(p_words) != names(s_words)
    out["negation_disagreement"] = [w.casefold() for w in p_words if w.casefold() in negatives] != [w.casefold() for w in s_words if w.casefold() in negatives]
    if not p_text and not s_text:
        out.update(verdict="both_empty",
                   note="Both engines returned nothing — treat as abstention, prompt re-record, do not reconstruct.")
    elif " ".join(p_text.split()).lower() == " ".join(s_text.split()).lower():
        out.update(verdict="agree",
                   note="Same words from both engines. Recorded as agreement, not proof — shared bias stays possible.")
    else:
        out.update(verdict="disagree", word_diffs=diff_words(p_text, s_text),
                   note="Engines differ; both transcripts preserved for the evidence package and user review.")
    return out


def evidence_package(primary: dict, secondary: dict | None, quality: dict | None, trigger: str) -> dict:
    """Everything Phase 3+ needs, in one place. model_confidence is
    explicitly None: no provider exposes it, and the key exists so nobody
    invents it later."""
    providers = [{"name": primary.get("provider"), "model_version": primary.get("model_version"),
                  "live": not primary.get("fallback", False) and not primary.get("inference_skipped"),
                  "input_representation": primary.get("input_representation", "unknown")}]
    if secondary is not None:
        providers.append({"name": secondary.get("provider"), "model_version": secondary.get("model_version"),
                          "live": not secondary.get("fallback", False) and not secondary.get("inference_skipped"),
                          "input_representation": secondary.get("input_representation", "unknown")})
    provider_input = primary.get("input_representation", "unknown")
    if provider_input not in ("none", "normalized", "enhanced", "unknown"):
        provider_input = "unknown"
    candidates = [{"source": result.get("provider"), "model_id": result.get("model_version"),
                   "model_revision": result.get("model_revision"), "text": result.get("text"),
                   "language": result.get("language"),
                   "language_detection_note": result.get("language_detection_note"),
                   "inference_skipped": result.get("inference_skipped"),
                   "word_timestamps": result.get("timestamps"),
                   "provider_confidence": result.get("confidence"),
                   "segment_avg_logprobs": result.get("segment_avg_logprobs"),
                   "input_representation": result.get("input_representation", "unknown")}
                  for result in (primary, secondary) if result is not None]
    return {
        "audio_quality": quality,
        "audio_representation": ASRRepresentation(
            source="original", provider_input=provider_input,
            processing_version=(NORMALIZE_VERSION + "+level-v1" if provider_input == "enhanced" else
                                NORMALIZE_VERSION if provider_input == "normalized" else None),
            segmentation_applied=False, enhancement_applied=provider_input == "enhanced", restored_audio_used=False),
        "providers": providers,
        "candidates": candidates,
        "secondary_trigger": trigger,
        "model_confidence": None,
        "reliability_note": ("Transcript(s) are unverified ASR interpretations with no word-level "
                             "confidence; the original audio is the primary evidence."),
    }


def _resolve_provider(name: str):
    try:
        return asr_providers.get_provider(name)
    except ValueError as exc:
        raise asr_providers.ASRFailure("ASR_CONFIGURATION", "Speech provider is not configured.") from exc


def short_trigger(text: str) -> str | None:
    if not text.strip():
        return "empty"
    return "short" if len(text.split()) <= 2 else None


async def orchestrate(data: bytes, mime: str, language_hint: str = "auto",
                      keywords: list[str] | None = None, quality: dict | None = None,
                      force_secondary: bool = False,
                      allow_external_processing: bool = False, *, asr_provider: str | None = None,
                      enhance_audio: bool = False, check_short: bool = False) -> dict:
    """Run primary (+ conditional secondary) and return the full result.

    {"primary", "secondary" | None, "comparison", "evidence_package"}.
    meta_asr_service.transcribe() returns just ["primary"] — the exact
    pre-Phase-2 shape — so the default path is behavior-identical.
    """
    explicit = asr_provider is not None
    configured = asr_provider if explicit else settings.PRIMARY_ASR_PROVIDER
    decisions = []
    if (not explicit and configured == "local-whisper" and language_hint == "hi"
            and settings.LOCAL_TINYASR_DIR.strip()):
        configured = "local-tinyasr"
    chosen = _resolve_provider(configured)
    requires_cloud_permission = (chosen.capabilities().device == "remote" and
                                 (explicit or configured != "meta-asr" or bool(settings.META_API_KEY)))
    if requires_cloud_permission and not allow_external_processing:
        if explicit or not settings.LOCAL_FALLBACK_ENABLED:
            raise asr_providers.ASRFailure("EXTERNAL_PROCESSING_CONSENT_REQUIRED",
                                            "Cloud speech recognition requires permission for this request.")
        configured = "local-whisper"
        decisions.append({"provider": configured, "reason": "cloud_permission_absent"})
    else:
        decisions.append({"provider": configured, "reason": "selected" if explicit else "configured_primary"})
    if explicit and chosen.capabilities().device == "remote" and not (await chosen.readiness())["configured"]:
        raise asr_providers.ASRFailure("ASR_CONFIGURATION", "Speech provider is not configured.")
    source_hash = hashlib.sha256(data).hexdigest()
    processing = {"applied": False, "gain_db": 0, "reason": "disabled"}
    if enhance_audio:
        from .speech_input import adjust_level
        try:
            wav = await normalize_async(data, mime)
            data, processing = await asyncio.to_thread(adjust_level, wav)
            mime = "audio/wav"
        except TimeoutError as exc:
            raise _failure(exc) from exc
        except ValueError as exc:
            raise asr_providers.ASRFailure("ASR_DECODE", "Could not process recording.") from exc
    try:
        primary = await _execute(_resolve_provider(configured), data, mime, language_hint, keywords)
    except asr_providers.ASRFailure as exc:
        if explicit or not settings.LOCAL_FALLBACK_ENABLED or configured == "local-whisper":
            raise
        decisions.append({"provider": "local-whisper", "reason": "primary_failure", "failure_code": exc.code})
        primary = await _execute(_resolve_provider("local-whisper"), data, mime, language_hint, keywords)
    if explicit and primary.get("fallback"):
        raise asr_providers.ASRFailure("ASR_CONFIGURATION", "Selected speech provider is unavailable.")
    if primary.get("fallback") and settings.LOCAL_FALLBACK_ENABLED and configured == "meta-asr":
        decisions.append({"provider": "local-whisper", "reason": "primary_unavailable"})
        primary = await _execute(_resolve_provider("local-whisper"), data, mime, language_hint, keywords)
    local_check = check_short and asr_provider == "meta-asr"
    if local_check:
        reason = short_trigger(primary["text"])
        run, trigger = bool(reason), reason or "no-trigger"
    elif explicit:
        run, trigger = False, "single-provider-selected"
    else:
        run, trigger = should_run_secondary(primary.get("text", ""), quality, force_secondary)
    if primary.get("inference_skipped") == "digital_silence":
        run, trigger = False, "digital-silence"
    secondary = None
    if run:
        ok, name = (True, "local-whisper") if local_check else asr_providers.second_available()
        if ok and name != primary.get("provider"):
            try:
                provider = _resolve_provider(name)
                if provider.capabilities().device == "remote" and not allow_external_processing:
                    trigger = "secondary-cloud-permission-absent"
                    decisions.append({"provider": name, "reason": trigger})
                else:
                    secondary = await _execute(provider, data, mime, language_hint, keywords)
                    trigger = f"ran-{trigger}"
                    decisions.append({"provider": name, "reason": trigger})
            except asr_providers.ASRFailure as exc:
                trigger = "secondary-failed"
                decisions.append({"provider": name, "reason": trigger, "failure_code": exc.code})
    if processing["applied"]:
        for result in (primary, secondary):
            if result and result.get("input_representation") == "normalized":
                result["input_representation"] = "enhanced"
    return {"primary": primary, "secondary": secondary,
            "comparison": compare_transcripts(primary, secondary),
            "evidence_package": {**evidence_package(primary, secondary, quality, trigger),
                                 "routing_decisions": decisions, "language_hint": language_hint,
                                 "processing": processing, "source_audio_sha256": source_hash}}
