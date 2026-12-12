from fastapi import Request, Response, APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from .. import models, schemas
from ..core.database import get_db
from ..core.deps import current_user
from ..core.security import COOKIE, marker, revoke, create_token, hash_password, verify_password
from ..core.config import settings

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def issue(user, request: Request, response: Response):
    token = create_token(user.id, user.password_hash)
    if request.headers.get("x-sv-browser") == "1":
        if not request.headers.get("origin") and request.headers.get("sec-fetch-site") != "same-origin":
            revoke(marker(token))
            raise HTTPException(403, "Browser origin required")
        revoke(marker(request.cookies.get(COOKIE, "")))
        response.set_cookie(COOKIE, token, secure=settings.APP_ENV == "production",
                            httponly=True, samesite="strict", max_age=settings.SESSION_MINUTES * 60)
        return {"access_token": marker(token), "token_type": "session"}
    return {"access_token": token}


@router.post("/logout")
def logout(request: Request, response: Response, user: models.User = Depends(current_user)):
    revoke(request.state.session_key)
    response.delete_cookie(COOKIE, secure=settings.APP_ENV == "production", httponly=True, samesite="strict")
    return {"revoked": True}


@router.post("/register", response_model=schemas.TokenOut)
def register(body: schemas.RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.email == body.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = models.User(email=body.email.lower(), password_hash=hash_password(body.password), display_name=body.display_name)
    db.add(user)
    try:
        db.flush()
        db.add(models.UserPreference(user_id=user.id))
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.query(models.User.id).filter(models.User.email == body.email.lower()).first():
            raise HTTPException(409, "Email already registered") from None
        raise HTTPException(503, "Account creation unavailable") from None
    return issue(user, request, response)


@router.post("/login", response_model=schemas.TokenOut)
def login(body: schemas.LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == body.email.lower()).first()
    if not verify_password(body.password, user.password_hash if user else "") or user is None:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return issue(user, request, response)


@router.get("/me")
def me(user: models.User = Depends(current_user)):
    return {"id": user.id, "email": user.email, "display_name": user.display_name}
