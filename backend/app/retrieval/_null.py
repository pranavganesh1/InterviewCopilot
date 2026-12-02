"""No-op store used when Qdrant is off or unreachable."""

from app.llm_access import Owner
from app.retrieval.contracts import Hit, VectorDoc


class NullStore:
    async def upsert(self, docs: list[VectorDoc], *, user_id: Owner | None = None) -> None:
        return None

    async def search(
        self,
        collection: str,
        text: str,
        *,
        filters: dict,
        limit: int = 8,
        user_id: Owner | None = None,
    ) -> list[Hit]:
        return []

    async def delete_where(self, collection: str, filters: dict) -> None:
        return None

    async def ensure_collections(self) -> None:
        return None
