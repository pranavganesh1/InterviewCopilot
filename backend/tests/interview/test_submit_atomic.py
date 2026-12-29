"""RC-S1: an answer, its evaluation, and the next turn commit together."""

import asyncio
import uuid

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.gateway.llm import LLMCause, LLMGatewayError
from app.main import create_app
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.models.user import User


async def _start(monkeypatch):
    from app.agents.interviewer import AnswerEvaluation
    from app.interview.turn_engine import ExplorativeDecision

    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"atom-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.commit()
        await session.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="DSA")
        session.add(track)
        await session.commit()
        await session.refresh(track)
        session.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={
                    "summary": "DSA basics",
                    "competencies": [
                        {"name": "Arrays", "description": "arrays", "importance": "core"}
                    ],
                    "question_areas": [{"topic": "Hashmaps", "guidance": "collisions"}],
                },
            )
        )
        await session.commit()
        user_id = user.id
        track_id = track.id

    async def fake_turn(*args, **kwargs):
        return ExplorativeDecision(
            evaluation=AnswerEvaluation(coverage="partial", strengths=["ok"], gaps=["depth"]),
            decision="follow_up",
            next_question="How would you handle collisions?",
            question_area="Hashmaps",
            move="deepen",
            target_concept="hashmaps",
        )

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake_turn)
    token = create_access_token(str(user_id))
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        started = await client.post(
            f"/api/v1/tracks/{track_id}/sessions",
            cookies={"ic_access": token},
        )
    assert started.status_code == 201
    return token, started.json()["session"]["id"], app


async def _turn_row(session_id: str) -> list[SessionTurn]:
    async with SessionFactory() as db:
        result = await db.execute(
            select(SessionTurn)
            .where(SessionTurn.session_id == uuid.UUID(session_id))
            .order_by(SessionTurn.turn_index)
        )
        return list(result.scalars().all())


async def test_llm_failure_rolls_back_answer(monkeypatch, clean_users_table):
    token, sid, app = await _start(monkeypatch)

    async def boom(*_args, **_kwargs):
        raise LLMGatewayError("down", cause=LLMCause.timeout, retry_after_seconds=2)

    async def no_sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr("app.services.interview_service._decide", boom)
    monkeypatch.setattr("app.resilience._runner.sleeper", no_sleep)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            f"/api/v1/sessions/{sid}/turns",
            json={"answer": "Buckets and hashing."},
            cookies={"ic_access": token},
        )
    assert response.status_code == 503
    assert response.json()["detail"] == "turn_retryable"
    assert response.json()["retry_after"] == 2
    rows = await _turn_row(sid)
    assert len(rows) == 1
    assert rows[0].answer is None


async def test_success_commits_answer_eval_and_next_turn_once(monkeypatch, clean_users_table):
    token, sid, app = await _start(monkeypatch)
    commits = {"n": 0}
    original = AsyncSession.commit

    async def spy(self, *args, **kwargs):
        commits["n"] += 1
        return await original(self, *args, **kwargs)

    monkeypatch.setattr(AsyncSession, "commit", spy)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            f"/api/v1/sessions/{sid}/turns",
            json={"answer": "Buckets and hashing."},
            cookies={"ic_access": token},
        )
    assert response.status_code == 200
    assert response.json()["completed"] is False
    assert commits["n"] == 1
    rows = await _turn_row(sid)
    assert len(rows) == 2
    assert rows[0].answer == "Buckets and hashing."
    assert rows[0].answered_at is not None
    assert rows[0].evaluation_coverage == "partial"
    assert rows[1].answer is None
    assert response.json()["turn"]["turn_index"] == rows[1].turn_index == 2


