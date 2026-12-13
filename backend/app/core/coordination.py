"""PostgreSQL-only authority. Never change backend in response to failure."""
import hashlib
from .telemetry import observe
import secrets
from contextlib import contextmanager

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .database import engine, _engine

shared = engine.dialect.name == "postgresql"
# Reserve connections so requests holding application sessions can still authorize.
pool = _engine() if shared else engine


@contextmanager
def transaction():
    try:
        with pool.begin() as conn:
            yield conn
    except SQLAlchemyError:
        observe("coordination", "unavailable", event=True)
        raise HTTPException(503, "Authorization unavailable. Please retry.") from None


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def reserve(scope: str, owner: int | None, binding: str | None, seconds: int,
            limit: int, per_owner: int = 0, token: str | None = None) -> str:
    token = token or secrets.token_hex(32)
    args = dict(scope=scope, owner=owner, binding=binding, seconds=seconds, token=token)
    with transaction() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(13013, hashtext(:scope))"), args)
        conn.execute(text("DELETE FROM sv_coord WHERE scope=:scope AND expires<=clock_timestamp()"), args)
        total, own = conn.execute(text("""SELECT count(*), count(*) FILTER (WHERE owner=:owner)
            FROM sv_coord WHERE scope=:scope"""), args).one()
        if total >= limit or (per_owner and own >= per_owner):
            observe("overload", "busy", event=True)
            raise HTTPException(429, "Busy. Wait before retrying or use the communication board.")
        conn.execute(text("""INSERT INTO sv_coord(scope,token,owner,binding,expires)
            VALUES (:scope,:token,:owner,:binding,clock_timestamp()+:seconds * interval '1 second')"""), args)
    return token


def rate(scope: str, key: str, limit: int, total: int = 10000):
    owner = int(digest(key)[:15], 16)
    reserve(scope, owner, None, 60, total, limit)


def release(scope: str, token: str):
    with transaction() as conn:
        conn.execute(text("DELETE FROM sv_coord WHERE scope=:scope AND token=:token"),
                     dict(scope=scope, token=token))


def lookup(conn, key: str, lock: bool = False, deleting: bool = False) -> tuple[int, str] | None:
    row = conn.execute(text("""SELECT owner,binding FROM sv_coord WHERE scope='session'
        AND token=:key AND expires>clock_timestamp()""" + (" FOR SHARE" if lock else "")),
        dict(key=key)).first()
    if not row:
        return None
    if not deleting:
        from .security import account_tag
        password = conn.scalar(text("SELECT password_hash FROM users WHERE id=:uid" +
                                    (" FOR SHARE" if lock else "")), dict(uid=row.owner))
        if not password or account_tag(password) != row.binding or conn.scalar(text(
                "SELECT 1 FROM sv_coord WHERE scope='deleting' AND owner=:uid"), dict(uid=row.owner)):
            return None
    return tuple(row)


def redeem(token: str, sid: int):
    with transaction() as conn:
        key = conn.scalar(text("""DELETE FROM sv_coord WHERE scope='ticket' AND token=:token
            AND owner=:sid AND expires>clock_timestamp() RETURNING binding"""), dict(token=token, sid=sid))
        owner = lookup(conn, key) if key else None
        return (*owner, key) if owner else None


def stream_valid(conn, key: str, uid: int, tag: str, token: str, renew: bool = False) -> bool:
    if lookup(conn, key, True) != (uid, tag):
        observe("auth", "revoked", event=True)
        return False
    query = ("UPDATE sv_coord SET expires=clock_timestamp()+interval '12 seconds'" if renew
             else "SELECT token FROM sv_coord")
    query += """ WHERE scope='stream' AND token=:token AND owner=:uid AND binding=:key
                 AND expires>clock_timestamp()"""
    if renew:
        conn.execute(text("""UPDATE sv_coord SET expires=clock_timestamp()+interval '12 seconds'
            WHERE scope='recording' AND token=:token AND expires>clock_timestamp()"""), dict(token=token))
    valid = bool(conn.scalar(text(query + (" RETURNING token" if renew else " FOR SHARE")),
                            dict(token=token, uid=uid, key=key)))
    if not valid:
        observe("lease", "expired", event=True)
    return valid


def cancel_stream(key: str, uid: int, tag: str, token: str) -> bool:
    """Serialize cancellation against the final publication share lock."""
    with transaction() as conn:
        if lookup(conn, key, True) != (uid, tag):
            return False
        removed = conn.scalar(text("""DELETE FROM sv_coord WHERE scope='stream'
            AND owner=:uid AND binding=:key AND token=:token RETURNING token"""),
            dict(uid=uid, key=key, token=token))
        if removed:
            conn.execute(text("""DELETE FROM sv_coord WHERE scope='recording'
                AND owner=:uid AND binding=:key AND token=:token"""),
                dict(uid=uid, key=key, token=token))
        return bool(removed)


def begin_deletion(db, uid: int, tag: str):
    """Durable denial before unlinking. Only authenticated deletion retries are permitted."""
    db.execute(text("SELECT id FROM users WHERE id=:uid FOR UPDATE"), dict(uid=uid))
    db.execute(text("""INSERT INTO sv_coord(scope, token, owner, expires)
        VALUES ('deleting', :tag, :uid, 'infinity') ON CONFLICT DO NOTHING"""), dict(tag=tag, uid=uid))
    db.commit()


def finish_deletion(db, uid: int):
    db.execute(text("""DELETE FROM sv_coord WHERE owner=:uid AND scope IN
        ('deleting','session','recording','stream','speech','dedupe')"""), dict(uid=uid))


def once(uid: int, tag: str, key: str, path: str, data: bytes):
    """Reject all repeats, including incompatible reuse. Never replay a speech authorization."""
    import hmac
    from .config import settings
    if not 16 <= len(key) <= 128 or not key.isascii():
        raise HTTPException(422, "Use a unique 16 to 128 character request key.")
    binding = hmac.digest(settings.JWT_SECRET.encode(), tag.encode()+path.encode()+data, "sha256").hex()
    token = digest(tag+key)
    with transaction() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(13013, hashtext('dedupe'))"))
        conn.execute(text("DELETE FROM sv_coord WHERE scope='dedupe' AND expires<=clock_timestamp()"))
        previous = conn.scalar(text("SELECT binding FROM sv_coord WHERE scope='dedupe' AND token=:token"),
                               dict(token=token))
        if previous:
            raise HTTPException(409, "Already submitted. Check the result before retrying."
                                if previous == binding else "Request key already used for different content.")
        if conn.scalar(text("SELECT count(*) FROM sv_coord WHERE scope='dedupe'")) >= 10000:
            raise HTTPException(429, "Please retry shortly.")
        conn.execute(text("""INSERT INTO sv_coord(scope,token,owner,binding,expires)
                     VALUES ('dedupe',:token,:uid,:binding,clock_timestamp()+interval '10 minutes')"""),
                     dict(token=token, uid=uid, binding=binding))
