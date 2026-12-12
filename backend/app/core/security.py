"""JWT auth + bcrypt password hashing."""
import hmac
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from .config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def account_tag(password_hash: str) -> str:
    # Salted hash changes on recreation even if SQLite reuses the numeric id.
    return hmac.digest(settings.JWT_SECRET.encode(), b"account-v1:" + password_hash.encode(), "sha256").hex()


def create_token(user_id: int, password_hash: str) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": exp, "purpose": "access", "account": account_tag(password_hash)}, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def parse_token(token: str) -> tuple[int, str] | None:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        if payload.get("purpose") != "access":
            return None
        return int(payload["sub"]), payload["account"]
    except (JWTError, KeyError, ValueError):
        return None
