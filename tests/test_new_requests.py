from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import select

from app.database import Session
from app.models import Custody, User
from app.services import assets
from app.services.accounts import dummy
from app.services.core import write
from app.utils.errors import Problem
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
    admin = login(client,"admin")
    if role == "support" and decision == "APPROVED":
        race_approvals(ident, admin["id"], asset, user["id"])
    else:
        assert client.post(url,json=body).status_code == 200
    assert client.post(url,json=body).status_code == 409
    login(client,role)
    owned = client.get("/assets",params=dict(holder_id=user["id"],q=tag)).json()["items"]
    assert bool(owned) == (decision=="APPROVED")


def race_approvals(request_id, admin_id, asset_id, employee_id):
    barrier = Barrier(2, timeout=10)
    with Session.begin() as db:
        other = User(name="Approval tester", role="ADMIN", code="QA-" + uuid4().hex[:8],
                     email=uuid4().hex + "@example.invalid",
                     password_hash=dummy)
        db.add(other)
        db.flush()
        other_id = other.id

    def approve(actor_id):
        with Session() as db:
            actor = db.get(User, actor_id)
            decision = assets.ReturnRequestDecision(decision="APPROVED", decision_note="Reviewed")
            barrier.wait()
            try:
                write(db, actor, assets.decide_asset_request, request_id, decision)
            except Problem as exc:
                return exc.status
            return 200

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(approve, [admin_id, other_id])) == [200, 409]
        with Session() as db:
            assert db.scalars(select(Custody.employee_id).where(
                Custody.asset_id == asset_id,
            )).all() == [employee_id]
    finally:
        with Session.begin() as db:
            db.get(User, other_id).active = False
