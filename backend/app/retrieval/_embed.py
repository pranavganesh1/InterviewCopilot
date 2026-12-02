"""Embeddings go through the gateway. Mock mode never calls a provider."""

from app.gateway.llm import embedding_completion, embeddings_available
from app.llm_access import Owner

__all__ = ["embed", "embeddings_available"]


async def embed(texts: list[str], *, user_id: Owner | None) -> list[list[float]]:
    return await embedding_completion(texts, user_id=user_id)
