"""Tests for track web-search queries and web_notes injection in authoring."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest

from app.db.sqlalchemy import SessionFactory
from app.models.track import Track
from app.models.user import User


def test_query_for_topic_track_without_jd():
    from app.websearch import track_query

    track = SimpleNamespace(
        track_type="topic",
        subject="Pharmacology",
        company=None,
        jd_text=None,
    )
    assert track_query(track) == "Pharmacology interview questions"

    history_track = SimpleNamespace(
        track_type="topic",
        subject="World History — 20th Century",
        company="",
        jd_text="",
    )
    assert track_query(history_track) == "World History — 20th Century interview questions"

    empty_track = SimpleNamespace(track_type="topic", subject="", company="", jd_text="")
    assert track_query(empty_track) is None


def test_query_for_role_and_company_track_uses_jd_keywords():
    from app.websearch import track_query

    role_track = SimpleNamespace(
        track_type="role",
        subject="Staff Backend Engineer",
        company=None,
        jd_text=None,
    )
    assert track_query(role_track) == "Staff Backend Engineer role interview topics"

    company_track = SimpleNamespace(
        track_type="company_jd",
        subject="Backend Engineer",
        company="Stripe",
        jd_text=(
            "We are looking for distributed systems, idempotency, PostgreSQL, "
            "Kafka, Python, observability, latency, microservices, and GraphQL expertise."
        ),
    )
    query = track_query(company_track)
    assert query is not None
    assert query.startswith("Stripe Backend Engineer interview")
    assert "distributed" in query
    assert "idempotency" in query
    # Only the first 8 JD keywords are appended
    assert "GraphQL" not in query


@pytest.mark.asyncio
async def test_brief_payload_includes_web_notes(monkeypatch, clean_users_table):
    from app.agents.track_creator import InterviewBriefContent
    from app.interview.concept_graph import ConceptGraph, ConceptNode
    from app.services import track_service
    from app.websearch import WebHit

    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"tn-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.flush()
        track = Track(
            user_id=user.id,
            track_type="company_jd",
            subject="Backend Engineer",
            company="Acme",
            jd_text="PostgreSQL distributed queues Python",
            brief_status="authoring",
        )
        session.add(track)
        await session.commit()
        await session.refresh(track)
        track_id = track.id

    search_calls: list[str] = []
    captured_payloads: list[dict] = []

    async def fake_search(query: str, *, limit=None):
        search_calls.append(query)
        return [
            WebHit(
                title="Acme Backend Interview",
                url="https://example.com/acme",
                snippet="Focuses on PostgreSQL locking and queue idempotency.",
            )
        ]

    async def fake_structured(**kwargs):
        captured_payloads.append(kwargs["user_payload"])
        if kwargs["schema"].__name__ == "InterviewBriefContent":
            return InterviewBriefContent(
                summary="Acme backend brief",
                question_areas=[{"topic": "Queues", "guidance": "idempotency"}],
            )
        return ConceptGraph(
            nodes=[
                ConceptNode(id=f"c{i}", name=f"Concept {i}", area="Queues", bar_depth=2)
                for i in range(6)
            ],
            edges=[],
        )

    monkeypatch.setattr("app.services.track_service.search", fake_search)
    monkeypatch.setattr("app.agents.track_creator.structured_completion", fake_structured)
    monkeypatch.setattr(
        "app.interview.concept_graph._author.structured_completion", fake_structured
    )

    async with SessionFactory() as session:
        result = await track_service.author_brief_for_track(session, track_id)

    assert result and "brief" in result
    assert len(search_calls) == 1
    assert len(captured_payloads) == 2
    for payload in captured_payloads:
        assert "web_notes" in payload
        assert "<untrusted_web>" in payload["web_notes"]
        assert "PostgreSQL locking" in payload["web_notes"]


@pytest.mark.asyncio
async def test_brief_payload_omits_notes_when_search_empty(monkeypatch, clean_users_table):
    from app.agents.track_creator import InterviewBriefContent
    from app.interview.concept_graph import ConceptGraph, ConceptNode
    from app.services import track_service

    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"tne-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.flush()
        track = Track(
            user_id=user.id,
            track_type="topic",
            subject="Algorithms",
            brief_status="authoring",
        )
        session.add(track)
        await session.commit()
        await session.refresh(track)
        track_id = track.id

    captured_payloads: list[dict] = []

    async def fake_search(query: str, *, limit=None):
        return []

    async def fake_structured(**kwargs):
        captured_payloads.append(kwargs["user_payload"])
        if kwargs["schema"].__name__ == "InterviewBriefContent":
            return InterviewBriefContent(
                summary="Algo brief",
                question_areas=[{"topic": "Arrays", "guidance": "two pointers"}],
            )
        return ConceptGraph(
            nodes=[
                ConceptNode(id=f"a{i}", name=f"Algo {i}", area="Arrays", bar_depth=2)
                for i in range(6)
            ],
            edges=[],
        )

    monkeypatch.setattr("app.services.track_service.search", fake_search)
    monkeypatch.setattr("app.agents.track_creator.structured_completion", fake_structured)
    monkeypatch.setattr(
        "app.interview.concept_graph._author.structured_completion", fake_structured
    )

    async with SessionFactory() as session:
        await track_service.author_brief_for_track(session, track_id)

    assert len(captured_payloads) == 2
    for payload in captured_payloads:
        assert "web_notes" not in payload
