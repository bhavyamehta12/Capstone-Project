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
        == 404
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
