"""Run inside the isolated, warm ASR service. No output content leaves the worker."""
import asyncio
import base64
import hashlib
from pathlib import Path
import time

import httpx


async def exercise():
    path = Path("/private/hi_in_0.wav")
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("Private queue probe requires its read-only Hindi fixture")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != "217f3abbd8e9cd3767d6e8b87d49fbf82421fc920a103de026b4586d7e644dc5":
        raise ValueError("Unexpected queue probe fixture")
    data = base64.b64encode(raw).decode()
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
