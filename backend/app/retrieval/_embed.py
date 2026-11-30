"""Embeddings go through the gateway. Mock mode never calls a provider."""

from app.gateway.llm import embedding_completion


async def embed(texts: list[str]) -> list[list[float]]:
    return await embedding_completion(texts)
