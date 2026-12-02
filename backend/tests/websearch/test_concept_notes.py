"""Tests for per-concept web notes in interview turns and feedback reports."""

from __future__ import annotations

import uuid

import pytest

from app.agents.feedback_agent import FeedbackReportContent
from app.agents.interviewer import AnswerEvaluation
from app.cache import MemoryCache
from app.core.config import get_settings
from app.db.sqlalchemy import SessionFactory
from app.flags import override_for_tests
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.interview.confidence import ConceptUpdate
from app.interview.turn_engine import ExplorativeDecision
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.services import feedback_service, interview_service
from app.websearch import WebHit


@pytest.fixture(autouse=True)
def _memory_cache(monkeypatch):
    monkeypatch.setattr(get_settings(), "cache_backend", "memory")
    import app.cache as cache_mod

    fresh = MemoryCache()
    monkeypatch.setattr(cache_mod, "_memory", fresh)
    return fresh


def _graph() -> dict:
    names = ["Hashmaps", "Sliding window", "Trees", "Graphs", "Heaps", "Tries"]
    nodes = [
        ConceptNode(
            id=f"c{i}",
            name=name,
            area=name,
            bar_depth=2,
            weight=2.0 if i == 0 else 1.0,
            seed_questions=[f"Walk through {name}."],
        ).model_dump()
        for i, name in enumerate(names)
    ]
    return ConceptGraph.model_validate({"nodes": nodes, "edges": []}).model_dump()


async def _seed_user_and_track() -> tuple[User, Track]:
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"cn-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.flush()
        track = Track(
            user_id=user.id,
            track_type="topic",
            subject="Python",
            brief_status="ready",
        )
        db.add(track)
        await db.flush()
        db.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={
                    "summary": "Python DSA",
                    "competencies": [
                        {"name": "Hashmaps", "description": "hashing", "importance": "core"}
                    ],
                    "question_areas": [{"topic": "Hashmaps"}],
                    "concept_graph": _graph(),
                },
            )
        )
        await db.commit()
        await db.refresh(user)
        await db.refresh(track)
        return user, track


@pytest.mark.asyncio
async def test_first_visit_searches_once(monkeypatch, clean_users_table):
    user, track = await _seed_user_and_track()
    search_calls: list[str] = []
    seen_payloads: list[dict] = []

    async def fake_search(query: str, *, limit=None):
        search_calls.append(query)
        return [
            WebHit(
                title="Concept Guide",
                url="https://example.com/guide",
                snippet="Key trade-offs and edge cases.",
            )
        ]

    async def fake_completion(**kwargs):
        seen_payloads.append(kwargs["user_payload"])
        target = (kwargs["user_payload"].get("current_concept") or {}).get("id") or "c0"
        return ExplorativeDecision(
            evaluation=AnswerEvaluation(coverage="partial", gaps=["depth"]),
            decision="follow_up",
            next_question="Explain collision handling in detail.",
            question_area="Hashmaps",
            move="deepen",
            target_concept=target,
            concept_updates=[ConceptUpdate(concept_id=target, demonstrated_depth=1, vague=False)],
        )

    monkeypatch.setattr("app.websearch._concepts.search", fake_search)
    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake_completion)

    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True):
            started = await interview_service.start_session(db, user, track.id, mode="strict")
            sid = uuid.UUID(started["session"]["id"])
            await interview_service.submit_answer(
                db, user, sid, "Hashmaps use keys mapped by a hash function into buckets."
            )
            await interview_service.submit_answer(
                db, user, sid, "Collisions can be resolved via open addressing or chaining."
            )
            row = await db.get(InterviewSession, sid)

    assert len(search_calls) == 1
    assert len(seen_payloads) == 2
    assert "reference_notes" in seen_payloads[0]
    assert "Key trade-offs" in seen_payloads[0]["reference_notes"]
    assert seen_payloads[1]["reference_notes"] == seen_payloads[0]["reference_notes"]
    web_notes = (row.concept_state or {}).get("_web_notes") or {}
    assert len(web_notes) == 1
    only_entry = next(iter(web_notes.values()))
    assert only_entry["urls"] == ["https://example.com/guide"]


@pytest.mark.asyncio
async def test_second_session_reuses_cache(monkeypatch, clean_users_table):
    user, track = await _seed_user_and_track()
    search_calls: list[str] = []

    async def fake_search(query: str, *, limit=None):
        search_calls.append(query)
        return [
            WebHit(
                title="Shared Ref",
                url="https://example.com/shared",
                snippet="Shared reference note.",
            )
        ]

    async def fake_completion(**kwargs):
        target = (kwargs["user_payload"].get("current_concept") or {}).get("id") or "c0"
        return ExplorativeDecision(
            evaluation=AnswerEvaluation(coverage="partial", gaps=["more"]),
            decision="follow_up",
            next_question="Follow up question?",
            question_area="Hashmaps",
            move="deepen",
            target_concept=target,
            concept_updates=[ConceptUpdate(concept_id=target, demonstrated_depth=1, vague=False)],
        )

    monkeypatch.setattr("app.websearch._concepts.search", fake_search)
    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake_completion)

    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True):
            s1 = await interview_service.start_session(db, user, track.id, mode="strict")
            await interview_service.complete_session(db, user, uuid.UUID(s1["session"]["id"]))
            s2 = await interview_service.start_session(db, user, track.id, mode="strict")
            await interview_service.submit_answer(
                db, user, uuid.UUID(s2["session"]["id"]), "Hashmaps store key value pairs."
            )

    # First session cached per track_id:node_id; second session reuses it.
    assert len(search_calls) == 1


