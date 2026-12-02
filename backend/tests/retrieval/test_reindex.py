"""The embedding reindex is durable: persisted state, resumable steps, no duplicate runs."""

import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import delete

from app.db.sqlalchemy import SessionFactory
from app.flags import override_for_tests
from app.models.llm_access import AppSettingRow
from app.retrieval import (
    REINDEX_MAX_ATTEMPTS as MAX_ATTEMPTS,
)
from app.retrieval import (
    NullStore,
    get_reindex_state,
    request_reindex,
    run_reindex_step,
)

pytestmark = pytest.mark.asyncio

TARGET = "gemini/text-embedding-004"


@pytest.fixture(autouse=True)
async def _clean_state():
    yield
    async with SessionFactory() as db:
        await db.execute(delete(AppSettingRow))
        await db.commit()


def _concept(i: int):
    return SimpleNamespace(
        id=uuid.UUID(int=i),
        track_id=uuid.uuid4(),
        node_id=f"n{i}",
        key=f"k{i}",
        name=f"Concept {i}",
        area="Arrays",
        bar_depth=2,
    )


def _vault(i: int):
    return SimpleNamespace(id=uuid.UUID(int=100 + i), user_id=uuid.uuid4(), title=f"Item {i}")


class FakeStore:
    def __init__(self, fail_on_call: int | None = None):
        self.calls: list[list[str]] = []
        self.fail_on_call = fail_on_call

    async def upsert(self, docs, *, user_id):
        self.calls.append([doc.id for doc in docs])
        if self.fail_on_call == len(self.calls):
            raise RuntimeError("qdrant exploded")


@pytest.fixture
def data(monkeypatch):
    concepts = [_concept(i) for i in range(1, 4)]
    items = [_vault(i) for i in range(1, 3)]

    async def page(model, after, limit):
        rows = concepts if model.__name__ == "ConceptNodeRow" else items
        wanted = [r for r in rows if after is None or r.id > uuid.UUID(after)]
        return wanted[:limit]

    monkeypatch.setattr("app.retrieval._reindex._page", page)
    return concepts, items


def _use(monkeypatch, store):
    async def get_store(owner=None):
        return store

    monkeypatch.setattr("app.retrieval.get_store", get_store)


async def test_identical_requests_do_not_start_duplicates():
    first = await request_reindex(TARGET)
    assert first.status == "pending"
    again = await request_reindex(TARGET)
    assert again.run_id == first.run_id
    other = await request_reindex("local/nomic-embed-text")
    assert other.run_id != first.run_id and other.target == "local/nomic-embed-text"
    forced = await request_reindex("local/nomic-embed-text", force=True)
    assert forced.run_id != other.run_id
    assert (await get_reindex_state()).run_id == forced.run_id


async def test_a_run_completes_in_pages_and_counts_only_real_writes(monkeypatch, data):
    store = FakeStore()
    _use(monkeypatch, store)
    await request_reindex(TARGET)
    with override_for_tests(qdrant_retrieval=True):
        state = await run_reindex_step(page_size=2)
    assert state.status == "done"
    assert state.stored == 5
    assert [len(call) for call in store.calls] == [2, 1, 2]
    # Finished runs are left alone.
    with override_for_tests(qdrant_retrieval=True):
        assert (await run_reindex_step()).status == "done"
    assert len(store.calls) == 3


async def test_a_failed_step_resumes_from_the_saved_cursor(monkeypatch, data):
    await request_reindex(TARGET)
    broken = FakeStore(fail_on_call=2)
    _use(monkeypatch, broken)
    with override_for_tests(qdrant_retrieval=True):
        state = await run_reindex_step(page_size=2)
    assert (state.status, state.error, state.attempts, state.stored) == (
        "failed",
        "RuntimeError",
        1,
        2,
    )
    assert state.cursor["collection"] == "concepts"
    # "Restart": a later pass with a healthy store continues after the cursor.
    healthy = FakeStore()
    _use(monkeypatch, healthy)
    with override_for_tests(qdrant_retrieval=True):
        state = await run_reindex_step(page_size=2)
    assert state.status == "done"
    assert state.stored == 5
    first_two = {doc for call in broken.calls[:1] for doc in call}
    assert not first_two & {doc for call in healthy.calls for doc in call}  # not re-embedded


async def test_a_null_store_is_a_failure_not_progress(monkeypatch, data):
    _use(monkeypatch, NullStore())
    await request_reindex(TARGET)
    with override_for_tests(qdrant_retrieval=True):
        state = await run_reindex_step()
        assert (state.status, state.stored, state.error) == (
            "failed",
            0,
            "embedding_store_unavailable",
        )
        for _ in range(MAX_ATTEMPTS + 2):
            state = await run_reindex_step()
    assert state.attempts == MAX_ATTEMPTS  # gives up until an admin re-triggers


async def test_retrieval_off_skips_the_run(monkeypatch, data):
    await request_reindex(TARGET)
    with override_for_tests(qdrant_retrieval=False):
        state = await run_reindex_step()
    assert (state.status, state.error) == ("skipped", "retrieval_disabled")


async def test_a_replaced_run_is_not_overwritten_by_a_slow_step(monkeypatch, data):
    first = await request_reindex(TARGET)

    class ReplacingStore(FakeStore):
        async def upsert(self, docs, *, user_id):
            await super().upsert(docs, user_id=user_id)
            await request_reindex("local/nomic-embed-text", force=True)  # admin re-triggers

    _use(monkeypatch, ReplacingStore())
    with override_for_tests(qdrant_retrieval=True):
        await run_reindex_step(page_size=2)
    latest = await get_reindex_state()
    assert latest.run_id != first.run_id and latest.target == "local/nomic-embed-text"
    assert latest.status == "pending" and latest.stored == 0


async def test_the_healer_advances_the_reindex(monkeypatch):
    from datetime import UTC, datetime

    from app.resilience.healer import heal_once

    steps: list[int] = []

    async def spy(**kwargs):
        steps.append(1)

    monkeypatch.setattr("app.retrieval.run_reindex_step", spy)
    await heal_once(now=datetime.now(UTC))
    assert steps == [1]
