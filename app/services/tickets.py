"""Ticket intake, scoped projections, comments, attachments and strict lifecycle transitions."""

import base64
import binascii
import uuid
from pathlib import Path
from typing import Literal

from sqlalchemy import select, text

from app.database.repositories import current, fetch
from app.models import Device, History, Ticket, TicketAttachment, TicketComment, User
from app.schemas import Change, Input, Name, OptionalText, Text
from app.services import assets
from app.services.notifications import notify_admins, notify_sla_breaches, notify_user
from app.services.rules import classify, sla, target
from app.utils.decorators import log_activity, login_required, set_audit
from app.utils.errors import InvalidStatusTransitionError, InvalidTicketError, require

deadline = Ticket.created_at + Ticket.hours * text("interval '1 hour'")
UPLOAD_DIR = Path(".local") / "attachments"
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".log": "text/plain",
    ".csv": "text/csv",
}
ACTIVE_STATUSES = ("OPEN", "ASSIGNED", "IN_PROGRESS", "WAITING_FOR_USER", "REOPENED")


class Issue(Input):
    requester_code: Name | None = None
    title: Name
    description: Text
    impact: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    urgency: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    asset_id: int | None = None


class Priority(Change):
    priority: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    reason: Text


class Start(Change):
    status: Literal["IN_PROGRESS"]


class Transition(Change):
    status: Literal[
        "ASSIGNED",
        "IN_PROGRESS",
        "WAITING_FOR_USER",
        "RESOLVED",
        "REOPENED",
        "CLOSED",
        "CANCELLED",
    ]
    assigned_to: int | None = None
    reason: OptionalText = None
    message: OptionalText = None
    resolution_summary: OptionalText = None
    problem_identified: OptionalText = None
    work_performed: OptionalText = None
    solution_applied: OptionalText = None
    additional_info: OptionalText = None


class Routing(Change):
    assigned_to: int
    reason: OptionalText = None


class Note(Change):
    message: Text


class Resolve(Change):
    resolution_summary: Text
    problem_identified: Text
    work_performed: Text
    solution_applied: Text
    additional_info: OptionalText = None


class ReasonAction(Change):
    reason: Text


class CloseAction(Change):
    reason: OptionalText = None


class EscalateAction(Change):
    request_type: Literal["ESCALATION", "REASSIGNMENT_REQUEST"] = "ESCALATION"
    reason: Text


class AttachmentUpload(Input):
    filename: Name
    content_base64: str
    visibility: Literal["PUBLIC", "INTERNAL"] = "PUBLIC"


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
    users = _user_map(db, {c.author_id for c in rows})
    return [
        dict(
            id=c.id,
            comment_type=c.comment_type,
            author=users[c.author_id][0],
            author_role=users[c.author_id][1],
            body=c.body,
            created_at=c.created_at,
        )
        for c in rows
    ]


def _format_attachments(db, ticket_id, actor):
    stmt = select(TicketAttachment).where(TicketAttachment.ticket_id == ticket_id)
    if actor and actor.role == "EMPLOYEE":
        stmt = stmt.where(TicketAttachment.visibility == "PUBLIC")
    rows = db.scalars(stmt.order_by(TicketAttachment.id)).all()
    users = _user_map(db, {a.uploaded_by for a in rows})
    return [
        dict(
            id=a.id,
            filename=a.original_name,
            content_type=a.content_type,
            size_bytes=a.size_bytes,
            visibility=a.visibility,
            uploaded_by=users[a.uploaded_by][0],
            created_at=a.created_at,
        )
        for a in rows
    ]


def _format_history(db, ticket_id):
    rows = db.scalars(
        select(History).where(History.ticket_id == ticket_id).order_by(History.id)
    ).all()
    users = _user_map(db, {h.actor_id for h in rows})
    return [
        dict(
            id=h.id,
            event=h.event,
            actor=users[h.actor_id][0],
            message=h.message,
            previous_value=h.previous_value,
            new_value=h.new_value,
            reason=h.reason,
            time=h.created_at,
        )
        for h in rows
    ]


