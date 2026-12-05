"""Offline Phase 3 registry/manifest CLI; no download or provider invocation.

python -m scripts.phase3_dataset registry --registry ../docs/v3/datasets.registry.json
python -m scripts.phase3_dataset validate --manifest <private.jsonl> --data-root <private-dir>
python -m scripts.phase3_dataset split --manifest <private.jsonl> --data-root <private-dir> --protocol generalization --output <private.jsonl>
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from app.research.phase3 import assign_splits, derive_manifest, load_registry, validate_manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["registry", "validate", "split", "derive"])
    parser.add_argument("--registry", type=Path, default=Path("../docs/v3/datasets.registry.json"))
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--data-root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--derivative-root", type=Path)
    parser.add_argument("--max-samples", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--protocol", choices=["generalization", "personalization"], default="generalization")
    args = parser.parse_args()
    registry = load_registry(args.registry)
    if args.command == "registry":
        print(json.dumps({"valid": True, "datasets": len(registry), "enabled_for_evaluation":
                          [k for k, v in registry.items() if v["permitted_uses"]["evaluate"]]}, indent=2))
        return 0
    if not args.manifest or not args.data_root:
        parser.error("--manifest and --data-root required")
    check = validate_manifest(args.manifest, args.data_root, registry, max_samples=args.max_samples,
                              processing=args.command == "derive")
    print(json.dumps({k: v for k, v in check.items() if k != "samples"}, indent=2))
    if not check["valid"]:
        return 1
    if args.command == "validate":
        return 0
    if not args.output:
        parser.error("--output required for split/derive")
    if args.output.resolve() == args.manifest.resolve():
        parser.error("output must not overwrite source manifest")
    checkout = Path(__file__).resolve().parents[2]
    if args.output.resolve().is_relative_to(checkout):
        parser.error("output must be outside the repository")
    if args.command == "split":
        rows = assign_splits(check["samples"], protocol=args.protocol, seed=args.seed)
    else:
        if not args.derivative_root:
            parser.error("--derivative-root required")
        if args.derivative_root.resolve().is_relative_to(checkout):
            parser.error("derivatives must be outside the repository")
        rows = derive_manifest(check["samples"], args.data_root, args.derivative_root)
    with args.output.open("x", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    counts = dict(sorted(Counter(row.get("split", "unassigned") for row in rows).items()))
    required_splits = {"train", "validation", "test"} if args.protocol == "generalization" else {"calibration", "evaluation"}
    print(json.dumps({"written": str(args.output), "rows": len(rows), "seed": args.seed,
                      "split_counts": counts if args.command == "split" else None,
                      "missing_splits": sorted(required_splits - counts.keys()) if args.command == "split" else None}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
