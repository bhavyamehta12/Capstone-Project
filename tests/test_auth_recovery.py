"""Public recovery through a captured mailbox, with private synthetic QA accounts."""
import re
import secrets
from uuid import uuid4

from app.services import recovery
from conftest import login


def test_recovery(client, monkeypatch):
    sent = []
    monkeypatch.setattr(recovery, "deliver", lambda email, subject, content: sent.append(content))
    email = f"{uuid4().hex}@example.org"
    password = secrets.token_urlsafe(20)
    form = {"email": email}
    request = lambda: client.post("/auth/forgot-password", json=form)

    # Unknown email -> 202, no delivery attempted
    unknown = request()
    assert unknown.status_code == 202 and not sent

    # Create the account as admin
    login(client, "admin")
    assert client.post("/auth/register", json=form).status_code == 403
    assert client.post("/users", json=dict(form, name="Recovery QA", password=password,
                                          role="EMPLOYEE")).status_code == 201
    assert client.post("/auth/login", json=dict(form, password=password)).status_code == 200

    # Known email -> 202, rate limited to 3 deliveries per hour
    for _ in range(4):
        assert request().json() == unknown.json()
    assert len(sent) == 3

    # Extract the OTP code from the latest delivery email (matches the unused token)
    code = re.search(r"code is (\d{6})", sent[-1]).group(1)
    assert code is not None

    # Verify the code -> receive a grant token
    verify = client.post("/auth/verify-recovery-code", json={"email": email, "code": code})
    assert verify.status_code == 200, verify.json()
    grant = verify.json()["token"]

    # Reset with an invalid token -> 400 (token format valid, but no matching record)
    assert client.post("/auth/reset-password", json={
        "token": secrets.token_urlsafe(32), "password": password, "confirm_password": password
    }).status_code == 400

    # Password mismatch -> 422
    assert client.post("/auth/reset-password", json={
        "token": grant, "password": password, "confirm_password": "different"
    }).status_code == 422

    # Reset with valid grant token -> 204, using a new password
    new_password = secrets.token_urlsafe(20)
    assert client.post("/auth/reset-password", json={
        "token": grant, "password": new_password, "confirm_password": new_password
    }).status_code == 204

    # Reset with already-used grant token -> 400
    assert client.post("/auth/reset-password", json={
        "token": grant, "password": new_password, "confirm_password": new_password
    }).status_code == 400

    # Old password no longer works; new password works
    assert client.post("/auth/login", json=dict(form, password=password)).status_code == 401
    assert client.post("/auth/login", json=dict(form, password=new_password)).status_code == 200


def test_admin_reset_password(client):
    login(client, "admin")
    email = f"{uuid4().hex}@example.org"
    old = secrets.token_urlsafe(16)
    created = client.post(
        "/users",
        json={"email": email, "name": "Reset QA", "password": old, "role": "EMPLOYEE"},
    )
    assert created.status_code == 201
    user_id = created.json()["id"]
    new = secrets.token_urlsafe(16)
    response = client.post(
        f"/users/{user_id}/reset-password",
        json={"password": new, "reason": "Administrative reset test", "version": created.json()["version"]},
    )
    assert response.status_code == 200
    assert "temporary_password" not in response.json()
    assert client.post("/auth/login", json={"email": email, "password": old}).status_code == 401
    assert client.post("/auth/login", json={"email": email, "password": new}).status_code == 200
