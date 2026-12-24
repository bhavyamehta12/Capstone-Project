"""Passwords, revocable sessions, employee profiles and administrative safeguards."""

import hashlib
import hmac
import secrets
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from threading import Lock

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import select, text, update

from app.config import settings
from app.database.repositories import current, fetch, person
from app.models import PasswordResetToken, Custody, EmployeeProfile, Login, Ticket, User
from app.services.core import write
from app.utils.decorators import admin_required, log_activity, login_required, set_audit
from app.utils.errors import require
from app.utils.logs import logger

hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe())
attempts = deque(maxlen=5000)
gate = Lock()


def now():
    return datetime.now(timezone.utc)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def csrf(token):
    return hmac.digest(
        settings().SECRET_KEY.get_secret_value().encode(), token.encode(), "sha256"
    ).hex()


def get_profile(db, user_id):
    return db.scalar(select(EmployeeProfile).where(EmployeeProfile.user_id == user_id))


def public(user, profile=None):
    data = {
        k: getattr(user, k)
        for k in (
            "id",
            "code",
            "email",
            "role",
            "name",
            "active",
            "must_change_password",
            "version",
        )
    }
    if profile is not None:
        data.update(
            department=profile.department,
            job_title=profile.job_title,
            phone=profile.phone,
            location=profile.location,
            joined_date=profile.joined_date,
        )
    return data


def lookup(db, token, lock=False):
    stmt = (
        select(User, Login)
        .join(Login, Login.user_id == User.id)
        .where(
            Login.digest == digest(token),
            Login.revoked.is_(False),
            Login.expires > now(),
            User.active.is_(True),
        )
    )
    if lock:
        stmt = stmt.with_for_update(read=True, of=User)
    return db.execute(stmt).first()


def revoke(db, user):
    db.execute(update(PasswordResetToken).where(PasswordResetToken.user_id == user.id,
               PasswordResetToken.used_at.is_(None)).values(used_at=now()))
    db.execute(update(Login).where(Login.user_id == user.id).values(revoked=True))


def matches(encoded, secret):
    try:
        return hasher.verify(encoded, secret)
    except VerifyMismatchError:
        return False


def _ensure_profile(db, user, *, department="General", job_title="Staff", phone=None, location=None, joined_date=None):
    profile = get_profile(db, user.id)
    if profile is None:
        profile = EmployeeProfile(
            user_id=user.id,
            employee_code=user.code,
            department=department,
            job_title=job_title,
            phone=phone,
            location=location,
            joined_date=joined_date,
        )
        db.add(profile)
        db.flush()
    return profile


@admin_required
@log_activity
def create_user(db, actor, body):
    require(not person(db, body.email), "Account already exists", 409)
    role = body.role
    prefix = {"ADMIN": "ADM", "IT_SUPPORT": "IT", "EMPLOYEE": "EMP"}[role]
    number = db.scalar(text("SELECT nextval('employee_numbers')"))
    stamp = now()
    user = User(
        name=body.name,
        email=body.email.lower(),
        role=role,
        code=f"{prefix}-{number}",
        password_hash=hasher.hash(body.password.get_secret_value()),
        created_at=stamp,
        updated_at=stamp,
    )
    db.add(user)
    db.flush()
    dept = getattr(body, "department", None) or (
        "IT Operations"
        if role == "ADMIN"
        else "IT Support"
        if role == "IT_SUPPORT"
        else "General"
    )
    title = getattr(body, "job_title", None) or (
        "Administrator"
        if role == "ADMIN"
        else "Support Engineer"
        if role == "IT_SUPPORT"
        else "Employee"
    )
    profile = _ensure_profile(
        db,
        user,
        department=dept,
        job_title=title,
        phone=getattr(body, "phone", None),
        location=getattr(body, "location", None),
        joined_date=getattr(body, "joined_date", None),
    )
    set_audit(
        db,
        action="user_created",
        entity_type="user",
        entity_id=user.id,
        entity=user.code,
        new_value={"role": user.role, "active": True, "department": profile.department},
    )
    return public(user, profile)



def authenticate(db, body, source):
    email = body.email.lower()
    logger.info("authentication_attempt")
    with gate:
        start = time.monotonic()
        while attempts and attempts[0][0] < start - 60:
            attempts.popleft()
        require(
            sum(e == email for _, e, _ in attempts) < 10
            and sum(ip == source for _, _, ip in attempts) < 100,
            "Too many attempts. Try again in one minute.",
            429,
        )
        marker = (start, email, source)
        attempts.append(marker)
    user = db.scalar(select(User).where(User.email == email).with_for_update(read=True))
    valid = matches(user.password_hash if user else dummy, body.password.get_secret_value())
    require(valid and user and user.active, "Email or password is incorrect", 401)
    with gate:
        if marker in attempts:
            attempts.remove(marker)
    token = secrets.token_urlsafe(36)
    write(db, user, sign_in, token)
    return token, user


@log_activity
def sign_in(db, actor, token):
    db.add(
        Login(
            user_id=actor.id,
            digest=digest(token),
            expires=now() + timedelta(minutes=settings().SESSION_MINUTES),
        )
    )
    set_audit(db, action="user_login", entity_type="user", entity_id=actor.id, entity=actor.code)
    return public(actor, get_profile(db, actor.id))


