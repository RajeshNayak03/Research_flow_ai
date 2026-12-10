import hashlib
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session as DB

from . import config
from .db import Session, User, get_db, now

COOKIE = "rf_session"
_ph = PasswordHasher()


def hash_password(pw: str) -> str:
    return _ph.hash(pw)


def check_password(user: User, pw: str) -> bool:
    try:
        return _ph.verify(user.password_hash, pw)
    except VerificationError:
        return False


def _h(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()  # only the hash is stored, so a leaked DB can't be replayed


def start_session(db: DB, user: User, resp: Response) -> None:
    token = secrets.token_urlsafe(32)
    db.add(Session(token_hash=_h(token), user_id=user.id, expires_at=now() + timedelta(days=config.SESSION_DAYS)))
    db.commit()
    resp.set_cookie(COOKIE, token, httponly=True, samesite="lax", secure=config.COOKIE_SECURE,
                    max_age=config.SESSION_DAYS * 86400, path="/")


def end_session(db: DB, req: Request, resp: Response) -> None:
    if token := req.cookies.get(COOKIE):
        db.query(Session).filter_by(token_hash=_h(token)).delete()
        db.commit()
    resp.delete_cookie(COOKIE, path="/")


def current_user(req: Request, db: DB = Depends(get_db)) -> User:
    token = req.cookies.get(COOKIE)
    s = db.get(Session, _h(token)) if token else None
    if not s or s.expires_at.replace(tzinfo=now().tzinfo) < now():
        raise HTTPException(401, "Not signed in")
    return db.get(User, s.user_id)
