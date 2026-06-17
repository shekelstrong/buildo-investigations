"""Buildo Investigations API tests.

Run with: pytest tests/
"""
from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

os.environ["BUILDO_INV_DEV_KEY"] = "test-key"

from api.main import app  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def api_key() -> str:
    return "test-key"


def test_health(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "neo4j" in body


def test_root(client: TestClient) -> None:
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["service"] == "buildo-investigations"
    assert body["version"] == "0.1.0"


def test_lookup_unauthorized(client: TestClient) -> None:
    r = client.post("/api/v1/lookup", json={})
    assert r.status_code == 401


def test_lookup_empty_request(client: TestClient, api_key: str) -> None:
    r = client.post(
        "/api/v1/lookup",
        json={},
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 400


def test_lookup_by_inn(client: TestClient, api_key: str) -> None:
    r = client.post(
        "/api/v1/lookup",
        json={"inn": "7707083893"},
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 200
    body = r.json()
    assert len(body["entities"]) == 1
    assert body["entities"][0]["type"] == "company"
    assert "egrul" in body["sources_used"]


def test_lookup_by_email(client: TestClient, api_key: str) -> None:
    r = client.post(
        "/api/v1/lookup",
        json={"email": "test@example.com"},
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 200
    body = r.json()
    assert any(e["type"] == "email" for e in body["entities"])


def test_graph(client: TestClient, api_key: str) -> None:
    r = client.get(
        "/api/v1/graph/test-entity",
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["entity"] == "test-entity"
    assert "graph" in body


def test_audit(client: TestClient, api_key: str) -> None:
    r = client.post(
        "/api/v1/audit",
        json={"inn": "7707083893"},
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 200
    body = r.json()
    assert "risk_score" in body
    assert "generated_at" in body


def test_usage(client: TestClient, api_key: str) -> None:
    r = client.get(
        "/api/v1/usage",
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["tier"] == "free"
    assert "limit" in body
