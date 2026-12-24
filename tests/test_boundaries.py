"""Adversarial workflow and audit consistency checks using local synthetic data."""

from datetime import timedelta
from uuid import uuid4
from unittest.mock import Mock
import pytest
from sqlalchemy.exc import OperationalError
from app.main import app
from app.database import session
from app.services.accounts import now
from app.services.rules import target
from app.services.reports import safe
from app.services import core
from app.utils.errors import SLAConfigurationError
from conftest import login
from test_tickets import report, ten, story


def test_database_unavailable(client):
    broken = Mock()
    broken.execute.side_effect = OperationalError("select", {}, RuntimeError("private cause"))
    app.dependency_overrides[session] = lambda: broken
    try:
        res = client.get("/health/ready")
        assert res.status_code == 503 and "private cause" not in res.text
    finally:
        app.dependency_overrides.clear()


def test_revoke_changes(client):
    from secrets import token_urlsafe

    account = {"email": uuid4().hex + "@example.org", "password": token_urlsafe(18)}
    assert client.post("/auth/register", json={"name": "Example User", **account}).status_code == 403
    login(client)
    assert client.post("/auth/register", json={"name": "Example User", **account}).status_code == 403
    login(client, "admin")
    user = client.post("/users", json={"name": "Example User", "role": "EMPLOYEE", **account})
    assert user.status_code == 201 and user.json()["role"] == "EMPLOYEE"
    url = "/users/" + str(user.json()["id"])
    signed = client.post("/auth/login", json=account)
    assert signed.status_code == 200
    old = client.cookies["desk"]
    login(client, "admin")
    replacement = client.put(
        url, json={"name": "Example User", "active": True, "role": "IT_SUPPORT", "version": 1}
    )
    assert replacement.status_code == 200
    assert client.delete(url + "?version=2").status_code == 204
    client.cookies.clear()
    client.cookies.set("desk", old)
    assert client.get("/auth/me").status_code == 401
    assert client.post("/auth/login", json=account).status_code == 401


def test_priority_history_and_audit(client):
    ticket = report(client)
    path = "/tickets/" + str(ticket["id"])
    assert (
        client.put(path, json={"priority": "LOW", "reason": "A", "version": 1}).status_code
        == 403
    )
    assert (
        client.post(
            path + "/comments", json={"message": "Still broken", "version": 1}
        ).status_code
        == 200
    )
    login(client, "admin")
    override = {"priority": "CRITICAL", "reason": "Whole floor affected", "version": 2}
    res = client.put(path, json=override)
    assert res.status_code == 200
    assert (
        res.json()["deadline"].replace("Z", "+00:00") == (ten + timedelta(hours=2)).isoformat()
    )
    assert client.put(path, json=override).status_code == 409
    timeline = client.get(path).json()["history"]
    assert len(timeline) == 3 and "Whole floor affected" in timeline[-1]["message"]
    assert client.get("/activity-logs?q=" + ticket["code"]).json()["total"] == 3


def test_delivery_error_does_not_undo_commit(client, monkeypatch):
    login(client)
    monkeypatch.setattr(core, "publish", Mock(side_effect=RuntimeError))
    res = client.post("/tickets", json=story)
    assert res.status_code == 201
    assert client.get("/tickets/" + str(res.json()["id"])).status_code == 200


def test_redaction(client, caplog):
    login(client)
    marker = uuid4().hex
    result = client.post("/tickets", json={"title": marker, "description": marker})
    assert result.status_code == 201
    assert marker not in caplog.text
    assert client.cookies["desk"] not in caplog.text
    assert client.headers["x-csrf-token"] not in caplog.text


@pytest.mark.parametrize("value", ["@text", "-1", " +5", "=cell"])
def test_formula(value):
    assert safe(value).startswith("'")


def test_unknown_target():
    with pytest.raises(SLAConfigurationError):
        target("UNKNOWN")