def _user_map(db, user_ids):
    """Batch-load users by id, returning {id: (name, role)}."""
    if not user_ids:
        return {}
    rows = db.scalars(select(User).where(User.id.in_(user_ids))).all()
    return {u.id: (u.name, u.role) for u in rows}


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
    data.update(
        sla(t, clock),
    )
    user_ids = {t.created_by}
    if t.assigned_to:
        user_ids.add(t.assigned_to)
    if t.assigned_by:
        user_ids.add(t.assigned_by)
    users = _user_map(db, user_ids)
    data.update(
        requester=users[t.created_by][0],
        agent=users[t.assigned_to][0] if t.assigned_to else None,
        assigned_by_name=users[t.assigned_by][0] if t.assigned_by else None,
    )
    if detail:
        data["description"] = t.description
        data["history"] = _format_history(db, t.id)
        data["comments"] = _format_comments(db, t.id, actor)
        data["attachments"] = _format_attachments(db, t.id, actor)
        if t.asset_id:
            a = db.get(Device, t.asset_id)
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


def history(db, t, actor, clock, event, message, *, previous_value=None, new_value=None, reason=None):
    db.add(
        History(
            ticket_id=t.id,
            actor_id=actor.id,
            created_at=clock,
            event=event,
            message=message,
            previous_value=previous_value,
            new_value=new_value,
            reason=reason,
        )
    )
    db.flush()


def valid(test, msg="That action is unavailable at this stage. Refresh the ticket."):
    if not test:
        raise InvalidStatusTransitionError(msg)


def _compose_resolution(body: Resolve) -> str:
    parts = [
        f"Summary: {body.resolution_summary}",
        f"Problem Identified: {body.problem_identified}",
        f"Work Performed: {body.work_performed}",
        f"Solution Applied: {body.solution_applied}",
    ]
    if body.additional_info:
        parts.append(f"Additional Info: {body.additional_info}")
    return "\n".join(parts)


