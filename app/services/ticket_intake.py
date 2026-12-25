"""Ticket intake, routing, priority and discussion."""

from app.database.repositories import current, fetch
from app.models import Device, Ticket, TicketComment, User
from app.services import assets
from app.services.notifications import notify_admins, notify_user
from app.services.rules import classify, sla, target
from app.services.ticket_commands import EscalateAction, Note, Priority, Routing
from app.services.ticket_history import history, valid
from app.services.ticket_queries import find, present
from app.utils.decorators import log_activity, login_required, set_audit
from app.utils.errors import require
from sqlalchemy import select, text


@login_required
@log_activity
def create_ticket(db, actor, body, clock):
    requester = actor
    if body.requester_code:
        require(actor.role in ("ADMIN","IT_SUPPORT"))
        requester = db.scalar(select(User).where(User.code == body.requester_code.upper(), User.role == "EMPLOYEE", User.active))
        require(requester, "Select an active employee", 422)
    if body.asset_id is not None:
        device = db.scalar(select(Device).where(Device.id == body.asset_id).with_for_update())
        require(device, "Asset not found", 404)
        row = assets.held(db, device)
        require(row and row.employee_id == requester.id, "Asset not found", 404)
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
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def update_priority(db, actor, identifier, body: Priority, clock):
    t = find(db, actor, identifier, True)
    require(actor.role == "ADMIN")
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
    return present(db, t, clock, actor=actor)


@login_required
@log_activity
def assign_ticket(db, actor, identifier, body: Routing, clock):
    t = find(db, actor, identifier, True)
    require(actor.role == "ADMIN", "Only administrators can assign or reassign tickets", 403)
    agent = fetch(db, User, body.assigned_to, lock=True)
    require(agent.active and agent.role == "IT_SUPPORT", "Select active IT Support staff", 422)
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
