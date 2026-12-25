"""Scoped ticket reads, SLA summaries and detail projections."""

from app.models import Device, History, Ticket, TicketAttachment, TicketComment, User
from app.services import assets
from app.services.rules import sla
from app.utils.errors import require
from sqlalchemy import select, text


deadline = Ticket.created_at + Ticket.hours * text("interval '1 hour'")


ACTIVE_STATUSES = ("OPEN", "ASSIGNED", "IN_PROGRESS", "WAITING_FOR_USER", "REOPENED")


def _user_map(db):
    return db.info.setdefault("user_map", {})


def _users(db, identifiers):
    users = _user_map(db)
    missing = {i for i in identifiers if i is not None and i not in users}
    if missing:
        for user in db.scalars(select(User).where(User.id.in_(missing))):
            users[user.id] = user
    return users


def _name(users, user_id):
    user = users.get(user_id) if user_id is not None else None
    return user.name if user else None


def _role(users, user_id):
    user = users.get(user_id) if user_id is not None else None
    return user.role if user else None


def sla_summary(db, actor, clock):
    active = db.scalars(
        scope(actor).where(Ticket.status.in_(ACTIVE_STATUSES))
    ).all()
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


def scope(actor):
    stmt = select(Ticket)
    if actor.role == "EMPLOYEE":
        return stmt.where(Ticket.created_by == actor.id)
    if actor.role == "IT_SUPPORT":
        return stmt.where((Ticket.assigned_to == actor.id) | (Ticket.created_by == actor.id) | Ticket.id.in_(select(History.ticket_id).where(History.actor_id == actor.id, History.event == "Created")))
    return stmt


def find(db, actor, identifier, lock=False):
    stmt = scope(actor).where(Ticket.id == identifier)
    item = db.scalar(stmt.with_for_update() if lock else stmt)
    require(item, "Ticket not found", 404)
    return item


def _format_comments(db, ticket_id, actor):
    stmt = select(TicketComment).where(TicketComment.ticket_id == ticket_id)
    if actor and actor.role == "EMPLOYEE":
        stmt = stmt.where(TicketComment.comment_type == "PUBLIC_COMMENT")
    rows = db.scalars(stmt.order_by(TicketComment.id)).all()
    users = _users(db, [c.author_id for c in rows])
    return [
        {
            "id": c.id,
            "comment_type": c.comment_type,
            "author": _name(users, c.author_id),
            "author_role": _role(users, c.author_id),
            "body": c.body,
            "created_at": c.created_at,
        }
        for c in rows
    ]


def _format_attachments(db, ticket_id, actor):
    stmt = select(TicketAttachment).where(TicketAttachment.ticket_id == ticket_id)
    if actor and actor.role == "EMPLOYEE":
        stmt = stmt.where(TicketAttachment.visibility == "PUBLIC")
    rows = db.scalars(stmt.order_by(TicketAttachment.id)).all()
    users = _users(db, [a.uploaded_by for a in rows])
    return [
        {
            "id": a.id,
            "filename": a.original_name,
            "content_type": a.content_type,
            "size_bytes": a.size_bytes,
            "visibility": a.visibility,
            "uploaded_by": _name(users, a.uploaded_by),
            "created_at": a.created_at,
        }
        for a in rows
    ]


def _format_history(db, ticket_id):
    rows = db.scalars(
        select(History).where(History.ticket_id == ticket_id).order_by(History.id)
    ).all()
    users = _users(db, [h.actor_id for h in rows])
    return [
        {
            "id": h.id,
            "event": h.event,
            "actor": _name(users, h.actor_id),
            "actor_role": _role(users, h.actor_id),
            "message": h.message,
            "previous_value": h.previous_value,
            "new_value": h.new_value,
            "reason": h.reason,
            "time": h.created_at,
        }
        for h in rows
    ]


def present(db, t, clock, detail=False, actor=None):
    data = {
        k: getattr(t, k)
        for k in (
            "id",
            "code",
            "title",
            "status",
            "priority",
            "impact",
            "urgency",
            "rule",
            "explanation",
            "category",
            "created_at",
            "created_by",
            "assigned_to",
            "assigned_by",
            "assigned_at",
            "asset_id",
            "version",
            "waiting_since",
            "user_responded_at",
            "resolution",
            "resolution_summary",
            "problem_identified",
            "work_performed",
            "solution_applied",
            "resolution_notes",
            "resolved_at",
            "closed_at",
            "cancelled_at",
            "cancel_reason",
            "reopen_reason",
            "force_close_reason",
            "previous_priority",
            "previous_hours",
            "previous_sla_deadline",
        )
    }
    users = _users(db, [t.created_by, t.assigned_to, t.assigned_by])
    data.update(
        sla(t, clock),
        requester=_name(users, t.created_by),
        agent=_name(users, t.assigned_to),
        assigned_by_name=_name(users, t.assigned_by),
    )
    if detail:
        data["description"] = t.description
        data["history"] = _format_history(db, t.id)
        data["comments"] = _format_comments(db, t.id, actor)
        data["attachments"] = _format_attachments(db, t.id, actor)
        a = None
        if t.asset_id and actor is not None:
            a = db.scalar(assets.visible(db, actor).where(Device.id == t.asset_id))
        if a is not None:
            data["device"] = dict(
                id=a.id,
                tag=a.tag,
                kind=a.kind,
                brand=a.brand,
                model=a.model,
                serial=a.serial,
                status=a.status,
                condition=a.condition,
                warranty_start=a.warranty_start,
                warranty_end=a.warranty_end,
                checks=assets.kinds[a.kind](assets.Specs(a.brand, a.model)).checklist(),
            )
    return data
