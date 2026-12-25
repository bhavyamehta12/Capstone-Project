"""Optional fictional activity for a newly bootstrapped local workspace."""

from datetime import timedelta

from sqlalchemy import select

from app.database.repositories import person
from app.models import Audit, Ticket
from app.schemas import Change
from app.services.accounts import now
from app.services.tickets import (
    Issue,
    ReasonAction,
    Resolve,
    Routing,
    assign_ticket,
    create_ticket,
    request_user_info,
    resolve_ticket,
    start_ticket,
)

# stage: 0=OPEN, 1=ASSIGNED, 2=IN_PROGRESS, 3=RESOLVED, 4=WAITING_FOR_USER
DEMO_TICKETS = [
    ("Office wide outage on floor 4", "Everyone is offline and cannot reach internal services.", "sam", 6, 2),
    ("Laptop not charging on desk 12", "Laptop is not charging even after trying another socket.", "priya", 10, 1),
    ("WiFi drops every 10 minutes", "Office wifi keeps disconnecting during meetings.", "sam", 16, 2),
    ("VPN drops during video calls", "The VPN reconnects every few minutes.", "sam", 3, 2),
    ("Unable to install design software", "The installer closes before it finishes.", "priya", 2, 1),
    ("Access denied to finance folder", "I cannot open the shared drive.", "sam", 1, 1),
    ("Mouse scroll wheel skips", "The mouse jumps when scrolling long documents.", "sam", 1, 0),
    ("Reset password for mail", "Password reset link has expired.", "priya", 1, 0),
    ("Monitor flickers after docking", "Screen keeps blinking.", "sam", 5, 3),
    ("Printer stuck on pending queue", "HP printer on floor 2 will not clear old print jobs.", "priya", 2, 4),
]


def examples(db):
    if db.scalar(select(Ticket.id).limit(1)) or db.scalar(
        select(Audit.id).where(Audit.action == "demo_initialized")
    ):
        return
    admin = person(db, "admin@assetdesk.example")
    support = person(db, "support@assetdesk.example")
    stamp = now()
    for title, body, who, age, stage in DEMO_TICKETS:
        owner = person(db, who + "@assetdesk.example")
        when = stamp - timedelta(hours=age)
        ticket = create_ticket(db, owner, Issue(title=title, description=body), when)
        if stage:
            assign_ticket(
                db,
                admin,
                ticket["id"],
                Routing(version=1, assigned_to=support.id),
                when + timedelta(minutes=10),
            )
        if stage in (2, 3, 4):
            start_ticket(
                db,
                support,
                ticket["id"],
                Change(version=2),
                when + timedelta(minutes=20),
            )
        if stage == 3:
            resolve_ticket(
                db,
                support,
                ticket["id"],
                Resolve(
                    version=3,
                    resolution_summary="Replaced a loose display cable.",
                    problem_identified="Intermittent DisplayPort signal on docking station.",
                    work_performed="Tested alternate port and swapped DisplayPort cable.",
                    solution_applied="Installed a new shielded cable and verified 30 min uptime.",
                ),
                when + timedelta(hours=1),
            )
        if stage == 4:
            request_user_info(
                db,
                support,
                ticket["id"],
                ReasonAction(version=3, reason="Please share the exact document name and printer IP shown in the dialog."),
                when + timedelta(minutes=30),
            )
    db.add(
        Audit(
            action="demo_initialized",
            entity="Demo",
            entity_type="system",
            actor_id=admin.id,
            request_id="local-seed",
        )
    )
