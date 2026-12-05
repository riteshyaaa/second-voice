"""Private, sequential Phase 3 ASR benchmark. No implicit model download.

Run only with a licensed manifest, a pre-existing local model directory, and
an output directory outside the checkout. The script writes no public sample
text and never sends audio to a third-party service.
"""
import argparse
import asyncio
import json
from pathlib import Path

from app.research.phase3 import (BenchmarkConfig, DatasetError, leakage_errors,
                                 load_registry, public_report, run_benchmark, validate_manifest)
from app.services.asr_providers import LocalWhisperProvider


async def run(args) -> int:
    checkout = Path(__file__).resolve().parents[2]
    if args.output.resolve().is_relative_to(checkout):
        raise DatasetError("reports must be outside the repository")
    config = BenchmarkConfig(**json.loads(args.config.read_text(encoding="utf-8")))
    config.validate()
    if config.provider != "local-whisper":
        raise DatasetError("CLI permits only local inference; external provider use requires separate license review")
    model_path = Path(config.model_id)
    if not model_path.is_dir():
        raise DatasetError("local model artifact directory missing; no automatic download")
    registry = load_registry(args.registry)
    checked = validate_manifest(args.manifest, args.data_root, registry, max_samples=args.max_samples)
    if not checked["valid"]:
        raise DatasetError(f"manifest invalid: {checked['errors'][:3]}")
    problems = leakage_errors(checked["samples"], protocol=args.protocol)
    if problems:
        raise DatasetError(f"split leakage: {problems[:3]}")
    provider = LocalWhisperProvider(str(model_path.resolve()))
    provider._import()  # fail before output if optional dependency is absent
    result = await run_benchmark(checked["samples"], args.data_root, provider, config, registry)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "private-results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    public = public_report(result)
    (args.output / "summary.json").write_text(json.dumps(public, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = result["aggregate"]
    metric_line = (f"Normalized WER: {summary['metrics']['normalized_wer']['rate']} "
                   f"({summary['metrics']['normalized_wer']['errors']}/"
                   f"{summary['metrics']['normalized_wer']['reference_units']} reference words)."
                   if "metrics" in public["aggregate"] else "Recognition metrics suppressed for fewer than five samples.")
    (args.output / "summary.md").write_text(
        f"# Phase 3 ASR benchmark\n\nModel: `{Path(config.model_id).name}` ({config.model_revision}); "
        f"dataset: `{config.dataset_id}` ({config.dataset_version}); split: `{config.split}`; "
        f"representation: `{config.representation}`.\n\n"
        f"Attempted: {summary['attempted']}; successful: {summary['successful']}; "
        f"failed: {summary['failed']}; timed out: {summary['timed_out']}; skipped: {summary['skipped']}.\n\n"
        f"{metric_line}\n\n"
        f"Reproduce with the private config and manifest using `python -m scripts.phase3_benchmark "
        f"--config <config.json> --manifest <manifest.jsonl> --data-root <data-root> "
        f"--output <new-private-output-dir>`.\n",
        encoding="utf-8")
    print(json.dumps({"attempted": summary["attempted"], "successful": summary["successful"],
                      "failed": summary["failed"], "timed_out": summary["timed_out"],
                      "output": str(args.output)}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--data-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--registry", type=Path, default=Path("../docs/v3/datasets.registry.json"))
    parser.add_argument("--protocol", choices=["generalization", "personalization"], default="generalization")
    parser.add_argument("--max-samples", type=int, default=100)
    return asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    raise SystemExit(main())