@login_required
@log_activity
def sign_out(db, actor, login):
    login.revoked = True
    set_audit(db, action="user_logout", entity_type="user", entity_id=actor.id, entity=actor.code)
    return public(actor, get_profile(db, actor.id))


@login_required
@log_activity
def edit_profile(db, actor, body):
    current(actor, body.version)
    profile = _ensure_profile(db, actor)
    before = {"name": actor.name, "phone": profile.phone, "location": profile.location}
    actor.name = body.name
    actor.updated_at = now()
    if "phone" in body.model_fields_set:
        profile.phone = body.phone
    if "location" in body.model_fields_set:
        profile.location = body.location
    profile.updated_at = now()
    after = {"name": actor.name, "phone": profile.phone, "location": profile.location}
    set_audit(
        db,
        action="profile_updated",
        entity_type="user",
        entity_id=actor.id,
        entity=actor.code,
        previous_value=before,
        new_value=after,
    )
    return public(actor, profile)


@admin_required
@log_activity
def edit_employee_profile(db, actor, user_id, body):
    user = fetch(db, User, user_id, lock=True)
    profile = _ensure_profile(db, user)
    before = {
        "department": profile.department,
        "job_title": profile.job_title,
        "phone": profile.phone,
        "location": profile.location,
        "joined_date": profile.joined_date.isoformat() if profile.joined_date else None,
    }
    profile.department = body.department
    profile.job_title = body.job_title
    profile.phone = body.phone
    profile.location = body.location
    profile.joined_date = body.joined_date
    profile.updated_at = now()
    user.updated_at = now()
    after = {
        "department": profile.department,
        "job_title": profile.job_title,
        "phone": profile.phone,
        "location": profile.location,
        "joined_date": profile.joined_date.isoformat() if profile.joined_date else None,
    }
    set_audit(
        db,
        action="employee_profile_updated",
        entity_type="employee",
        entity_id=user.id,
        entity=user.code,
        previous_value=before,
        new_value=after,
    )
    return public(user, profile)


@login_required
@log_activity
def change_password(db, actor, body):
    require(
        matches(actor.password_hash, body.current_password.get_secret_value()),
        "Incorrect current password",
        403,
    )
    actor.password_hash = hasher.hash(body.password.get_secret_value())
    actor.must_change_password = False
    actor.updated_at = now()
    actor.version += 1
    revoke(db, actor)
    set_audit(
        db,
        action="password_changed",
        entity_type="user",
        entity_id=actor.id,
        entity=actor.code,
    )
    return public(actor, get_profile(db, actor.id))


@admin_required
@log_activity
def reset_password(db, actor, identifier, body):
    user = fetch(db, User, identifier, lock=True)
    current(user, body.version)
    temp_secret = (
        body.password.get_secret_value()
        if body.password is not None
        else secrets.token_urlsafe(14)
    )
    user.password_hash = hasher.hash(temp_secret)
    user.must_change_password = True
    user.updated_at = now()
    revoke(db, user)
    set_audit(
        db,
        action="account_password_reset",
        entity_type="user",
        entity_id=user.id,
        entity=user.code,
        new_value={"must_change_password": True, "sessions_revoked": True},
        reason=body.reason,
    )
    result = public(user, get_profile(db, user.id))
    if body.password is None:
        result["temporary_password"] = temp_secret
    return result


@admin_required
@log_activity
def manage(db, actor, identifier, body, version):
    db.execute(text("SELECT pg_advisory_xact_lock(874201)"))
    user = fetch(db, User, identifier, lock=True)
    current(user, version)
    before = {"name": user.name, "role": user.role, "active": user.active}
    role = body.role if body else user.role
    active = body.active if body else False
    if user.role != role or user.active != active:
        if user.active and user.role == "ADMIN":
            require(
                db.scalar(
                    select(User.id).where(
                        User.role == "ADMIN", User.active, User.id != identifier
                    )
                ),
                "Keep at least one active administrator",
                409,
            )
        require(actor.id != identifier, "Use a different admin to change your access", 409)
        require(
            not db.scalar(
                select(Ticket.id).where(
                    Ticket.assigned_to == identifier,
                    Ticket.status.in_(
                        ("ASSIGNED", "IN_PROGRESS", "WAITING_FOR_USER", "REOPENED")
                    ),
                )
            ),
            "Reassign open tickets first",
            409,
        )
        require(
            not db.scalar(
                select(Custody.id).where(
                    Custody.employee_id == identifier, Custody.returned_at.is_(None)
                )
            ),
            "Return assigned equipment first",
            409,
        )
        revoke(db, user)
    user.active = active
    user.role = role
    if body:
        user.name = body.name
    user.updated_at = now()
    after = {"name": user.name, "role": user.role, "active": user.active}
    if before["role"] != after["role"]:
        action = "role_changed"
    elif before["active"] and not after["active"]:
        action = "user_deactivated"
    elif not before["active"] and after["active"]:
        action = "user_activated"
    else:
        action = "user_updated"
    set_audit(
        db,
        action=action,
        entity_type="user",
        entity_id=user.id,
        entity=user.code,
        previous_value=before,
        new_value=after,
    )
    return public(user, get_profile(db, user.id))
