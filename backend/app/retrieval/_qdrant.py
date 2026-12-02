"""Qdrant adapter. Failures are logged by the package entrypoints, not raised."""

import uuid

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from app.core.config import get_settings
from app.llm_access import Owner
from app.retrieval._embed import embed
from app.retrieval.contracts import Hit, VectorDoc

_NAMESPACE = uuid.NAMESPACE_URL
_COLLECTIONS = ("concepts", "vault_items")


def point_id(collection: str, doc_id: str) -> str:
    return str(uuid.uuid5(_NAMESPACE, f"{collection}:{doc_id}"))


def _filter(filters: dict) -> Filter | None:
    must = [
        FieldCondition(key=key, match=MatchValue(value=value))
        for key, value in filters.items()
        if value is not None
    ]
    if not must:
        return None
    return Filter(must=must)


class QdrantStore:
    def __init__(self, client: AsyncQdrantClient) -> None:
        self._client = client

    async def ensure_collections(self) -> None:
        dim = get_settings().embedding_dim
        existing = {item.name for item in (await self._client.get_collections()).collections}
        for name in _COLLECTIONS:
            if name in existing:
                continue
            await self._client.create_collection(
                collection_name=name,
                vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
            )

    async def upsert(self, docs: list[VectorDoc], *, user_id: Owner | None = None) -> None:
        if not docs:
            return
        await self.ensure_collections()
        by_collection: dict[str, list[VectorDoc]] = {}
        for doc in docs:
            by_collection.setdefault(doc.collection, []).append(doc)
        for collection, group in by_collection.items():
            vectors = await embed([doc.text for doc in group], user_id=user_id)
            points = [
                PointStruct(
                    id=point_id(collection, doc.id),
                    vector=vector,
                    payload={**doc.payload, "doc_id": doc.id, "text": doc.text},
                )
                for doc, vector in zip(group, vectors, strict=True)
            ]
            await self._client.upsert(collection_name=collection, points=points, wait=True)

    async def search(
        self,
        collection: str,
        text: str,
        *,
        filters: dict,
        limit: int = 8,
        user_id: Owner | None = None,
    ) -> list[Hit]:
        vectors = await embed([text], user_id=user_id)
        if not vectors:
            return []
        found = await self._client.query_points(
            collection_name=collection,
            query=vectors[0],
            query_filter=_filter(filters),
            limit=limit,
            with_payload=True,
        )
        hits: list[Hit] = []
        for point in found.points:
            payload = dict(point.payload or {})
            hits.append(
                Hit(
                    id=str(payload.get("doc_id") or point.id),
                    score=float(point.score or 0.0),
                    payload=payload,
                )
            )
        return hits

    async def delete_where(self, collection: str, filters: dict) -> None:
        filt = _filter(filters)
        if filt is None:
            return
        await self._client.delete(
            collection_name=collection,
            points_selector=filt,
            wait=True,
        )
