"""Optional fictional activity for a newly bootstrapped local workspace."""

from datetime import timedelta

from sqlalchemy import select

from app.database.repositories import person
from app.models import Audit, Ticket
from app.schemas import Change
from app.services.accounts import now
from app.services.tickets import (
    Issue,
    Resolve,
    Routing,
    assign_ticket,
    create_ticket,
    resolve_ticket,
    start_ticket,
)


def examples(db):
    if db.scalar(select(Ticket.id).limit(1)) or db.scalar(
        select(Audit.id).where(Audit.action == "demo_initialized")
    ):
        return
    admin = person(db, "admin@assetdesk.example")
    support = person(db, "support@assetdesk.example")
    stamp = now()
    for title, body, who, age, stage in [
        (
            "VPN drops during video calls",
            "The VPN reconnects every few minutes.",
            "sam",
            10,
            2,
        ),
        (
            "Unable to install design software",
            "The installer closes before it finishes.",
            "priya",
            7,
            1,
        ),
        ("Access denied to finance folder", "I cannot open the shared drive.", "sam", 2, 1),
        (
            "Mouse scroll wheel skips",
            "The mouse jumps when scrolling long documents.",
            "sam",
            2,
            0,
        ),
        ("Reset password for mail", "Password reset link has expired.", "priya", 1, 0),
        ("Monitor flickers after docking", "Screen keeps blinking.", "sam", 22, 3),
    ]:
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
        if stage > 1:
            start_ticket(
                db,
                support,
                ticket["id"],
                Change(version=2),
                when + timedelta(minutes=20),
            )
        if stage > 2:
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
    db.add(
        Audit(
            action="demo_initialized",
            entity="Demo",
            entity_type="system",
            actor_id=admin.id,
            request_id="local-seed",
        )
    )
