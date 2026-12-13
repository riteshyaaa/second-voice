"""Paired typical-speech CPU engineering probe; writes no private hypotheses."""
import argparse
import asyncio
import json
import platform
import statistics
import sys
import time
import wave
from io import BytesIO
from pathlib import Path

from app.research.phase3 import score
from app.services.asr_providers import LocalWhisperProvider
from app.services.audio_service import normalize_to_wav16k
from app.api.streaming import TranscriptAssembly, _wav
from scripts.phase4_typical_baseline import windows_peak_working_set


async def run(model: Path, max_samples: int, first_s: int, interval_s: int, window_s: int):
    root = Path(__file__).resolve().parents[2]
    refs = json.loads((root / "infrastructure/bench-clips/refs.jsonl").read_text(encoding="utf-8"))
    chosen = [next(r for r in refs if r["language"] == lang) for lang in ("en", "hi")][:max_samples]
    provider = LocalWhisperProvider(str(model.resolve(strict=True)))
    cpu_started = time.process_time()
    rows = []
    for item in chosen:
        data = (root / item["file"]).read_bytes()
        normalized = normalize_to_wav16k(data, "audio/wav")
        with wave.open(BytesIO(normalized), "rb") as wav:
            pcm = wav.readframes(wav.getnframes())
        duration = len(pcm) / 32000
        windows = []
        assembly = TranscriptAssembly()
        next_end = min(len(pcm), first_s * 32000)
        began = time.perf_counter()
        failures = []
        first_provisional = None
        first_stable = None
        revision = 0
        while next_end < len(pcm):
            start = max(0, next_end - window_s * 32000)
            try:
                start_at = time.perf_counter()
                result = await provider.transcribe(_wav(pcm[start:next_end]), "audio/wav", item["language"])
                elapsed = time.perf_counter() - start_at
                revision += 1
                stable, provisional = assembly.add(result, start / 32000, next_end / 32000, revision)
                if provisional and first_provisional is None:
                    first_provisional = time.perf_counter() - began
                if stable and first_stable is None:
                    first_stable = time.perf_counter() - began
                windows.append({"audio_start_s": start / 32000, "audio_end_s": next_end / 32000,
                                "latency_s": elapsed, "has_text": bool(provisional),
                                "stable_segments": len(stable)})
            except Exception as exc:
                failures.append(getattr(exc, "code", type(exc).__name__))
            next_end += interval_s * 32000
        start_at = time.perf_counter()
        try:
            final = await provider.transcribe(normalized, "audio/wav", item["language"])
            final_s = time.perf_counter() - start_at
            metric = score(item["reference"], final["text"], item["language"])
            wer = metric["normalized_wer"]
            cer = metric["normalized_cer"]
            errors = None
        except Exception as exc:
            final_s = None
            wer = cer = None
            errors = getattr(exc, "code", type(exc).__name__)
        rows.append({"language": item["language"], "duration_s": round(duration, 3),
                     "incremental_windows": windows, "time_to_first_provisional_s": first_provisional,
                     "time_to_first_stable_s": first_stable,
                     "incremental_failures": failures, "final_latency_s": final_s,
                     "final_rtf": final_s / duration if final_s else None,
                     "normalized_wer": wer, "normalized_cer": cer, "final_error": errors})
    successful_latencies = [r["final_latency_s"] for r in rows if r["final_latency_s"] is not None]
    if sys.platform == "win32":
        peak_bytes = windows_peak_working_set()
    else:
        import resource
        peak_bytes = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    return {"samples": len(rows), "model": model.name, "compute": "cpu-int8",
            "platform": platform.platform(), "python": sys.version.split()[0],
            "window_configuration": {"first_s": first_s, "interval_s": interval_s, "max_window_s": window_s},
            "model_load_latency_s": provider.model_load_latency_s,
            "model_artifact_sha256": provider._artifact_hash,
            "model_reused_across_calls": provider._model is not None and sum(
                len(row["incremental_windows"]) + int(row["final_error"] is None) for row in rows) > 1,
            "process_cpu_time_s": time.process_time() - cpu_started,
            "peak_process_working_set_bytes": peak_bytes,
            "mean_final_latency_s": statistics.mean(successful_latencies) if successful_latencies else None,
            "rows": rows, "note": "Archived FLEURS typical speech; original split and speaker IDs unknown. No dysarthric effectiveness claim."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--max-samples", type=int, default=2)
    parser.add_argument("--first-s", type=int, default=2, choices=(2, 4))
    parser.add_argument("--interval-s", type=int, default=4, choices=(4, 6))
    parser.add_argument("--window-s", type=int, default=8, choices=(8, 10))
    args = parser.parse_args()
    print(json.dumps(asyncio.run(run(args.model, args.max_samples, args.first_s, args.interval_s,
                                 args.window_s)), ensure_ascii=False, indent=2))
