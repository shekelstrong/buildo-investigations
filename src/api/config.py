"""Buildo Investigations config (pydantic-settings)."""
from __future__ import annotations

import os

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
except ImportError:  # dev fallback — read from os.environ
    BaseSettings = object  # type: ignore[assignment,misc]
    SettingsConfigDict = None  # type: ignore[assignment,misc]


_DEFAULTS = {
    "environment": "local",
    "api_master_key": "",
    "neo4j_url": "bolt://localhost:7687",
    "neo4j_user": "neo4j",
    "neo4j_password": "",
    "redis_url": "redis://localhost:6379/0",
    "free_tier_quota": 100,
    "log_level": "INFO",
}


if BaseSettings is not object:
    class Settings(BaseSettings):
        environment: str = "local"
        api_master_key: str = ""
        neo4j_url: str = "bolt://localhost:7687"
        neo4j_user: str = "neo4j"
        neo4j_password: str = ""
        redis_url: str = "redis://localhost:6379/0"
        free_tier_quota: int = 100
        log_level: str = "INFO"

        model_config = SettingsConfigDict(env_file=".env", extra="ignore") if SettingsConfigDict else None  # type: ignore[assignment]


def get_settings():
    if BaseSettings is object:
        # Pure os.environ fallback (no pydantic validation)

        class _OsSettings:
            def __init__(self):
                for k, default in _DEFAULTS.items():
                    env_key = k.upper()
                    raw = os.getenv(env_key, default)
                    if k == "free_tier_quota":
                        raw = int(raw)
                    setattr(self, k, raw)

        return _OsSettings()
    return Settings()


settings = get_settings()

