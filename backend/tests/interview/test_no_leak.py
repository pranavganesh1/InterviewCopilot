"""Candidate JSON never carries the admin hire signal."""

import json
import uuid
from types import SimpleNamespace

import httpx
import pytest

from app.api.v1.schemas.interviews import SessionOut, TurnOut
from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.models.feedback import FeedbackReport
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.services import interview_service as svc

FORBIDDEN_KEYS = {
    "hire_signal",
    "verdict",
    "bar_depth",
    "bar_coverage",
    "per_concept",
    "beyond_bar",
    "met",
    "score",
    "integrity",
    "anomaly",
    "web_sources",
    "_web_notes",
}
FORBIDDEN_VALUES = {"strong_hire", "lean_no", "no_hire"}
CONFIDENCE_KEYS = {"confidence", "confidence_band", "confidence_pct"}


def _hits(value, path=""):
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in FORBIDDEN_KEYS:
                found.append(f"{path}.{key}")
            found.extend(_hits(item, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(_hits(item, f"{path}[{index}]"))
    elif isinstance(value, str) and value in FORBIDDEN_VALUES:
        found.append(path or "$")
    return found


def _confidence_keys(value):
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in CONFIDENCE_KEYS:
                found.append(key)
            found.extend(_confidence_keys(item))
    elif isinstance(value, list):
        for item in value:
            found.extend(_confidence_keys(item))
    return found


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


async def _setup():
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"leak-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.flush()
        track = Track(user_id=user.id, track_type="topic", subject="Backend", brief_status="ready")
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
        token = create_access_token(str(user.id))
        return SimpleNamespace(id=user.id), SimpleNamespace(id=track.id), token


@pytest.mark.asyncio
async def test_candidate_endpoints_never_expose_admin_fields(clean_users_table):
    from app.main import create_app

    user, track, token = await _setup()
    async with SessionFactory() as db:
        started = await svc.start_session(db, user, track.id, mode="strict")
    session_id = started["session"]["id"]
    app = create_app()
    cookies = {"ic_access": token}
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        turn = await client.post(
            f"/api/v1/sessions/{session_id}/turns",
            json={"answer": "pass"},
            cookies=cookies,
        )
        assert turn.status_code == 200, turn.text
        async with SessionFactory() as db:
            await svc.complete_session(db, user, uuid.UUID(session_id))
            from sqlalchemy import select

            row = await db.get(InterviewSession, uuid.UUID(session_id))
            # The candidate grade belongs to the submitted SQL turn. The report
            # below deliberately disagrees and includes an invented turn.
            submitted = (
                await db.scalars(
                    select(SessionTurn).where(
                        SessionTurn.session_id == row.id, SessionTurn.answer.is_not(None)
                    )
                )
            ).one()
            submitted.evaluation_coverage = "good"
            row.hire_signal = {
                "verdict": "strong_hire",
                "score": 0.9,
                "bar_coverage": 1,
                "per_concept": [{"met": True, "bar_depth": 2}],
                "beyond_bar": [],
            }
            row.concept_state = {
                **(row.concept_state or {}),
                "_web_notes": {
                    "n0": {
                        "notes": "<untrusted_web>\n1. Ref\n</untrusted_web>",
                        "urls": ["https://example.com/secret-source"],
                    }
                },
            }
            db.add(
                FeedbackReport(
                    session_id=row.id,
                    track_id=track.id,
                    user_id=user.id,
                    content={
                        "hire_signal": {"verdict": "no_hire"},
                        "summary_overview": "ok",
                        "question_assessments": [
                            {"turn_index": 0, "coverage": "excellent", "score": 100},
                            {
                                "turn_index": submitted.turn_index,
                                "coverage": "none",
                                "score": 0,
                                "verdict": "lean_no",
                                "evidence_excerpt": "invented",
                            },
                        ],
                    },
                )
            )
            await db.commit()
        paths = [
            ("GET", f"/api/v1/sessions/{session_id}"),
            ("GET", f"/api/v1/sessions/{session_id}/state"),
            ("GET", "/api/v1/me/open-sessions"),
            ("GET", f"/api/v1/tracks/{track.id}/open-session"),
            ("GET", f"/api/v1/sessions/{session_id}/report"),
            ("GET", "/api/v1/me/assessments"),
            ("GET", f"/api/v1/tracks/{track.id}/progression"),
            ("GET", f"/api/v1/sessions/{session_id}/summary"),
        ]
        bodies = [("POST /turns", turn.json())]
        for method, path in paths:
            response = await client.request(method, path, cookies=cookies)
            bodies.append((f"{method} {path}", response.json()))
        leaked = []
        for label, body in bodies:
            for hit in _hits(body):
                leaked.append(f"{label} {hit}")
    assert leaked == []
    report = next(body for label, body in bodies if label.endswith("/report"))
    assert len(report["content"]["question_assessments"]) == 1
    assert report["content"]["question_assessments"][0]["turn_index"] == submitted.turn_index
    assert report["content"]["question_assessments"][0]["evidence_excerpt"] != "invented"
    assert report["content"]["question_assessments"][0]["coverage_pct"] == 75
    assert set(SessionOut.model_fields).isdisjoint(FORBIDDEN_KEYS)
    assert set(TurnOut.model_fields).isdisjoint(FORBIDDEN_KEYS)


@pytest.mark.asyncio
async def test_strict_mode_has_no_confidence_fields(clean_users_table):
    from app.main import create_app

    user, track, token = await _setup()
    async with SessionFactory() as db:
        started = await svc.start_session(db, user, track.id, mode="strict")
    session_id = started["session"]["id"]
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        session = await client.get(f"/api/v1/sessions/{session_id}", cookies={"ic_access": token})
        state = await client.get(
            f"/api/v1/sessions/{session_id}/state", cookies={"ic_access": token}
        )
    assert session.status_code == 200
    assert state.status_code == 200
    blob = json.dumps({"session": session.json(), "state": state.json()})
    assert _confidence_keys(json.loads(blob)) == []
