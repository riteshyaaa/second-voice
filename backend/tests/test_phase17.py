"""Controlled scheduling tests. No live model or private data."""
import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app import asr_worker as worker
from app.api import streaming


class Request:
    headers = {"content-length": "100"}

    def __init__(self, name, partial=False):
        self.payload = worker.Input(data="YQ==", language=name, mime="audio/wav",
                                    keywords=[], partial=partial)
        self.enqueued = asyncio.Event()
        self.disconnected = False

    async def body(self):
        return self.payload.model_dump_json().encode()

    async def is_disconnected(self):
        self.enqueued.set()
        return self.disconnected


@pytest.mark.asyncio
async def test_saturation_priority_and_cancel(monkeypatch):
    queue = asyncio.PriorityQueue(maxsize=4)
    monkeypatch.setattr(worker, "waiting", queue)
    release, entered = asyncio.Event(), asyncio.Event()
    calls = []

    async def decode(data, mime, language, keywords):
        calls.append(language)
        entered.set()
        await release.wait()
        return {"text": "fixture"}

    consumer = asyncio.create_task(worker.consume(SimpleNamespace(transcribe=decode)))
    tasks = []
    try:
        async with asyncio.timeout(5):
            active = Request("active")
            tasks.append(asyncio.create_task(worker.infer(active)))
            await entered.wait()
            for name in ("partial", "cancel", "final", "last"):
                request = Request(name, name != "final")
                tasks.append(asyncio.create_task(worker.infer(request)))
                await request.enqueued.wait()
            with pytest.raises(HTTPException) as busy:
                await worker.infer(Request("overflow"))
            assert busy.value.status_code == 429
            tasks[2].cancel()
            with pytest.raises(asyncio.CancelledError):
                await tasks[2]
            active.disconnected = True
            release.set()
            with pytest.raises(HTTPException) as gone:
                await tasks[0]
            assert gone.value.status_code == 499
            await queue.join()
            assert calls == ["active", "final", "partial", "last"]
            for i in (1, 3, 4):
                assert (await tasks[i])["text"] == "fixture"
    finally:
        consumer.cancel()
        release.set()
        await asyncio.gather(consumer, *tasks, return_exceptions=True)


@pytest.mark.asyncio
async def test_expired_never_dispatched(monkeypatch):
    queue = asyncio.PriorityQueue()
    monkeypatch.setattr(worker, "waiting", queue)
    result = asyncio.get_running_loop().create_future()
    started = asyncio.Event()
    queue.put_nowait((0, 0, -1, Request("expired").payload, result, started, "", ""))
    consumer = asyncio.create_task(worker.consume(object()))
    try:
        with pytest.raises(HTTPException) as expired:
            await asyncio.wait_for(result, 2)
        assert expired.value.status_code == 429 and not started.is_set()
    finally:
        consumer.cancel()
        await asyncio.gather(consumer, return_exceptions=True)


@pytest.mark.asyncio
async def test_superseded_window_preserves_pcm(monkeypatch):
    session = streaming.StreamSession(None, 1, 2, "tag", "key")
    session.pcm.extend(b"ab"*32000)
    session.revision = 2
    monkeypatch.setattr(streaming.asr_providers, "local_provider", lambda: pytest.fail("stale"))
    session.final_requested.set()
    await session.partial(len(session.pcm), 2)
    assert bytes(session.pcm) == b"ab"*32000 and session.event_sequence == 0


@pytest.mark.asyncio
async def test_cancel_during_finalization_discards_noncooperative_provider(monkeypatch):
    from unittest.mock import AsyncMock
    from app.core import security
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.database import init_db
    from uuid import uuid4

    init_db()
    client = TestClient(app)
    secret = client.post("/api/v1/auth/register", json={
        "email": f"{uuid4()}@example.org", "password": "password123"
    }).json()["access_token"]
    client.headers["Authorization"] = "Bearer " + secret
    sid = client.post("/api/v1/audio/sessions", json={"title": "race"}).json()["id"]
    key = security.marker(secret)
    uid, tag = security.identity(key)
    socket = AsyncMock()
    session = streaming.StreamSession(socket, uid, sid, tag, key)
    session.state = "RECORDING"
    session.pcm.extend(b"\0\0" * 16000)
    entered, returned = asyncio.Event(), asyncio.Event()

    async def late(*args):
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            returned.set()
            return {"transcript": dict(text_original="stale", language="en", provider="fixture",
                                       model_version="test", evidence={}),
                    "response": dict(text_original="stale", language="en", provider="fixture",
                                     model_version="test", uncertainty=[])}

    monkeypatch.setattr(streaming, "_recognize", late)
    fields = dict(session_id=session.id, generation=session.generation)
    async with asyncio.timeout(8):
        await session.handle(dict(fields, type="finalize"))
        await entered.wait()
        await session.handle(dict(fields, type="cancel"))
        await session.final_task
    assert returned.is_set() and session.state == "CANCELLED"
    assert [c.args[0]["type"] for c in socket.send_json.await_args_list] == ["processing_state", "cancelled"]
    assert not client.get(f"/api/v1/sessions/{sid}").json()["items"]


