"""Federal Bailiff Service (ФССП) connector — enforcement proceedings.

Public API: https://fssp.gov.ru/iss/ip/
MVP: stub. Real impl in week 3.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class FsspConnector:
    name = "fssp"

    async def lookup(self, full_name: str | None = None, inn: str | None = None) -> list[dict]:
        if not (full_name or inn):
            return []
        logger.info(f"fssp.lookup({full_name=}, {inn=}) — STUB")
        return []

    async def close(self) -> None:
        pass
