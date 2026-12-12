"""Bounded process-local aggregates. No user-defined dimensions or event history."""
import asyncio
import hashlib
import os
import time
import uuid
from bisect import bisect_left
from contextvars import ContextVar
from functools import wraps
from threading import Lock

from .logging import log

trace = ContextVar("trace", default="")
correlation = ContextVar("correlation", default="")
boot = uuid.uuid4().hex[:12]
service = "api"
started = time.monotonic()
limits = (.001, .005, .01, .025, .05, .1, .25, .5, 1, 2, 3, 5, 10, 30, 60)
operations = frozenset("""
http database query coordination lease ticket websocket provisional final stream
audio transcribe_file transcribe reconstruct synthesize authored preview speech
load native cold warm rtf queue worker socket integrity baseline evaluation experiment
promotion reconciliation job publication auth rate overload meta diagnostics
login register logout delete_all export_all patch_prefs stream_ticket unknown
""".split())
outcomes = frozenset("""
ok failed denied expired stale revoked busy timeout cancelled discarded interrupted
opened closed incompatible invalid review unavailable recovered fallback verified
1xx 2xx 3xx 4xx 5xx unauthorized forbidden limited unconfirmed rejected
""".split())
_lock = Lock()
_rows: dict[str, list] = {}
_last_log = 0
_budget = 0
_dropped = 0


def link(ticket: str) -> None:
    # Single-use, high entropy ticket, only after successful issue/redemption.
    correlation.set(hashlib.sha256(ticket.encode()).hexdigest()[:16])


def observe(op: str, outcome: str = "ok", seconds: float | None = None, *,
            event: bool = False) -> None:
    global _last_log, _budget, _dropped
    if op not in operations or outcome not in outcomes:
        return
    with _lock:
        key = op + "." + outcome
        if key not in _rows:
            _rows[key] = [0, 0., [0] * (len(limits)+1)]
        row = _rows[key]
        row[0] += 1
        if seconds is not None:
            row[1] += seconds
            row[2][bisect_left(limits, seconds)] += 1
        if not event:
            return
        now = int(time.monotonic())
        if _last_log != now:
            _last_log, _budget = now, 50
        if not _budget:
            _dropped += 1
            return
        _budget -= 1
    emit = log.info if outcome in {"ok", "opened", "closed", "verified", "2xx", "recovered"} else log.warning
    emit("operation", extra={"sv": (op, outcome, seconds)})


def snapshot() -> dict:
    with _lock:
        rows = {k: [n, round(total, 6), bins.copy()] for k, (n, total, bins) in _rows.items()}
    result = dict(boot=boot, uptime_s=round(time.monotonic()-started, 3),
                  cpu_s=time.process_time(), dropped=_dropped, rows=rows, bounds=limits)
    try:
        with open("/proc/self/statm") as stat:
            result["rss_bytes"] = int(stat.readline(128).split()[1])*os.sysconf("SC_PAGE_SIZE")
    except (OSError, ValueError, IndexError):
        pass
    return result


def timed(op: str):
    def decorate(fn):
        @wraps(fn)
        def sync(*args, **kwargs):
            start = time.perf_counter()
            try:
                value = fn(*args, **kwargs)
            except Exception:
                observe(op, "failed", time.perf_counter()-start, event=True)
                raise
            observe(op, "ok", time.perf_counter()-start, event=op != "database")
            return value

        @wraps(fn)
        async def asynchronous(*args, **kwargs):
            start = time.perf_counter()
            try:
                value = await fn(*args, **kwargs)
            except (Exception, asyncio.CancelledError) as exc:
                outcome = "cancelled" if isinstance(exc, asyncio.CancelledError) else "failed"
                observe(op, outcome, time.perf_counter()-start, event=True)
                raise
            observe(op, "ok", time.perf_counter()-start)
            return value
        return asynchronous if asyncio.iscoroutinefunction(fn) else sync
    return decorate
