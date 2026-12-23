"""All roles can submit, while ownership and work permissions stay distinct."""

import pytest
from conftest import login

ISSUE = {"title": "Laptop not starting", "description": "Blank display after power on"}


@pytest.mark.parametrize("role", ["admin", "support", "priya"])
def test_intake(client, role):
    me = login(client, role)
    assert client.post("/tickets/preview", json=ISSUE).status_code == 200
    response = client.post("/tickets", json=ISSUE)
    assert response.status_code == 201
    item = response.json()
    assert item["created_by"] == me["id"]
    url = f"/tickets/{item['id']}"
    assert client.get(url).json()["history"][0]["actor"] == me["name"]
    assert client.put(url, json={"version": 1, "status": "IN_PROGRESS"}).status_code == 403
    login(client, "sam")
    assert client.get(url).status_code == 404


def test_delegated_request(client):
    employee = login(client)
    issue = dict(ISSUE, requester_code=employee["code"])
    assert client.post("/tickets", json=issue).status_code == 403
    staff = login(client, "support")
    assert client.post("/tickets", json=dict(issue, requester_code="bad")).status_code == 422
    ticket = client.post("/tickets", json=issue).json()
    url = f"/tickets/{ticket['id']}"
    assert client.get(url).json()["history"][0]["actor"] == staff["name"]
    login(client)
    assert client.get(url).json()["created_by"] == employee["id"]
    login(client, "sam")
    assert client.get(url).status_code == 404


def test_report_metrics(client):
    login(client, "admin")
    data = client.get("/reports/tickets").json()
    assert sum(data["volume"].values()) == data["total"]
    header = client.get("/reports/tickets?format=csv").text.splitlines()[0]
    assert "duration_seconds" in header and "sla_status" in header
    assert "deadline" not in header and "breached" not in header
