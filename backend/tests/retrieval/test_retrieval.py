"""Qdrant retrieval degrades to empty results and ranks mock embeddings."""

import socket
import uuid

import pytest

from app.core.config import get_settings
from app.flags import override_for_tests
from app.retrieval import VectorDoc, delete_where, search, upsert


def _port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), 0.4):
            return True
    except OSError:
        return False


def _needs_qdrant() -> None:
    if not _port_open("127.0.0.1", 6333):
        pytest.skip("qdrant not reachable on localhost:6333")


async def test_null_store_when_flag_off():
    with override_for_tests(qdrant_retrieval=False):
        found = await search("concepts", "sliding window", filters={"track_id": "t"})
    assert found == []


async def test_search_degrades_to_empty_when_qdrant_down(monkeypatch):
    monkeypatch.setattr(get_settings(), "qdrant_url", "http://127.0.0.1:1")
    found = await search("concepts", "sliding window", filters={"track_id": "t"})
    assert found == []


@pytest.mark.qdrant
async def test_upsert_then_search_returns_closest(monkeypatch):
    _needs_qdrant()
    monkeypatch.setenv("LLM_MODE", "mock")
    track = f"track-{uuid.uuid4()}"
    docs = [
        VectorDoc(
            id=f"photo-{track}",
            collection="concepts",
            text="photosynthesis in green plants",
            payload={"track_id": track},
        ),
        VectorDoc(
            id=f"window-{track}",
            collection="concepts",
            text="sliding window technique",
            payload={"track_id": track},
        ),
    ]
    await upsert(docs)
    found = await search(
        "concepts",
        "sliding window technique",
        filters={"track_id": track},
        limit=4,
    )
    assert found
    assert found[0].id == f"window-{track}"
    await delete_where("concepts", {"track_id": track})


@pytest.mark.qdrant
async def test_user_filter_isolates_users(monkeypatch):
    _needs_qdrant()
    monkeypatch.setenv("LLM_MODE", "mock")
    user_a = f"user-{uuid.uuid4()}"
    user_b = f"user-{uuid.uuid4()}"
    await upsert(
        [
            VectorDoc(
                id=f"a-{user_a}",
                collection="vault_items",
                text="sliding window technique",
                payload={"user_id": user_a},
            ),
            VectorDoc(
                id=f"b-{user_b}",
                collection="vault_items",
                text="sliding window technique",
                payload={"user_id": user_b},
            ),
        ]
    )
    found = await search(
        "vault_items",
        "sliding window technique",
        filters={"user_id": user_a},
    )
    assert found
    assert {hit.id for hit in found} == {f"a-{user_a}"}
    await delete_where("vault_items", {"user_id": user_a})
    await delete_where("vault_items", {"user_id": user_b})


@pytest.mark.qdrant
async def test_delete_where_user(monkeypatch):
    _needs_qdrant()
    monkeypatch.setenv("LLM_MODE", "mock")
    user = f"user-{uuid.uuid4()}"
    doc_id = f"item-{user}"
    await upsert(
        [
            VectorDoc(
                id=doc_id,
                collection="vault_items",
                text="two pointers array",
                payload={"user_id": user},
            )
        ]
    )
    await delete_where("vault_items", {"user_id": user})
    found = await search("vault_items", "two pointers array", filters={"user_id": user})
    assert found == []


async def test_null_store_when_no_embedding_provider(monkeypatch):
    """Live mode without the embedding key must not call the provider at all."""
    from app.retrieval import NullStore, get_store

    monkeypatch.setenv("LLM_MODE", "live")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with override_for_tests(qdrant_retrieval=True):
        store = await get_store()
    assert isinstance(store, NullStore)


async def test_embedding_completion_refuses_disabled_alias(monkeypatch):
    from app.gateway.llm import LLMCause, LLMGatewayError, embedding_completion

    monkeypatch.setenv("LLM_MODE", "live")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with pytest.raises(LLMGatewayError) as info:
        await embedding_completion(["sliding window"])
    assert info.value.cause == LLMCause.auth_failed


def test_embeddings_available_in_mock_mode(monkeypatch):
    from app.retrieval import embeddings_available

    monkeypatch.setenv("LLM_MODE", "mock")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert embeddings_available()
