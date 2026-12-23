import pytest
from conftest import login
from uuid import uuid4


@pytest.mark.parametrize("role,decision", [("support","APPROVED"),("priya","APPROVED"),("priya","REJECTED")])
def test_request(client, role, decision):
    login(client,"admin")
    tag = "QA-" + uuid4().hex[:10]
    created = client.post("/assets",json=dict(kind="Laptop",brand="QA",model="Request",tag=tag,serial=tag,purchased="2025-01-01"))
    assert created.status_code == 201, created.text
    asset = created.json()["id"]
    user = login(client,role)
    assert asset in [a["id"] for a in client.get("/requestable-assets").json()]
    response = client.post("/asset-requests",json=dict(asset_id=asset,reason="New starter"))
    assert response.status_code == 201, response.text
    ident = response.json()["id"]
    url = f"/asset-requests/{ident}/decision"
    body = dict(decision=decision,decision_note="Reviewed")
    assert client.post(url,json=body).status_code == 403
    login(client,"sam")
    assert ident not in [r["id"] for r in client.get("/asset-requests").json()["items"]]
    login(client,"admin")
    assert client.post(url,json=body).status_code == 200
    assert client.post(url,json=body).status_code == 409
    login(client,role)
    owned = client.get("/assets",params=dict(holder_id=user["id"],q=tag)).json()["items"]
    assert bool(owned) == (decision=="APPROVED")


def test_asset_request_decision_concurrency(client):
    """Two concurrent decisions on the same asset request: exactly one succeeds."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from app.database import Session
    from app.models import User
    from app.services import assets as svc
    from app.services.core import write
    from app.utils.errors import Problem

    login(client, "admin")
    tag = "QA-CONC-" + uuid4().hex[:8]
    created = client.post("/assets", json=dict(
        kind="Laptop", brand="QA", model="Concurrency", tag=tag, serial=tag, purchased="2025-01-01"
    ))
    assert created.status_code == 201, created.text
    asset_id = created.json()["id"]

    login(client, "priya")
    req = client.post("/asset-requests", json=dict(asset_id=asset_id, reason="Concurrency test"))
    assert req.status_code == 201, req.text
    request_id = req.json()["id"]

    login(client, "admin")
    admin_id = client.get("/auth/me").json()["id"]

    barrier = Barrier(2, timeout=8)

    def decide(decision):
        with Session() as db:
            actor = db.get(User, admin_id)
            barrier.wait()
            try:
                write(
                    db,
                    actor,
                    svc.decide_asset_request,
                    request_id,
                    svc.ReturnRequestDecision(decision=decision, decision_note="Concurrent decision"),
                )
            except Problem as exc:
                return exc.status
            return 200

    with ThreadPoolExecutor(2) as pool:
        results = sorted(pool.map(decide, ["APPROVED", "REJECTED"]))

    assert results == [200, 409], f"Expected one success and one conflict, got {results}"

    # The request must no longer be pending
    login(client, "admin")
    requests = client.get("/asset-requests").json()["items"]
    req_row = next(r for r in requests if r["id"] == request_id)
    assert req_row["status"] != "PENDING"
    assert req_row["decided_by"] is not None
