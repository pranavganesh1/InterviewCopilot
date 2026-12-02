"""Background concept-graph backfill and vector reindex paging."""

import uuid

import pytest
from sqlalchemy import select

from app.db.sqlalchemy import SessionFactory
from app.interview.concept_graph import backfill_one, enqueue_backfill
from app.models.concept import ConceptNodeRow
from app.models.track import InterviewBrief, Track
from app.models.user import User


async def _ready_track(*, status="none", archived=False, heals=0, areas=None):
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"bf-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.flush()
        track = Track(
            user_id=user.id,
            track_type="topic",
            subject="Arrays",
            brief_status="ready",
            graph_status=status,
            heal_attempts=heals,
        )
        if archived:
            from datetime import UTC, datetime

            track.archived_at = datetime.now(UTC)
        session.add(track)
        await session.flush()
        session.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={"question_areas": areas or ["Sorting"], "question_bank": []},
            )
        )
        await session.commit()
        await session.refresh(track)
        return track


@pytest.mark.asyncio
async def test_enqueue_marks_queued_and_publishes(monkeypatch, clean_users_table):
    track = await _ready_track()
    published: list[str] = []

    async def fake_publish(track_id):
        published.append(str(track_id))

    monkeypatch.setattr("app.services.events.publish_graph_backfill", fake_publish)
    async with SessionFactory() as session:
        count = await enqueue_backfill(session, batch=500)
    assert count >= 1
    assert str(track.id) in published
    async with SessionFactory() as session:
        fresh = await session.get(Track, track.id)
    assert fresh.graph_status == "queued"


@pytest.mark.asyncio
async def test_backfill_one_sets_ready(monkeypatch, clean_users_table):
    from app.interview.concept_graph import ConceptGraph, ConceptNode

    track = await _ready_track(status="queued")
    nodes = [
        ConceptNode(id=f"n{i}", name=f"Concept {i}", area="Arrays", bar_depth=2, weight=1.0)
        for i in range(6)
    ]

    async def fake_author(brief, row, snapshot):
        return ConceptGraph(nodes=nodes, edges=[])

    monkeypatch.setattr("app.interview.concept_graph._backfill.author_concept_graph", fake_author)
    async with SessionFactory() as session:
        result = await backfill_one(session, track.id)
        fresh = await session.get(Track, track.id)
    assert result == "done"
    assert fresh.graph_status == "ready"


@pytest.mark.asyncio
async def test_backfill_one_idempotent(monkeypatch, clean_users_table):
    track = await _ready_track(status="ready")
    called = {"n": 0}

    async def fake_author(*args, **kwargs):
        called["n"] += 1
        raise AssertionError("should not author")

    monkeypatch.setattr("app.interview.concept_graph._backfill.author_concept_graph", fake_author)
    async with SessionFactory() as session:
        result = await backfill_one(session, track.id)
    assert result == "skipped"
    assert called["n"] == 0


@pytest.mark.asyncio
async def test_backfill_failure_sets_failed_after_max_heals(monkeypatch, clean_users_table):
    track = await _ready_track(status="queued", heals=2)

    async def fake_author(*args, **kwargs):
        raise RuntimeError("author down")

    monkeypatch.setattr("app.interview.concept_graph._backfill.author_concept_graph", fake_author)
    async with SessionFactory() as session:
        result = await backfill_one(session, track.id)
    async with SessionFactory() as session:
        fresh = await session.get(Track, track.id)
    assert result == "failed"
    assert fresh.graph_status == "failed"


@pytest.mark.asyncio
async def test_archived_tracks_not_backfilled(monkeypatch, clean_users_table):
    track = await _ready_track(archived=True)
    published: list[str] = []

    async def fake_publish(track_id):
        published.append(str(track_id))

    monkeypatch.setattr("app.services.events.publish_graph_backfill", fake_publish)
    async with SessionFactory() as session:
        await enqueue_backfill(session, batch=50)
    assert str(track.id) not in published


@pytest.mark.asyncio
async def test_reindex_all_pages(monkeypatch, clean_users_table):
    from app.retrieval import reindex_all

    track = await _ready_track()
    async with SessionFactory() as session:
        brief = (
            await session.execute(select(InterviewBrief).where(InterviewBrief.track_id == track.id))
        ).scalar_one()
        for index in range(3):
            session.add(
                ConceptNodeRow(
                    track_id=track.id,
                    brief_id=brief.id,
                    node_id=f"p{index}",
                    key=f"concept {index}",
                    name=f"Concept {index}",
                    area="Arrays",
                    bar_depth=2,
                    weight=1.0,
                    origin="authored",
                )
            )
        await session.commit()
    pages: list[int] = []

    async def fake_upsert(docs, *, user_id):
        pages.append(len(docs))

    monkeypatch.setattr("app.retrieval.upsert", fake_upsert)
    stored = await reindex_all(page_size=2)
    assert stored >= 3
    assert pages[0] == 2
