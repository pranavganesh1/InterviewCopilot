"""No-op store used when Qdrant is off or unreachable."""

from app.retrieval.contracts import Hit, VectorDoc


class NullStore:
    async def upsert(self, docs: list[VectorDoc]) -> None:
        return None

    async def search(
        self,
        collection: str,
        text: str,
        *,
        filters: dict,
        limit: int = 8,
    ) -> list[Hit]:
        return []

    async def delete_where(self, collection: str, filters: dict) -> None:
        return None

    async def ensure_collections(self) -> None:
        return None
