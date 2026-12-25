"""Issue and consume short-lived recovery links for active accounts."""
from datetime import timedelta
from email.message import EmailMessage
from pathlib import Path
import hmac
import secrets
import smtplib
import ssl
from uuid import uuid4

from sqlalchemy import func, select, update
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.models import PasswordResetToken, User
from app.services.accounts import digest, hasher, now, revoke
from app.utils.errors import require
from app.utils.logs import logger


def deliver(email: str, subject: str, content: str) -> None:
    cfg = settings()
    message = EmailMessage()
    message["To"] = email
    message["Subject"] = subject
    message.set_content(content)
    if cfg.APP_ENV in ("dev", "qa") and not cfg.SMTP_HOST:
        folder = Path(".local") / f"{cfg.APP_ENV}-mail"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{uuid4().hex}.eml").write_bytes(message.as_bytes())
        return
    if not cfg.SMTP_HOST or not cfg.SMTP_FROM:
        logger.error("password_recovery_mail_unconfigured")
        return
    message["From"] = cfg.SMTP_FROM
    with smtplib.SMTP_SSL(cfg.SMTP_HOST, cfg.SMTP_PORT, timeout=10,
                          context=ssl.create_default_context()) as smtp:
        if cfg.SMTP_USER:
            smtp.login(cfg.SMTP_USER, cfg.SMTP_PASSWORD.get_secret_value())
        smtp.send_message(message)


def send_recovery(email: str, subject: str, content: str) -> None:
    try:
        deliver(email, subject, content)
    except (OSError, smtplib.SMTPException):
        logger.error("password_recovery_delivery_failed")


def issue(db, email: str):
    user = db.scalar(select(User).where(User.email == email.lower(), User.active).with_for_update())
    if not user:
        return None
    clock = now()
    count = db.scalar(select(func.count(PasswordResetToken.id)).where(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.created_at > clock - timedelta(hours=1),
    ))
    if count >= 3:
        return None
    db.execute(update(PasswordResetToken).where(
        PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None)
    ).values(used_at=clock))
    salt = secrets.token_hex(32)
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.add(PasswordResetToken(user_id=user.id, token_hash=salt, otp_hash=code_digest(salt, code),
                              created_at=clock, expires_at=clock + timedelta(minutes=15)))
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    return code


def code_digest(salt: str, code: str) -> str:
    key = settings().SECRET_KEY.get_secret_value().encode()
    return hmac.digest(key, f"recovery:{salt}:{code}".encode(), "sha256").hex()


def verify(db, email: str, code: str) -> str:
    user = db.scalar(select(User).where(User.email == email.lower(), User.active).with_for_update())
    clock = now()
    invalid = "This code is invalid or expired. Request a new code if needed."
    record = db.scalar(select(PasswordResetToken).where(
        PasswordResetToken.user_id == user.id, PasswordResetToken.otp_hash.is_not(None),
        PasswordResetToken.used_at.is_(None), PasswordResetToken.expires_at > clock,
    )) if user else None
    require(record is not None, invalid, 400)
    if not hmac.compare_digest(record.otp_hash, code_digest(record.token_hash, code)):
        record.attempts += 1
        if record.attempts >= 5:
            record.used_at = clock
        db.commit()
        require(False, invalid, 400)
    grant = secrets.token_urlsafe(32)
    record.token_hash = digest(grant)
    record.otp_hash = None
    record.verified_at = clock
    record.expires_at = clock + timedelta(minutes=10)
    db.commit()
    return grant


def reset(db, body) -> str:
    password = body.password.get_secret_value()
    require(password == body.confirm_password.get_secret_value(), "Passwords must match", 422)
    token_hash = digest(body.token.get_secret_value())
    owner = select(PasswordResetToken.user_id).where(PasswordResetToken.token_hash == token_hash)
    user = db.scalar(select(User).where(User.id == owner.scalar_subquery(), User.active).with_for_update())
    clock = now()
    record = db.scalar(select(PasswordResetToken).where(
        PasswordResetToken.token_hash == token_hash, PasswordResetToken.verified_at.is_not(None),
        PasswordResetToken.used_at.is_(None),
        PasswordResetToken.expires_at > clock,
    )) if user else None
    require(record is not None, "Password verification expired. Request a new code", 400)
    user.password_hash = hasher.hash(password)
    user.updated_at = clock
    user.version += 1
    user.must_change_password = False
    revoke(db, user)
    db.commit()
    return user.email
