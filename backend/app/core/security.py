"""PostgreSQL or SQLite development opaque sessions + bcrypt password hashing."""
import hmac
import hashlib
import secrets
import time
from threading import RLock

import bcrypt
from fastapi import HTTPException

from .config import settings
from . import coordination as coord
from sqlalchemy import text

_dummy = bcrypt.hashpw(secrets.token_bytes(32), bcrypt.gensalt())


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode() if password_hash else _dummy)


def account_tag(password_hash: str) -> str:
    # Salted hash changes on recreation even if SQLite reuses the numeric id.
    return hmac.digest(settings.JWT_SECRET.encode(), b"account-v1:" + password_hash.encode(), "sha256").hex()


COOKIE = "__Host-sv" if settings.APP_ENV == "production" else "sv_dev"
_lock = RLock()
_sessions: dict[str, tuple[int, str, float]] = {}
_tickets: dict[str, tuple[str, int, float]] = {}


def marker(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def create_token(user_id: int, password_hash: str) -> str:
    secret = secrets.token_urlsafe(32)
    if coord.shared:
        coord.reserve("session", user_id, account_tag(password_hash), settings.SESSION_MINUTES * 60,
                      10000, token=marker(secret))
        return secret
    with _lock:
        now = time.monotonic()
        for key, (_, _, expiry) in list(_sessions.items()):
            if expiry <= now:
                del _sessions[key]
        if len(_sessions) >= 10000:
            raise HTTPException(503, "Session capacity reached")
        _sessions[marker(secret)] = (user_id, account_tag(password_hash), now + settings.SESSION_MINUTES * 60)
    return secret


def identity(key: str) -> tuple[int, str] | None:
    if coord.shared:
        with coord.transaction() as conn:
            return coord.lookup(conn, key)
    with _lock:
        entry = _sessions.get(key)
        if entry and entry[2] > time.monotonic():
            return entry[:2]
        return None


_writes: dict[str, tuple[float, int]] = {}


def check_write_budget(tag: str):
    if coord.shared:
        return coord.rate("write", tag, settings.WRITES_PER_MINUTE)
    with _lock:
        now = time.monotonic()
        start, count = _writes.get(tag, (now, 0))
        if now - start >= 60:
            start, count = now, 0
        if count >= settings.WRITES_PER_MINUTE:
            raise HTTPException(429, "Too many changes. Retry shortly.")
        if len(_writes) >= 10000 and tag not in _writes:
            for old, (since, _) in list(_writes.items()):
                if now - since >= 60:
                    del _writes[old]
            if len(_writes) >= 10000:
                raise HTTPException(429, "Retry shortly.")
        _writes[tag] = (start, count + 1)


def revoke(key: str):
    if coord.shared:
        return coord.release("session", key)
    with _lock:
        _sessions.pop(key, None)


def revoke_account(user_id: int, tag: str):
    if coord.shared:
        with coord.transaction() as conn:
            conn.execute(text("DELETE FROM sv_coord WHERE scope='session' AND owner=:uid AND binding=:tag"),
                         dict(uid=user_id, tag=tag))
        return
    with _lock:
        for key, entry in list(_sessions.items()):
            if entry[:2] == (user_id, tag):
                del _sessions[key]


def issue_ticket(key: str, session_id: int) -> str:
    if coord.shared:
        ticket = secrets.token_urlsafe(32)
        coord.reserve("ticket", session_id, key, 60, 10000, token=marker(ticket))
        return ticket
    with _lock:
        now = time.monotonic()
        for digest, (_, _, expiry) in list(_tickets.items()):
            if expiry <= now:
                del _tickets[digest]
        if len(_tickets) >= 10000:
            raise HTTPException(429, "Too many outstanding tickets")
        ticket = secrets.token_urlsafe(32)
        _tickets[marker(ticket)] = (key, session_id, now + 60)
        return ticket


def consume_ticket(raw: str, session_id: int):
    if coord.shared:
        return coord.redeem(marker(raw), session_id)
    with _lock:
        entry = _tickets.pop(marker(raw), None)
        if entry and entry[1] == session_id and entry[2] > time.monotonic():
            owner = identity(entry[0])
            if owner:
                return (*owner, entry[0])
        return None
