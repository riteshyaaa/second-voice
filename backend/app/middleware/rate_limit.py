"""Brute-force guard for auth endpoints: per-IP fixed window.

PostgreSQL sliding window or SQLite development memory.
"""
import time
import asyncio
from fastapi import HTTPException
from ..core import coordination

from starlette.middleware.base import BaseHTTPMiddleware

from ..core.config import settings
from ..core.errors import error_response

_hits: dict[str, list[float]] = {}


def reset() -> None:
    _hits.clear()


class AuthRateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.url.path.rstrip("/") not in {"/api/v1/auth/login", "/api/v1/auth/register"}:
            return await call_next(request)
        limit = settings.RATE_LIMIT_PER_MINUTE
        if limit <= 0:
            return await call_next(request)
        ip = request.client.host if request.client else "unknown"
        if coordination.shared:
            try:
                await asyncio.to_thread(coordination.rate, "auth", ip, limit)
            except HTTPException as exc:
                return error_response(request, exc.status_code, "RATE_LIMITED" if exc.status_code == 429 else
                                      "AUTH_UNAVAILABLE", exc.detail, retryable=True)
            return await call_next(request)
        now = time.monotonic()
        if ip not in _hits and len(_hits) >= 4096:
            for key, hits in list(_hits.items()):
                if not hits or hits[-1] <= now - 60:
                    del _hits[key]
            if len(_hits) >= 4096:
                return error_response(request, 429, "RATE_LIMITED", "Retry shortly.", retryable=True)
        window = _hits.setdefault(ip, [])
        window[:] = [t for t in window if now - t < 60]
        if len(window) >= limit:
            message = "Too many auth attempts; wait a minute and retry."
            return error_response(request, 429, "RATE_LIMITED", message, retryable=True,
                                  legacy_detail={"code": "RATE_LIMITED", "message": message, "retryable": True})
        window.append(now)
        return await call_next(request)
