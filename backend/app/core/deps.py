"""Request auth dependency + per-user scoping helper."""
from fastapi import Request, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..models import User
from .database import get_db
from .security import account_tag, COOKIE, identity, marker, check_write_budget

_bearer = HTTPBearer(auto_error=False)


async def keyed_body(request: Request) -> bytes:
    if request.headers.get("idempotency-key") is not None and request.scope["route"].name in {
            "confirm", "authored", "synthesize", "create_job", "transcribe"}:
        return await request.body()
    return b""


def current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
    payload: bytes = Depends(keyed_body),
) -> User:
    key = marker(creds.credentials if creds else request.cookies.get(COOKIE, ""))
    if not creds and (request.headers.get("x-sv-session") != key or (not request.headers.get("origin") and request.headers.get("sec-fetch-site") != "same-origin")):
        raise HTTPException(401, "Not authenticated")
    request.state.session_key = key
    from . import coordination
    deleting = request.scope["route"].name == "delete_all"
    if coordination.shared and deleting:
        with coordination.transaction() as conn:
            owner = coordination.lookup(conn, key, deleting=True)
    else:
        owner = identity(key)
    if owner is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user_id, tag = owner
    user = db.query(User).filter(User.id == user_id).first()
    if user is None or account_tag(user.password_hash) != tag:
        raise HTTPException(status_code=401, detail="Account no longer exists")
    if request.method in {"PATCH", "POST", "PUT"} and request.url.path != "/api/v1/auth/logout":
        check_write_budget(tag)
    from sqlalchemy import event

    def fence(session):
        # PostgreSQL holds the session lock until commit. Local requests
        # also need a fresh check after awaiting a provider.
        active = coordination.lookup(session, key, True, deleting) if coordination.shared else identity(key)
        if active != owner:
            from .telemetry import observe
            observe("auth", "revoked", event=True)
            raise HTTPException(401, "Session revoked")

    event.listen(db, "before_commit", fence)
    db.info["fence"] = fence
    if coordination.shared:
        dedupe = request.headers.get("idempotency-key")
        if dedupe is not None and request.method == "POST":
            if request.scope["route"].name not in {"confirm", "authored", "synthesize", "create_job",
                                                    "transcribe", "export_all"}:
                raise HTTPException(422, "Request keys are unsupported for this operation.")
            coordination.once(user_id, tag, dedupe, request.url.path, payload)
        path = request.url.path
        if request.method != "DELETE" and not path.endswith("/logout"):
            coordination.rate("api", tag, 600, 60000)
            for fragment, limit in (("/account/data", 5), ("/adaptation/jobs", 10),
                                    ("/stream-ticket", 20), ("/translate", 30), ("/transcription/file", 20), ("/audio/", 60)):
                if fragment in path and request.method == "POST":
                    coordination.rate("operation", tag + fragment, limit)
                    break
    return user


def expensive_operation(request: Request, user: User = Depends(current_user)):
    from . import coordination
    if not coordination.shared:
        yield user
        return
    scope = request.scope["route"].name
    token = coordination.reserve(scope, user.id, None, 120, 4, 2)
    try:
        yield user
    finally:
        coordination.release(scope, token)
