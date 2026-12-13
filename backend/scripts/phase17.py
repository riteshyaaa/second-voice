"""Closed-loop local samples. Requires a fresh isolated Phase 13 project."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from math import ceil
from threading import Barrier, Lock

from . import phase13_runtime as probe


def run(mode: str, n: int, count: int):
    probe.worker()
    samples = defaultdict(list)
    failures = defaultdict(int)
    lock = Lock()
    gate = Barrier(n, timeout=15)
    accounts = [] if mode in ("http", "job") else [probe.Account() for _ in range(n)]

    def record(key, elapsed):
        with lock:
            samples[key].append(elapsed)

    def lane(i):
        api = i % 2
        kind = ("workflow", "coord", "http", "batch")[i % 4] if mode == "mixed" else mode
        gate.wait()
        for _ in range(count):
            start = probe.clock()
            outcome = kind
            try:
                if kind == "http":
                    assert probe.client.get(probe.base(api)+"/readyz").status_code == 200
                elif kind == "coord":
                    accounts[i].api(api, "auth/me")
                elif kind == "job":
                    probe.cancel_job()
                elif kind == "batch":
                    assert accounts[i].batch(api, "en").status_code == 200
                else:
                    probe.stream(api, "en", "ingest" if kind == "ingest" else "normal",
                                 record=record, account=accounts[i])
            except Exception as exc:
                outcome += "_failed"
                with lock:
                    failures[kind+"."+type(exc).__name__] += 1
            record(outcome, probe.clock()-start)

    try:
        with ThreadPoolExecutor(n) as pool:
            start = probe.clock()
            list(pool.map(lane, range(n)))
        elapsed = probe.clock()-start
        print(mode, n, "attempts", n*count, "errors", dict(failures),
              "success/s", round((n*count-sum(failures.values()))/elapsed, 3))
        for key, values in sorted(samples.items()):
            values.sort()
            print(key, len(values), "ms p50/95/99",
                  [round(values[ceil(len(values)*q/100)-1]*1000, 2) for q in (50,95,99)])
    finally:
        for account in accounts:
            account.delete()
    return bool(failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices="http coord ingest batch workflow job mixed".split())
    parser.add_argument("lanes", type=int, choices=[1,2,4,8,16])
    parser.add_argument("--count", type=int, choices=range(1,21), default=1)
    args = parser.parse_args()
    if args.mode not in ("http", "coord") and (args.lanes > 4 or args.count != 1):
        parser.error("local active probes limited to one wave of up to four")
    raise SystemExit(run(args.mode, args.lanes, args.count))
