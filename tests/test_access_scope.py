"""Authorization regressions through HTTP and the WebSocket delivery scope."""
from uuid import uuid4

import pytest
from starlette.websockets import WebSocketDisconnect

from app.api.live import check
from conftest import login
from test_tickets import story


def test_support_access_ends_at_resolution(client):
    owner = login(client)
    agent = login(client, "support")
    login(client, "admin")
    tag = "QA-" + uuid4().hex
    asset = client.post("/assets", json=dict(tag=tag, serial=tag, kind="Laptop",
        brand="QA", model="Lifecycle", purchased="2025-01-01")).json()
    path = f"/assets/{asset['id']}"
    assert client.post(path + "/assign", json=dict(employee_id=owner["id"], version=1)).status_code == 200
    login(client)
    ticket = client.post("/tickets", json=dict(story, asset_id=asset["id"])).json()
    url = f"/tickets/{ticket['id']}"
    login(client, "sam")
    for hidden in (url, "/tickets/2147483647"):
        assert client.get(hidden).status_code == 404
        assert client.get(hidden + "/history").json()["detail"] == "Ticket not found"
    login(client, "admin")
    assert client.post(url + "/assign", json=dict(assigned_to=agent["id"], version=1)).status_code == 200
    login(client, "support")
    token = client.cookies["desk"]
    change = dict(type="asset.changed", id=asset["id"])
    assert check(token, change) == change
    assert client.get(path).status_code == 200
    assert client.put(url, json=dict(status="IN_PROGRESS", version=2)).status_code == 200
    assert client.post(url + "/resolve", json=dict(version=3, resolution_summary="Repaired",
        problem_identified="Damaged cable", work_performed="Replaced cable",
        solution_applied="Connection restored")).status_code == 200
    for hidden in (path, "/assets/2147483647"):
        for suffix in ("", "/maintenance", "/history"):
            response = client.get(hidden + suffix)
            assert (response.status_code, response.json()["detail"]) == (404, "Asset not found")
    assert client.get("/assets", params={"q": tag}).json()["total"] == 0
    assert "device" not in client.get(url).json()
    assert check(token, change) == {}
    login(client)
    assert client.post(url + "/confirm-close", json={"version": 4}).status_code == 200
    login(client, "support")
    assert client.get(path).status_code == 404


@pytest.mark.parametrize("role", ["priya", "support"])
def test_role_and_session_boundaries(client, role):
    login(client, role)
    assert client.get("/users").status_code == 403
    for user_id in (1, 2147483647):
        response = client.get(f"/users/{user_id}")
        assert (response.status_code, response.json()["detail"]) == (404, "Record not found")
    client.headers["x-csrf-token"] = "invalid"
    assert client.post("/tickets", json=story).status_code == 403
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/events", headers={"origin": "https://example.org"}):
            pass
