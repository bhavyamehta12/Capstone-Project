"""Integration tests may only use the private loopback QA instance."""

import os

os.environ["APP_ENV"] = "qa"
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

cfg = settings()
if (cfg.APP_ENV, cfg.DB_NAME, cfg.DB_PORT, cfg.DB_HOST) != (
    "qa",
    "assetdesk_qa",
    55432,
    "127.0.0.1",
):
    raise RuntimeError("Refusing non-local QA target")


@pytest.fixture
def client():
    with TestClient(app, headers={"origin": cfg.ORIGIN}) as web:
        yield web


def login(web, role="priya"):
    data = json.loads(Path(".local/qa-accounts.json").read_text())[role]
    res = web.post("/auth/login", json=data)
    assert res.status_code == 200, res.text
    web.headers["x-csrf-token"] = res.json()["csrf"]
    return res.json()
