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
    login(client, "admin")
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
        == 403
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
    assert client.get("/users/1").status_code == 404
    assert (
        client.put(
            "/users/1", json={"name": "Test", "role": "ADMIN", "active": True, "version": 1}
        ).status_code
        == 404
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
