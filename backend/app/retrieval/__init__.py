"""Vector retrieval. Qdrant is derived data: every failure becomes an empty result."""

from qdrant_client import AsyncQdrantClient

from app.core.config import get_settings
from app.core.logging import get_logger
from app.flags import Flag, is_enabled
from app.llm_access import SYSTEM, Owner, require_owner
from app.retrieval._embed import embed, embeddings_available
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
    "embeddings_available",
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


async def reindex_all(page_size: int = 200) -> int:
    """Page concept nodes and vault items back into the vector store."""
    from sqlalchemy import select

    from app.db.sqlalchemy import SessionFactory
    from app.models.concept import ConceptNodeRow
    from app.models.vault import VaultItem

    stored = 0
    async with SessionFactory() as db:
        for model in (ConceptNodeRow, VaultItem):
            offset = 0
            while True:
                rows = (
                    (await db.execute(select(model).offset(offset).limit(page_size)))
                    .scalars()
                    .all()
                )
                if not rows:
                    break
                docs = [_reindex_doc(row) for row in rows]
                # Admin reindex after an embedding-model change: the system's admin key.
                await upsert(docs, user_id=SYSTEM)
                stored += len(docs)
                if len(rows) < page_size:
                    break
                offset += page_size
    return stored


def _reindex_doc(row):
    from app.retrieval.contracts import VectorDoc

    if hasattr(row, "node_id"):
        return VectorDoc(
            id=f"{row.track_id}:{row.node_id}",
            collection="concepts",
            text=row.name,
            payload={
                "track_id": str(row.track_id),
                "node_id": row.node_id,
                "key": row.key,
                "area": row.area,
                "bar_depth": row.bar_depth,
            },
        )
    return VectorDoc(
        id=str(row.id),
        collection="vault_items",
        text=row.title,
        payload={"user_id": str(row.user_id)},
    )


async def ensure_collections() -> None:
    store = await get_store()
    await _guarded(store.ensure_collections())
