"""Vector retrieval. Qdrant is derived data: every failure becomes an empty result."""

from qdrant_client import AsyncQdrantClient

from app.core.config import get_settings
from app.core.logging import get_logger
from app.flags import Flag, is_enabled
from app.llm_access import Owner, require_owner
from app.retrieval._embed import embed, embeddings_available
from app.retrieval._null import NullStore
from app.retrieval._qdrant import QdrantStore
from app.retrieval._reindex import MAX_ATTEMPTS as REINDEX_MAX_ATTEMPTS
from app.retrieval._reindex import (
    ReindexState,
    get_reindex_state,
    request_reindex,
    run_reindex_step,
)
from app.retrieval.contracts import Hit, VectorDoc

log = get_logger(__name__)

__all__ = [
    "REINDEX_MAX_ATTEMPTS",
    "Hit",
    "NullStore",
    "QdrantStore",
    "ReindexState",
    "VectorDoc",
    "delete_where",
    "embed",
    "embeddings_available",
    "ensure_collections",
    "get_reindex_state",
    "get_store",
    "request_reindex",
    "run_reindex_step",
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


async def get_store(owner: Owner | None = None) -> QdrantStore | NullStore:
    """The vector store. Pass the ``owner`` (user id or ``SYSTEM``) of an embedding call:
    without a usable embedding key for them the store degrades to empty results, like an
    unreachable Qdrant. Operations that embed nothing (delete, ensure) pass no owner."""
    if not is_enabled(Flag.QDRANT_RETRIEVAL):
        return NullStore()
    if owner is not None and not await embeddings_available(owner):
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


async def upsert(docs: list[VectorDoc], *, user_id: Owner) -> None:
    """Embed and store ``docs`` with the owner's embedding key (or SYSTEM's admin key)."""
    store = await get_store(require_owner(user_id))
    await _guarded(store.upsert(docs, user_id=user_id))


async def search(
    collection: str, text: str, *, filters: dict, user_id: Owner, limit: int = 8
) -> list[Hit]:
    store = await get_store(require_owner(user_id))
    found = await _guarded(
        store.search(collection, text, filters=filters, limit=limit, user_id=user_id)
    )
    return found if isinstance(found, list) else []


async def delete_where(collection: str, filters: dict) -> None:
    store = await get_store()
    await _guarded(store.delete_where(collection, filters))


async def ensure_collections() -> None:
    store = await get_store()
    await _guarded(store.ensure_collections())
