"""Synthetic transport contracts. No connection to a model or external provider."""
import asyncio
import json

import httpx
import pytest

from app.services import asr_socket as socket


def transport(monkeypatch, handler):
    def create(*, uds):
        assert uds == socket.SOCKET
        return httpx.MockTransport(handler)
    monkeypatch.setattr(httpx, "AsyncHTTPTransport", create)
    return socket.SocketProvider("synthetic")


@pytest.mark.asyncio
async def test_cancelling_partial_cannot_reclassify_or_publish_final(monkeypatch):
    entered = asyncio.Event()
    calls = []

    async def reply(request):
        partial = json.loads(request.content)["partial"]
        calls.append(partial)
        if partial:
            entered.set()
            await asyncio.Event().wait()
        return httpx.Response(200, json={"text":"final"})

    provider = transport(monkeypatch, reply)

    async def partial():
        socket.partial.set(True)
        return await provider.transcribe(b"partial", "audio/wav")

    async with asyncio.timeout(4):
        task = asyncio.create_task(partial())
        await entered.wait()
        assert await provider.transcribe(b"full", "audio/wav") == {"text":"final"}
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert calls == [True, False]


@pytest.mark.asyncio
@pytest.mark.parametrize("status, code", [
    (429, "ASR_BUSY"), (503, "ASR_BUSY"), (422, "ASR_DECODE"),
    (httpx.ReadTimeout, "ASR_MODEL_UNAVAILABLE"), (httpx.ConnectError, "ASR_MODEL_UNAVAILABLE"),
])
async def test_worker_failure_never_echoes_payload_or_returns_text(monkeypatch, status, code):
    def reply(request):
        if not isinstance(status, int):
            raise status("private marker")
        return httpx.Response(status, json={"text": "private marker"})

    provider = transport(monkeypatch, reply)
    with pytest.raises(socket.ASRFailure) as exc:
        await provider.transcribe(b"private marker", "audio/wav")
    assert exc.value.code == code and "private marker" not in str(exc.value)
    assert exc.value.retryable == (code == "ASR_BUSY")
    assert not (await provider.readiness())["model_ready"]
    assert await socket.diagnostics() == {"connected": False}


@pytest.mark.asyncio
async def test_ready_does_not_imply_verified_and_missing_socket_fails_closed(monkeypatch, tmp_path):
    def reply(request):
        if request.url.path == "/ready":
            return httpx.Response(200, json={"model_ready":True,"inference_verified":False})
        return httpx.Response(200, json={"connected":True,"verified":False})

    provider = transport(monkeypatch, reply)
    monkeypatch.setattr(socket, "SOCKET", str(tmp_path/"absent.sock"))
    assert provider._artifact_error() and provider.provider_metadata()["live"] is not True
    assert (await provider.readiness())["inference_verified"] is False
    assert await socket.diagnostics() == {"connected":True,"verified":False}
