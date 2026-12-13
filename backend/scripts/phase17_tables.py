"""Generate Phase 17 report tables from one isolated run, without test payloads."""
import json
import os
from pathlib import Path

root = Path(os.environ["SV17_REPORT"])


def load(name):
    return json.loads((root/name).read_text(encoding="utf8"))


def pair(s, b):
    def pct(hit, total):
        return f"{hit*100/total:.1f}" if total else "-"
    return pct(*s)+" / "+pct(*b)


def backend(summary):
    return pair((summary["covered_lines"], summary["num_statements"]),
                (summary["covered_branches"], summary["num_branches"]))


def vitest(summary):
    return pair(*[(summary[k]["covered"], summary[k]["total"]) for k in ("statements","branches")])


def browser(key, snapshots):
    if key not in snapshots[0]:
        return "unmeasured"
    def values(row):
        return (list(row["s"].values()), [count for arms in row["b"].values() for count in arms])
    def union(rows):
        assert len(set(map(len, rows))) == 1
        return sum(any(column) for column in zip(*rows)), len(rows[0])
    return pair(*(union(group) for group in zip(*(values(x[key]) for x in snapshots))))


def main():
    print("## Backend\n")
    reports = [load(k+".json") for k in ("unit","suite","pg","combined")]
    _, suite, pg, combined = [r["files"] for r in reports]
    if set(combined) != set(suite) | set(pg):
        raise ValueError("Coverage file lists disagree")
    for name in combined:
        for metric in ("executed_lines", "executed_branches"):
            def hits(data):
                return {str(hit) for hit in data.get(name, {}).get(metric, [])}
            if hits(combined) != hits(suite) | hits(pg):
                raise ValueError(f"Unexpected coverage union for {name} {metric}")
    print("| app/ module | Unit | Full pytest | PG integration | Union |")
    print("|---|---:|---:|---:|---:|")
    for file in """api/auth core/security core/deps core/coordination core/telemetry
            api/settings api/sessions api/calibration api/transcription api/streaming
            asr_worker services/asr_socket services/asr_providers services/asr_orchestration
            services/audio_service services/uncertainty_service api/feedback api/reconstruction
            services/reconstruction_service api/speech services/tts_service api/cards
            api/adaptation services/adaptation services/adaptation_evaluation research/lifecycle""".split():
        rows = [next((v for k,v in r["files"].items() if k.replace(chr(92),"/") == "app/"+file+".py"), None)
                for r in reports]
        assert len({(r["summary"]["num_statements"], r["summary"]["num_branches"]) for r in rows if r}) == 1
        print("| "+file+".py | "+" | ".join(backend(r["summary"]) if r else "unmeasured" for r in rows)+" |")
    print("| Measured scope | "+" | ".join(backend(r["totals"]) for r in reports)+" |")
    print("\n## Frontend\n")
    unit = load("unitSrc/coverage/coverage-summary.json")
    snapshots = [load(path) for path in root.glob("hits-*.json")]
    if len(snapshots) != 5:
        raise ValueError("Expected exactly five clean workflow snapshots")
    print("| Source | Vitest V8 | Browser Istanbul |")
    print("|---|---:|---:|")
    for key in sorted(set(snapshots[0]) | {"lib/offline.ts", "app/sw.js/route.ts", "app/write/route.ts"}):
        row = next((v for k,v in unit.items() if k.replace(chr(92),"/").endswith("/"+key)), None)
        print("| "+key+" | "+(vitest(row) if row else "unmeasured")+" | "+browser(key, snapshots)+" |")
    print("| Vitest scope | "+vitest(unit["total"])+" | separate |")


if __name__ == "__main__":
    main()
