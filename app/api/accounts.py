"""Cookie, CSRF, users, employees and authorized settings boundary."""

import hmac

from app.services import recovery
from fastapi import BackgroundTasks, APIRouter, Depends, Request, Response
from sqlalchemy import select

from app import schemas as s
from app.config import settings
from app.database import session
from app.database.repositories import fetch, page
from app.models import AppSetting, EmployeeProfile, User
from app.services import accounts as service
from app.services.core import write
from app.services.rules import target
from app.utils.decorators import admin_required, log_activity, set_audit
from app.utils.errors import require

router = APIRouter()


def principal(request: Request, db=Depends(session)):
    token = request.cookies.get("desk", "")
    row = service.lookup(db, token)
    require(row, "Session expired. Please sign in.", 401)
    if request.method not in ("GET", "HEAD"):
        require(
            hmac.compare_digest(request.headers.get("x-csrf-token", ""), service.csrf(token)),
            "Refresh the page and try again",
        )
    request.state.login = row[1]
    return row[0]


def admin(actor=Depends(principal)):
    require(actor.role == "ADMIN")
    return actor


def directory_record_admin(actor=Depends(principal)):
    require(actor.role == "ADMIN", "Record not found", 404)
    return actor


@router.post("/auth/register", status_code=403)
def register():
    require(False, "Account creation is managed by your administrator", 403)


@router.post("/auth/forgot-password", status_code=202)
def forgot_password(body: s.ForgotPassword, tasks: BackgroundTasks, db=Depends(session)):
    code = recovery.issue(db, body.email)
    if code:
        tasks.add_task(recovery.send_recovery, body.email, "Your AssetDesk recovery code",
                       f"Your verification code is {code}. It expires in 15 minutes.")
    return {"message": "If your account is eligible, a verification code will be sent."}


@router.post("/auth/verify-recovery-code")
def verify_recovery_code(body: s.VerifyRecoveryCode, db=Depends(session)):
    return {"token": recovery.verify(db, body.email, body.code)}


@router.post("/auth/reset-password", status_code=204)
def reset_password_from_code(body: s.ResetPassword, tasks: BackgroundTasks, db=Depends(session)):
    email = recovery.reset(db, body)
    tasks.add_task(recovery.send_recovery, email, "Your AssetDesk password was changed",
                   "Your password has been changed and existing sessions were signed out. "
                   "Contact your administrator if you did not make this change.")


@router.post("/auth/login")
def login(body: s.Credentials, request: Request, response: Response, db=Depends(session)):
    token, user = service.authenticate(db, body, request.client.host)
    response.set_cookie(
        "desk",
        token,
        httponly=True,
        secure=settings().secure,
        samesite="lax",
        max_age=settings().SESSION_MINUTES * 60,
    )
    return dict(**service.public(user, service.get_profile(db, user.id)), csrf=service.csrf(token))


@router.get("/auth/me")
def me(request: Request, actor=Depends(principal), db=Depends(session)):
    return dict(
        **service.public(actor, service.get_profile(db, actor.id)),
        csrf=service.csrf(request.cookies["desk"]),
    )


@router.patch("/auth/me", response_model=s.Identity)
def profile(body: s.Profile, db=Depends(session), actor=Depends(principal)):
    return write(db, actor, service.edit_profile, body)


@router.post("/auth/password", status_code=204)
def password(body: s.NewPassword, db=Depends(session), actor=Depends(principal)):
    write(db, actor, service.change_password, body)


@router.post("/auth/logout", status_code=204)
def logout(
    request: Request, response: Response, db=Depends(session), actor=Depends(principal)
):
    write(db, actor, service.sign_out, request.state.login)
    response.delete_cookie("desk")


@router.get("/users")
def users(
    q: str = "",
    role: str = "",
    active: bool | None = None,
    number: int = 1,
    size: int = 25,
    db=Depends(session),
    actor=Depends(admin),
):
    stmt = select(User).order_by(User.name, User.id)
    if q:
        stmt = stmt.where(
            (User.name + " " + User.email + " " + User.code).icontains(q, autoescape=True)
        )
    if role:
        stmt = stmt.where(User.role == role)
    if active is not None:
        stmt = stmt.where(User.active == active)
    return page(
        db,
        stmt,
        lambda u: service.public(u, service.get_profile(db, u.id)),
        number,
        size,
    )


