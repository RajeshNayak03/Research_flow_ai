"""Account security (Phase 2 and 3B): email verification and password reset links, TOTP two-factor sign-in,
an audit log of security-relevant actions, and per-user daily quotas."""
import base64
import hashlib
import hmac
import logging
import secrets
import smtplib
import struct
import time
from datetime import datetime, time as dtime, timedelta, timezone
from email.message import EmailMessage
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func
from sqlalchemy.orm import Session as DB

from . import config
from .auth import _h, check_password, current_user, hash_password
from .db import AuditEvent, Dataset, Document, Message, Project, ResearchRun, Session, Token, User, get_db, now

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


# ---------- email ----------
def send_mail(to: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = config.MAIL_FROM, to, subject
    msg.set_content(body)
    if not config.SMTP_HOST:  # no mail server configured: keep the message where the owner can read it
        with open(config.DATA_DIR / "outbox.log", "a", encoding="utf-8") as f:
            f.write(f"--- {now().isoformat()} to {to}: {subject}\n{body}\n")
        log.warning("SMTP_HOST is not set; mail to %s written to outbox.log", to)
        return
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as s:
        if config.SMTP_USER:
            s.starttls()
            s.login(config.SMTP_USER, config.SMTP_PASSWORD)
        s.send_message(msg)


def _new_token(db: DB, user: User, purpose: str, hours: int) -> str:
    db.query(Token).filter_by(user_id=user.id, purpose=purpose).delete()  # only the newest link works
    token = secrets.token_urlsafe(32)
    db.add(Token(token_hash=_h(token), user_id=user.id, purpose=purpose, expires_at=now() + timedelta(hours=hours)))
    db.commit()
    return token


def _use_token(db: DB, token: str, purpose: str) -> User:
    t = db.get(Token, _h(token))
    expires = t and (t.expires_at if t.expires_at.tzinfo else t.expires_at.replace(tzinfo=timezone.utc))
    # the conditional delete is the claim: of two requests racing with one link, only one deletes a row
    if not t or t.purpose != purpose or expires < now() or not db.query(Token).filter_by(token_hash=t.token_hash).delete():
        raise HTTPException(400, "This link is invalid or has expired. Ask for a new one.")
    return db.get(User, t.user_id)


def send_verification(db: DB, user: User, tasks: BackgroundTasks) -> None:
    link = f"{config.APP_URL}/verify?token={_new_token(db, user, 'verify', 48)}"
    tasks.add_task(send_mail, user.email, "Confirm your ResearchFlow email",
                   f"Open this link to confirm your email address:\n\n{link}\n\nIt works for 48 hours.")


@router.post("/me/verify-email", status_code=202)
def resend_verification(tasks: BackgroundTasks, user: User = Depends(current_user), db: DB = Depends(get_db)):
    if user.email_verified:
        return {"sent": False}
    send_verification(db, user, tasks)
    return {"sent": True}


class TokenIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)


@router.post("/auth/verify")
def verify_email(body: TokenIn, req: Request, db: DB = Depends(get_db)):
    u = _use_token(db, body.token, "verify")
    u.email_verified = True
    audit(db, u.id, "email.verified", req)
    return {"email_verified": True}


class Forgot(BaseModel):
    email: EmailStr


@router.post("/auth/forgot", status_code=202)
def forgot(body: Forgot, req: Request, tasks: BackgroundTasks, db: DB = Depends(get_db)):
    """Always 202, so the answer doesn't reveal which emails have accounts. At most 3 links per hour per account."""
    u = db.query(User).filter_by(email=body.email.lower()).first()
    if u:
        recent = db.query(func.count(AuditEvent.id)).filter(AuditEvent.user_id == u.id, AuditEvent.action == "password.reset_requested",
                                                            AuditEvent.created_at >= now() - timedelta(hours=1)).scalar()
        if recent < 3:
            link = f"{config.APP_URL}/reset?token={_new_token(db, u, 'reset', 1)}"
            tasks.add_task(send_mail, u.email, "Reset your ResearchFlow password",
                           f"Open this link to choose a new password:\n\n{link}\n\nIt works for one hour. "
                           "If you didn't ask for this, ignore this email.")
            audit(db, u.id, "password.reset_requested", req)
    return {"sent": True}


class Reset(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    password: str = Field(min_length=10, max_length=128)


@router.post("/auth/reset")
def reset_password(body: Reset, req: Request, db: DB = Depends(get_db)):
    u = _use_token(db, body.token, "reset")
    u.password_hash = hash_password(body.password)
    u.email_verified = True  # the link proves the address
    db.query(Session).filter_by(user_id=u.id).delete()  # sign out everywhere
    audit(db, u.id, "password.reset", req)
    return {"reset": True}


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
