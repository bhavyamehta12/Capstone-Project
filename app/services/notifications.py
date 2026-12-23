"""In-transaction notification records for role-relevant workflow events."""

from sqlalchemy import select

from app.models import Notification, User


def notify_user(db, user_id: int, kind: str, title: str, message: str, entity_type=None, entity_id=None):
    db.add(
        Notification(
            user_id=user_id,
            kind=kind,
            title=title,
            message=message,
            entity_type=entity_type,
            entity_id=entity_id,
        )
    )
    db.flush()


def notify_admins(db, kind: str, title: str, message: str, entity_type=None, entity_id=None):
    admin_ids = db.scalars(
        select(User.id).where(User.role == "ADMIN", User.active.is_(True))
    ).all()
    for admin_id in admin_ids:
        db.add(
            Notification(
                user_id=admin_id,
                kind=kind,
                title=title,
                message=message,
                entity_type=entity_type,
                entity_id=entity_id,
            )
        )
    if admin_ids:
        db.flush()


def notify_sla_breaches(db, tickets, clock):
    """Notify active admins once per breached active ticket."""
    from app.services.rules import sla

    notified = False
    for ticket in tickets:
        if ticket.status in ("RESOLVED", "CLOSED", "CANCELLED"):
            continue
        if ticket.sla_breach_notified_at is not None:
            continue
        if sla(ticket, clock)["breached"]:
            ticket.sla_breach_notified_at = clock
            notify_admins(
                db,
                "sla.breached",
                f"SLA breached: {ticket.code}",
                f"{ticket.title} ({ticket.priority}) exceeded its SLA target.",
                "ticket",
                ticket.id,
            )
            notified = True
    return notified