async def test_concurrent_double_submit_yields_one_next_turn(monkeypatch, clean_users_table):
    token, sid, app = await _start(monkeypatch)

    async def post():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.post(
                f"/api/v1/sessions/{sid}/turns",
                json={"answer": "Buckets and hashing."},
                cookies={"ic_access": token},
            )

    first, second = await asyncio.gather(post(), post())
    statuses = sorted([first.status_code, second.status_code])
    assert statuses[0] == 200
    assert statuses[1] in (200, 409)
    if second.status_code == 200 and first.status_code == 200:
        assert first.json() == second.json()
    rows = await _turn_row(sid)
    assert len(rows) == 2


async def test_replay_same_answer_returns_same_result(monkeypatch, clean_users_table):
    token, sid, app = await _start(monkeypatch)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        first = await client.post(
            f"/api/v1/sessions/{sid}/turns",
            json={"answer": "Buckets and hashing."},
            cookies={"ic_access": token},
        )
        second = await client.post(
            f"/api/v1/sessions/{sid}/turns",
            json={"answer": "Buckets and hashing."},
            cookies={"ic_access": token},
        )
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()
    rows = await _turn_row(sid)
    assert len(rows) == 2


async def test_legacy_answer_without_eval_is_recoverable(monkeypatch, clean_users_table):
    token, sid, app = await _start(monkeypatch)
    async with SessionFactory() as db:
        session = await db.get(InterviewSession, uuid.UUID(sid))
        assert session is not None
        result = await db.execute(select(SessionTurn).where(SessionTurn.session_id == session.id))
        turn = result.scalar_one()
        turn.answer = "saved before the crash"
        await db.commit()

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            f"/api/v1/sessions/{sid}/turns",
            json={"answer": "Recovered explanation of hashing."},
            cookies={"ic_access": token},
        )
    assert response.status_code == 200
    assert response.json()["completed"] is False
    rows = await _turn_row(sid)
    assert rows[0].answer == "Recovered explanation of hashing."
    assert rows[0].evaluation_coverage == "partial"
    assert len(rows) == 2


async def test_recover_evaluation_without_answer(monkeypatch, clean_users_table):
    """Old first-turn submissions sometimes stored only the grade."""
    token, sid, app = await _start(monkeypatch)
    async with SessionFactory() as db:
        turn = await db.scalar(select(SessionTurn).where(SessionTurn.session_id == uuid.UUID(sid)))
        turn.evaluation_coverage = "excellent"
        turn.evaluation_strengths = ["orphaned grade"]
        await db.commit()

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        result = await client.post(
            f"/api/v1/sessions/{sid}/turns",
            json={"answer": "Buckets and hashing.", "expected_turn_index": 1},
            cookies={"ic_access": token},
        )
    assert result.status_code == 200
    first, follow_up = await _turn_row(sid)
    assert first.answer == "Buckets and hashing."
    assert first.evaluation_coverage == "partial"
    assert first.evaluation_strengths == ["ok"]
    assert follow_up.turn_index == 2


async def test_same_text_for_distinct_questions_and_explicit_replay(monkeypatch, clean_users_table):
    token, sid, app = await _start(monkeypatch)
    url = f"/api/v1/sessions/{sid}/turns"
    answer = "The same explanation applies here."
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        cookies={"ic_access": token},
    ) as client:
        first = await client.post(url, json={"answer": answer, "expected_turn_index": 1})
        replay = await client.post(url, json={"answer": answer, "expected_turn_index": 1})
        second = await client.post(url, json={"answer": answer, "expected_turn_index": 2})
    assert first.status_code == replay.status_code == second.status_code == 200
    assert first.json() == replay.json()
    assert first.json()["turn"]["turn_index"] == 2
    assert second.json()["turn"]["turn_index"] == 3
    rows = await _turn_row(sid)
    assert [row.answer for row in rows] == [answer, answer, None]


