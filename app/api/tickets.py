"""Scoped ticket API."""

from typing import Literal

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy import case, select

from app.api.accounts import principal
from app.database import session
from app.database.repositories import page
from app.models import Ticket, User
from app.services import tickets as svc
from app.services.accounts import now
from app.services.core import write
from app.services.notifications import notify_sla_breaches
from app.services.rules import sla
from app.utils.errors import require

router = APIRouter()
deadline = svc.deadline


def filtered(actor, clock, status="", priority="", q="", overdue=False):
    stmt = svc.scope(actor)
    if status:
        stmt = stmt.where(Ticket.status == status)
    if priority:
        stmt = stmt.where(Ticket.priority == priority)
    if overdue:
        stmt = stmt.where(
            Ticket.status.in_(svc.ACTIVE_STATUSES),
            deadline < clock,
        )
    if q:
        stmt = stmt.where(
            (Ticket.code + " " + Ticket.title).icontains(q, autoescape=True)
            | Ticket.created_by.in_(
                select(User.id).where(User.name.icontains(q, autoescape=True))
            )
        )
    return stmt


@router.get("/tickets/sla-summary")
def sla_summary(actor=Depends(principal), db=Depends(session), clock=Depends(now)):
    require(actor.role in ("ADMIN", "IT_SUPPORT"))
    active = db.scalars(
        svc.scope(actor).where(Ticket.status.in_(svc.ACTIVE_STATUSES))
    ).all()
    if notify_sla_breaches(db, active, clock):
        db.commit()
    breached = 0
    warning = 0
    within_target = 0
    for item in active:
        m = sla(item, clock)
        if m["breached"]:
            breached += 1
        elif m["warning"]:
            warning += 1
        else:
            within_target += 1
    return {
        "active": len(active),
        "breached": breached,
        "warning": warning,
        "within_target": within_target,
    }


