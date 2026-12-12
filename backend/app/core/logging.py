"""Structured logging with request tracing."""
import logging
import json
import sys
import re
import uuid
from datetime import datetime, timezone

from .config import settings

log = logging.getLogger("secondvoice")
log.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
log.propagate = False


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        from . import telemetry as t
        data = dict(timestamp=datetime.now(timezone.utc).isoformat(), level=record.levelname,
                    service=t.service, replica=t.boot)
        for key, value in (("request", t.trace.get()), ("correlation", t.correlation.get())):
            if re.fullmatch("[0-9a-f]{12,16}", value):
                data[key] = value
        # Never interpolate messages, exception text, SQL, provider IDs or arguments.
        if record.msg == "operation" and hasattr(record, "sv"):
            op, outcome, seconds = record.sv
            if op in t.operations and outcome in t.outcomes:
                data.update(operation=op, outcome=outcome)
                if isinstance(seconds, (int, float)):
                    data["duration_ms"] = round(seconds*1000, 3)
                if t.service == "worker":
                    data.update(provider="local-whisper", model="ct2-v1")
        else:
            known = {"api_started": "startup", "JWT_SECRET": "unsafe_default",
                     "Expired": "retention", "audio_retention_cleanup_failed": "cleanup_failed",
                     "adaptation_dispatch_failed": "dispatch_failed", "unhandled": "internal_error",
                     "alembic": "migration", "meta_call": "provider"}
            data["operation"] = known.get(str(record.msg)[:64].partition(" ")[0], "redacted")
        return json.dumps(data)


if not log.handlers:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JSONFormatter())
    log.addHandler(handler)


def new_trace() -> str:
    return uuid.uuid4().hex[:12]


class ServerErrors(logging.Filter):
    """ASGI tracebacks can include SQL, provider messages and credentials."""
    def filter(self, record: logging.LogRecord) -> bool:
        if record.exc_info or record.exc_text or "websocket" in str(record.msg).lower():
            # Uvicorn emits WebSocket paths and peer addresses on its error logger
            # even with access logging disabled.
            record.msg = "Server exception (details suppressed)" if record.exc_info else "Server event (details suppressed)"
            record.args = ()
            record.exc_info = record.exc_text = record.stack_info = None
        return True


logging.getLogger("uvicorn.error").addFilter(ServerErrors())