@pytest.mark.asyncio
async def test_disabled_setting_skips_search(monkeypatch, clean_users_table):
    user, track = await _seed_user_and_track()
    search_calls: list[str] = []
    seen_payloads: list[dict] = []
    enabled_flag = {"value": True}

    async def fake_get_setting(key: str, default=None):
        if key == "websearch_enabled":
            return enabled_flag["value"]
        return default

    async def fake_search(query: str, *, limit=None):
        search_calls.append(query)
        return [
            WebHit(
                title="Initial Note",
                url="https://example.com/init",
                snippet="Initial concept notes.",
            )
        ]

    async def fake_completion(**kwargs):
        seen_payloads.append(kwargs["user_payload"])
        target = (kwargs["user_payload"].get("current_concept") or {}).get("id") or "c0"
        # Switch to a different concept on turn 1 so turn 2 visits a new concept.
        next_c = "c1" if target != "c1" else "c0"
        return ExplorativeDecision(
            evaluation=AnswerEvaluation(coverage="good", strengths=["solid"]),
            decision="next_area",
            next_question="How does sliding window maintain invariants?",
            question_area="Sliding window",
            move="switch",
            target_concept=next_c,
            concept_updates=[ConceptUpdate(concept_id=target, demonstrated_depth=2, vague=False)],
        )

    monkeypatch.setattr("app.websearch._concepts.get_app_setting", fake_get_setting)
    monkeypatch.setattr("app.websearch._concepts.search", fake_search)
    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake_completion)

    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True):
            started = await interview_service.start_session(db, user, track.id, mode="strict")
            sid = uuid.UUID(started["session"]["id"])
            # Force opening turn onto c0, then disable web search before visiting c1.
            turn0 = (
                await db.execute(
                    SessionTurn.__table__.select().where(SessionTurn.session_id == sid)
                )
            ).first()
            assert turn0 is not None
            await interview_service.submit_answer(
                db, user, sid, "Hashmap lookup is O(1) average time with good hash functions."
            )
            enabled_flag["value"] = False
            await interview_service.submit_answer(
                db, user, sid, "Sliding window moves two pointers across a contiguous subarray."
            )

    assert len(search_calls) == 1
    assert "reference_notes" not in seen_payloads[1]


@pytest.mark.asyncio
async def test_feedback_payload_reuses_session_notes(monkeypatch, clean_users_table):
    user, track = await _seed_user_and_track()
    search_calls: list[str] = []
    captured_feedback_payloads: list[dict] = []

    async def fake_search(query: str, *, limit=None):
        search_calls.append(query)
        return []

    async def fake_feedback_agent(*, payload: dict, meta=None, user_id=None):
        captured_feedback_payloads.append(payload)
        return FeedbackReportContent(
            session_mode="strict",
            summary_overview="Solid foundational session.",
            coverage_status="PARTIAL",
        )

    monkeypatch.setattr("app.websearch.search", fake_search)
    monkeypatch.setattr("app.websearch._concepts.search", fake_search)
    monkeypatch.setattr(feedback_service, "run_feedback_agent", fake_feedback_agent)

    async with SessionFactory() as db:
        session = InterviewSession(
            user_id=user.id,
            track_id=track.id,
            mode="strict",
            status="completed",
            engine="explorative",
            concept_state={
                "_web_notes": {
                    "c0": {
                        "notes": "<untrusted_web>\n1. Hashmaps — O(1) lookup\n</untrusted_web>",
                        "urls": ["https://example.com/hash"],
                    }
                }
            },
        )
        db.add(session)
        await db.flush()
        db.add(
            SessionTurn(
                session_id=session.id,
                turn_index=0,
                question_area="Hashmaps",
                question="Explain hashmaps.",
                answer="Keys hash into buckets for O(1) lookup.",
                concept_id="c0",
                evaluation_coverage="good",
            )
        )
        await db.commit()
        sid = session.id

    async with SessionFactory() as db:
        await feedback_service.process_session_feedback(db, sid)

    assert search_calls == []
    assert len(captured_feedback_payloads) == 1
    ref = captured_feedback_payloads[0].get("reference_notes")
    assert isinstance(ref, dict)
    assert "Hashmaps" in ref
    assert "O(1) lookup" in ref["Hashmaps"]
