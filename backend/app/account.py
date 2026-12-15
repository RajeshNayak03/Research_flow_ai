"""Account security (Phase 2 and 3B): TOTP two-factor sign-in,
an audit log of security-relevant actions, and per-user daily quotas."""
import base64
import hashlib
import hmac
import logging
import secrets
import struct
import time
from datetime import datetime, time as dtime, timezone
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session as DB

from . import config
from .auth import check_password, current_user
from .db import AuditEvent, Dataset, Document, Message, Project, ResearchRun, User, get_db

log = logging.getLogger("researchflow.account")
router = APIRouter(prefix="/api/v1")


# ---------- audit log ----------
def audit(db: DB, user_id: str, action: str, req: Request | None = None, **detail) -> None:
    """Record one action (commits, together with anything else pending in the session)."""
    db.add(AuditEvent(user_id=user_id, action=action, detail=detail, ip=(req.client.host if req and req.client else "")))
    db.commit()


@router.get("/me/audit")
def my_audit(limit: int = 50, user: User = Depends(current_user), db: DB = Depends(get_db)):
    rows = db.query(AuditEvent).filter_by(user_id=user.id).order_by(AuditEvent.id.desc()).limit(min(limit, 200))
    return {"items": [{"action": e.action, "detail": e.detail, "ip": e.ip, "at": e.created_at} for e in rows]}


# ---------- quotas ----------
def _today() -> datetime:
    return datetime.combine(datetime.now(timezone.utc).date(), dtime.min, tzinfo=timezone.utc)


def check_quota(db: DB, user: User, kind: str, add_bytes: int = 0) -> None:
    """429 with a plain message once today's allowance is used. kind: run | chat | upload (add_bytes: this upload)."""
    since = _today()
    if kind == "run":
        used = db.query(func.count(ResearchRun.id)).filter(ResearchRun.user_id == user.id, ResearchRun.created_at >= since).scalar()
        over, limit, what = used >= config.QUOTA_RUNS_PER_DAY, config.QUOTA_RUNS_PER_DAY, "research runs"
    elif kind == "chat":
        used = db.query(func.count(Message.id)).join(Project, Message.project_id == Project.id).filter(
            Project.user_id == user.id, Message.role == "user", Message.created_at >= since).scalar()
        over, limit, what = used >= config.QUOTA_CHATS_PER_DAY, config.QUOTA_CHATS_PER_DAY, "questions"
    else:
        size = sum(db.query(func.coalesce(func.sum(t.size), 0)).filter(t.user_id == user.id, t.created_at >= since).scalar()
                   for t in (Document, Dataset))
        over, limit, what = (size + add_bytes) / 1e6 > config.QUOTA_UPLOAD_MB_PER_DAY, config.QUOTA_UPLOAD_MB_PER_DAY, "MB of uploads"
    if over:
        raise HTTPException(429, f"Daily limit of {limit} {what} reached. It resets at midnight UTC.")


# ---------- TOTP two-factor sign-in (RFC 6238: SHA-1, 6 digits, 30 s) ----------
def totp(secret: str, at: float | None = None) -> str:
    key = base64.b32decode(secret + "=" * (-len(secret) % 8))
    digest = hmac.new(key, struct.pack(">Q", int((time.time() if at is None else at) // 30)), hashlib.sha1).digest()
    o = digest[-1] & 15
    return f"{(struct.unpack('>I', digest[o:o + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


def check_totp(secret: str | None, code: str | None) -> bool:
    """Accepts the previous, current and next 30 s window, for clock drift."""
    code = (code or "").replace(" ", "")
    return bool(secret and code.isdigit()) and any(hmac.compare_digest(totp(secret, time.time() + d), code) for d in (-30, 0, 30))


@router.post("/me/mfa/setup")
def mfa_setup(user: User = Depends(current_user), db: DB = Depends(get_db)):
    """A new secret for an authenticator app. Nothing changes at sign-in until /me/mfa/enable confirms a code."""
    if user.totp_enabled:
        raise HTTPException(409, "Two-factor sign-in is already on. Turn it off first to set up a new app.")
    user.totp_secret = base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")
    db.commit()
    uri = f"otpauth://totp/ResearchFlow:{quote(user.email)}?secret={user.totp_secret}&issuer=ResearchFlow"
    return {"secret": user.totp_secret, "otpauth_uri": uri}


class MfaCode(BaseModel):
    code: str = Field(min_length=6, max_length=8)


@router.post("/me/mfa/enable")
def mfa_enable(body: MfaCode, req: Request, user: User = Depends(current_user), db: DB = Depends(get_db)):
    u = db.get(User, user.id)
    if not check_totp(u.totp_secret, body.code):
        raise HTTPException(400, "That code doesn't match. Check the time on your phone and try the newest code.")
    u.totp_enabled = True
    audit(db, u.id, "mfa.enabled", req)
    return {"mfa_enabled": True}


class MfaOff(BaseModel):
    password: str = Field(max_length=128)
    code: str = Field(min_length=6, max_length=8)


@router.post("/me/mfa/disable")
def mfa_disable(body: MfaOff, req: Request, user: User = Depends(current_user), db: DB = Depends(get_db)):
    u = db.get(User, user.id)
    if not check_password(u, body.password) or not check_totp(u.totp_secret, body.code):
        raise HTTPException(403, "Wrong password or code")
    u.totp_enabled, u.totp_secret = False, None
    audit(db, u.id, "mfa.disabled", req)
    return {"mfa_enabled": False}
