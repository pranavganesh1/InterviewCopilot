"""Embeddings go through the gateway. Mock mode never calls a provider."""

from uuid import UUID

from app.gateway.llm import embedding_completion, embeddings_available

__all__ = ["embed", "embeddings_available"]


async def embed(texts: list[str], *, user_id: UUID | None = None) -> list[list[float]]:
    return await embedding_completion(texts, user_id=user_id)
