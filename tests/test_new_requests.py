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
