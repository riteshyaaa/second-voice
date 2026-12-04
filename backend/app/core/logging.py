"""Structured logging with request tracing."""
import logging
import json
import sys
import uuid
from datetime import datetime, timezone

from .config import settings

log = logging.getLogger("secondvoice")
log.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
log.propagate = False


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps({"timestamp": datetime.now(timezone.utc).isoformat(),
                           "level": record.levelname, "logger": record.name,
                           "message": record.getMessage()}, ensure_ascii=False)


if not log.handlers:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    log.addHandler(handler)


def new_trace() -> str:
    return uuid.uuid4().hex[:12]
