"""Boundary and provider checks."""

import shutil
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests
from conftest import login

from app.main import app
from app.services.files import FileProcessingError, process
from app.services.reports import network_status, safe


@pytest.mark.parametrize(
    "failure,expected",
    [
        (requests.Timeout(), "Timed out"),
        (requests.ConnectionError(), "Connection unavailable"),
        (requests.HTTPError(), "HTTP error"),
        (ValueError(), "Invalid response"),
        (KeyError(), "Invalid response"),
        (TypeError(), "Invalid response"),
        (None, "Invalid response"),
    ],
)
def test_errors(monkeypatch, failure, expected):
    response = Mock()
    response.json.return_value = {}
    monkeypatch.setattr(requests, "get", Mock(return_value=response, side_effect=failure))
    assert network_status()["description"] == expected


def test_success(monkeypatch):
    response = Mock()
    response.json.return_value = {"status": {"indicator": "none", "description": "OK"}}
    monkeypatch.setattr(requests, "get", Mock(return_value=response))
    assert network_status()["available"]


@pytest.mark.parametrize("name", ["assets", "employees", "tickets"])
def test_process(name, tmp_path):
    path = Path("data/samples") / (name + ".txt")
    for i in range(2):
        shutil.copy(path, tmp_path)
        counts = process(tmp_path)[path.name]
        assert counts["accepted"] == 2 and counts["rejected"] >= 1
        assert counts["characters"] == len(path.read_text())
        assert counts["words"] == len(path.read_text().split())
        assert counts["lines"] == len(path.read_text().splitlines())
    assert len(list((tmp_path / "archive").iterdir())) == 2
    assert len((tmp_path / "runs.log").read_text().splitlines()) == 2


def test_bad_input(tmp_path):
    with pytest.raises(FileProcessingError):
        process(tmp_path)


@pytest.mark.parametrize("kind", ["tickets", "assets", "sla"])
def test_reports(client, kind):
    login(client)
    url = "/reports/" + kind
    assert client.get(url).status_code == 403
    login(client, "admin")
    result = client.get(url)
    assert result.status_code == 200, result.text
    assert result.json()["total"] == len(client.get(url + "?format=csv").text.splitlines()) - 1
    assert client.get(url + "?start=2100-01-01").json()["total"] == 0
    assert client.get(url + "?start=2026-01-01&end=2020-01-01").status_code == 422


def test_csv():
    assert safe("  =SUM(A1)") == "'  =SUM(A1)"


def test_openapi():
    paths = app.openapi()["paths"]
    pairs = Path("tests/required.txt").read_text().splitlines()
    assert len(set(pairs)) == 26
    for pair in pairs:
        method, path = pair.split()
        assert method.lower() in paths[path]
