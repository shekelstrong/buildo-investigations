"""Buildo Investigations connectors package.

Each connector is a Python module under this package:
- egrul — Federal Tax Service company registry (free, no auth)
- fssp — Federal Bailiff Service enforcement proceedings (free, no auth)
- vk   — VKontakte profiles/groups (OAuth, requires token)
- telegram — public Telegram channels/posts (no auth, public preview)
- avito — Avito listings/sellers (no public API; scraping)

All connectors implement the same interface:

```python
class Connector:
    name: str = "connector-name"
    async def lookup(self, request: LookupRequest) -> list[Entity]:
        ...
    async def close(self) -> None:
        ...
```
"""
from .egrul import EgrulConnector
from .fssp import FsspConnector
from .telegram import TelegramConnector
from .vk import VKConnector

__all__ = [
    "EgrulConnector",
    "FsspConnector",
    "TelegramConnector",
    "VKConnector",
    "get_neo4j_status",
    "get_redis_status",
    "run_lookup",
]


async def run_lookup(request):  # type: ignore[no-untyped-def]
    """Fan out lookup across all connectors. MVP: returns empty list."""
    # Production implementation goes here in week 2
    from ..api.schemas import Entity, Relation
    return [], [], []


def get_neo4j_status() -> str:
    return "not implemented in MVP"


def get_redis_status() -> str:
    return "not implemented in MVP"
