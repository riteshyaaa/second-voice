"""Bound audio request bodies before Starlette's multipart spool/parser runs."""
import asyncio
import time

from starlette.requests import Request

from ..core.errors import error_response

from ..services.audio_service import MAX_BYTES


class UploadLimitsMiddleware:
    MAX_MULTIPART_OVERHEAD = 64 * 1024
    MAX_CONCURRENT = 4
    READ_DEADLINE_S = 60
    PROCESS_DEADLINE_S = 150

    def __init__(self, app):
        self.app = app
        self.general = asyncio.Semaphore(32)
        self.slots = asyncio.Semaphore(self.MAX_CONCURRENT)

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        speech = path.startswith("/api/v1/speech/") or path == "/api/v1/transcription/manual"
        protected = scope.get("type") == "http" and scope.get("method") == "POST" and (
            speech or path == "/api/v1/transcription/file" or
            (path.startswith("/api/v1/audio/sessions/") and path.endswith("/audio")))
        if scope.get("type") != "http" or scope.get("method") not in {"POST", "PATCH", "PUT", "DELETE"}:
            return await self.app(scope, receive, send)

        async def reject(status, code, message):
            await error_response(Request(scope), status, code, message,
                retryable=status in (408, 429, 504),
                legacy_detail={"code": code, "message": message})(scope, receive, send)

        slots = self.slots if protected else self.general
        try:
            await asyncio.wait_for(slots.acquire(), timeout=0.01)
        except asyncio.TimeoutError:
            return await reject(429, "UPLOAD_BUSY", "Too many requests. Retry shortly.")
        try:
            limit = MAX_BYTES + (self.MAX_MULTIPART_OVERHEAD if path == "/api/v1/transcription/file" else 0)
            if not protected:
                limit = 256 * 1024
            if speech:
                limit = 6 * 16000 * 2 if path == "/api/v1/speech/command" else 64 * 1024
            content_length = next((v for k, v in scope.get("headers", []) if k.lower() == b"content-length"), None)
            if content_length is not None:
                try:
                    if int(content_length) > limit:
                        return await reject(413, "UPLOAD_TOO_LARGE", "Request exceeds the size limit.")
                except ValueError:
                    return await reject(400, "INVALID_LENGTH", "Invalid Content-Length header.")
            body = bytearray()
            deadline = time.monotonic() + self.READ_DEADLINE_S
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return await reject(408, "UPLOAD_TIMEOUT", "Audio upload timed out.")
                try:
                    message = await asyncio.wait_for(receive(), timeout=min(remaining, 10))
                except asyncio.TimeoutError:
                    return await reject(408, "UPLOAD_TIMEOUT", "Audio upload timed out.")
                if message["type"] == "http.disconnect":
                    return
                if message["type"] != "http.request":
                    continue
                chunk = message.get("body", b"")
                if len(body) + len(chunk) > limit:
                    return await reject(413, "UPLOAD_TOO_LARGE", "Request exceeds the size limit.")
                body.extend(chunk)
                if not message.get("more_body", False):
                    break
            served = False

            async def replay():
                nonlocal served
                if not served:
                    served = True
                    return {"type": "http.request", "body": bytes(body), "more_body": False}
                return {"type": "http.disconnect"}

            response_started = False

            async def tracked_send(message):
                nonlocal response_started
                if message["type"] == "http.response.start":
                    response_started = True
                await send(message)

            try:
                await asyncio.wait_for(self.app(scope, replay, tracked_send), timeout=self.PROCESS_DEADLINE_S)
            except asyncio.TimeoutError:
                if not response_started:
                    await reject(504, "AUDIO_PROCESSING_TIMEOUT", "Audio processing timed out. Try typing or the board.")
        finally:
            slots.release()
