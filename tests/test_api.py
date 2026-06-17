"""Buildo Investigations API tests.

Run with: pytest tests/

Unit tests mock external EGRUL API. Integration test (test_egrul_real_integration)
hits real egrul.nalog.ru — skipped by default, run with `--integration`.
"""
from __future__ import annotations

import os
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

os.environ["BUILDO_INV_DEV_KEY"] = "test-key"

from api.main import app  # noqa: E402
from connectors.egrul import EgrulRow  # noqa: E402


# -----------------------------------------------------------------------
# Fixtures
# -----------------------------------------------------------------------


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def api_key() -> str:
    return "test-key"


@pytest.fixture
def mock_sberbank_row() -> EgrulRow:
    return EgrulRow(
        inn="7707083893",
        name='ПУБЛИЧНОЕ АКЦИОНЕРНОЕ ОБЩЕСТВО "СБЕРБАНК РОССИИ"',
        ogrn="1027700132195",
        kpp="773601001",
        region="г. Москва",
        director="Греф Герман Оскарович",
        reg_date="16.08.2002",
        raw={"i": "7707083893", "n": "СБЕРБАНК", "o": "1027700132195"},
    )


@pytest.fixture
def mock_egrul_lookup(mock_sberbank_row):
    """Patches EgrulConnector.lookup to return Sberbank row without network."""
    with patch("api.main.egrul") as mock_egrul:
        mock_egrul.lookup = AsyncMock(return_value=[mock_sberbank_row])
        mock_egrul._client = None
        yield mock_egrul


# -----------------------------------------------------------------------
# Health / Root
# -----------------------------------------------------------------------