@router.get("/tickets")
def listing(
    recent: bool = False,
    active: bool = False,
    asset_id: int | None = None,
    queue: Literal["all", "assigned", "unassigned","mine"] = "all",
    q: str = "",
    status: str = "",
    priority: str = "",
    overdue: bool = False,
    number: int = 1,
    size: int = 25,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    stmt = filtered(actor, clock, status, priority, q, overdue)
    if asset_id is not None:
        stmt = stmt.where(Ticket.asset_id == asset_id)
    if active:
        stmt = stmt.where(Ticket.status.in_(svc.ACTIVE_STATUSES))
    if queue == "mine":
        stmt = stmt.where(Ticket.created_by == actor.id)
    if queue == "assigned":
        stmt = stmt.where(
            Ticket.assigned_to == actor.id
            if actor.role == "IT_SUPPORT"
            else Ticket.assigned_to.is_not(None)
        )
    elif queue == "unassigned":
        require(actor.role == "ADMIN", "Only administrators can view unassigned tickets", 403)
        stmt = stmt.where(Ticket.assigned_to.is_(None), Ticket.status == "OPEN")
    rank = case({"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}, value=Ticket.priority, else_=3)
    return page(
        db,
        stmt.order_by(
            Ticket.created_at.desc()
            if recent
            else Ticket.status.in_(("RESOLVED", "CLOSED", "CANCELLED")),
            rank,
            deadline,
            Ticket.id,
        ),
        lambda t: svc.present(db, t, clock, actor=actor),
        number,
        size,
    )


@router.post("/tickets/preview")
def preview(body: svc.Issue, actor=Depends(principal)):
    require(not body.requester_code or actor.role in ("ADMIN","IT_SUPPORT"))
    return svc.classify(body.title, body.description)


@router.post("/tickets", status_code=201)
def create(body: svc.Issue, actor=Depends(principal), db=Depends(session), clock=Depends(now)):
    return write(db, actor, svc.create_ticket, body, clock)


@router.get("/tickets/{ticket_id}")
def detail(ticket_id: int, actor=Depends(principal), db=Depends(session), clock=Depends(now)):
    item = svc.find(db, actor, ticket_id)
    if notify_sla_breaches(db, [item], clock):
        db.commit()
    return svc.present(db, item, clock, True, actor=actor)


@router.put("/tickets/{ticket_id}")
def update(
    ticket_id: int,
    body: svc.Priority | svc.Start,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    if isinstance(body, svc.Priority):
        return write(db, actor, svc.update_priority, ticket_id, body, clock)
    return write(db, actor, svc.start_ticket, ticket_id, body, clock)


@router.post("/tickets/{ticket_id}/assign")
def assign(
    ticket_id: int,
    body: svc.Routing,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    return write(db, actor, svc.assign_ticket, ticket_id, body, clock)


@router.post("/tickets/{ticket_id}/transition")
def transition(
    ticket_id: int,
    body: svc.Transition,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    return write(db, actor, svc.dispatch_transition, ticket_id, body, clock)


@router.post("/tickets/{ticket_id}/resolve")
def resolve(
    ticket_id: int,
    body: svc.Resolve,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    return write(db, actor, svc.resolve_ticket, ticket_id, body, clock)


@router.post("/tickets/{ticket_id}/confirm-close")
def confirm_close(
    ticket_id: int,
    body: svc.Change,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    return write(db, actor, svc.confirm_close, ticket_id, body, clock)


@router.post("/tickets/{ticket_id}/admin-close")
def admin_close(
    ticket_id: int,
    body: svc.ReasonAction,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    return write(db, actor, svc.admin_close, ticket_id, body, clock)


@router.post("/tickets/{ticket_id}/close")
def close(
    ticket_id: int,
    body: svc.CloseAction,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    if actor.role == "ADMIN":
        require(body.reason, "Administrator force-close requires a documented reason", 422)
        return write(
            db,
            actor,
            svc.admin_close,
            ticket_id,
            svc.ReasonAction(version=body.version, reason=body.reason),
            clock,
        )
    return write(db, actor, svc.confirm_close, ticket_id, body, clock)


@router.post("/tickets/{ticket_id}/reopen")
def reopen(
    ticket_id: int,
    body: svc.ReasonAction,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    return write(db, actor, svc.reopen_ticket, ticket_id, body, clock)


@router.post("/tickets/{ticket_id}/cancel")
def cancel(
    ticket_id: int,
    body: svc.ReasonAction,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    return write(db, actor, svc.cancel_ticket, ticket_id, body, clock)


@router.post("/tickets/{ticket_id}/escalate")
def escalate(
    ticket_id: int,
    body: svc.EscalateAction,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    return write(db, actor, svc.escalate_ticket, ticket_id, body, clock)


@router.get("/tickets/{ticket_id}/comments")
def list_comments(ticket_id: int, actor=Depends(principal), db=Depends(session)):
    item = svc.find(db, actor, ticket_id)
    return {"items": svc._format_comments(db, item.id, actor)}  # pylint: disable=protected-access


@router.post("/tickets/{ticket_id}/comments")
def comments(
    ticket_id: int,
    body: svc.Note,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    return write(db, actor, svc.add_comment, ticket_id, body, clock, "PUBLIC_COMMENT")


@router.post("/tickets/{ticket_id}/work-notes")
def work_notes(
    ticket_id: int,
    body: svc.Note,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    return write(db, actor, svc.add_comment, ticket_id, body, clock, "INTERNAL_NOTE")


@router.get("/tickets/{ticket_id}/history")
def ticket_history(ticket_id: int, actor=Depends(principal), db=Depends(session)):
    item = svc.find(db, actor, ticket_id)
    return {"items": svc._format_history(db, item.id)}  # pylint: disable=protected-access


@router.post("/tickets/{ticket_id}/attachments", status_code=201)
def upload_attachment(
    ticket_id: int,
    body: svc.AttachmentUpload,
    actor=Depends(principal),
    db=Depends(session),
    clock=Depends(now),
):
    return write(db, actor, svc.add_attachment, ticket_id, body, clock)


@router.get("/tickets/{ticket_id}/attachments/{attachment_id}")
def download_attachment(
    ticket_id: int,
    attachment_id: int,
    actor=Depends(principal),
    db=Depends(session),
):
    record, path = svc.get_attachment(db, actor, ticket_id, attachment_id)
    return FileResponse(
        path,
        media_type=record.content_type,
        filename=record.original_name,
        headers={"Content-Disposition": f'attachment; filename="{record.original_name}"'},
    )
