"""SLA delivery does not depend on opening a ticket or dashboard."""

from datetime import timedelta

from sqlalchemy import select

from app.database import Session
from app.models import Notification, Ticket, User
from app.services.accounts import now
from app.services.sla_monitor import scan_breaches
from conftest import login


def test_sla_delivery(client):
    login(client, "admin")
    response = client.post("/tickets", json={
        "title": "Monitor loses power", "description": "Office monitor switches off unexpectedly",
    })
    assert response.status_code == 201
    ticket_id = response.json()["id"]
    clock = now()
    with Session.begin() as db:
        ticket = db.get(Ticket, ticket_id)
        ticket.created_at = clock - timedelta(hours=ticket.hours + 1)
    assert client.get(f"/tickets/{ticket_id}").json()["breached"]
    assert client.get("/tickets/sla-summary").status_code == 200
    with Session() as db:
        assert db.get(Ticket, ticket_id).sla_breach_notified_at is None
    scan_breaches(clock)
    scan_breaches(clock)
    with Session() as db:
        recipients = db.scalars(select(Notification.user_id).where(
            Notification.kind == "sla.breached", Notification.entity_id == ticket_id,
        )).all()
        admins = db.scalars(select(User.id).where(User.active, User.role == "ADMIN")).all()
        assert sorted(recipients) == sorted(admins)
