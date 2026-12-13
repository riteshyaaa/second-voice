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
from .core import telemetry as t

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
        _, number, deadline, payload, result, started, request_id, link = await waiting.get()
        t.trace.set(request_id)
        t.correlation.set(link)
        begin = time.perf_counter()
        cold = getattr(provider, "_model", None) is None
        t.observe("queue", "discarded" if result.done() else "ok",
                  asyncio.get_running_loop().time() - (deadline - 5))
        try:
            if result.done():
                continue
            if asyncio.get_running_loop().time() >= deadline:
                result.set_exception(HTTPException(429))
                continue
            started.set()
            app.state.busy = True
            if profile:
                import resource
                cpu = time.process_time()
                delay = asyncio.get_running_loop().time() - (deadline - 5)
                print(f"worker start n={number} partial={payload.partial} queue_ms={delay*1000:.2f}", flush=True)
            try:
                output = await provider.transcribe(base64.b64decode(payload.data, validate=True),
                                                    payload.mime, payload.language, payload.keywords)
                app.state.verified = isinstance(output.get("text"), str) and not output.get("fallback")
                t.observe("cold" if cold else "warm", "discarded" if result.done() else "ok",
                          time.perf_counter()-begin, event=True)
                if not result.done():
                    result.set_result(output)
                if profile:
                    load = provider.model_load_latency_s if cold else 0
                    print(f"worker done n={number} load_s={load} elapsed_s={time.perf_counter()-begin:.3f} "
                          f"cpu_s={time.process_time()-cpu:.3f} peak_kib={resource.getrusage(resource.RUSAGE_SELF).ru_maxrss} "
                          f"discarded={result.cancelled()}", flush=True)
            except Exception as exc:
                app.state.verified = False
                t.observe("worker", "failed", time.perf_counter()-begin, event=True)
                if not result.done():
                    result.set_exception(HTTPException(429 if isinstance(exc, ASRFailure)
                                                       and exc.code == "ASR_BUSY" else 422))
        finally:
            app.state.busy = False
            waiting.task_done()
            del payload, result
            output = None


@asynccontextmanager
async def lifespan(app):
    if sys.platform != "linux":
        raise RuntimeError("Linux runtime required")
    t.service = "worker"
    provider = LocalWhisperProvider(settings.LOCAL_ASR_MODEL)
    with (Path(provider.model_id) / "model.bin").open("rb") as artifact:
        if hashlib.file_digest(artifact, "sha256").hexdigest() != EXPECTED:
            t.observe("integrity", "failed", event=True)
            raise RuntimeError("Unexpected local model checksum")
    app.state.ready = await provider.readiness()
    if not app.state.ready["model_ready"]:
        raise RuntimeError("Local ASR unavailable")
    if os.getenv("SV_ASR_PRELOAD") == "1":
        await asyncio.to_thread(provider.preload)
        if provider.capabilities().model_revision != EXPECTED:
            raise RuntimeError("Local model changed during startup")
    app.state.provider = provider
    app.state.verified = app.state.busy = False
    t.observe("worker", "opened", time.monotonic()-t.started, event=True)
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


@app.get("/ops")
async def diagnostics():
    loaded = app.state.provider._model is not None
    return dict(t.snapshot(), connected=True, artifact=True, loaded=loaded,
                loading=app.state.busy and not loaded, verified=app.state.verified,
                baseline="ct2-v1", busy=app.state.busy, depth=waiting.qsize(), saturated=waiting.full())


@app.post("/infer")
async def infer(request: Request):
    t.trace.set(request.headers.get("x-request-id", ""))
    t.correlation.set(request.headers.get("x-correlation-id", ""))
    size = request.headers.get("content-length", "")
    if not size.isdecimal() or int(size) > 21*1024*1024:
        raise HTTPException(413)
    if waiting.full():
        t.observe('queue', 'busy', event=True)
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
        waiting.put_nowait((now + (2 if payload.partial else 0), next(sequence), now+5,
                            payload, result, started, t.trace.get(), t.correlation.get()))
        while not result.done():
            if await request.is_disconnected():
                raise HTTPException(499, "Client disconnected")
            if not started.is_set() and loop.time()-now > 5:
                raise HTTPException(429)
            if loop.time()-now > settings.ASR_TIMEOUT_S:
                raise HTTPException(503)
            await asyncio.wait([result], timeout=.1)
        # Completion may wake us after a deadline or disconnect, before
        # the next polling iteration. Never return that late output.
        if loop.time()-now >= settings.ASR_TIMEOUT_S:
            raise HTTPException(503)
        if await request.is_disconnected():
            raise HTTPException(499, "Client disconnected")
        return result.result()
    except asyncio.CancelledError:
        t.observe("worker", "cancelled", loop.time()-now, event=True)
        raise
    except HTTPException as exc:
        outcome = {499: "cancelled", 429: "busy" if started.is_set() else "expired",
                   503: "timeout"}.get(exc.status_code, "failed")
        t.observe("worker", outcome, loop.time()-now, event=True)
        raise
    except asyncio.QueueFull:
        t.observe("queue", "busy", event=True)
        raise HTTPException(429) from None
    finally:
        if not result.cancel() and not result.cancelled():
            result.exception()  # consume an exception racing disconnect
