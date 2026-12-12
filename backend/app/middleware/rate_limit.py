"""Brute-force guard for auth endpoints: per-IP fixed window.

Single-process in-memory scope: correct for the shipped single-node Docker
Compose deployment; a multi-replica setup would need a shared store (Redis)
and must not rely on this.
"""
import time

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
