"""Multi-role journey with deterministic IST clock and socket checks."""

from datetime import timedelta

import pytest
from conftest import cfg, login
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from test_tickets import report, ten

from app.main import app
from app.services.accounts import now


def test_complete(client):
    ticket = report(client)
    url = "/tickets/" + str(ticket["id"])
    me = login(client, "admin")
    agent = client.get("/users?role=IT_SUPPORT").json()["items"][0]
    assert client.post(url + "/close", json={"version": 1,"reason":"Review"}).status_code == 409
    result = client.post(url + "/assign", json={"version": 1, "assigned_to": agent["id"]})
    assert result.status_code == 200
    login(client, "support")
    app.dependency_overrides[now] = lambda: ten + timedelta(hours=3, minutes=30)
    try:
        assert client.get(url).json()["remaining_seconds"] == 1800
        assert client.put(url, json={"status": "CLOSED", "version": 2}).status_code == 422
        assert client.put(url, json={"status": "IN_PROGRESS", "version": 2}).status_code == 200
        assert (
            client.post(url + "/resolve", json={"version": 3, "resolution": " "}).status_code
            == 422
        )
        assert (
            client.post(
                url + "/resolve", json={"version": 3, "resolution_summary":"Charging restored","problem_identified":"Broken charger","work_performed":"Replaced adapter","solution_applied":"New charger"}
            ).status_code
            == 200
        )
    finally:
        app.dependency_overrides.clear()
    login(client)
    result = client.post(url + "/close", json={"version": 4})
    assert result.status_code == 200
    assert result.json()["duration_seconds"] == 12600
    assert len(client.get(url).json()["history"]) == 5


def test_socket(client):
    login(client)
    with client.websocket_connect("/ws/events") as ws:
        assert ws.receive_json()["type"] == "ready"
        ws.send_text("invalid")
        assert ws.receive_json()["type"] == "error"
        client.post("/tickets", json={"title": "WiFi", "description": "Need help"})
        notice = ws.receive_json()
        assert notice["type"] == "ticket.changed" and "description" not in notice
        client.post("/auth/logout")
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()


def test_socket_auth(client):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/events"):
            pass
    login(client)
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/events", headers={"origin": "https://example.org"}):
            pass