async def test_distinct_submissions_for_one_question_conflict(monkeypatch, clean_users_table):
    token, sid, app = await _start(monkeypatch)
    url = f"/api/v1/sessions/{sid}/turns"
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        cookies={"ic_access": token},
    ) as client:
        answers = ["First tab's explanation.", "Second tab's explanation."]
        responses = await asyncio.gather(
            *(client.post(url, json={"answer": a, "expected_turn_index": 1}) for a in answers)
        )
        assert sorted(r.status_code for r in responses) == [200, 409]
        winner = next(i for i, r in enumerate(responses) if r.status_code == 200)
        stale = await client.post(
            f"{url}/stream", json={"answer": answers[1 - winner], "expected_turn_index": 1}
        )
        assert stale.status_code == 409
        future = await client.post(url, json={"answer": answers[winner], "expected_turn_index": 3})
        assert future.status_code == 409
    saved, follow_up = await _turn_row(sid)
    assert saved.answer == answers[winner]
    assert follow_up.answer is None


async def test_final_answer_replay_does_not_regenerate_or_republish(monkeypatch, clean_users_table):
    from app.agents.interviewer import AnswerEvaluation, TurnDecision
    from app.services import interview_service as svc

    token, sid, app = await _start(monkeypatch)
    decisions = []
    publications = []

    async def finish(*_args, **kwargs):
        decisions.append(kwargs["last_answer"])
        return TurnDecision(
            decision="complete",
            evaluation=AnswerEvaluation(coverage="good"),
            next_question="Thank you for the explanation.",
            question_area="Hashmaps",
        )

    async def publish(session_id, *_args, **_kwargs):
        publications.append(str(session_id))

    monkeypatch.setattr(svc, "_decide", finish)
    monkeypatch.setattr(svc, "publish_feedback_job", publish)
    url = f"/api/v1/sessions/{sid}/turns"
    body = {"answer": "My final answer.", "expected_turn_index": 1}
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        cookies={"ic_access": token},
    ) as client:
        first = await client.post(url, json=body)
        retry = await client.post(url, json=body)
        changed = await client.post(url, json={**body, "answer": "Late edit."})
    assert first.status_code == retry.status_code == 200
    assert first.json()["completed"] is True
    assert first.json() == retry.json()
    assert changed.status_code == 409
    assert decisions == [body["answer"]]
    assert publications == [sid]
    (saved,) = await _turn_row(sid)
    assert saved.answer == body["answer"]


async def test_late_finish_cannot_score_an_aborted_interview(monkeypatch, clean_users_table):
    from app.services import interview_service as svc

    token, sid, app = await _start(monkeypatch)
    publications = []

    async def publish(*args, **_kwargs):
        publications.append(args)

    monkeypatch.setattr(svc, "publish_feedback_job", publish)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        cookies={"ic_access": token},
    ) as client:
        aborted = await client.post(f"/api/v1/sessions/{sid}/abort")
        assert aborted.status_code == 200
        late_finish = await client.post(f"/api/v1/sessions/{sid}/complete")
        assert late_finish.status_code == 200
        assert late_finish.json()["session"]["status"] == "aborted"
        late_answer = await client.post(
            f"/api/v1/sessions/{sid}/turns", json={"answer": "Late.", "expected_turn_index": 1}
        )
        assert late_answer.status_code == 409
    assert publications == []
    (saved,) = await _turn_row(sid)
    assert saved.answer is None


async def test_overlapping_finishes_roll_mastery_once(monkeypatch, clean_users_table):
    from app.interview import turn_engine
    from app.services import interview_service as svc

    _, sid, _ = await _start(monkeypatch)
    completions = []

    async def count_completion(_db, session, *, mongo_db):
        completions.append(session.id)

    monkeypatch.setattr(turn_engine, "on_session_completed", count_completion)
    # Both requests have already loaded an in-progress snapshot.
    async with SessionFactory() as left, SessionFactory() as right:
        session_id = uuid.UUID(sid)
        first = await left.get(InterviewSession, session_id)
        second = await right.get(InterviewSession, session_id)
        results = await asyncio.gather(svc._finish(left, first), svc._finish(right, second))
    assert sorted(results) == [False, True]
    assert completions == [session_id]
