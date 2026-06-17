"""Federal Tax Service (ФНС) ЕГРЮЛ/ЕГРИП connector.

Real implementation against public egrul.nalog.ru API.

API flow:
  1. POST / with query=ИНН&mode=all  → {t: token, captchaRequired: bool}
  2. GET  /search-result/{t}        → {rows: [{i: ИНН, n: name, o: ОГРН, ...}]}
  3. GET  /vyp-content/{t}/{id}     → XML выписка (big file, not in MVP scope)

No auth, no captcha for ИНН lookup. Public service.
"""
from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from typing import Any

import httpx

logger = logging.getLogger(__name__)

EGRUL_BASE = "https://egrul.nalog.ru"
DEFAULT_TIMEOUT = 10.0


@dataclass
class EgrulRow:
    """Single search result row from egrul.nalog.ru."""

    inn: str
    name: str
    ogrn: str
    kpp: str | None
    region: str | None
    director: str | None
    reg_date: str | None
    raw: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "inn": self.inn,
            "name": self.name,
            "ogrn": self.ogrn,
            "kpp": self.kpp,
            "region": self.region,
            "director": self.director,
            "reg_date": self.reg_date,
        }


class EgrulConnector:
    """EGRUL/ЕГРИП lookup — Federal Tax Service open data.

    Public API, no auth, no captcha for ИНН/ОГРН search.
    Free to use, ~1 req/sec rate-limit recommended.
    """

    name = "egrul"

    def __init__(self, timeout: float = DEFAULT_TIMEOUT) -> None:
        self.timeout = timeout
        self._client: httpx.AsyncClient | None = None
        self._lock = asyncio.Lock()
        self._last_request_at = 0.0
        self._min_interval = 1.1  # seconds — respect ФНС rate limit

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=EGRUL_BASE,
                timeout=self.timeout,
                headers={
                    "User-Agent": "Mozilla/5.0 (Buildo Investigations)",
                    "Origin": EGRUL_BASE,
                    "Referer": EGRUL_BASE + "/",
                },
            )
        return self._client

    async def _throttle(self) -> None:
        async with self._lock:
            now = asyncio.get_event_loop().time()
            wait = self._min_interval - (now - self._last_request_at)
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_request_at = asyncio.get_event_loop().time()

    @staticmethod
    def _validate_inn(inn: str) -> str | None:
        inn = re.sub(r"\D", "", inn or "")
        if len(inn) not in (10, 12):
            return None
        return inn

    @staticmethod
    def _validate_ogrn(ogrn: str) -> str | None:
        ogrn = re.sub(r"\D", "", ogrn or "")
        if len(ogrn) not in (13, 15):
            return None
        return ogrn

    async def _get_token(
        self, client: httpx.AsyncClient, query: str
    ) -> tuple[str, bool]:
        """POST egrul.nalog.ru/ — returns (token, captcha_required)."""
        await self._throttle()
        resp = await client.post(
            "/",
            data={"query": query, "mode": "all"},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        resp.raise_for_status()
        j = resp.json()
        return j["t"], bool(j.get("captchaRequired", False))

    async def _get_results(
        self, client: httpx.AsyncClient, token: str, max_wait: float = 6.0
    ) -> list[dict[str, Any]]:
        """GET /search-result/{token} — poll until status=ready or timeout."""
        deadline = asyncio.get_event_loop().time() + max_wait
        while asyncio.get_event_loop().time() < deadline:
            await self._throttle()
            resp = await client.get(f"/search-result/{token}")
            resp.raise_for_status()
            j = resp.json()
            status = j.get("status", "wait")
            rows = j.get("rows", [])
            if status == "ready" or rows:
                return rows
            if status in ("not_found", "error"):
                return []
            await asyncio.sleep(0.5)
        return []

    @staticmethod
    def _parse_row(row: dict[str, Any]) -> EgrulRow:
        # `g` field is "ДОЛЖНОСТЬ: ФИО" — extract director
        director = None
        g = row.get("g", "")
        if ":" in g:
            director = g.split(":", 1)[1].strip() or None

        return EgrulRow(
            inn=row.get("i", ""),
            name=row.get("n", ""),
            ogrn=row.get("o", ""),
            kpp=row.get("p") or None,
            region=row.get("rn") or None,
            director=director,
            reg_date=row.get("r") or None,
            raw=row,
        )

    async def lookup(
        self,
        inn: str | None = None,
        ogrn: str | None = None,
    ) -> list[EgrulRow]:
        """Lookup company by ИНН (10/12 digits) or ОГРН (13/15 digits).

        Returns list of EgrulRow (typically 1 match per ИНН).
        """
        query = self._validate_inn(inn or "") or self._validate_ogrn(ogrn or "")
        if not query:
            return []
        try:
            client = await self._get_client()
            token, captcha = await self._get_token(client, query)
            if captcha:
                logger.warning(f"egrul captcha required for {query} — skipping")
                return []
            rows = await self._get_results(client, token)
            return [self._parse_row(r) for r in rows]
        except httpx.HTTPError as e:
            logger.error(f"egrul HTTP error for {query}: {e}")
            return []
        except Exception as e:
            logger.error(f"egrul unexpected error for {query}: {type(e).__name__}: {e}")
            return []

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None
