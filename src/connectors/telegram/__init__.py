"""Telegram public connector — channels, posts, mentions.

Uses t.me/s/{channel} preview pages. No MTProto, no auth.
MVP: stub. Real impl in week 2.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class TelegramConnector:
    name = "telegram"

    async def lookup(self, telegram_username: str | None = None, full_name: str | None = None) -> list[dict]:
        if not telegram_username:
            return []
        logger.info(f"telegram.lookup({telegram_username=}) — STUB")
        return []

    async def close(self) -> None:
        pass
