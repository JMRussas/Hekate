"""Hades admin API authentication checks; no services, workers or data stores start."""
import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


def load(name, monkeypatch):
    spec = importlib.util.spec_from_file_location(name, ROOT / "hades" / "server.py")
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def hades(monkeypatch):
    for var in ("HADES_TOKEN", "HADES_BIND", "HADES_CORS_ORIGINS"):
        monkeypatch.delenv(var, raising=False)
    return load("hades_auth_under_test", monkeypatch)


def test_health_is_open_and_reports_the_lock(hades):
    with TestClient(hades.app) as c:
        r = c.get("/health")
    assert r.status_code == 200
    assert r.json()["auth"] == "locked"


def test_without_a_configured_token_everything_else_is_locked(hades):
    with TestClient(hades.app) as c:
        assert c.get("/info").status_code == 503
        assert c.post("/exec", json={"command": "echo hi"}).status_code == 503
        assert c.post("/deploy").status_code == 503
        assert c.get("/services").status_code == 503


def test_a_configured_token_is_required_and_checked(hades, monkeypatch):
    monkeypatch.setattr(hades, "HADES_TOKEN", "correct-horse")
    with TestClient(hades.app) as c:
        assert c.get("/info").status_code == 401
        assert c.get("/info", headers={"Authorization": "Bearer wrong"}).status_code == 401
        assert c.get("/info", headers={"Authorization": "Basic correct-horse"}).status_code == 401
        ok = c.get("/info", headers={"Authorization": "Bearer correct-horse"})
        assert ok.status_code == 200
        assert ok.json()["port"] == hades.PORT
        assert c.get("/health").json()["auth"] == "token"


def test_default_bind_is_loopback_and_cors_is_closed(hades):
    assert hades.BIND_HOST == "127.0.0.1"
    assert hades.CORS_ORIGINS == []
    with TestClient(hades.app) as c:
        r = c.get("/health", headers={"Origin": "http://evil.example"})
    assert r.status_code == 200
    assert "access-control-allow-origin" not in r.headers