@login_required
@log_activity
def create_ticket(db, actor, body, clock):
    requester = actor
    if body.requester_code:
        require(actor.role in ("ADMIN","IT_SUPPORT"))
        requester = db.scalar(select(User).where(User.code == body.requester_code.upper(), User.role == "EMPLOYEE", User.active))
        require(requester, "Select an active employee", 422)
    if body.asset_id is not None:
        device = fetch(db, Device, body.asset_id, lock=True)
        row = assets.held(db, device)
        if not row or row.employee_id != requester.id:
            raise InvalidTicketError("Choose one of your current devices")
    number = db.scalar(text("SELECT nextval('incident_numbers')"))
    rule = classify(body.title, body.description)
    hours = target(rule["priority"], db)
    t = Ticket(
        title=body.title,
        description=body.description,
        impact=body.impact,
        urgency=body.urgency,
        asset_id=body.asset_id,
        **rule,
        code=f"INC-{number}",
        created_at=clock,
        created_by=requester.id,
        hours=hours,
        status="OPEN",
    )
    db.add(t)
    db.flush()
    history(
        db,
        t,
        actor,
        clock,
        "Created",
        f"{t.category} · {t.priority} · {t.explanation}",
        new_value={"status": "OPEN", "category": t.category, "priority": t.priority, "hours": hours},
    )
    notify_admins(
        db,
        "ticket.created",
        f"New ticket awaiting assignment: {t.code}",
        f"{actor.name}: {t.title} ({t.priority})",
        "ticket",
        t.id,
    )
    set_audit(
        db,
        action="ticket_created",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        new_value={"status": "OPEN", "priority": t.priority, "category": t.category},
    )
    notify_sla_breaches(db, [t], clock)
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def update_priority(db, actor, identifier, body: Priority, clock):
    require(actor.role == "ADMIN")
    t = find(db, actor, identifier, True)
    current(t, body.version)
    valid(t.status not in ("RESOLVED", "CLOSED", "CANCELLED"))
    old_sla = sla(t, clock)["deadline"]
    old_priority = t.priority
    old_hours = t.hours
    new_hours = target(body.priority, db)
    t.previous_priority = old_priority
    t.previous_hours = old_hours
    t.previous_sla_deadline = old_sla
    t.priority = body.priority
    t.hours = new_hours
    t.sla_breach_notified_at = None
    t.explanation = "Administrator override: " + body.reason
    new_sla = sla(t, clock)["deadline"]
    msg = (
        f"{old_priority} ({old_hours}h) → {body.priority} ({new_hours}h) · "
        f"Previous SLA: {old_sla.isoformat()} · New SLA: {new_sla.isoformat()} · {body.reason}"
    )
    history(
        db,
        t,
        actor,
        clock,
        "Priority changed",
        msg,
        previous_value={"priority": old_priority, "hours": old_hours, "deadline": old_sla.isoformat()},
        new_value={"priority": body.priority, "hours": new_hours, "deadline": new_sla.isoformat()},
        reason=body.reason,
    )
    set_audit(
        db,
        action="ticket_priority_changed",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        previous_value={"priority": old_priority, "hours": old_hours, "deadline": old_sla.isoformat()},
        new_value={"priority": body.priority, "hours": new_hours, "deadline": new_sla.isoformat()},
        reason=body.reason,
    )
    notify_sla_breaches(db, [t], clock)
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def assign_ticket(db, actor, identifier, body: Routing, clock):
    require(actor.role == "ADMIN", "Only administrators can assign or reassign tickets", 403)
    agent = fetch(db, User, body.assigned_to, lock=True)
    require(agent.active and agent.role == "IT_SUPPORT", "Select active IT Support staff", 422)
    t = find(db, actor, identifier, True)
    current(t, body.version)
    valid(
        t.status in ("OPEN", "ASSIGNED", "IN_PROGRESS", "WAITING_FOR_USER", "REOPENED")
        and agent.id != t.assigned_to
    )
    former_id = t.assigned_to
    if former_id:
        require(body.reason, "Give a reason for reassignment", 422)
        db.info["former"] = former_id
    before = {"status": t.status, "assigned_to": former_id}
    t.assigned_to = agent.id
    t.assigned_by = actor.id
    t.assigned_at = clock
    t.status = "ASSIGNED"
    t.waiting_since = None
    event = "Reassigned" if former_id else "Assigned"
    msg = agent.name + (" · " + body.reason if body.reason else "")
    history(
        db,
        t,
        actor,
        clock,
        event,
        msg,
        previous_value=before,
        new_value={"status": "ASSIGNED", "assigned_to": agent.id},
        reason=body.reason,
    )
    notify_user(
        db,
        agent.id,
        "ticket.assigned",
        f"Ticket assigned: {t.code}",
        f"You have been assigned {t.code}: {t.title}.",
        "ticket",
        t.id,
    )
    if former_id:
        notify_user(
            db,
            former_id,
            "ticket.reassigned",
            f"Ticket reassigned: {t.code}",
            f"{t.code} was reassigned to {agent.name}. Reason: {body.reason}",
            "ticket",
            t.id,
        )
    set_audit(
        db,
        action="ticket_reassigned" if former_id else "ticket_assigned",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        previous_value=before,
        new_value={"status": "ASSIGNED", "assigned_to": agent.id},
        reason=body.reason,
    )
    notify_sla_breaches(db, [t], clock)
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def start_ticket(db, actor, identifier, body: Change, clock):
    t = find(db, actor, identifier, True)
    current(t, body.version)
    require(actor.role == "IT_SUPPORT" and actor.id == t.assigned_to, "Only the assigned IT Support engineer can start work", 403)
    valid(t.status in ("ASSIGNED", "REOPENED", "WAITING_FOR_USER"))
    if t.status == "WAITING_FOR_USER":
        valid(
            t.user_responded_at is not None
            and (t.waiting_since is None or t.user_responded_at >= t.waiting_since),
            "Wait for the employee to respond before resuming investigation",
        )
    before = {"status": t.status}
    t.status = "IN_PROGRESS"
    t.waiting_since = None
    history(
        db,
        t,
        actor,
        clock,
        "Started",
        "Investigation started",
        previous_value=before,
        new_value={"status": "IN_PROGRESS"},
    )
    set_audit(
        db,
        action="ticket_status_changed",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        previous_value=before,
        new_value={"status": "IN_PROGRESS"},
    )
    notify_sla_breaches(db, [t], clock)
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def request_user_info(db, actor, identifier, body: ReasonAction, clock):
    t = find(db, actor, identifier, True)
    current(t, body.version)
    require(actor.role == "IT_SUPPORT" and actor.id == t.assigned_to, "Only the assigned IT Support engineer can request info", 403)
    valid(t.status == "IN_PROGRESS")
    before = {"status": t.status}
    t.status = "WAITING_FOR_USER"
    t.waiting_since = clock
    t.user_responded_at = None
    db.add(
        TicketComment(
            ticket_id=t.id,
            author_id=actor.id,
            comment_type="PUBLIC_COMMENT",
            body=body.reason,
            created_at=clock,
        )
    )
    history(
        db,
        t,
        actor,
        clock,
        "Waiting for user",
        body.reason,
        previous_value=before,
        new_value={"status": "WAITING_FOR_USER"},
        reason=body.reason,
    )
    notify_user(
        db,
        t.created_by,
        "ticket.waiting_for_user",
        f"Information requested: {t.code}",
        f"IT Support asked for more details on {t.code}.",
        "ticket",
        t.id,
    )
    set_audit(
        db,
        action="ticket_status_changed",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        previous_value=before,
        new_value={"status": "WAITING_FOR_USER"},
        reason=body.reason,
    )
    notify_sla_breaches(db, [t], clock)
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def resolve_ticket(db, actor, identifier, body: Resolve, clock):
    t = find(db, actor, identifier, True)
    current(t, body.version)
    require(actor.role == "IT_SUPPORT" and t.assigned_to == actor.id, "Only the assigned IT Support engineer can resolve this ticket", 403)
    valid(t.status == "IN_PROGRESS")
    before = {"status": t.status}
    t.status = "RESOLVED"
    t.resolution_summary = body.resolution_summary
    t.problem_identified = body.problem_identified
    t.work_performed = body.work_performed
    t.solution_applied = body.solution_applied
    t.resolution_notes = body.additional_info
    t.resolution = _compose_resolution(body)
    t.resolved_at = clock
    history(
        db,
        t,
        actor,
        clock,
        "Resolved",
        body.resolution_summary,
        previous_value=before,
        new_value={"status": "RESOLVED", "resolution_summary": body.resolution_summary},
    )
    notify_user(
        db,
        t.created_by,
        "ticket.resolved",
        f"Ticket resolved: {t.code}",
        f"{t.title} has been resolved. Please confirm resolution or reopen.",
        "ticket",
        t.id,
    )
    set_audit(
        db,
        action="ticket_resolved",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        previous_value=before,
        new_value={"status": "RESOLVED", "resolution_summary": body.resolution_summary},
    )
    notify_sla_breaches(db, [t], clock)
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def confirm_close(db, actor, identifier, body: Change, clock):
    t = find(db, actor, identifier, True)
    current(t, body.version)
    require(actor.id == t.created_by, "Only the ticket owner can confirm closure", 403)
    valid(t.status == "RESOLVED")
    before = {"status": t.status}
    t.status = "CLOSED"
    t.closed_at = clock
    history(db, t, actor, clock, "Closed", "Resolution confirmed by employee", previous_value=before, new_value={"status": "CLOSED"})
    if t.assigned_to:
        notify_user(
            db,
            t.assigned_to,
            "ticket.closed",
            f"Ticket closed: {t.code}",
            f"{actor.name} confirmed resolution and closed {t.code}.",
            "ticket",
            t.id,
        )
    set_audit(
        db,
        action="ticket_closed",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        previous_value=before,
        new_value={"status": "CLOSED"},
    )
    notify_sla_breaches(db, [t], clock)
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def admin_close(db, actor, identifier, body: ReasonAction, clock):
    require(actor.role == "ADMIN", "Only administrators can force-close tickets", 403)
    t = find(db, actor, identifier, True)
    current(t, body.version)
    valid(t.status == "RESOLVED")
    before = {"status": t.status}
    t.status = "CLOSED"
    t.closed_at = clock
    t.force_close_reason = body.reason
    history(
        db,
        t,
        actor,
        clock,
        "Force closed",
        f"Administrator force-closed ticket · {body.reason}",
        previous_value=before,
        new_value={"status": "CLOSED"},
        reason=body.reason,
    )
    notify_user(
        db,
        t.created_by,
        "ticket.closed",
        f"Ticket closed by administrator: {t.code}",
        f"{t.code} was closed. Reason: {body.reason}",
        "ticket",
        t.id,
    )
    set_audit(
        db,
        action="ticket_force_closed",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        previous_value=before,
        new_value={"status": "CLOSED"},
        reason=body.reason,
    )
    notify_sla_breaches(db, [t], clock)
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def reopen_ticket(db, actor, identifier, body: ReasonAction, clock):
    t = find(db, actor, identifier, True)
    current(t, body.version)
    if t.status == "RESOLVED":
        require(
            actor.role == "EMPLOYEE" and actor.id == t.created_by,
            "Only the ticket owner can reopen a resolved ticket",
            403,
        )
    elif t.status == "CLOSED":
        require(
            actor.role == "ADMIN",
            "Only an administrator can reopen a closed ticket",
            403,
        )
    else:
        raise InvalidStatusTransitionError("Only RESOLVED or CLOSED tickets can be reopened")
    prev_snapshot = {
        "status": t.status,
        "resolution_summary": t.resolution_summary,
        "resolved_at": t.resolved_at.isoformat() if t.resolved_at else None,
        "closed_at": t.closed_at.isoformat() if t.closed_at else None,
    }
    t.status = "REOPENED"
    t.reopen_reason = body.reason
    t.resolution = None
    t.resolution_summary = None
    t.problem_identified = None
    t.work_performed = None
    t.solution_applied = None
    t.resolution_notes = None
    t.resolved_at = None
    t.closed_at = None
    history(
        db,
        t,
        actor,
        clock,
        "Reopened",
        body.reason,
        previous_value=prev_snapshot,
        new_value={"status": "REOPENED"},
        reason=body.reason,
    )
    if t.assigned_to:
        notify_user(
            db,
            t.assigned_to,
            "ticket.reopened",
            f"Ticket reopened: {t.code}",
            f"{t.code} was reopened. Reason: {body.reason}",
            "ticket",
            t.id,
        )
    if actor.role == "ADMIN":
        notify_user(
            db,
            t.created_by,
            "ticket.reopened",
            f"Ticket reopened by admin: {t.code}",
            f"{t.code} was reopened. Reason: {body.reason}",
            "ticket",
            t.id,
        )
    set_audit(
        db,
        action="ticket_reopened",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        previous_value=prev_snapshot,
        new_value={"status": "REOPENED"},
        reason=body.reason,
    )
    notify_sla_breaches(db, [t], clock)
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def cancel_ticket(db, actor, identifier, body: ReasonAction, clock):
    require(actor.role == "ADMIN", "Only administrators can cancel tickets", 403)
    t = find(db, actor, identifier, True)
    current(t, body.version)
    valid(t.status in ("OPEN", "ASSIGNED"), "Only OPEN or ASSIGNED tickets can be cancelled")
    before = {"status": t.status, "assigned_to": t.assigned_to}
    t.status = "CANCELLED"
    t.cancelled_at = clock
    t.cancel_reason = body.reason
    history(
        db,
        t,
        actor,
        clock,
        "Cancelled",
        body.reason,
        previous_value=before,
        new_value={"status": "CANCELLED"},
        reason=body.reason,
    )
    notify_user(
        db,
        t.created_by,
        "ticket.cancelled",
        f"Ticket cancelled: {t.code}",
        f"{t.code} was cancelled. Reason: {body.reason}",
        "ticket",
        t.id,
    )
    if t.assigned_to:
        notify_user(
            db,
            t.assigned_to,
            "ticket.cancelled",
            f"Ticket cancelled: {t.code}",
            f"{t.code} was cancelled. Reason: {body.reason}",
            "ticket",
            t.id,
        )
    set_audit(
        db,
        action="ticket_cancelled",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        previous_value=before,
        new_value={"status": "CANCELLED"},
        reason=body.reason,
    )
    notify_sla_breaches(db, [t], clock)
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def add_comment(db, actor, identifier, body: Note, clock, comment_type="PUBLIC_COMMENT"):
    t = find(db, actor, identifier, True)
    if comment_type == "INTERNAL_NOTE":
        require(
            actor.role in ("ADMIN", "IT_SUPPORT"),
            "Employees cannot add internal work notes",
            403,
        )
    current(t, body.version)
    valid(t.status not in ("CLOSED", "CANCELLED"), "Comments cannot be added to closed or cancelled tickets")
    db.add(
        TicketComment(
            ticket_id=t.id,
            author_id=actor.id,
            comment_type=comment_type,
            body=body.message,
            created_at=clock,
        )
    )
    if comment_type == "PUBLIC_COMMENT":
        history(db, t, actor, clock, "Comment", body.message)
        if actor.role == "EMPLOYEE" and t.status == "WAITING_FOR_USER":
            t.user_responded_at = clock
            if t.assigned_to:
                notify_user(
                    db,
                    t.assigned_to,
                    "ticket.user_responded",
                    f"Employee responded: {t.code}",
                    f"{actor.name} replied on {t.code}. You may resume investigation.",
                    "ticket",
                    t.id,
                )
        set_audit(
            db,
            action="ticket_comment_added",
            entity_type="ticket",
            entity_id=t.id,
            entity=t.code,
            new_value={"comment_type": "PUBLIC_COMMENT"},
        )
    else:
        # Never leak internal note body into ticket_history or employee-visible logs.
        set_audit(
            db,
            action="ticket_internal_note_added",
            entity_type="ticket",
            entity_id=t.id,
            entity=t.code,
            new_value={"comment_type": "INTERNAL_NOTE"},
        )
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def escalate_ticket(db, actor, identifier, body: EscalateAction, clock):
    t = find(db, actor, identifier, True)
    require(actor.role == "IT_SUPPORT" and t.assigned_to == actor.id, "Only the assigned IT Support engineer can escalate or request reassignment", 403)
    current(t, body.version)
    valid(t.status in ("ASSIGNED", "IN_PROGRESS", "WAITING_FOR_USER", "REOPENED"))
    event = "Reassignment requested" if body.request_type == "REASSIGNMENT_REQUEST" else "Escalated"
    history(db, t, actor, clock, event, body.reason, reason=body.reason)
    notify_admins(
        db,
        "ticket.escalated",
        f"{event}: {t.code}",
        f"{actor.name} ({event.lower()}): {body.reason}",
        "ticket",
        t.id,
    )
    set_audit(
        db,
        action="ticket_reassignment_requested" if body.request_type == "REASSIGNMENT_REQUEST" else "ticket_escalated",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        reason=body.reason,
    )
    return present(db, t, clock, actor=actor)


