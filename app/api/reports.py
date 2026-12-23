"""Role-aware summary, audit and export endpoints."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.api.accounts import admin, principal
from app.database import session
from app.database.repositories import page
from app.models import Audit, User
from app.services import reports as svc
from app.services.accounts import now
from app.utils.errors import require

router = APIRouter()


def report(kind):
    def read(
        start: date | None = None,
        end: date | None = None,
        output: Literal["json", "csv"] = Query("json", alias="format"),
        actor=Depends(principal),
        db=Depends(session),
        clock=Depends(now),
    ):
        stmt = svc.cohort(actor, kind, start, end)
        if output == "csv":
            return StreamingResponse(
                svc.stream(db, stmt, kind, clock),
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{kind}.csv"'},
            )
        return svc.aggregate(db, stmt, kind, clock)

    router.add_api_route("/reports/" + kind, read, methods=["GET"], name=kind + " report")


for category in ("tickets", "assets", "sla"):
    report(category)


@router.get("/activity-logs")
def activity(
    records: bool = False,
    q: str = "",
    number: int = 1,
    size: int = 25,
    actor=Depends(admin),
    db=Depends(session),
):
    stmt = select(Audit).order_by(Audit.id.desc())
    if records:
        stmt = stmt.where(
            Audit.entity_type.in_(("ticket", "asset", "asset_request", "employee", "user"))
        )
    if q:
        stmt = stmt.where(
            (Audit.entity + " " + Audit.action + " " + Audit.entity_type).icontains(
                q, autoescape=True
            )
            | Audit.actor_id.in_(
                select(User.id).where(User.name.icontains(q, autoescape=True))
            )
        )

    def show(entry):
        return dict(
            id=entry.id,
            actor=db.get(User, entry.actor_id).name if entry.actor_id else "Registration",
            action=entry.action,
            entity=entry.entity,
            entity_type=entry.entity_type,
            entity_id=entry.entity_id,
            previous_value=entry.previous_value,
            new_value=entry.new_value,
            reason=entry.reason,
            time=entry.created_at,
            request=entry.request_id,
        )

    return page(db, stmt, show, number, size)


@router.get("/integrations/network-status")
def network_status(actor=Depends(principal)):
    require(actor.role in ("ADMIN", "IT_SUPPORT"))
    return svc.network_status()
