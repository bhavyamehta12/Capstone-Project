"""Identity boundary."""

from datetime import timedelta

import pytest
from conftest import login
from sqlalchemy import update

from app.database import Session
from app.models import Login
from app.services.accounts import digest, now


def test_ready(client):
    assert client.get("/health/ready").status_code == 200


def test_missing(client):
    assert client.get("/auth/me").status_code == 401


def test_wrong(client):
    assert (
        client.post(
            "/auth/login", json={"email": "x@example.org", "password": "invalid"}
        ).status_code
        == 401
    )


def test_escalation(client):
    assert (
        client.post(
            "/auth/register",
            json={
                "name": "A",
                "email": "a@example.org",
                "password": "x" * 12,
                "role": "ADMIN",
            },
        ).status_code
        == 422
    )


def test_logout(client):
    login(client)
    assert client.post("/auth/logout").status_code == 204
    assert client.get("/auth/me").status_code == 401


def test_expiry(client):
    login(client)
    with Session.begin() as db:
        db.execute(
            update(Login)
            .where(Login.digest == digest(client.cookies["desk"]))
            .values(expires=now() - timedelta(seconds=1))
        )
    assert client.get("/auth/me").status_code == 401


def test_csrf(client):
    login(client)
    client.headers.pop("x-csrf-token")
    assert client.post("/auth/logout").status_code == 403


def test_scoped(client):
    login(client, "sam")
    assert client.get("/users/1").status_code == 403
    assert (
        client.put(
            "/users/1", json={"name": "Test", "role": "ADMIN", "active": True, "version": 1}
        ).status_code
        == 403
    )


def test_last_admin(client):
    me = login(client, "admin")
    assert (
        client.delete("/users/" + str(me["id"]), params={"version": me["version"]}).status_code
        == 409
    )


def test_origin(client):
    login(client)
    assert (
        client.post("/auth/logout", headers={"origin": "https://example.org"}).status_code
        == 403
    )


def test_password_reset_no_temporary_password(client):
    """Password reset must not return a generated temporary password in the API response."""
    login(client, "admin")
    # Create a test employee
    res = client.post(
        "/auth/register",
        json={"name": "Reset User", "email": "reset@example.org", "password": "SecurePass12!"},
    )
    assert res.status_code == 201, res.text
    user_id = res.json()["id"]

    # Admin resets password without providing one
    res = client.put(
        f"/users/{user_id}/reset-password",
        json={"reason": "Forgot password", "version": 1},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert "temporary_password" not in body, "Temporary password must not be in API response"
    assert body["must_change_password"] is True

    # Old session is revoked
    assert client.get("/auth/me").status_code == 401

    # Admin providing a password explicitly still works
    res = client.put(
        f"/users/{user_id}/reset-password",
        json={"reason": "Set known password", "password": "NewSecurePass12!", "version": 2},
    )
    assert res.status_code == 200, res.text
    assert "temporary_password" not in res.json()
