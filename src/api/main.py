"""Buildo Investigations API — MVP.

FastAPI + Neo4j + 3 коннектора (EGRUL/ФНС, VK, Telegram).
Auth: API key per tenant + Telegram initData for Mini App.
"""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query

from .config import settings
from .schemas import Entity, LookupRequest, LookupResponse, Relation

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Buildo Investigations API starting in {settings.environment} mode")
    try:
        from neo4j import GraphDatabase

        driver = GraphDatabase.driver(
            settings.neo4j_url,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )
        driver.verify_connectivity()
        logger.info("Neo4j connection OK")
        driver.close()
        neo4j_status = "ok"
    except Exception as e:
        logger.warning(f"Neo4j unreachable: {e} — running in mock mode")
        neo4j_status = f"down: {type(e).__name__}"
    app.state.neo4j_status = neo4j_status
    yield
    logger.info("Buildo Investigations API shutting down")


app = FastAPI(
    title="Buildo Investigations API",
    version="0.1.0",
    description="B2B OSINT-расследования на базе flowsint + российские коннекторы",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


async def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    """Verify tenant API key. MVP: shared key. Production: per-tenant keys."""
    expected = settings.api_master_key or os.getenv("BUILDO_INV_DEV_KEY", "dev-key")
    if not x_api_key or x_api_key != expected:
        raise HTTPException(status_code=401, detail="invalid api key")
    return x_api_key


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "service": "buildo-investigations",
        "version": "0.1.0",
        "status": "ok",
        "docs": "/docs",
    }


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check — verifies Neo4j connectivity."""
    return {
        "status": "ok",
        "neo4j": getattr(app.state, "neo4j_status", "unknown"),
    }


@app.post("/api/v1/lookup", response_model=LookupResponse)
async def lookup(
    req: LookupRequest,
    api_key: str = Depends(require_api_key),
) -> LookupResponse:
    """Multi-source entity lookup (MVP: returns mock data).

    Production: runs all enabled connectors in parallel, merges results
    into a Neo4j graph.
    """
    if not any([
        req.inn, req.ogrn, req.email, req.phone, req.full_name,
        req.telegram_username, req.vk_id,
    ]):
        raise HTTPException(
            status_code=400,
            detail=(
                "at least one field is required "
                "(inn/ogrn/email/phone/full_name/telegram_username/vk_id)"
            ),
        )

    entities: list[Entity] = []
    relations: list[Relation] = []
    sources: list[str] = []

    if req.inn or req.ogrn:
        entities.append(
            Entity(
                id=f"company-{req.inn or req.ogrn}",
                type="company",
                value=req.inn or req.ogrn or "",
                attributes={"status": "mock", "queried": "MVP"},
                sources=["egrul"],
            )
        )
        sources.append("egrul")
    if req.email:
        entities.append(
            Entity(
                id=f"email-{req.email}",
                type="email",
                value=req.email,
                sources=[],
            )
        )
    if req.phone:
        entities.append(
            Entity(
                id=f"phone-{req.phone}",
                type="phone",
                value=req.phone,
                sources=[],
            )
        )

    return LookupResponse(entities=entities, relations=relations, sources_used=sources)


@app.get("/api/v1/graph/{entity_value}")
async def get_graph(
    entity_value: str,
    depth: int = Query(default=2, ge=1, le=4),
    api_key: str = Depends(require_api_key),
) -> dict[str, Any]:
    """Build a graph around an entity, N hops deep. MVP: empty graph."""
    return {
        "entity": entity_value,
        "depth": depth,
        "graph": {"nodes": [], "edges": []},
        "status": "mock — neo4j not connected",
    }


@app.post("/api/v1/audit")
async def audit(
    req: LookupRequest,
    api_key: str = Depends(require_api_key),
) -> dict[str, Any]:
    """Full audit: lookup + graph + risk score. MVP: stub."""
    lookup_resp = await lookup(req, api_key=api_key)
    return {
        "lookup": lookup_resp.model_dump(),
        "risk_score": 0.0,
        "risk_factors": [],
        "recommendations": [
            "Подключите коннектор ФНС (egrul) — реализация на неделе 2",
            "Подключите коннектор ВК (vk) — реализация на неделе 2",
        ],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/usage")
async def usage(api_key: str = Depends(require_api_key)) -> dict[str, Any]:
    """Current tenant usage stats."""
    return {
        "tier": "free",
        "used": 0,
        "limit": settings.free_tier_quota,
        "reset_at": "2026-07-01T00:00:00Z",
    }
