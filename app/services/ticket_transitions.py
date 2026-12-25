"""Ticket lifecycle and transition dispatch."""

from app.database.repositories import current
from app.models import TicketComment
from app.schemas import Change
from app.services.notifications import notify_user
from app.services.ticket_commands import ReasonAction, Resolve, Routing, Transition
from app.services.ticket_history import history, valid
from app.services.ticket_intake import assign_ticket
from app.services.ticket_queries import find, present
from app.utils.decorators import log_activity, login_required, set_audit
from app.utils.errors import InvalidStatusTransitionError, require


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
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def admin_close(db, actor, identifier, body: ReasonAction, clock):
    t = find(db, actor, identifier, True)
    require(actor.role == "ADMIN", "Only administrators can force-close tickets", 403)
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
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def cancel_ticket(db, actor, identifier, body: ReasonAction, clock):
    t = find(db, actor, identifier, True)
    require(actor.role == "ADMIN", "Only administrators can cancel tickets", 403)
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
    return present(db, t, clock, actor=actor)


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
