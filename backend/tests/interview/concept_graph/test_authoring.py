"""Concept-graph authoring payload, fallback, and storage."""

import os
import uuid

import pytest
from sqlalchemy import select

from app.db.sqlalchemy import SessionFactory
from app.interview.concept_graph import (
    ConceptGraph,
    ConceptNode,
    author_concept_graph,
    graph_payload,
    index_graph_vectors,
)
from app.models.concept import ConceptNodeRow
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.services.track_service import author_brief_for_track


def _graph() -> ConceptGraph:
    names = ["Arrays", "Two pointers", "Sliding window", "Hash maps", "Trees", "Graphs"]
    nodes = [
        ConceptNode(
            id=f"n{index}",
            name=name,
            area=name,
            bar_depth=2,
            weight=2.0,
            seed_questions=["Walk through one example."],
        )
        for index, name in enumerate(names)
    ]
    return ConceptGraph(nodes=nodes, edges=[])


async def _track(**fields) -> Track:
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"cg-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.flush()
        track = Track(
            user_id=user.id,
            track_type=fields.get("track_type", "company_jd"),
            subject=fields.get("subject", "Backend"),
            company=fields.get("company", "Acme"),
            jd_text=fields.get("jd_text", "two pointers only"),
            brief_status="authoring",
        )
        session.add(track)
        await session.commit()
        await session.refresh(track)
        return track


@pytest.mark.asyncio
async def test_company_bar_respected_in_payload():
    track = type("T", (), {})()
    track.company = "Acme"
    track.jd_text = "x" * 2000
    track.track_type = "company_jd"
    track.subject = "Backend"
    track.id = "t1"
    payload = graph_payload({"question_areas": ["arrays"]}, track, {"projects": []})
    assert payload["company"] == "Acme"
    assert len(payload["jd_excerpt"]) <= 1500
    assert payload["seniority"]


@pytest.mark.asyncio
async def test_authoring_failure_stores_flat_graph_and_incident(monkeypatch):
    os.environ["RESILIENCE_CONCEPT_GRAPH_AUTHORING_MAX_ATTEMPTS"] = "1"
    os.environ["RESILIENCE_CONCEPT_GRAPH_AUTHORING_BASE_DELAY_S"] = "0"
    opened: list[str] = []

    async def boom(**kwargs):
        raise TimeoutError("llm down")

    async def fake_record(*args, **kwargs):
        opened.append(args[2])

    monkeypatch.setattr("app.interview.concept_graph._author.structured_completion", boom)
    monkeypatch.setattr("app.interview.concept_graph._author.record", fake_record)
    brief = {"question_areas": ["Hashmaps"], "question_bank": []}
    graph = await author_concept_graph(brief, {"company": "Acme", "id": "t"}, None)
    assert graph.is_flat is True
    assert opened


@pytest.mark.asyncio
async def test_authoring_stores_graph_in_brief_and_rows(monkeypatch, clean_users_table):
    track = await _track()

    async def fake_brief(**kwargs):
        return {
            "summary": "Backend at Acme",
            "question_areas": [{"topic": "Arrays"}],
            "question_bank": [],
            "preparation_plan": [],
            "competencies": [],
        }

    async def fake_completion(**kwargs):
        return _graph()

    monkeypatch.setattr("app.services.track_service.build_track_creator_brief", fake_brief)
    monkeypatch.setattr(
        "app.interview.concept_graph._author.structured_completion", fake_completion
    )
    async with SessionFactory() as session:
        result = await author_brief_for_track(session, track.id)
    assert result["brief"]["content"]["concept_graph"]["nodes"]
    async with SessionFactory() as session:
        rows = (
            (
                await session.execute(
                    select(ConceptNodeRow).where(ConceptNodeRow.track_id == track.id)
                )
            )
            .scalars()
            .all()
        )
    assert len(rows) == 6


@pytest.mark.asyncio
async def test_load_graph_prefers_brief_then_flat(clean_users_table):
    from app.interview.concept_graph import load_graph

    track = await _track(track_type="topic", company=None)
    async with SessionFactory() as session:
        session.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={"question_areas": ["Sorting"], "question_bank": []},
            )
        )
        await session.commit()
        flat = await load_graph(session, track.id)
    assert flat.is_flat is True
    async with SessionFactory() as session:
        brief = (
            await session.execute(select(InterviewBrief).where(InterviewBrief.track_id == track.id))
        ).scalar_one()
        brief.content = {
            **brief.content,
            "concept_graph": _graph().model_dump(mode="json"),
        }
        await session.commit()
        loaded = await load_graph(session, track.id)
    assert loaded.is_flat is False
    assert len(loaded.nodes) == 6


@pytest.mark.asyncio
async def test_index_graph_vectors_called(monkeypatch):
    stored: list = []

    owners: list = []

    async def fake_upsert(docs, *, user_id):
        stored.extend(docs)
        owners.append(user_id)

    monkeypatch.setattr("app.retrieval.upsert", fake_upsert)
    owner = uuid.uuid4()
    await index_graph_vectors(uuid.uuid4(), _graph(), user_id=owner)
    assert owners == [owner]
    assert stored
    assert stored[0].collection == "concepts"
    assert stored[0].payload["bar_depth"] == 2