def _check_magic(ext: str, raw: bytes):
    if ext == ".png":
        require(raw.startswith(b"\x89PNG\r\n\x1a\n"), "File content does not match PNG format", 422)
    elif ext in (".jpg", ".jpeg"):
        require(raw.startswith(b"\xff\xd8\xff"), "File content does not match JPEG format", 422)
    elif ext == ".pdf":
        require(raw.startswith(b"%PDF-"), "File content does not match PDF format", 422)


@login_required
@log_activity
def add_attachment(db, actor, identifier, body: AttachmentUpload, clock):
    t = find(db, actor, identifier)
    require(t.status not in ("CANCELLED",), "Cannot attach files to cancelled tickets", 409)
    name = Path(body.filename).name
    require(
        name == body.filename and "/" not in body.filename and "\\" not in body.filename and ".." not in name,
        "Invalid filename",
        422,
    )
    ext = Path(name).suffix.lower()
    require(ext in ALLOWED_EXTENSIONS, "Unsupported attachment type. Allowed: png, jpg, jpeg, pdf, txt, log, csv", 422)
    try:
        raw = base64.b64decode(body.content_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise InvalidTicketError("Invalid base64 attachment payload") from exc
    require(0 < len(raw) <= MAX_ATTACHMENT_BYTES, "Attachment must be between 1 byte and 5 MB", 422)
    _check_magic(ext, raw)
    visibility = "PUBLIC" if actor.role == "EMPLOYEE" else body.visibility
    stored_name = f"{uuid.uuid4().hex}{ext}"
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest = UPLOAD_DIR / stored_name
    dest.write_bytes(raw)
    record = TicketAttachment(
        ticket_id=t.id,
        uploaded_by=actor.id,
        original_name=name,
        stored_name=stored_name,
        content_type=ALLOWED_EXTENSIONS[ext],
        size_bytes=len(raw),
        visibility=visibility,
        created_at=clock,
    )
    db.add(record)
    db.flush()
    if visibility == "PUBLIC":
        history(db, t, actor, clock, "Attachment added", f"{name} ({len(raw)} bytes)")
    set_audit(
        db,
        action="ticket_attachment_added",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        new_value={"filename": name, "visibility": visibility, "size_bytes": len(raw)},
    )
    return dict(
        id=record.id,
        code=t.code,
        ticket_id=t.id,
        filename=record.original_name,
        content_type=record.content_type,
        size_bytes=record.size_bytes,
        visibility=record.visibility,
        created_at=record.created_at,
    )


def get_attachment(db, actor, ticket_id, attachment_id):
    t = find(db, actor, ticket_id)
    stmt = select(TicketAttachment).where(
        TicketAttachment.id == attachment_id, TicketAttachment.ticket_id == t.id
    )
    if actor.role == "EMPLOYEE":
        stmt = stmt.where(TicketAttachment.visibility == "PUBLIC")
    record = db.scalar(stmt)
    require(record, "Attachment not found", 404)
    path = (UPLOAD_DIR / record.stored_name).resolve()
    require(path.is_relative_to(UPLOAD_DIR.resolve()) and path.exists(), "Attachment file missing", 404)
    return record, path


def dispatch_transition(db, actor, identifier, body: Transition, clock):
    if body.status == "ASSIGNED":
        require(body.assigned_to is not None, "assigned_to is required for ASSIGNED", 422)
        return assign_ticket(
            db, actor, identifier, Routing(version=body.version, assigned_to=body.assigned_to, reason=body.reason), clock
        )
    if body.status == "IN_PROGRESS":
        return start_ticket(db, actor, identifier, Change(version=body.version), clock)
    if body.status == "WAITING_FOR_USER":
        require(body.reason or body.message, "Message explaining what information is needed is required", 422)
        return request_user_info(
            db, actor, identifier, ReasonAction(version=body.version, reason=body.reason or body.message), clock
        )
    if body.status == "RESOLVED":
        require(
            all([body.resolution_summary, body.problem_identified, body.work_performed, body.solution_applied]),
            "Resolution summary, problem identified, work performed, and solution applied are required",
            422,
        )
        return resolve_ticket(
            db,
            actor,
            identifier,
            Resolve(
                version=body.version,
                resolution_summary=body.resolution_summary,
                problem_identified=body.problem_identified,
                work_performed=body.work_performed,
                solution_applied=body.solution_applied,
                additional_info=body.additional_info,
            ),
            clock,
        )
    if body.status == "REOPENED":
        require(body.reason, "A reason is required to reopen a ticket", 422)
        return reopen_ticket(db, actor, identifier, ReasonAction(version=body.version, reason=body.reason), clock)
    if body.status == "CLOSED":
        if actor.role == "ADMIN":
            require(body.reason, "Administrator force-close requires a documented reason", 422)
            return admin_close(db, actor, identifier, ReasonAction(version=body.version, reason=body.reason), clock)
        return confirm_close(db, actor, identifier, Change(version=body.version), clock)
    require(body.reason, "A reason is required to cancel a ticket", 422)
    return cancel_ticket(db, actor, identifier, ReasonAction(version=body.version, reason=body.reason), clock)
