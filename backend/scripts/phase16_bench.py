"""Synthetic CLI measurement in an isolated SQLite process."""
import asyncio
from contextlib import nullcontext
import os
import statistics
import tempfile
import time
from unittest.mock import patch

import httpx


async def bench():
    from app.main import app, engine
    from app.core import telemetry as t
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                 base_url="http://localhost") as client:
        for path in ("/livez", "/readyz"):
            results = {True: [], False: []}
            for active in (True, False, False, True)*3:
                with nullcontext() if active else patch.object(t, "observe", lambda *args, **kw: None):
                    for i in range(55):
                        start = time.perf_counter_ns()
                        r = await client.get(path)
                        elapsed = (time.perf_counter_ns()-start)/1000
                        assert r.status_code == 200
                        if i >= 5:
                            results[active].append(elapsed)
            for active, samples in results.items():
                print(path, "aggregation", active, "n", len(samples), "median/p95 us",
                      statistics.median(samples), statistics.quantiles(samples, n=100)[94])
    engine.dispose()
    for action, n in ((lambda: t.observe("query", "ok", .001), 100000), (t.snapshot, 10000)):
        start = time.perf_counter_ns()
        for _ in range(n):
            action()
        print(n, "calls, mean us", (time.perf_counter_ns()-start)/n/1000)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATABASE_URL"] = "sqlite:///"+tmp+"/probe.db"
        asyncio.run(bench())
