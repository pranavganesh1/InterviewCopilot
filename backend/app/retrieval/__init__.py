"""Vector retrieval. Qdrant is derived data: every failure becomes an empty result."""

from qdrant_client import AsyncQdrantClient

from app.core.config import get_settings
from app.core.logging import get_logger
from app.flags import Flag, is_enabled
from app.retrieval._embed import embed
from app.retrieval._null import NullStore
from app.retrieval._qdrant import QdrantStore
from app.retrieval.contracts import Hit, VectorDoc

log = get_logger(__name__)

__all__ = [
    "Hit",
    "NullStore",
    "QdrantStore",
    "VectorDoc",
    "delete_where",
    "embed",
    "ensure_collections",
    "get_store",
    "search",
    "upsert",
]


async def _reachable(url: str) -> bool:
    key = get_settings().qdrant_api_key or None
    client = AsyncQdrantClient(url=url, api_key=key, timeout=2, check_compatibility=False)
    try:
        await client.get_collections()
        return True
    except Exception as exc:
        log.warning(
            "qdrant_unreachable",
            module="retrieval",
            error_class=exc.__class__.__name__,
        )
        return False
    finally:
        await client.close()


async def get_store() -> QdrantStore | NullStore:
    if not is_enabled(Flag.QDRANT_RETRIEVAL):
        return NullStore()
    settings = get_settings()
    if not await _reachable(settings.qdrant_url):
        return NullStore()
    key = settings.qdrant_api_key or None
    client = AsyncQdrantClient(
        url=settings.qdrant_url, api_key=key, timeout=5, check_compatibility=False
    )
    return QdrantStore(client)


async def _guarded(op):
    try:
        return await op
    except Exception as exc:
        log.warning(
            "retrieval_failed",
            module="retrieval",
            error_class=exc.__class__.__name__,
        )
        return None


async def upsert(docs: list[VectorDoc]) -> None:
    store = await get_store()
    await _guarded(store.upsert(docs))


async def search(collection: str, text: str, *, filters: dict, limit: int = 8) -> list[Hit]:
    store = await get_store()
    found = await _guarded(store.search(collection, text, filters=filters, limit=limit))
    return found if isinstance(found, list) else []


async def delete_where(collection: str, filters: dict) -> None:
    store = await get_store()
    await _guarded(store.delete_where(collection, filters))


async def ensure_collections() -> None:
    store = await get_store()
    await _guarded(store.ensure_collections())
