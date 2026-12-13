"""Re-run the archived, locally stored FLEURS typical-speech subset.

The exact upstream FLEURS revision and speaker IDs of these historical clips
are unknown. This script pins the local subset bytes and reference file, runs
Phase 3 scoring twice, and writes sample-level results outside the checkout.
"""
import argparse
import asyncio
import hashlib
import json
import os
import ctypes
from pathlib import Path

from scripts.private_clips import archive, verified_clip
from app.research.phase3 import (BenchmarkConfig, compare_paired, load_registry,
                                 public_report, run_benchmark, validate_manifest)
from app.services.asr_providers import LocalWhisperProvider
from app.services.audio_service import probe_audio
from app.core.config import settings


def windows_peak_working_set() -> int | None:
    if os.name != "nt":
        return None
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong)] + [
            (name, ctypes.c_size_t) for name in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                "PagefileUsage", "PeakPagefileUsage")]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    ctypes.windll.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
    ctypes.windll.psapi.GetProcessMemoryInfo.restype = ctypes.c_int
    process = ctypes.windll.kernel32.GetCurrentProcess()
    success = ctypes.windll.psapi.GetProcessMemoryInfo(process, ctypes.byref(counters), counters.cb)
    return int(counters.PeakWorkingSetSize) if success else None


async def run(args):
    root = Path(__file__).resolve().parents[2]
    if args.output.resolve().is_relative_to(root) or args.output.exists():
        raise ValueError("choose a new private output directory outside the checkout")
    model = args.model.resolve(strict=True)
    if not (model / "model.bin").is_file():
        raise ValueError("complete local CTranslate2 model required")
    private_root, refs = archive()
    refs_path = private_root / "infrastructure/bench-clips/refs.jsonl"
    pools = [[r for r in refs if r["language"] == lang] for lang in args.languages]
    selected = []
    for offset in range(max(map(len, pools), default=0)):
        selected.extend(pool[offset] for pool in pools if offset < len(pool))
    selected = selected[:args.max_samples]
    if not selected:
        raise ValueError("no local samples selected")
    source_hash = hashlib.sha256(refs_path.read_bytes())
    rows = []
    for index, item in enumerate(selected):
        relative = item["file"]
        audio_path = verified_clip(private_root, relative)
        data = audio_path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        source_hash.update(relative.encode("utf-8") + bytes.fromhex(digest))
        info = probe_audio(data, "audio/wav")
        duration = info["source_duration_s_estimate"]
        rate, channels = info["source_sample_rate"], info["source_channels"]
        rows.append({"sample_id": f"local_{index:02d}", "dataset_id": "fleurs",
                     "speaker_id": "unknown_archived_speakers", "audio_path": relative,
                     "reference_transcript": item["reference"], "language": item["language"],
                     "duration_s": duration, "sample_rate": rate, "channels": channels,
                     "license_ref": "https://huggingface.co/datasets/google/fleurs",
                     "audio_sha256": digest, "split": "evaluation",
                     "provenance": {"source": "archived local FLEURS subset; upstream revision unverified"}})
    local_version = "archived-local-subset-sha256:" + source_hash.hexdigest()
    registry = load_registry(root / "docs/v3/datasets.registry.json")
    registry["fleurs"] = {**registry["fleurs"], "version": local_version}
    args.output.mkdir(parents=True)
    manifest = args.output / "locked-manifest.jsonl"
    manifest.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    validated = validate_manifest(manifest, private_root, registry, max_samples=len(rows))
    if not validated["valid"]:
        raise ValueError(f"invalid archived sample manifest: {validated['errors']}")
    digest = hashlib.sha256()
    with (model / "model.bin").open("rb") as artifact:
        for chunk in iter(lambda: artifact.read(1024 * 1024), b""):
            digest.update(chunk)
    model_sha = digest.hexdigest()
    provider = LocalWhisperProvider(str(model))
    runs = []
    for representation in ("original", "normalized"):
        config = BenchmarkConfig(provider="local-whisper", model_id=str(model),
                                 model_revision="sha256:" + model_sha,
                                 dataset_id="fleurs", dataset_version=local_version,
                                 split="evaluation", representation=representation,
                                 max_samples=len(rows), timeout_s=args.timeout_s, device="cpu",
                                 decoding_parameters=json.dumps({"temperature": 0.0, "beam_size": 5,
                                                                 "compute_type": settings.LOCAL_ASR_COMPUTE,
                                                                 "word_timestamps": True, "vad_filter": False}))
        result = await run_benchmark(validated["samples"], private_root, provider, config, registry)
        (args.output / f"private-{representation}.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        runs.append(result)
    comparison = compare_paired(*runs)
    summary = {"local_subset_version": local_version, "model_sha256": model_sha,
               "upstream_dataset_revision": None,
               "speaker_identity_verified": False,
               "model_load_latency_s": provider.model_load_latency_s,
               "peak_process_working_set_bytes": windows_peak_working_set(),
               "original": public_report(runs[0]), "normalized": public_report(runs[1]),
               "paired": comparison}
    (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(args.output), "samples": len(rows),
                      "model_load_latency_s": provider.model_load_latency_s,
                      "peak_process_working_set_bytes": summary["peak_process_working_set_bytes"],
                      "original": runs[0]["aggregate"], "normalized": runs[1]["aggregate"],
                      "paired": comparison}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--languages", nargs="+", default=["hi", "en"])
    parser.add_argument("--max-samples", type=int, default=10)
    parser.add_argument("--timeout-s", type=float, default=90.0)
    args = parser.parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
