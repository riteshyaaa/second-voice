"""Paired evaluation. No reference, speaker history or vocabulary enters recognition."""
import time
from pathlib import Path

from app.services import asr_orchestration, asr_providers
from . import communication_trials as trials, phase3


async def recognize(data: bytes, mime: str, language: str, name: str) -> dict:
    start = time.perf_counter()
    try:
        result = await asr_orchestration.orchestrate(
            data, mime, language, asr_provider=name,
            allow_external_processing=name == "meta-asr", enhance_audio=True)
        raw = result["primary"]
        text = raw["text"].strip()
        if raw.get("fallback") or raw.get("inference_skipped") or len(text) > 2048:
            raise ValueError("No scoreable live result")
        attempt = {"status": "ok" if text else "empty", "text": text,
                   "model": raw.get("model_version"), "provider": raw["provider"]}
    except (asr_providers.ASRFailure, TimeoutError, ValueError) as exc:
        attempt = {"status": "failed", "error": getattr(exc, "code", type(exc).__name__)}
    return {**attempt, "ms": round((time.perf_counter() - start) * 1000)}


def trigger(meta: dict) -> str | None:
    if meta["status"] == "failed":
        return "failure"
    return asr_orchestration.short_trigger(meta["text"])


def selective(meta: dict, whisper: dict) -> dict:
    """Replay the predeclared policy from two cached attempts. Never pick by score."""
    reason = trigger(meta)
    chosen = meta
    if reason in {"failure", "empty"} and whisper["status"] == "ok":
        chosen = whisper
    out = dict(chosen, trigger=reason)
    if reason:
        out["second_status"] = whisper["status"]
        if reason == "short" and whisper["status"] == "ok":
            comparison = asr_orchestration.compare_transcripts(meta, whisper)
            if comparison["verdict"] == "disagree":
                out["review_other"] = whisper["text"]
    # Simulated routing cannot supply measured end-to-end latency.
    out.pop("ms", None)
    return out


def score_trial(meta: dict, whisper: dict, reference: str, language: str) -> dict:
    results = {"meta": dict(meta), "whisper": dict(whisper), "selective": selective(meta, whisper)}
    for attempt in results.values():
        attempt["outcome"] = trials.Outcome()
        if attempt["status"] != "failed":
            attempt["scores"] = phase3.score(reference, attempt["text"], language)
    return results


async def compare(root: Path, *, rate=None):
    """Preflight the complete split before processing. Refresh grants between calls."""
    root = trials.private(root)
    rows = trials.held_out(root, cloud=True)
    results = []
    for row in rows:
        grant = trials.permission(root, row, cloud=True)
        data = trials.read_original(root, row)
        mime = phase3.FORMATS[Path(row["audio_path"]).suffix.lower()]
        language = row["language"]
        hint = "auto" if language == "hinglish" else language
        whisper = await recognize(data, mime, hint, "local-whisper")
        if trials.permission(root, row, cloud=True) != grant:
            raise phase3.DatasetError("Permission changed")
        meta = await recognize(data, mime, hint, "meta-asr")
        if trials.permission(root, row, cloud=True) != grant:
            raise phase3.DatasetError("Permission changed")
        result = score_trial(meta, whisper, row["reference_transcript"], language)
        if rate:
            rate(result, grant.intended_words)
        results.append(result)
    for row in rows:
        trials.permission(root, row, cloud=True)
    return rows, results
