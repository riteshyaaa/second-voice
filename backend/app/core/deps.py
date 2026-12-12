"""Request auth dependency + per-user scoping helper."""
from fastapi import Request, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..models import User
from .database import get_db
from .security import account_tag, COOKIE, identity, marker, check_write_budget

_bearer = HTTPBearer(auto_error=False)


def current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    key = marker(creds.credentials if creds else request.cookies.get(COOKIE, ""))
    if not creds and (request.headers.get("x-sv-session") != key or (not request.headers.get("origin") and request.headers.get("sec-fetch-site") != "same-origin")):
        raise HTTPException(401, "Not authenticated")
    request.state.session_key = key
    owner = identity(key)
    if owner is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user_id, tag = owner
    user = db.query(User).filter(User.id == user_id).first()
    if user is None or account_tag(user.password_hash) != tag:
        raise HTTPException(status_code=401, detail="Account no longer exists")
    if request.method in {"PATCH", "POST", "PUT"} and request.url.path != "/api/v1/auth/logout":
        check_write_budget(tag)
    return user
