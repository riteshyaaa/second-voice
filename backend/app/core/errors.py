"""Public API error envelope. Never serialize exception objects or request bodies."""
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from .logging import log

STATUS_CODES = {
    400: "BAD_REQUEST", 401: "AUTHENTICATION_REQUIRED", 403: "FORBIDDEN",
    404: "NOT_FOUND", 408: "TIMEOUT", 409: "CONFLICT", 410: "GONE",
    413: "PAYLOAD_TOO_LARGE", 415: "UNSUPPORTED_MEDIA_TYPE",
    422: "VALIDATION_ERROR", 429: "RATE_LIMITED", 502: "PROVIDER_FAILURE",
    503: "SERVICE_UNAVAILABLE", 504: "PROVIDER_TIMEOUT",
}


def error_response(request: Request, status: int, code: str, message: str,
                   *, retryable: bool = False, details: list[dict] | None = None,
                   legacy_detail=None) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "")
    error = {"code": code, "message": message, "request_id": request_id,
             "retryable": retryable}
    if details is not None:
        error["details"] = details
    # Keep detail for existing clients while the top-level envelope is adopted.
    body = {"error": error, "detail": legacy_detail if legacy_detail is not None else message}
    return JSONResponse(body, status_code=status, headers={"Cache-Control": "no-store"})


async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict):
        code = str(detail.get("code") or STATUS_CODES.get(exc.status_code, "HTTP_ERROR"))
        message = str(detail.get("message") or "Request failed.")
        retryable = bool(detail.get("retryable", exc.status_code in (408, 429, 502, 503, 504)))
    elif isinstance(detail, str):
        code = STATUS_CODES.get(exc.status_code, "HTTP_ERROR")
        message = detail
        retryable = exc.status_code in (408, 429, 502, 503, 504)
    else:
        code, message, retryable = "HTTP_ERROR", "Request failed.", False
        detail = message
    return error_response(request, exc.status_code, code, message,
                          retryable=retryable, legacy_detail=detail)


async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Pydantic's input/context may include passwords or transcripts. Expose only locations and types.
    details = [{"field": ".".join(str(part) for part in item["loc"][:2]),
                "type": item["type"]} for item in exc.errors()]
    return error_response(request, 422, "VALIDATION_ERROR", "Check the submitted fields.",
                          details=details, legacy_detail="Check the submitted fields.")


async def internal_error(request: Request, exc: Exception) -> JSONResponse:
    log.error("unhandled request_id=%s method=%s path=%s exception_type=%s",
              getattr(request.state, "request_id", ""), request.method,
              getattr(request.scope.get("route"), "path", "unknown"), type(exc).__name__)
    return error_response(request, 500, "INTERNAL_ERROR", "An internal error occurred.")
