"""Validate private trials or run the paired comparison after approved transfer."""
import argparse
import asyncio
from collections import Counter
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile

from scripts.local_voice import ROOT, local_env, meta_env


def adjudicate(result, intended):
    from app.research.communication_trials import Outcome
    # Only the reviewer at a private terminal sees any words. Escape controls.
    arms = list(result.values())
    secrets.SystemRandom().shuffle(arms)
    for item in arms:
        if item["status"] == "failed":
            continue
        print(json.dumps({"intended": intended, "reading": item["text"]}, ensure_ascii=False),
              file=sys.stderr)
        print("Enter preserved, changed, uncertain or blank. Optional task data follows as "
              "mode total_ms corrections review_ms.", file=sys.stderr)
        parts = input().split()
        if not parts:
            continue
        if len(parts) == 1:
            item["outcome"] = Outcome(meaning=parts[0])
        else:
            label, mode, total, changes, review = parts
            if int(total) < int(review):
                raise ValueError("Invalid timing")
            item["outcome"] = Outcome(meaning=label, mode=mode, time_to_communicate_ms=int(total),
                                      corrections=int(changes), review_ms=int(review))


async def run(args):
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(local_env(Path(tmp), 3000, ROOT / "models/whisper-small-hindi-ct2"))
        if args.compare:
            os.environ.update(meta_env(ROOT / ".env"))
        from app.research import communication_trials as trials, paired_asr
        root = trials.private(args.root)
        if args.compare:
            from app.research.lifecycle import BUNDLE, check_bundle
            if not check_bundle(ROOT / "models/whisper-small-hindi-ct2", BUNDLE):
                raise ValueError("Unverified local model")
            rows, results = await paired_asr.compare(root, rate=adjudicate if args.rate else None)
        else:
            rows = trials.held_out(root, cloud=False)
        languages = Counter(row["language"] for row in rows)
        report = {"test_recordings": len(rows), "languages": languages,
                  "speakers": len({r["speaker_id"] for r in rows}), "training_authorized": False}
        if args.compare:
            report["overall"] = trials.summarize(results)
            report["models"] = {arm: sorted({r[arm]["model"] for r in results if r[arm].get("model")})
                                for arm in ("meta", "whisper")}
            report["by_language"] = {lang: trials.summarize(
                [result for row, result in zip(rows, results) if row["language"] == lang])
                for lang in languages}
            report["second_pass_triggers"] = Counter(
                r["selective"]["trigger"] or "none" for r in results)
            report["disagreements_for_review"] = sum("review_other" in r["selective"] for r in results)
        print(json.dumps(report, indent=2))
        if args.compare and any(report["overall"][a]["failed"] for a in trials.ARMS):
            return 1
        return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--compare", action="store_true", help="Transfer eligible test audio to Meta")
    parser.add_argument("--rate", action="store_true", help="Show private text on a secure terminal")
    args = parser.parse_args()
    if args.rate and not (args.compare and sys.stdin.isatty() and sys.stderr.isatty()):
        parser.error("Rating requires --compare and an interactive private terminal")
    try:
        return asyncio.run(run(args))
    except Exception as exc:
        # Pydantic errors and filesystem paths may contain private values.
        print(f"Trial stopped ({type(exc).__name__}). Check permissions, inputs and provider setup.",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
