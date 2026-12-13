"""Read Phase 17 unit contexts and Vitest V8 summary without pooling denominators."""

import argparse
import json
from pathlib import Path

from .critical import CRITICAL

WEB = """lib/api.ts lib/auth.ts lib/audio.ts lib/playback.ts lib/streaming.ts lib/offline.ts
lib/cards.ts lib/candidates.ts app/board/page.tsx app/communicate/page.tsx
app/communicate/[sessionId]/page.tsx components/CorrectionReview.tsx app/sw.js/route.ts
app/write/route.ts""".split()


# Phase 18A initial measured unit hits. These only detect development regressions.
BASELINE = {
    "lib/auth.ts": ((5, 5), (2, 2)),
    "lib/cards.ts": ((19, 19), (18, 18)),
    "lib/candidates.ts": ((16, 16), (6, 6)),
    "lib/streaming.ts": ((170, 187), (91, 109)),
    "lib/audio.ts": ((89, 155), (21, 51)),
    "lib/playback.ts": ((59, 103), (37, 60)),
    "app/services/asr_socket.py": ((34, 52), (6, 6)),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("unit", type=Path)
    parser.add_argument("web", type=Path)
    parser.add_argument("--acceptance", action="store_true")
    args = parser.parse_args()
    files = json.loads(args.unit.read_text(encoding="utf8"))["files"]
    web = json.loads(args.web.read_text(encoding="utf8"))
    missing = []
    failed = []
    regressions = []
    print("Module | Unit statements | Unit branches")
    print("---|---:|---:")
    for name in ["app/" + file + ".py" for file in CRITICAL] + WEB:
        python = name.endswith(".py")
        rows = [
            row
            for key, row in (files if python else web).items()
            if ("/" + key.replace(chr(92), "/")).endswith("/" + name)
        ]
        if len(rows) != 1:
            missing.append(name)
            print(name, "| missing | missing")
            continue
        metrics: list[str] = []
        for metric in ("statements", "branches"):
            row = rows[0]
            if python:
                hit = row["summary"]["covered_lines" if metric == "statements" else "covered_branches"]
                total = row["summary"]["num_" + metric]
            else:
                hit, total = row[metric]["covered"], row[metric]["total"]
            if not 0 <= hit <= total:
                raise ValueError(f"Invalid counts for {name}")
            if name in BASELINE:
                prior, denominator = BASELINE[name][len(metrics)]
                if not total or hit * denominator < prior * total:
                    regressions.append((name, metric))
            metrics.append(f"{100 * hit / total:.2f}% ({hit}/{total})" if total else "n/a")
            if hit * 10 < total * 9 or (metric == "statements" and not total):
                failed.append(name)
        print(name, *metrics, sep=" | ")
    print("Below 90%:", len(set(failed)), "missing:", len(missing))
    print("Unit regressions:", regressions)
    if regressions or missing or (args.acceptance and failed):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