@pytest.mark.asyncio
async def test_native_result_at_deadline_is_never_returned(monkeypatch):
    queue = asyncio.PriorityQueue(maxsize=4)
    monkeypatch.setattr(worker, "waiting", queue)
    request = Request("final")
    task = asyncio.create_task(worker.infer(request))
    async with asyncio.timeout(3):
        await request.enqueued.wait()
        _, _, _, _, result, started, *_ = queue.get_nowait()
        started.set()
        # Simulate the native future completing exactly as the deadline passes.
        monkeypatch.setattr(worker.settings, "ASR_TIMEOUT_S", 0)
        result.set_result({"text": "expired"})
        with pytest.raises(HTTPException) as timeout:
            await task
        assert timeout.value.status_code == 503
        queue.task_done()


@pytest.mark.asyncio
async def test_aged_window_keeps_precedence_over_later_final(monkeypatch):
    queue = asyncio.PriorityQueue(maxsize=4)
    monkeypatch.setattr(worker, "waiting", queue)
    window, final = Request("window", True), Request("final")
    tasks = []
    loop = asyncio.get_running_loop()
    clock = loop.time
    try:
        tasks.append(asyncio.create_task(worker.infer(window)))
        await asyncio.wait_for(window.enqueued.wait(), 2)
        # Advance only the request clock, leaving asyncio scheduling untouched.
        fake_loop = SimpleNamespace(time=lambda: clock()+2.1, create_future=loop.create_future)
        with monkeypatch.context() as patch:
            patch.setattr(worker, "asyncio", SimpleNamespace(**{
                **vars(asyncio), "get_running_loop": lambda: fake_loop}))
            tasks.append(asyncio.create_task(worker.infer(final)))
            await asyncio.wait_for(final.enqueued.wait(), 2)
        for expected in ("window", "final"):
            _, _, _, payload, future, _, *_ = queue.get_nowait()
            assert payload.language == expected
            future.set_result({"text": "fixture"})
            queue.task_done()
        await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["checksum", "unavailable", "changed", None])
async def test_worker_integrity_before_ready(tmp_path, monkeypatch, failure):
    import hashlib
    artifact = tmp_path / "model.bin"
    artifact.write_bytes(b"fixture")
    digest = hashlib.sha256(b"fixture").hexdigest()
    monkeypatch.setattr(worker, "EXPECTED", digest)
    monkeypatch.setattr(worker, "sys", SimpleNamespace(platform="linux"))
    monkeypatch.setenv("SV_ASR_PRELOAD", "1")
    monkeypatch.setattr(worker.t, "service", "worker")
    monkeypatch.setattr(worker, "waiting", asyncio.PriorityQueue(maxsize=4))
    monkeypatch.setattr(worker.app, "state", SimpleNamespace())

    class Provider:
        model_id = str(tmp_path)
        _model = None

        async def readiness(self):
            return {"model_ready": failure != "unavailable"}

        def preload(self):
            self._model = object()

        def capabilities(self):
            return SimpleNamespace(model_revision="changed" if failure == "changed" else digest)

    monkeypatch.setattr(worker, "LocalWhisperProvider", lambda _: Provider())
    if failure == "checksum":
        artifact.write_bytes(b"tampered")
    if failure:
        with pytest.raises(RuntimeError, match=failure):
            async with worker.lifespan(worker.app):
                pytest.fail("Invalid worker reached readiness")
    else:
        async with worker.lifespan(worker.app):
            state = await worker.diagnostics()
            assert state["loaded"] and not state["verified"] and worker.ready()["model_ready"]
