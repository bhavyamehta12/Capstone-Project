"""PostgreSQL custody proofs."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from conftest import login
from sqlalchemy import select, update

from app.database import Session
from app.models import Custody, Device, User
from app.services import assets as svc
from app.services.core import write
from app.utils.errors import Problem


@pytest.mark.parametrize("cls", list(svc.kinds.values()))
def test_contract(cls):
    item = cls(svc.Specs("Test", "Desk"))
    assert isinstance(item, svc.Asset) and len(item.checklist()) >= 3


def test_inventory(client):
    login(client, "sam")
    assert all(i["tag"] != "LAP-1023" for i in client.get("/assets").json()["items"])
    assert client.post("/assets", json={}).status_code == 403


def test_race(client):
    me = login(client, "admin")
    item = client.get("/assets?q=LAP-1023").json()["items"][0]
    url = "/assets/" + str(item["id"])
    users = [user for code in ("EMP-102", "EMP-103")
             for user in client.get("/users", params={"role": "EMPLOYEE", "q": code}).json()["items"]
             if user["code"] == code]
    priya = next(x["id"] for x in users if x["code"] == "EMP-102")
    sam = next(x["id"] for x in users if x["code"] == "EMP-103")

    def refresh():
        return client.get(url).json()

    def release(d):
        return client.post(
            url + "/return", json=dict(assignment_id=d["assignment_id"], version=d["version"])
        )

    if item["status"] == "ASSIGNED":
        assert client.delete(url + "?version=" + str(item["version"])).status_code == 409
        assert release(item).status_code == 200
        assert release(item).status_code == 409
    current = refresh()
    barrier = Barrier(2, timeout=8)
    with Session.begin() as db:
        other = db.scalar(select(User).where(User.code == "QA-ADMIN"))
        if not other:
            from app.services.accounts import dummy

            other = User(
                name="QA Admin",
                email="qa-admin@assetdesk.example",
                code="QA-ADMIN",
                role="ADMIN",
                password_hash=dummy,
            )
            db.add(other)
        other.active = True
        db.flush()
        other_id = other.id

    def attempt(employee):
        with Session() as db:
            actor = db.get(User, me["id"] if employee == priya else other_id)
            barrier.wait()
            try:
                write(
                    db,
                    actor,
                    svc.assign_asset,
                    item["id"],
                    svc.Assign(employee_id=employee, version=current["version"]),
                )
            except Problem as exc:
                return exc.status
            return 200

    try:
        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(attempt, [priya, sam])) == [200, 409]
    finally:
        with Session.begin() as db:
            db.get(User, other_id).active = False
    assert sum(not h["end"] for h in refresh()["history"]) == 1
    item = refresh()
    assert (
        client.post(
            url + "/return", json={"version": item["version"], "assignment_id": -1}
        ).status_code
        == 409
    )
    for target in [sam, priya]:
        item = refresh()
        if item["holder"] != next(u["name"] for u in users if u["id"] == target):
            assert (
                client.post(
                    url + "/transfer",
                    json=dict(reason="Custody test",
                        version=item["version"],
                        employee_id=target,
                        assignment_id=item["assignment_id"],
                    ),
                ).status_code
                == 200
            )
    assert refresh()["holder"] == "Priya Sharma"


def test_repair(client):
    login(client, "admin")
    item = client.get("/assets?q=MON-310").json()["items"][0]
    for status in ("UNDER_REPAIR", "AVAILABLE"):
        result = client.put(
            "/assets/" + str(item["id"]),
            json=dict(
                status=status,
                brand=item["brand"],
                model=item["model"],
                version=item["version"],
            ),
        )
        assert result.status_code == 200
        item = result.json()

@pytest.mark.parametrize("role", ["support", "admin"])
def test_staff_custody_visibility(client, role):
    from uuid import uuid4
    holder = login(client, role)
    login(client, "admin")
    tag = "QA-" + uuid4().hex
    item = client.post("/assets", json=dict(tag=tag, serial=tag, kind="Laptop",
        brand="QA", model="Scope", purchased="2025-01-01")).json()
    path = f"/assets/{item['id']}"
    assigned = client.post(path + "/assign", json=dict(employee_id=holder["id"],
        version=item["version"])).json()
    login(client, role)
    assert client.get(path).status_code == 200
    assert client.get("/assets", params={"holder_id": holder["id"], "q": tag}).json()["total"] == 1
    login(client, "priya")
    assert client.get(path).status_code == 404
    assert client.get("/assets", params={"holder_id": holder["id"]}).status_code == 403
    login(client, "admin")
    assert client.post(path+"/return", json=dict(assignment_id=assigned["assignment_id"],
        version=assigned["version"])).status_code == 200
