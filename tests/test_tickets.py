"""Rules, SLA boundaries, isolation and rollback."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from conftest import login
from sqlalchemy import event, func, select

from app.database import Session
from app.main import app
from app.models import Audit, History, Ticket
from app.services.accounts import now
from app.services.rules import classify, sla, target

story = dict(
    title="My laptop is not starting", description="Blank screen after pressing power."
)
ten = datetime(2026, 12, 21, 4, 30, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "text,category,priority",
    [
        ("MY LAPTOP is NOT starting!", "Hardware", "HIGH"),
        ("not a network problem", "Other", "MEDIUM"),
        ("Mousepad", "Other", "MEDIUM"),
        ("Access denied, laptop not starting", "Hardware", "HIGH"),
        ("VPN unavailable", "Network", "MEDIUM"),
        ("how do I", "Other", "LOW"),
        ("office-wide outage!", "Network", "CRITICAL"),
        ("PASSWORD", "Access", "MEDIUM"),
        ("app crashes", "Software", "MEDIUM"),
    ],
)
def test_classification(text, category, priority):
    rule = classify(text, "")
    assert (rule["category"], rule["priority"]) == (category.upper(), priority)


@pytest.mark.parametrize(
    "priority,hours", [("CRITICAL", 2), ("HIGH", 4), ("MEDIUM", 8), ("LOW", 24)]
)
def test_sla(priority, hours):
    item = SimpleNamespace(hours=target(priority), created_at=ten, resolved_at=None)
    deadline = ten + timedelta(hours=hours)
    assert sla(item, deadline)["remaining_seconds"] == 0
    assert sla(item, deadline + timedelta(seconds=1))["breached"]
    item.resolved_at = deadline
    assert not sla(item, deadline + timedelta(days=1))["breached"]


def report(client):
    login(client)
    asset = client.get("/assets?q=LAP-1023").json()["items"][0]
    app.dependency_overrides[now] = lambda: ten
    try:
        res = client.post("/tickets", json=dict(**story, asset_id=asset["id"]))
        assert res.status_code == 201, res.text
        return res.json()
    finally:
        app.dependency_overrides.clear()


def test_priya(client):
    ticket = report(client)
    assert ticket["priority"] == "HIGH" and ticket["category"] == "HARDWARE"
    assert datetime.fromisoformat(ticket["deadline"]) == ten + timedelta(hours=4)
    login(client, "sam")
    assert client.get("/tickets/" + str(ticket["id"])).status_code == 404
    assert client.get("/tickets?q=" + ticket["code"]).json()["total"] == 0
    assert (
        client.post("/tickets", json=dict(**story, asset_id=ticket["asset_id"])).status_code
        == 422
    )
    assert client.post("/tickets", json={"title": "  ", "description": "x"}).status_code == 422


def test_rollback(client, monkeypatch):
    sent = []
    monkeypatch.setattr("app.services.core.publish", sent.append)
    login(client)

    def counts():
        with Session() as db:
            return [
                db.scalar(select(func.count()).select_from(cls))
                for cls in (Ticket, History, Audit)
            ]

    def fail(*args):
        raise RuntimeError("injected")

    before = counts()
    sent.clear()
    event.listen(Audit, "before_insert", fail)
    try:
        assert client.post("/tickets", json=story).status_code == 500
    finally:
        event.remove(Audit, "before_insert", fail)
    assert before == counts()
    assert not sent


def test_ticket_detail_no_nplus1(client):
    """Fetching ticket detail with history/comments/attachments must not N+1 query users."""
    from sqlalchemy import event

    login(client, "admin")
    asset = client.get("/assets?q=LAP-1023").json()["items"][0]
    app.dependency_overrides[now] = lambda: ten
    try:
        res = client.post("/tickets", json=dict(story, asset_id=asset["id"]))
        assert res.status_code == 201, res.text
        ticket = res.json()
        url = "/tickets/" + str(ticket["id"])
    finally:
        app.dependency_overrides.clear()

    # Add several comments and history rows
    for i in range(5):
        client.post(url + "/comments", json={"message": f"Comment {i}", "version": ticket["version"] + i})
        ticket = client.get(url).json()

    query_count = []

    def count_queries(conn, cursor, statement, parameters, context, executemany):
        query_count.append(1)

    event.listen(Session, "before_cursor_execute", count_queries)
    try:
        query_count.clear()
        client.get(url)
        # Should be bounded: a few queries for ticket, users, comments, attachments, history
        # Not O(n) where n = number of comments
        assert query_count[0] < 15, f"Too many queries ({query_count[0]}) for ticket detail - possible N+1"
    finally:
        event.remove(Session, "before_cursor_execute", count_queries)


def test_sla_notification_once_per_breach(client):
    """A breached ticket generates exactly one notification on mutation.

    Views (GET) must not trigger any database writes or alerts, even when the
    ticket is already past its SLA deadline. Repeated views after a mutation
    must not create duplicate notifications.
    """
    login(client, "admin")
    asset = client.get("/assets?q=LAP-1023").json()["items"][0]

    # Create a HIGH priority ticket at ten (4-hour SLA, deadline = ten + 4hr)
    app.dependency_overrides[now] = lambda: ten
    try:
        res = client.post("/tickets", json=dict(story, asset_id=asset["id"]))
        assert res.status_code == 201, res.text
        ticket = res.json()
        url = "/tickets/" + str(ticket["id"])
    finally:
        app.dependency_overrides.clear()

    # Advance clock past the SLA deadline
    app.dependency_overrides[now] = lambda: ten + timedelta(hours=5)
    try:
        # Views must not create notifications
        client.get(url)
        client.get(url)

        notifs = client.get("/notifications").json()
        breach_notifs = [n for n in notifs["items"] if n["kind"] == "sla.breached"]
        assert len(breach_notifs) == 0, "Viewing a breached ticket must not create a notification"

        # A mutation triggers notify_sla_breaches - exactly one notification
        res = client.post(
            url + "/comments",
            json={"message": "Breach check", "version": ticket["version"]},
        )
        assert res.status_code == 200, res.text

        notifs = client.get("/notifications").json()
        breach_notifs = [n for n in notifs["items"] if n["kind"] == "sla.breached"]
        assert len(breach_notifs) == 1

        # Repeated views after mutation must not create duplicates
        for _ in range(3):
            client.get(url)

        notifs = client.get("/notifications").json()
        breach_notifs = [n for n in notifs["items"] if n["kind"] == "sla.breached"]
        assert len(breach_notifs) == 1
    finally:
        app.dependency_overrides.clear()
