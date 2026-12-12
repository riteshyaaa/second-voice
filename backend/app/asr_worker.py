"""Single-process Linux only. Private Unix socket, no network ingress or DB credentials."""
import asyncio
import base64
from contextlib import asynccontextmanager
import hashlib
import itertools
import os
import time
from pathlib import Path
import sys

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from .core.config import settings
from .services.asr_providers import ASRFailure, LocalWhisperProvider

EXPECTED = "3fb5c3cf40b41940d9a8a75a90ff4659395580d7926181c8aa49d771e30695eb"
sequence = itertools.count()
waiting = asyncio.PriorityQueue(maxsize=4)
profile = os.getenv("SV13_LOCAL_TIMINGS") == "1" and settings.APP_ENV == "development"


class Input(BaseModel):
    data: str = Field(max_length=20*1024*1024)
    mime: str = Field(max_length=128)
    language: str = Field(max_length=16)
    keywords: list[str] = Field(max_length=100)
    partial: bool


async def consume(provider):
    while True:
        _, number, deadline, payload, result, started = await waiting.get()
        try:
            if result.done():
                continue
            if asyncio.get_running_loop().time() >= deadline:
                result.set_exception(HTTPException(429))
                continue
            started.set()
            if profile:
                import resource
                cold = provider._model is None
                begin = time.perf_counter()
                cpu = time.process_time()
                delay = asyncio.get_running_loop().time() - (deadline - 5)
                print(f"worker start n={number} partial={payload.partial} queue_ms={delay*1000:.2f}", flush=True)
            try:
                output = await provider.transcribe(base64.b64decode(payload.data, validate=True),
                                                    payload.mime, payload.language, payload.keywords)
                if not result.done():
                    result.set_result(output)
                if profile:
                    load = provider.model_load_latency_s if cold else 0
                    print(f"worker done n={number} load_s={load} elapsed_s={time.perf_counter()-begin:.3f} "
                          f"cpu_s={time.process_time()-cpu:.3f} peak_kib={resource.getrusage(resource.RUSAGE_SELF).ru_maxrss} "
                          f"discarded={result.cancelled()}", flush=True)
            except Exception as exc:
                if not result.done():
                    result.set_exception(HTTPException(429 if isinstance(exc, ASRFailure)
                                                       and exc.code == "ASR_BUSY" else 422))
        finally:
            waiting.task_done()
            del payload, result
            output = None


@asynccontextmanager
async def lifespan(app):
    if sys.platform != "linux":
        raise RuntimeError("Linux runtime required")
    provider = LocalWhisperProvider(settings.LOCAL_ASR_MODEL)
    with (Path(provider.model_id) / "model.bin").open("rb") as artifact:
        if hashlib.file_digest(artifact, "sha256").hexdigest() != EXPECTED:
            raise RuntimeError("Unexpected local model checksum")
    app.state.ready = await provider.readiness()
    if not app.state.ready["model_ready"]:
        raise RuntimeError("Local ASR unavailable")
    task = asyncio.create_task(consume(provider))
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


app = FastAPI(lifespan=lifespan)


@app.get("/ready")
def ready():
    return app.state.ready


@app.post("/infer")
async def infer(request: Request):
    size = request.headers.get("content-length", "")
    if not size.isdecimal() or int(size) > 21*1024*1024:
        raise HTTPException(413)
    if waiting.full():
        raise HTTPException(429)
    try:
        payload = Input.model_validate_json(await request.body())
        if any(len(word)>256 for word in payload.keywords):
            raise ValueError()
    except ValueError:
        raise HTTPException(422) from None
    loop = asyncio.get_running_loop()
    result = loop.create_future()
    started = asyncio.Event()
    now = loop.time()
    # A final can overtake provisional work by at most two seconds.
    try:
        waiting.put_nowait((now + (2 if payload.partial else 0), next(sequence), now+5, payload, result, started))
        while not result.done():
            if await request.is_disconnected():
                raise HTTPException(499)
            if not started.is_set() and loop.time()-now > 5:
                raise HTTPException(429)
            if loop.time()-now > settings.ASR_TIMEOUT_S:
                raise HTTPException(503)
            await asyncio.wait([result], timeout=.1)
        return result.result()
    except asyncio.QueueFull:
        raise HTTPException(429) from None
    finally:
        result.cancel()
