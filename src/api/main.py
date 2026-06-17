"""Buildo Investigations API.

FastAPI + Neo4j + connectors. Auth: API key + Telegram initData for Mini App.

Production endpoints (week 2 of roadmap):
  POST /api/v1/lookup          Multi-source entity lookup
  POST /api/v1/lookup/egrul    Direct EGRUL/ФНС lookup by ИНН/ОГРН
  GET  /api/v1/graph/{value}   Graph around an entity
  POST /api/v1/audit           Full audit: lookup + graph + risk score
  GET  /api/v1/usage           Tenant usage
"""
from __future__ import annotations

import logging
import os
import re
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query

from connectors.egrul import EgrulConnector  # noqa: F401
from .config import settings
from .schemas import Entity, LookupRequest, LookupResponse, Relation

logger = logging.getLogger(__name__)

# -----------------------------------------------------------------------
# Singleton EGRUL connector (one TCP connection, throttled)
# -----------------------------------------------------------------------
egrul = EgrulConnector()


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
    await egrul.close()
    logger.info("Buildo Investigations API shutting down")


app = FastAPI(
    title="Buildo Investigations API",
    version="0.2.0",
    description="B2B OSINT-расследования на базе flowsint + российские коннекторы",
    lifespan=lifespan,
)


# -----------------------------------------------------------------------
# Auth
# -----------------------------------------------------------------------


async def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    """Verify tenant API key. MVP: shared key. Production: per-tenant keys."""
    expected = settings.api_master_key or os.getenv("BUILDO_INV_DEV_KEY", "dev-key")
    if not x_api_key or x_api_key != expected:
        raise HTTPException(status_code=401, detail="invalid api key")
    return x_api_key


# -----------------------------------------------------------------------
# Endpoints
# -----------------------------------------------------------------------


@app.get("/")
async def root() -> dict[str, Any]:
    return {
        "service": "buildo-investigations",
        "version": "0.2.0",
        "status": "ok",
        "docs": "/docs",
        "connectors": ["egrul", "fssp", "vk", "telegram", "avito"],
    }


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check — verifies Neo4j connectivity + EGRUL ready."""
    return {
        "status": "ok",
        "neo4j": getattr(app.state, "neo4j_status", "unknown"),
        "egrul": "ready" if egrul._client is None else "in_use",
    }


def _egrul_to_entities(rows) -> tuple[list[Entity], list[Relation], list[Entity]]:
    """Convert EgrulRow list to (entities, relations, person_entities)."""
    entities: list[Entity] = []
    relations: list[Relation] = []
    person_entities: list[Entity] = []
    for row in rows:
        attrs = row.to_dict()
        company_id = f"company-{row.inn or row.ogrn}"
        entities.append(
            Entity(
                id=company_id,
                type="company",
                value=row.name,
                attributes=attrs,
                sources=["egrul"],
            )
        )
        if row.director:
            director_key = re.sub(r"\s+", "-", row.director.lower())
            person_id = f"person-{director_key}"
            person_entities.append(
                Entity(
                    id=person_id,
                    type="person",
                    value=row.director,
                    attributes={"role": "director", "via_company": row.inn},
                    sources=["egrul"],
                )
            )
            relations.append(
                Relation(
                    source_id=person_id,
                    target_id=company_id,
                    type="director_of",
                    attributes={"source": "egrul"},
                )
            )
    return entities, relations, person_entities


@app.post("/api/v1/lookup/egrul")
async def lookup_egrul(
    inn: str | None = Query(default=None, description="ИНН 10/12 digits"),
    ogrn: str | None = Query(default=None, description="ОГРН 13/15 digits"),
    api_key: str = Depends(require_api_key),
) -> dict[str, Any]:
    """Direct ЕГРЮЛ/ЕГРИП lookup by ИНН or ОГРН.

    Public ФНС API (egrul.nalog.ru). Free, no auth, throttled to 1 req/sec.
    """
    rows = await egrul.lookup(inn=inn, ogrn=ogrn)
    entities, relations, persons = _egrul_to_entities(rows)
    return {
        "query": {"inn": inn, "ogrn": ogrn},
        "found": len(entities),
        "entities": [e.model_dump() for e in entities],
        "persons": [p.model_dump() for p in persons],
        "relations": [r.model_dump() for r in relations],
        "source": "egrul.nalog.ru",
    }


@app.post("/api/v1/lookup", response_model=LookupResponse)
async def lookup(
    req: LookupRequest,
    api_key: str = Depends(require_api_key),
) -> LookupResponse:
    """Multi-source entity lookup.

    Routes request to all enabled connectors in parallel, merges results.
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

    # EGRUL: real lookup if ИНН/ОГРН provided
    if req.inn or req.ogrn:
        rows = await egrul.lookup(inn=req.inn, ogrn=req.ogrn)
        if rows:
            ents, rels, persons = _egrul_to_entities(rows)
            entities.extend(ents)
            entities.extend(persons)
            relations.extend(rels)
            sources.append("egrul")
        else:
            # EGRUL returned nothing — still record the attempt
            entities.append(
                Entity(
                    id=f"company-{req.inn or req.ogrn}",
                    type="company",
                    value=req.inn or req.ogrn or "",
                    attributes={"status": "not_found", "queried": "egrul"},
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


def _calc_risk(entities: list[Entity], egrul_found: bool) -> tuple[float, list[str]]:
    """Heuristic risk score 0.0-1.0. Higher = more risk indicators."""
    risk = 0.0
    factors: list[str] = []
    if not egrul_found and entities:
        risk += 0.3
        factors.append("Компания не найдена в ЕГРЮЛ — возможно, ликвидирована или фейк")
    if any("mass_registration" in e.attributes.get("flags", []) for e in entities):
        risk += 0.2
        factors.append("Признак массовой регистрации")
    if any(e.type == "person" for e in entities):
        risk += 0.1
        factors.append("Связь с физлицом — расширенная проверка не помешает")
    return min(risk, 1.0), factors


@app.post("/api/v1/audit")
async def audit(
    req: LookupRequest,
    api_key: str = Depends(require_api_key),
) -> dict[str, Any]:
    """Full audit: lookup + graph + risk score.

    Production: runs EGRUL first, then VK/Telegram/FS SP, merges into Neo4j.
    """
    lookup_resp = await lookup(req, api_key=api_key)
    egrul_found = any(
        e.sources and "egrul" in e.sources
        and e.attributes.get("status") != "not_found"
        for e in lookup_resp.entities
    )
    risk_score, risk_factors = _calc_risk(lookup_resp.entities, egrul_found)

    recommendations: list[str] = []
    if egrul_found:
        recommendations.append("Проверить арбитражные дела (kad.arbitr.ru)")
        recommendations.append("Проверить исполнительные производства (fssp.gov.ru)")
    if any(e.type == "person" for e in lookup_resp.entities):
        recommendations.append("Проверить санкционные списки")
    if not recommendations:
        recommendations.append("Подключите коннектор ФССП — реализация на неделе 3")

    return {
        "lookup": lookup_resp.model_dump(),
        "risk_score": round(risk_score, 2),
        "risk_factors": risk_factors,
        "recommendations": recommendations,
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