@router.post("/users", status_code=201, response_model=s.Identity)
def create(body: s.CreateUser, db=Depends(session), actor=Depends(admin)):
    return write(db, actor, service.create_user, body)


@router.get("/users/{user_id}", response_model=s.Identity)
def detail(user_id: int, db=Depends(session), actor=Depends(directory_record_admin)):
    u = fetch(db, User, user_id)
    return service.public(u, service.get_profile(db, u.id))


@router.put("/users/{user_id}", response_model=s.Identity)
def update(user_id: int, body: s.EditUser, db=Depends(session), actor=Depends(directory_record_admin)):
    return write(db, actor, service.manage, user_id, body, body.version)


@router.delete("/users/{user_id}", status_code=204)
def deactivate(user_id: int, version: int, db=Depends(session), actor=Depends(directory_record_admin)):
    write(db, actor, service.manage, user_id, None, version)


@router.post("/users/{user_id}/reset-password")
def reset_password(
    user_id: int, body: s.AdminResetPassword, db=Depends(session), actor=Depends(directory_record_admin)
):
    return write(db, actor, service.reset_password, user_id, body)


@router.get("/employees")
def employees(
    q: str = "",
    department: str = "",
    active: bool | None = None,
    number: int = 1,
    size: int = 25,
    db=Depends(session),
    actor=Depends(admin),
):
    stmt = (
        select(User)
        .outerjoin(EmployeeProfile, EmployeeProfile.user_id == User.id)
        .where(User.role == "EMPLOYEE")
        .order_by(User.name, User.id)
    )
    if q:
        stmt = stmt.where(
            (User.name + " " + User.email + " " + User.code).icontains(q, autoescape=True)
        )
    if department:
        stmt = stmt.where(EmployeeProfile.department.icontains(department, autoescape=True))
    if active is not None:
        stmt = stmt.where(User.active == active)
    return page(
        db,
        stmt,
        lambda u: service.public(u, service.get_profile(db, u.id)),
        number,
        size,
    )


@router.get("/employees/{user_id}", response_model=s.Identity)
def employee_detail(user_id: int, db=Depends(session), actor=Depends(directory_record_admin)):
    u = fetch(db, User, user_id)
    return service.public(u, service.get_profile(db, u.id))


@router.patch("/employees/{user_id}", response_model=s.Identity)
def update_employee(
    user_id: int, body: s.EmployeeUpdate, db=Depends(session), actor=Depends(directory_record_admin)
):
    return write(db, actor, service.edit_employee_profile, user_id, body)


@router.get("/settings")
def read_settings(db=Depends(session), actor=Depends(admin)):
    return {
        "SLA_CRITICAL": target("CRITICAL", db),
        "SLA_HIGH": target("HIGH", db),
        "SLA_MEDIUM": target("MEDIUM", db),
        "SLA_LOW": target("LOW", db),
        "APP_ENV": settings().APP_ENV,
        "SESSION_MINUTES": settings().SESSION_MINUTES,
    }


@admin_required
@log_activity
def _save_settings(db, actor, body: s.SettingsUpdate):
    before = {lvl: target(lvl, db) for lvl in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    stamp = service.now()
    for lvl in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
        key = "SLA_" + lvl
        val = str(getattr(body, key))
        row = db.get(AppSetting, key)
        if row is None:
            db.add(
                AppSetting(
                    key=key,
                    value=val,
                    description=f"Default SLA hours for {lvl} tickets",
                    updated_by=actor.id,
                    updated_at=stamp,
                )
            )
        else:
            row.value = val
            row.updated_by = actor.id
            row.updated_at = stamp
    db.flush()
    after = {lvl: getattr(body, "SLA_" + lvl) for lvl in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    set_audit(
        db,
        action="settings_updated",
        entity_type="settings",
        entity="SLA_POLICY",
        previous_value=before,
        new_value=after,
    )
    return {"id": 0, "version": 1, **{f"SLA_{k}": v for k, v in after.items()}}


@router.patch("/settings")
def update_settings(body: s.SettingsUpdate, db=Depends(session), actor=Depends(admin)):
    return write(db, actor, _save_settings, body)
