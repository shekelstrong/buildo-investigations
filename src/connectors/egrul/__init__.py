"""Federal Tax Service (ФНС) ЕГРЮЛ/ЕГРИП connector.

Looks up company info by ИНН or ОГРН. Uses the public egrul.nalog.ru API.

MVP: stub. Real implementation in week 2.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class EgrulConnector:
    """EGRUL/ЕГРИП lookup — Federal Tax Service open data."""

    name = "egrul"

    async def lookup(self, inn: str | None = None, ogrn: str | None = None) -> list[dict]:
        """Lookup company by ИНН (10/12 digits) or ОГРН (13/15 digits).

        Returns list of company records (typically 1 match).
        """
        if not (inn or ogrn):
            return []
        logger.info(f"egrul.lookup(inn={inn}, ogrn={ogrn}) — STUB")
        # TODO week 2: real impl using https://egrul.nalog.ru/
        return []

    async def close(self) -> None:
        pass