def test_health(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "neo4j" in body
    assert "egrul" in body


def test_root(client: TestClient) -> None:
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["service"] == "buildo-investigations"
    assert body["version"] == "0.2.0"
    assert "egrul" in body["connectors"]


# -----------------------------------------------------------------------
# Auth
# -----------------------------------------------------------------------


def test_lookup_unauthorized(client: TestClient) -> None:
    r = client.post("/api/v1/lookup", json={})
    assert r.status_code == 401


def test_egrul_lookup_unauthorized(client: TestClient) -> None:
    r = client.post("/api/v1/lookup/egrul?inn=7707083893")
    assert r.status_code == 401


# -----------------------------------------------------------------------
# Validation
# -----------------------------------------------------------------------


def test_lookup_empty_request(client: TestClient, api_key: str) -> None:
    r = client.post(
        "/api/v1/lookup",
        json={},
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 400


# -----------------------------------------------------------------------
# Multi-source lookup (with mocked EGRUL)
# -----------------------------------------------------------------------


def test_lookup_by_inn_returns_company_and_director(
    client: TestClient, api_key: str, mock_egrul_lookup: Any
) -> None:
    r = client.post(
        "/api/v1/lookup",
        json={"inn": "7707083893"},
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 200
    body = r.json()
    assert "egrul" in body["sources_used"]
    assert len(body["entities"]) == 2  # company + director person
    types = {e["type"] for e in body["entities"]}
    assert types == {"company", "person"}
    assert body["entities"][0]["value"] == "7707083893" or "СБЕРБАНК" in body["entities"][0]["value"]
    # Real relation between person and company
    assert any(rel["type"] == "director_of" for rel in body["relations"])


def test_lookup_by_inn_not_found(
    client: TestClient, api_key: str
) -> None:
    with patch("api.main.egrul") as mock_egrul:
        mock_egrul.lookup = AsyncMock(return_value=[])
        mock_egrul._client = None
        r = client.post(
            "/api/v1/lookup",
            json={"inn": "0000000000"},
            headers={"x-api-key": api_key},
        )
    assert r.status_code == 200
    body = r.json()
    assert any(e["attributes"].get("status") == "not_found" for e in body["entities"])


def test_lookup_by_email(client: TestClient, api_key: str) -> None:
    r = client.post(
        "/api/v1/lookup",
        json={"email": "test@example.com"},
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 200
    body = r.json()
    assert any(e["type"] == "email" for e in body["entities"])


# -----------------------------------------------------------------------
# Direct EGRUL endpoint
# -----------------------------------------------------------------------


def test_egrul_lookup_direct(
    client: TestClient, api_key: str, mock_egrul_lookup: Any
) -> None:
    r = client.post(
        "/api/v1/lookup/egrul?inn=7707083893",
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["found"] == 1
    assert body["source"] == "egrul.nalog.ru"
    assert body["entities"][0]["attributes"]["ogrn"] == "1027700132195"
    assert body["persons"][0]["value"] == "Греф Герман Оскарович"


# -----------------------------------------------------------------------
# Graph
# -----------------------------------------------------------------------


def test_graph(client: TestClient, api_key: str) -> None:
    r = client.get(
        "/api/v1/graph/test-entity",
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["entity"] == "test-entity"
    assert "graph" in body


# -----------------------------------------------------------------------
# Audit
# -----------------------------------------------------------------------


def test_audit_risk_known_company(
    client: TestClient, api_key: str, mock_egrul_lookup: Any
) -> None:
    r = client.post(
        "/api/v1/audit",
        json={"inn": "7707083893"},
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 200
    body = r.json()
    assert "risk_score" in body
    assert "recommendations" in body
    assert "generated_at" in body
    # Сбер найден → должны быть реальные рекомендации
    assert any("арбитраж" in rec.lower() for rec in body["recommendations"])


def test_audit_risk_unknown_company(
    client: TestClient, api_key: str
) -> None:
    with patch("api.main.egrul") as mock_egrul:
        mock_egrul.lookup = AsyncMock(return_value=[])
        mock_egrul._client = None
        r = client.post(
            "/api/v1/audit",
            json={"inn": "0000000000"},
            headers={"x-api-key": api_key},
        )
    assert r.status_code == 200
    body = r.json()
    # Не нашли → risk_score > 0, есть risk_factors
    assert body["risk_score"] >= 0.3
    assert any("ЕГРЮЛ" in f for f in body["risk_factors"])


# -----------------------------------------------------------------------
# Usage
# -----------------------------------------------------------------------


def test_usage(client: TestClient, api_key: str) -> None:
    r = client.get(
        "/api/v1/usage",
        headers={"x-api-key": api_key},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["tier"] == "free"
    assert "limit" in body


# -----------------------------------------------------------------------
# EGRUL connector unit tests
# -----------------------------------------------------------------------


def test_egrul_validate_inn() -> None:
    from connectors.egrul import EgrulConnector

    assert EgrulConnector._validate_inn("7707083893") == "7707083893"
    assert EgrulConnector._validate_inn("7707 083 893") == "7707083893"
    assert EgrulConnector._validate_inn("12345") is None
    assert EgrulConnector._validate_inn("") is None


def test_egrul_validate_ogrn() -> None:
    from connectors.egrul import EgrulConnector

    assert EgrulConnector._validate_ogrn("1027700132195") == "1027700132195"
    assert EgrulConnector._validate_ogrn("not-a-number") is None


def test_egrul_parse_row() -> None:
    from connectors.egrul import EgrulConnector

    row = EgrulConnector._parse_row(
        {"i": "7707083893", "n": "СБЕРБАНК", "o": "1027700132195", "g": "ПРЕЗИДЕНТ: Греф Герман", "rn": "г. Москва", "r": "16.08.2002"}
    )
    assert row.inn == "7707083893"
    assert row.director == "Греф Герман"
    assert row.region == "г. Москва"


# -----------------------------------------------------------------------
# INTEGRATION test — hits real egrul.nalog.ru. Skipped by default.
# -----------------------------------------------------------------------


@pytest.mark.skip(reason="integration test — requires network and 1+ second per run")
def test_egrul_real_integration() -> None:
    """Run with: pytest tests/test_api.py::test_egrul_real_integration -v --no-skip."""
    import asyncio
    from connectors.egrul import EgrulConnector

    async def run() -> list[EgrulRow]:
        c = EgrulConnector()
        try:
            return await c.lookup(inn="7707083893")
        finally:
            await c.close()

    rows = asyncio.run(run())
    assert len(rows) >= 1
    assert "СБЕРБАНК" in rows[0].name.upper()
    assert rows[0].ogrn == "1027700132195"
    assert rows[0].director is not None
