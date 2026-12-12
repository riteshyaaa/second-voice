"""Private Linux Unix socket client. Only a model worker imports the native runtime."""
from contextvars import ContextVar
import os
import asyncio
import time
from ..core import telemetry as t

import httpx

from .asr_providers import ASRFailure, LocalWhisperProvider
from ..core.config import settings

partial = ContextVar("provisional", default=False)
SOCKET = "/run/sv/asr.sock"


class SocketProvider(LocalWhisperProvider):
    def _artifact_error(self):
        return None if os.path.exists(SOCKET) else "Local recognition worker unavailable."

    @staticmethod
    def _import():
        # Registry compatibility only. Native execution lives in the worker.
        return None

    async def readiness(self):
        try:
            async with httpx.AsyncClient(transport=httpx.AsyncHTTPTransport(uds=SOCKET), timeout=2) as client:
                result = await client.get("http://worker/ready")
                if result.status_code == 200:
                    return result.json()
        except httpx.HTTPError:
            pass
        return dict(configured=True, model_ready=False, inference_verified=False,
                    detail="Local recognition worker unavailable.")

    async def transcribe(self, data: bytes, mime: str, language_hint: str = "auto",
                         keywords: list[str] | None = None) -> dict:
        import base64
        start = time.monotonic()
        try:
            async with httpx.AsyncClient(transport=httpx.AsyncHTTPTransport(uds=SOCKET),
                                          timeout=settings.ASR_TIMEOUT_S) as client:
                response = await client.post("http://worker/infer", headers={
                    "x-request-id": t.trace.get(), "x-correlation-id": t.correlation.get()}, json={
                    "data": base64.b64encode(data).decode("ascii"), "mime": mime,
                    "language": language_hint, "keywords": keywords or [], "partial": partial.get()})
        except asyncio.CancelledError:
            t.observe("socket", "cancelled", time.monotonic()-start, event=True)
            raise
        except httpx.HTTPError as exc:
            t.observe("socket", "timeout" if isinstance(exc, httpx.TimeoutException) else "interrupted",
                      time.monotonic()-start, event=True)
            raise ASRFailure("ASR_MODEL_UNAVAILABLE", "Local recognition worker unavailable.") from None
        outcome = "ok" if response.status_code == 200 else (
            "busy" if response.status_code in (429, 503) else "failed")
        t.observe("socket", outcome, time.monotonic()-start, event=True)
        if response.status_code in (429, 503):
            raise ASRFailure("ASR_BUSY", "Recognition busy. Retry or type your message.", retryable=True)
        if response.status_code != 200:
            raise ASRFailure("ASR_DECODE", "Local recognition failed.")
        return response.json()


async def diagnostics() -> dict:
    try:
        async with httpx.AsyncClient(transport=httpx.AsyncHTTPTransport(uds=SOCKET), timeout=1) as client:
            response = await client.get("http://worker/ops")
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPError, ValueError):
        return {"connected": False}
