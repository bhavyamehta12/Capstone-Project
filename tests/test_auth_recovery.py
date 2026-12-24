"""Public recovery through a captured mailbox, with private synthetic QA accounts."""
import secrets
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import select

from app.database import Session
from app.models import PasswordResetToken
from app.services import recovery
from app.services.accounts import now, digest
from conftest import login


def test_recovery(client, monkeypatch):
    sent = []
    monkeypatch.setattr(recovery, "deliver", lambda email, token: sent.append(token))
    email = f"{uuid4().hex}@example.org"
    password = secrets.token_urlsafe(20)
    form = {"email": email}
    request = lambda: client.post("/auth/forgot-password", json=form)
    unknown = request()
    assert unknown.status_code == 202 and not sent
    login(client, "admin")
    assert client.post("/auth/register", json=form).status_code == 403
    assert client.post("/users", json=dict(form, name="Recovery QA", password=password,
                                          role="EMPLOYEE")).status_code == 201
    assert client.post("/auth/login", json=dict(form, password=password)).status_code == 200
    for _ in range(4):
        assert request().json() == unknown.json()
    assert len(sent) == 3
    replacement = secrets.token_urlsafe(20)
    def reset(token, confirm=replacement):
        return client.post("/auth/reset-password", json=dict(token=token, password=replacement,
                                                           confirm_password=confirm))
    with Session.begin() as db:
        row = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == digest(sent[0])))
        row.expires_at = now() - timedelta(seconds=1)
    assert reset(sent[0]).status_code == 400
    assert reset(sent[1], password).status_code == 422
    assert reset(sent[1]).status_code == 204
    assert reset(sent[1]).status_code == reset(sent[2]).status_code == 400
    assert client.get("/auth/me").status_code == 401
    assert client.post("/auth/login", json=dict(form, password=password)).status_code == 401
    assert client.post("/auth/login", json=dict(form, password=replacement)).status_code == 200
