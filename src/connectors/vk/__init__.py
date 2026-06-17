"""VKontakte connector — profiles, groups, posts.

OAuth token required (env VK_SERVICE_TOKEN). Without it, returns [].
MVP: stub. Real impl in week 2.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class VKConnector:
    name = "vk"

    def __init__(self, service_token: str = "") -> None:
        self.service_token = service_token

    async def lookup(self, vk_id: str | None = None, full_name: str | None = None) -> list[dict]:
        if not (vk_id or full_name):
            return []
        if not self.service_token:
            logger.warning("vk.lookup called without VK_SERVICE_TOKEN — skipping")
            return []
        logger.info(f"vk.lookup({vk_id=}, {full_name=}) — STUB")
        return []

    async def close(self) -> None:
        pass
