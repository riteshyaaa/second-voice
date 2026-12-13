"""Run inside the isolated, warm ASR service. No output content leaves the worker."""
import asyncio
import base64
import json
from pathlib import Path
import time

import httpx


async def exercise():
    refs = json.loads(Path("/infrastructure/bench-clips/refs.jsonl").read_text())
    path = Path("/") / next(r["file"] for r in refs if r["language"] == "hi")
    assert path.resolve().is_relative_to("/infrastructure/bench-clips")
    data = base64.b64encode(path.read_bytes()).decode()
    async with httpx.AsyncClient(transport=httpx.AsyncHTTPTransport(uds="/run/sv/asr.sock"),
                                 timeout=45) as client:
        async def submit(index):
            before = time.monotonic()
            r = await client.post("http://worker/infer",json=dict(
                data=data, mime="audio/wav", language="hi", keywords=[], partial=index!=2))
            print(index,r.status_code,round(time.monotonic()-before,3),flush=True)
            return r.status_code
        tasks = []
        for i in range(6):
            tasks.append(asyncio.create_task(submit(i)))
            await asyncio.sleep(.15)
        results = await asyncio.gather(*tasks)
        print("success", results.count(200), "overload", results.count(429))
        # Arrival order and expiry depend on actual native service time.
        assert set(results) <= {200, 429}
        if 429 not in results:
            raise RuntimeError("No saturation observed")


asyncio.run(exercise())
