"""Issue and consume short-lived recovery links for active accounts."""
from datetime import timedelta
from email.message import EmailMessage
from pathlib import Path
import secrets
import smtplib
import ssl
from uuid import uuid4

from sqlalchemy import func, select

from app.config import settings
from app.models import PasswordResetToken, User
from app.services.accounts import digest, hasher, now, revoke
from app.utils.errors import require
from app.utils.logs import logger


def deliver(email: str, token: str) -> None:
    cfg = settings()
    link = f"{cfg.ORIGIN}/reset-password#token={token}"
    message = EmailMessage()
    message["To"] = email
    message["Subject"] = "Reset your AssetDesk password"
    message.set_content(f"Use this link within 15 minutes to reset your password.\n\n{link}")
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


def send_recovery(email: str, token: str) -> None:
    try:
        deliver(email, token)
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
    token = secrets.token_urlsafe(32)
    db.add(PasswordResetToken(user_id=user.id, token_hash=digest(token),
                              created_at=clock, expires_at=clock + timedelta(minutes=15)))
    db.commit()
    return token


def reset(db, body) -> None:
    password = body.password.get_secret_value()
    require(password == body.confirm_password.get_secret_value(), "Passwords must match", 422)
    token_hash = digest(body.token.get_secret_value())
    owner = select(PasswordResetToken.user_id).where(PasswordResetToken.token_hash == token_hash)
    user = db.scalar(select(User).where(User.id == owner.scalar_subquery(), User.active).with_for_update())
    clock = now()
    record = db.scalar(select(PasswordResetToken).where(
        PasswordResetToken.token_hash == token_hash, PasswordResetToken.used_at.is_(None),
        PasswordResetToken.expires_at > clock,
    )) if user else None
    require(record is not None, "This reset link is invalid or expired", 400)
    user.password_hash = hasher.hash(password)
    user.updated_at = clock
    user.version += 1
    user.must_change_password = False
    revoke(db, user)
    db.commit()
