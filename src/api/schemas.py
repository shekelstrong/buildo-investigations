"""Pydantic schemas for Buildo Investigations API."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class Entity(BaseModel):
    id: str
    type: str  # company, person, email, phone, telegram, vk
    value: str
    attributes: dict[str, Any] = Field(default_factory=dict)
    sources: list[str] = Field(default_factory=list)


class Relation(BaseModel):
    source_id: str
    target_id: str
    type: str  # owns, works_at, related_to, etc.
    attributes: dict[str, Any] = Field(default_factory=dict)


class LookupRequest(BaseModel):
    """Multi-source lookup request.

    At least one field is required. Multiple fields are merged.
    """

    inn: str | None = Field(default=None, description="Company tax ID (10/12 digits)")
    ogrn: str | None = Field(default=None, description="Company registration number")
    email: str | None = None
    phone: str | None = None
    full_name: str | None = None
    telegram_username: str | None = None
    vk_id: str | None = None


class LookupResponse(BaseModel):
    entities: list[Entity]
    relations: list[Relation]
    sources_used: list[str]


class AuditRequest(LookupRequest):
    """Same as LookupRequest — kept separate for API stability."""


class AuditResponse(BaseModel):
    lookup: LookupResponse
    risk_score: float
    risk_factors: list[str]
    recommendations: list[str]
    generated_at: str
