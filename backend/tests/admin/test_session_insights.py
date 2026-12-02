"""Admin session insights expose the path, concepts and hire signal."""

import uuid

import httpx
import pytest

from app.admin.insights import session_insight, sessions_overview, user_mastery
from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.models.interview import InterviewSession, SessionTurn
from app.models.metrics import SessionMetrics, UserConceptMastery
from app.models.track import InterviewBrief, Track
from app.models.user import User

pytestmark = pytest.mark.asyncio


def _graph() -> dict:
    nodes = [
        ConceptNode(
            id=f"n{index}",
            name=name,
            area=name,
            bar_depth=2,
            weight=1,
            seed_questions=[f"Walk through {name}."],
        ).model_dump()
        for index, name in enumerate(
            ["Arrays", "Two pointers", "Hash maps", "Trees", "Graphs", "Heaps"]
        )
    ]
    return ConceptGraph.model_validate({"nodes": nodes, "edges": []}).model_dump()


async def _user(email: str | None = None) -> User:
    async with SessionFactory() as db:
        user = User(
            google_sub=f"sub-{uuid.uuid4()}",
            email=email or f"adm-{uuid.uuid4()}@example.com",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user


async def _track(user: User) -> Track:
    async with SessionFactory() as db:
        track = Track(
            user_id=user.id,
            track_type="company_jd",
            subject="Backend",
            company="Northwind",
            brief_status="ready",
        )
        db.add(track)
        await db.flush()
        db.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={
                    "summary": "Backend",
                    "question_areas": [{"topic": "Arrays"}],
                    "concept_graph": _graph(),
                },
            )
        )
        await db.commit()
        await db.refresh(track)
        return track


async def _session(user: User, track: Track, *, verdict: str = "hire") -> uuid.UUID:
    async with SessionFactory() as db:
        row = InterviewSession(
            user_id=user.id,
            track_id=track.id,
            mode="strict",
            status="completed",
            engine="explorative",
            concept_state={
                "n0": {
                    "concept_id": "n0",
                    "depth_estimate": 2.5,
                    "confidence": 0.8,
                    "attempts": 1,
                }
            },
            hire_signal={
                "verdict": verdict,
                "score": 0.8,
                "bar_coverage": 0.5,
                "per_concept": [
                    {"concept_id": "n0", "status": "met", "bar_depth": 2, "name": "Arrays"}
                ],
                "beyond_bar": [],
            },
        )
        db.add(row)
        await db.flush()
        db.add(
            SessionTurn(
                session_id=row.id,
                turn_index=0,
                question_area="Arrays",
                question="Walk through Arrays.",
                answer="indexing from both ends",
                move="deepen",
                concept_id="n0",
                evaluation_coverage="good",
                evaluation_detail={
                    "llm": {
                        "alias": "interview-chat",
                        "ladder_level": "primary",
                        "profile": "default",
                    },
                    "override_reason": None,
                },
            )
        )
        db.add(
            SessionMetrics(
                session_id=row.id,
                user_id=user.id,
                track_id=track.id,
                engine="explorative",
                mode="strict",
                verdict=verdict,
                score=0.8,
                bar_coverage=0.5,
                avg_confidence=0.8,
                turns=1,
                moves_by_type={"deepen": 1},
            )
        )
        await db.commit()
        return row.id


@pytest.fixture
def admin_env(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "admin_emails", "admin-insight@example.com")


async def test_insight_requires_admin(admin_env, clean_users_table):
    from app.main import create_app

    user = await _user()
    track = await _track(user)
    session_id = await _session(user, track)
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        logged_out = await client.get(f"/api/v1/admin/insights/sessions/{session_id}")
    assert logged_out.status_code == 401
    token = create_access_token(str(user.id))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        denied = await client.get(
            f"/api/v1/admin/insights/sessions/{session_id}", cookies={"ic_access": token}
        )
    assert denied.status_code == 403
    admin = await _user("admin-insight@example.com")
    admin_token = create_access_token(str(admin.id))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        allowed = await client.get(
            f"/api/v1/admin/insights/sessions/{session_id}",
            cookies={"ic_access": admin_token},
        )
    assert allowed.status_code == 200


async def test_insight_contains_path_concepts_signal(clean_users_table):
    user = await _user()
    track = await _track(user)
    session_id = await _session(user, track)
    async with SessionFactory() as db:
        insight = await session_insight(db, None, session_id)
    assert insight is not None
    assert insight.hire_signal["verdict"] == "hire"
    assert insight.company == "Northwind"
    assert any(row.name == "Arrays" and row.status == "met" for row in insight.concepts)
    assert insight.path[0].move == "deepen"
    assert insight.path[0].concept == "Arrays"
    assert insight.path[0].alias == "interview-chat"
    assert insight.metrics["verdict"] == "hire"


async def test_overview_paginates(clean_users_table):
    user = await _user()
    track = await _track(user)
    ids = [str(await _session(user, track, verdict=f"hire-{index}")) for index in range(3)]
    async with SessionFactory() as db:
        first = await sessions_overview(db, days=1, limit=2)
        assert first.next_cursor
        assert len(first.items) == 2
        second = await sessions_overview(db, days=1, limit=2, cursor=first.next_cursor)
    seen = {item.session_id for item in first.items + second.items}
    assert set(ids).issubset(seen)


async def test_user_mastery(clean_users_table):
    user = await _user()
    async with SessionFactory() as db:
        db.add(
            UserConceptMastery(
                user_id=user.id,
                concept_key="array",
                depth_estimate=2.2,
                confidence=0.56,
                sessions=2,
            )
        )
        await db.commit()
        rows = await user_mastery(db, user.id)
    assert rows[0].concept_key == "array"
    assert rows[0].sessions == 2
