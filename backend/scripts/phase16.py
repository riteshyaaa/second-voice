"""Loopback terminal dashboard. No disk, cookies, redirects or proxy credentials."""
import argparse
from collections import deque
import math
import os
import time

import httpx


def alerts(old: dict, new: dict, elapsed: float, worker: bool) -> list[str]:
    if old["boot"] != new["boot"]:
        return ["restart"]
    def delta(key):
        return new["rows"].get(key, [0])[0]-old["rows"].get(key, [0])[0]
    flags = []
    requests = sum(delta(f"http.{n}xx") for n in range(1, 6))
    if requests >= 20 and delta("http.5xx")/requests > .05:
        flags.append("errors")
    if delta("auth.unauthorized")+delta("auth.forbidden") >= 10:
        flags.append("authorization")
    if delta("integrity.failed") >= 2:
        flags.append("integrity")
    if delta("database.failed") or delta("query.unavailable"):
        flags.append("database")
    if delta("queue.busy"):
        flags.append("overload")
    if delta("queue.ok"):
        total = new["rows"]["queue.ok"][1]-old["rows"].get("queue.ok", [0, 0])[1]
        if total/delta("queue.ok") > 1:
            flags.append("queue")
    if (new["cpu_s"]-old["cpu_s"])/elapsed > .9*(3 if worker else 1):
        flags.append("cpu")
    if new.get("rss_bytes", 0) > .85*(4 if worker else 1)*2**30:
        flags.append("memory")
    return flags


def display(name, sample, history, now):
    history.append((now, sample))
    before, old = history[0]
    seconds = now-before
    flags = []
    if seconds:
        flags = alerts(old, sample, seconds, name == "worker")
        if old["boot"] != sample["boot"]:
            history.clear()
            history.append((now, sample))
        else:
            cpu = (sample["cpu_s"]-old["cpu_s"])/seconds
            print(f"{seconds:.1f}s mean CPU cores {cpu:.2f}")
            if name != "worker":
                def requests(data, status):
                    return data["rows"].get(f"http.{status}xx", [0])[0]
                counts = [requests(sample, n)-requests(old, n) for n in range(1, 6)]
                print("req/s", round(sum(counts)/seconds, 3), "5xx fraction",
                      round(counts[-1]/sum(counts), 4) if sum(counts) else "idle")
    print(name, sample["boot"], "RSS MiB", sample.get("rss_bytes", 0)//2**20,
          "log drops", sample["dropped"], "alerts", flags)
    print("operation.outcome   count   mean   p50/p95/p99 upper bounds (seconds, RTF unitless)")
    for key, (count, total, bins) in sorted(sample["rows"].items()):
        n = sum(bins)
        if not n:
            print(key, count)
            continue
        def percentile(p):
            left = math.ceil(p*n)
            for limit, size in zip(sample["bounds"], bins):
                left -= size
                if left <= 0:
                    return limit
            return ">60"
        print(key, count, round(total/n, 4), *(percentile(p) for p in (.5, .95, .99)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch", action="store_true")
    watch = parser.parse_args().watch
    histories = {k: deque(maxlen=13) for k in ("api1", "api2", "worker")}
    down = {}
    def check(name, healthy):
        if not healthy:
            down.setdefault(name, time.monotonic())
            print("ALERT", name, "unavailable")
        elif name in down:
            print(name, "recovered after", round(time.monotonic()-down.pop(name), 2), "s observed")

    headers = {"Authorization": "Bearer "+os.environ["SV_OPS_KEY"]}
    with httpx.Client(headers=headers, trust_env=False, timeout=8) as client:
        while True:
            worker = None
            for i, name in enumerate(("api1", "api2")):
                try:
                    response = client.get(f"http://127.0.0.1:{18000+i}/ops")
                    response.raise_for_status()
                    data = response.json()
                except (httpx.HTTPError, ValueError):
                    check(name, False)
                    continue
                check(name, True)
                check(name+" database", data["database"])
                print(name, "degraded", data["degraded"])
                display(name, data["api"], histories[name], time.monotonic())
                current = data["worker"]
                if current is not None:
                    check(name+" socket", current["connected"])
                    if current["connected"]:
                        worker = current
            if worker:
                print({k: worker[k] for k in ("baseline", "loaded", "loading", "verified", "depth", "saturated")})
                if worker["saturated"]:
                    print("ALERT queue full")
                display("worker", worker, histories["worker"], time.monotonic())
            if not watch:
                break
            time.sleep(5)


if __name__ == "__main__":
    main()
