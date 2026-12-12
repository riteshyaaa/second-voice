"""Request auth dependency + per-user scoping helper."""
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..models import User
from .database import get_db
from .security import account_tag, parse_token

_bearer = HTTPBearer(auto_error=False)


def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None or not creds.credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    identity = parse_token(creds.credentials)
    if identity is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user_id, tag = identity
    user = db.query(User).filter(User.id == user_id).first()
    if user is None or account_tag(user.password_hash) != tag:
        raise HTTPException(status_code=401, detail="Account no longer exists")
    return user
