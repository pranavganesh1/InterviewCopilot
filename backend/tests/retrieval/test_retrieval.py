"""Qdrant retrieval degrades to empty results and ranks mock embeddings."""

import json
import socket
import uuid

import httpx
import pytest

from app.core.config import get_settings
from app.flags import override_for_tests
from app.llm_access import SYSTEM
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
        found = await search(
            "concepts", "sliding window", filters={"track_id": "t"}, user_id=SYSTEM
        )
    assert found == []


async def test_search_degrades_to_empty_when_qdrant_down(monkeypatch):
    monkeypatch.setattr(get_settings(), "qdrant_url", "http://127.0.0.1:1")
    found = await search("concepts", "sliding window", filters={"track_id": "t"}, user_id=SYSTEM)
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
    await upsert(docs, user_id=SYSTEM)
    found = await search(
        "concepts",
        "sliding window technique",
        filters={"track_id": track},
        limit=4,
        user_id=SYSTEM,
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
        ],
        user_id=SYSTEM,
    )
    found = await search(
        "vault_items",
        "sliding window technique",
        filters={"user_id": user_a},
        user_id=SYSTEM,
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
        ],
        user_id=SYSTEM,
    )
    await delete_where("vault_items", {"user_id": user})
    found = await search(
        "vault_items", "two pointers array", filters={"user_id": user}, user_id=SYSTEM
    )
    assert found == []


async def test_null_store_when_no_embedding_key(monkeypatch):
    """An unpaid user without their own embedding key never reaches the provider."""
    from app.retrieval import NullStore, get_store

    monkeypatch.setenv("LLM_MODE", "live")

    async def none(_owner):
        return None

    monkeypatch.setattr("app.gateway.llm.resolve_embedding", none)
    with override_for_tests(qdrant_retrieval=True):
        store = await get_store(uuid.uuid4())
    assert isinstance(store, NullStore)


async def test_paid_user_embeds_with_admin_key(monkeypatch):
    from app.gateway import llm as gateway_llm
    from app.llm_access import ResolvedEntry

    monkeypatch.setenv("LLM_MODE", "live")
    owners: list = []

    async def admin_entry(owner):
        owners.append(owner)
        return ResolvedEntry(
            provider="gemini",
            litellm_model="gemini/text-embedding-004",
            api_key="ADMIN-EMB-KEY",
            source="admin",
        )

    monkeypatch.setattr(gateway_llm, "resolve_embedding", admin_entry)
    sent: dict = {}

    async def fake_client():
        def handler(request: httpx.Request) -> httpx.Response:
            sent.update(json.loads(request.content))
            return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.1, 0.2]}]})

        return httpx.AsyncClient(transport=httpx.MockTransport(handler))

    monkeypatch.setattr(gateway_llm, "get_http_client", fake_client)
    paid = uuid.uuid4()
    vectors = await gateway_llm.embedding_completion(["sliding window"], user_id=paid)
    assert vectors == [[0.1, 0.2]]
    assert sent["model"] == "gemini/text-embedding-004"
    assert sent["api_key"] == "ADMIN-EMB-KEY"
    assert owners == [paid]


async def test_embedding_completion_raises_llm_not_configured_without_a_model(monkeypatch):
    from app.gateway.llm import embedding_completion
    from app.llm_access import LlmNotConfigured

    monkeypatch.setenv("LLM_MODE", "live")

    async def none(_owner):
        return None

    monkeypatch.setattr("app.gateway.llm.resolve_embedding", none)
    with pytest.raises(LlmNotConfigured) as info:
        await embedding_completion(["sliding window"], user_id=uuid.uuid4())
    assert info.value.code == "llm_not_configured"


async def test_embedding_calls_without_an_owner_fail_loudly(monkeypatch):
    from app.gateway.llm import embedding_completion, embeddings_available
    from app.llm_access import OwnerRequired
    from app.retrieval import upsert as retrieval_upsert

    with pytest.raises(OwnerRequired):
        await embeddings_available(None)
    with pytest.raises(OwnerRequired):
        await embedding_completion(["x"], user_id=None)
    with pytest.raises(OwnerRequired):
        await retrieval_upsert([], user_id=None)  # type: ignore[arg-type]


async def test_embeddings_available_in_mock_mode(monkeypatch):
    from app.retrieval import embeddings_available

    monkeypatch.setenv("LLM_MODE", "mock")
    assert await embeddings_available(uuid.uuid4())


async def test_delete_and_ensure_do_not_need_an_embedding_key(monkeypatch):
    """Cleanup must still reach the store when no embedding key exists."""
    from app.retrieval import QdrantStore, get_store

    monkeypatch.setenv("LLM_MODE", "live")
    monkeypatch.setattr("app.retrieval._reachable", _always_reachable)
    with override_for_tests(qdrant_retrieval=True):
        store = await get_store()
    assert isinstance(store, QdrantStore)


async def _always_reachable(_url: str) -> bool:
    return True
