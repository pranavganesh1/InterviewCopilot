"""Unit tests for brief version pinning, concept graph cloning, and pool topup locks.

Run fast with no DB/services:
    uv run pytest --noconftest tests/test_brief_pinning_fixes.py
"""

import contextlib
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from sqlalchemy.dialects import postgresql

from app.agents.interviewer import AnswerEvaluation, TurnDecision
from app.interview.agenda.contracts import Agenda, AgendaEntry
from app.interview.concept_graph import ConceptGraph, ConceptNode, load_graph
from app.interview.turn_engine import (
    decide_explorative,
    on_session_completed,
    start_explorative,
)
from app.models.concept import ConceptNodeRow
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.services import feedback_service, interview_service, track_service


def _compile_sql(stmt) -> str:
    return str(stmt.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}))


def _scalar_result(value):
    result = Mock()
    result.scalar_one_or_none.return_value = value
    return result


def _scalars_result(values):
    result = Mock()
    scalars = Mock()
    scalars.all.return_value = values
    result.scalars.return_value = scalars
    return result


def _make_graph(node_id: str, name: str) -> ConceptGraph:
    return ConceptGraph(
        nodes=[ConceptNode(id=node_id, name=name, area=name, origin="flat")],
        is_flat=True,
    )


def _async_session_factory(db):
    @contextlib.asynccontextmanager
    async def _factory():
        yield db

    return _factory


def _decision(question: str = "Next question?") -> TurnDecision:
    return TurnDecision(
        evaluation=AnswerEvaluation(coverage="good", strengths=["clear"]),
        decision="next_area",
        next_question=question,
        question_area="Core",
    )


def _setup_start_session_deps(monkeypatch, *, brief_version: int, plan_rows: list[dict]):
    decision = _decision("First question?")
    monkeypatch.setattr(interview_service, "_require_usable_model", AsyncMock())
    monkeypatch.setattr(interview_service, "_lock_track_starts", AsyncMock())
    monkeypatch.setattr(interview_service, "_track_history", AsyncMock(return_value=[]))
    monkeypatch.setattr(
        interview_service, "_track_practice_history", AsyncMock(return_value=([], []))
    )
    monkeypatch.setattr(interview_service, "_dispatch_feedback", AsyncMock())
    monkeypatch.setattr(
        interview_service.question_plan,
        "build_question_plan",
        AsyncMock(return_value=list(plan_rows)),
    )
    monkeypatch.setattr(
        "app.services.candidate_intelligence.get_candidate_intelligence_for_user",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "app.interview.turn_engine.start_explorative",
        AsyncMock(return_value=decision),
    )
    monkeypatch.setattr(interview_service, "_count_turns", AsyncMock(return_value=0))
    track_brief = {
        "track": {"id": str(uuid.uuid4()), "subject": "Backend", "archived": False},
        "brief": {
            "version": brief_version,
            "content": {"summary": f"v{brief_version}", "question_areas": [], "pool": True},
        },
    }
    monkeypatch.setattr(
        interview_service, "get_track_with_brief", AsyncMock(return_value=track_brief)
    )
    topup = Mock()
    monkeypatch.setattr(interview_service, "_maybe_topup", topup)
    return topup


def test_session_brief_version_handles_metadata_and_invalid_values():
    for plan, expected in [
        ([{"_brief_version": 4}], 4),
        ([{"_brief_version": 2, "topic": "SQL"}], 2),
        ([], 1),
        (None, 1),
        ([{}], 1),
        ([{"_brief_version": None}], 1),
        ([{"_brief_version": 0}], 1),
        ([{"_brief_version": -2}], 1),
        ([{"_brief_version": True}], 1),
        ([{"_brief_version": "2"}], 1),
    ]:
        session = SimpleNamespace(question_plan=plan)
        assert track_service.session_brief_version(session) == expected


@pytest.mark.asyncio
async def test_load_graph_filters_exact_brief_version_and_defaults_to_latest():
    track_id = uuid.uuid4()
    v1_brief = InterviewBrief(
        id=uuid.uuid4(),
        track_id=track_id,
        version=1,
        content={"concept_graph": _make_graph("v1_node", "V1 Concept").model_dump(mode="json")},
    )
    v2_brief = InterviewBrief(
        id=uuid.uuid4(),
        track_id=track_id,
        version=2,
        content={"concept_graph": _make_graph("v2_node", "V2 Concept").model_dump(mode="json")},
    )

    pinned_db = Mock(execute=AsyncMock(return_value=_scalar_result(v1_brief)))
    pinned = await load_graph(pinned_db, track_id, brief_version=1)
    assert [node.id for node in pinned.nodes] == ["v1_node"]
    pinned_sql = _compile_sql(pinned_db.execute.await_args.args[0])
    assert f"interview_briefs.track_id = '{track_id}'" in pinned_sql
    assert "interview_briefs.version = 1" in pinned_sql
    assert "ORDER BY" not in pinned_sql.upper()

    latest_db = Mock(execute=AsyncMock(return_value=_scalar_result(v2_brief)))
    latest = await load_graph(latest_db, track_id)
    assert [node.id for node in latest.nodes] == ["v2_node"]
    latest_sql = _compile_sql(latest_db.execute.await_args.args[0])
    assert "ORDER BY interview_briefs.version DESC" in latest_sql
    assert "interview_briefs.version =" not in latest_sql


@pytest.mark.asyncio
async def test_load_graph_callers_pass_session_brief_version(monkeypatch):
    user = SimpleNamespace(id=uuid.uuid4(), name="Ada", professional_title="", skills=[])
    track_id = uuid.uuid4()
    graph = _make_graph("sql", "SQL")
    agenda = Agenda(
        entries=[AgendaEntry(concept_id="sql", reason="bar", priority=1.0)],
        time_budget_min=30,
        opening_concept_id="sql",
        created_from="flat",
    )
    session = InterviewSession(
        id=uuid.uuid4(),
        user_id=user.id,
        track_id=track_id,
        mode="strict",
        duration_minutes=30,
        created_at=datetime.now(UTC),
        question_plan=[{"_brief_version": 2, "topic": "SQL"}],
        agenda=agenda.model_dump(),
        concept_state={"_web_notes": {"sql": {"notes": "Join types"}}},
    )

    monkeypatch.setattr("app.services.events.publish_graph_backfill", AsyncMock())
    session_loader = AsyncMock(return_value=graph)
    monkeypatch.setattr("app.interview.turn_engine._session.load_graph", session_loader)
    monkeypatch.setattr(
        "app.interview.turn_engine._session._revision_due", AsyncMock(return_value=[])
    )
    monkeypatch.setattr(
        "app.interview.turn_engine._session.track_history", AsyncMock(return_value=[])
    )
    monkeypatch.setattr(
        "app.interview.turn_engine._session.concept_notes", AsyncMock(return_value=("", []))
    )
    monkeypatch.setattr(
        "app.interview.turn_engine._session.run_explorative_turn",
        AsyncMock(
            return_value=SimpleNamespace(
                decision=_decision("Explain joins?"),
                concept_id="sql",
                move="opening",
                states={},
                graph=graph,
                trace={},
                ladder_level="primary",
            )
        ),
    )

    db = Mock(get=AsyncMock(return_value=Track(id=track_id, user_id=user.id, subject="SQL")))
    await start_explorative(db, session, {}, user=user)
    assert session_loader.await_args.kwargs == {"brief_version": 2}
    assert session.question_plan[0]["_brief_version"] == 2

    turn = SessionTurn(
        session_id=session.id,
        turn_index=1,
        question_area="SQL",
        question="Explain joins?",
        answer="Inner joins match keys.",
        concept_id="sql",
        move="opening",
    )
    db.execute = AsyncMock(return_value=_scalars_result([turn]))
    session.question_plan = [{"_brief_version": 3, "topic": "SQL"}]
    await decide_explorative(db, session, {}, last_answer=turn.answer, mongo_db=None)
    assert session_loader.await_args.kwargs == {"brief_version": 3}

    completion_loader = AsyncMock(return_value=graph)
    monkeypatch.setattr("app.interview.turn_engine._completion.load_graph", completion_loader)
    monkeypatch.setattr("app.interview.turn_engine._completion._write_metrics", AsyncMock())
    monkeypatch.setattr("app.interview.turn_engine._completion._roll_mastery", AsyncMock())
    monkeypatch.setattr("app.interview.answer_patterns.persist_session_patterns", AsyncMock())
    session.question_plan = [{"_brief_version": 2}]
    await on_session_completed(db, session, mongo_db=None)
    assert completion_loader.await_args.kwargs == {"brief_version": 2}

    feedback_loader = AsyncMock(return_value=graph)
    monkeypatch.setattr("app.interview.concept_graph.load_graph", feedback_loader)
    session.concept_state = {"_web_notes": {"sql": {"notes": "Join types"}}}
    notes = await feedback_service._session_reference_notes(db, session, [turn])
    assert notes == {"SQL": "Join types"}
    assert feedback_loader.await_args.kwargs == {"brief_version": 2}


@pytest.mark.asyncio
async def test_revise_brief_clones_concept_nodes_to_new_brief(monkeypatch):
    user = SimpleNamespace(id=uuid.uuid4())
    track = Track(id=uuid.uuid4(), user_id=user.id, subject="Systems", archived_at=None)
    old_brief = InterviewBrief(
        id=uuid.uuid4(),
        track_id=track.id,
        version=1,
        content={"summary": "Old", "candidate_angle_notes": "Notes"},
        created_at=datetime.now(UTC),
    )
    existing_node = ConceptNodeRow(
        id=uuid.uuid4(),
        track_id=track.id,
        brief_id=old_brief.id,
        node_id="n1",
        key="consensus",
        name="Consensus",
        area="Distributed Systems",
        bar_depth=3,
        weight=1.5,
        origin="authored",
    )
    added = []

    async def _flush():
        for item in added:
            if isinstance(item, InterviewBrief) and item.id is None:
                item.id = uuid.uuid4()
            if isinstance(item, InterviewBrief) and item.created_at is None:
                item.created_at = datetime.now(UTC)

    db = Mock(
        scalar=AsyncMock(return_value=track),
        execute=AsyncMock(return_value=_scalars_result([existing_node])),
        add=Mock(side_effect=added.append),
        flush=AsyncMock(side_effect=_flush),
        commit=AsyncMock(),
    )
    monkeypatch.setattr(track_service, "_latest_brief", AsyncMock(return_value=old_brief))

    result = await track_service.revise_brief(db, user, track.id, 1, "New", "Focus")
    assert result["version"] == 2
    new_brief = next(item for item in added if isinstance(item, InterviewBrief))
    cloned = [item for item in added if isinstance(item, ConceptNodeRow)]
    assert len(cloned) == 1
    assert cloned[0].brief_id == new_brief.id
    assert cloned[0].brief_id != old_brief.id
    assert cloned[0].track_id == track.id
    assert cloned[0].node_id == "n1"
    assert cloned[0].key == "consensus"
    assert cloned[0].name == "Consensus"
    assert cloned[0].area == "Distributed Systems"
    assert cloned[0].bar_depth == 3
    assert cloned[0].weight == 1.5
    assert cloned[0].origin == "authored"
    assert "FOR UPDATE" in _compile_sql(db.scalar.await_args.args[0]).upper()


@pytest.mark.asyncio
async def test_archive_track_locks_track_with_for_update():
    user = SimpleNamespace(id=uuid.uuid4())
    track = Track(
        id=uuid.uuid4(),
        user_id=user.id,
        track_type="topic",
        subject="Databases",
        status="active",
        brief_status="ready",
        graph_status="ready",
        archived_at=None,
        created_at=datetime.now(UTC),
    )
    db = Mock(
        scalar=AsyncMock(return_value=track),
        execute=AsyncMock(),
        commit=AsyncMock(),
        refresh=AsyncMock(),
    )

    result = await track_service.archive_track(db, user, track.id)
    assert result["track"]["archived"] is True
    sql = _compile_sql(db.scalar.await_args.args[0]).upper()
    assert "FOR UPDATE" in sql
    assert f"TRACKS.ID = '{track.id}'".upper() in sql
    assert f"TRACKS.USER_ID = '{user.id}'".upper() in sql


@pytest.mark.asyncio
async def test_start_session_aborts_empty_v1_when_brief_is_v2_and_pins_empty_plan(monkeypatch):
    user = SimpleNamespace(id=uuid.uuid4(), email="owner@example.com")
    track_id = uuid.uuid4()
    topup = _setup_start_session_deps(monkeypatch, brief_version=2, plan_rows=[])

    stale_empty = InterviewSession(
        id=uuid.uuid4(),
        track_id=track_id,
        user_id=user.id,
        mode="strict",
        status="in_progress",
        duration_minutes=60,
        created_at=datetime.now(UTC),
        question_plan=[
            {
                "_brief_version": 1,
                "_session_opts": {
                    "use_resume": False,
                    "include_vault_topics": False,
                    "focus_weak": False,
                    "defense_mode": False,
                    "persona_id": "balanced",
                },
            }
        ],
    )
    monkeypatch.setattr(
        interview_service, "_list_open_sessions_for_track", AsyncMock(return_value=[stale_empty])
    )
    monkeypatch.setattr(interview_service, "_answered_turn_count", AsyncMock(return_value=0))
    added = []

    async def _refresh(obj):
        if getattr(obj, "created_at", None) is None:
            obj.created_at = datetime.now(UTC)

    db = Mock(
        add=Mock(side_effect=added.append),
        commit=AsyncMock(),
        refresh=AsyncMock(side_effect=_refresh),
    )

    started = await interview_service.start_session(db, user, track_id, mode="strict")
    assert stale_empty.status == "aborted"
    created = next(item for item in added if isinstance(item, InterviewSession))
    assert created.id != stale_empty.id
    assert created.question_plan == [{"_brief_version": 2}]
    assert started["session"]["brief_version"] == 2
    assert topup.call_args.kwargs["brief_version"] == 2


@pytest.mark.asyncio
async def test_start_session_reuses_empty_session_with_matching_brief_version(monkeypatch):
    user = SimpleNamespace(id=uuid.uuid4(), email="owner@example.com")
    track_id = uuid.uuid4()
    _setup_start_session_deps(monkeypatch, brief_version=2, plan_rows=[])

    matching_empty = InterviewSession(
        id=uuid.uuid4(),
        track_id=track_id,
        user_id=user.id,
        mode="strict",
        status="in_progress",
        duration_minutes=60,
        created_at=datetime.now(UTC),
        question_plan=[
            {
                "_brief_version": 2,
                "_session_opts": {
                    "use_resume": False,
                    "include_vault_topics": False,
                    "focus_weak": False,
                    "defense_mode": False,
                    "persona_id": "balanced",
                },
            }
        ],
    )
    existing_turn = SessionTurn(
        session_id=matching_empty.id,
        turn_index=1,
        question_area="Core",
        question="Existing Q1?",
        question_type="conceptual",
    )
    monkeypatch.setattr(
        interview_service, "_list_open_sessions_for_track", AsyncMock(return_value=[matching_empty])
    )
    monkeypatch.setattr(interview_service, "_answered_turn_count", AsyncMock(return_value=0))
    monkeypatch.setattr(interview_service, "_latest_turn", AsyncMock(return_value=existing_turn))
    db = Mock(add=Mock(), commit=AsyncMock(), refresh=AsyncMock())

    started = await interview_service.start_session(db, user, track_id, mode="strict")
    assert started["session"]["id"] == str(matching_empty.id)
    assert started["session"]["brief_version"] == 2
    assert matching_empty.status == "in_progress"
    db.add.assert_not_called()


@pytest.mark.asyncio
async def test_run_pool_topup_locks_exact_brief_version_and_handles_missing_rows(monkeypatch):
    track_id = uuid.uuid4()
    track = Track(id=track_id, user_id=uuid.uuid4(), track_type="topic", subject="Algorithms")
    brief_v1 = InterviewBrief(
        id=uuid.uuid4(),
        track_id=track_id,
        version=1,
        content={"pool": True, "question_bank": [{"question": "Q1"}]},
    )

    events = []

    async def _extend(**kwargs):
        events.append("extend")
        return [{"question": "Q2"}]

    executed = []

    async def _execute(stmt):
        executed.append(stmt)
        return _scalar_result(brief_v1)

    db = Mock(
        get=AsyncMock(return_value=track),
        execute=AsyncMock(side_effect=_execute),
        commit=AsyncMock(side_effect=lambda: events.append("commit")),
    )
    monkeypatch.setattr(interview_service, "SessionFactory", _async_session_factory(db))
    monkeypatch.setattr(interview_service, "extend_question_pool", _extend)
    monkeypatch.setattr(interview_service, "flag_modified", Mock())

    await interview_service._run_pool_topup(track_id, brief_version=1)
    assert len(executed) == 2
    assert "interview_briefs.version = 1" in _compile_sql(executed[0])
    locked_sql = _compile_sql(executed[1])
    assert "interview_briefs.version = 1" in locked_sql
    assert "FOR UPDATE" in locked_sql.upper()
    assert events == ["commit", "extend", "commit"]
    assert brief_v1.content["question_bank"] == [{"question": "Q1"}, {"question": "Q2"}]

    # brief_version=None pins the version read before extend_question_pool.
    brief_v3 = InterviewBrief(
        id=uuid.uuid4(),
        track_id=track_id,
        version=3,
        content={"pool": True, "question_bank": []},
    )
    executed.clear()

    async def _execute_latest(stmt):
        executed.append(stmt)
        return _scalar_result(brief_v3)

    db.execute = AsyncMock(side_effect=_execute_latest)
    await interview_service._run_pool_topup(track_id)
    assert "ORDER BY interview_briefs.version DESC" in _compile_sql(executed[0])
    pinned_sql = _compile_sql(executed[1])
    assert "interview_briefs.version = 3" in pinned_sql
    assert "FOR UPDATE" in pinned_sql.upper()

    # Missing on locked re-fetch returns cleanly without mutating or failing.
    extend_mock = AsyncMock(return_value=[{"question": "Q3"}])
    monkeypatch.setattr(interview_service, "extend_question_pool", extend_mock)
    db.execute = AsyncMock(side_effect=[_scalar_result(brief_v1), _scalar_result(None)])
    db.commit = AsyncMock()
    await interview_service._run_pool_topup(track_id, brief_version=1)
    assert db.commit.await_count == 1  # only the pre-LLM snapshot release commit

    # Missing on initial lookup never calls extend_question_pool.
    extend_mock.reset_mock()
    db.execute = AsyncMock(return_value=_scalar_result(None))
    db.commit = AsyncMock()
    await interview_service._run_pool_topup(track_id, brief_version=9)
    extend_mock.assert_not_awaited()
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_submit_answer_guards_missing_brief_and_missing_content(monkeypatch):
    user = SimpleNamespace(id=uuid.uuid4())
    session = InterviewSession(
        id=uuid.uuid4(),
        track_id=uuid.uuid4(),
        user_id=user.id,
        mode="strict",
        status="in_progress",
        duration_minutes=60,
        created_at=datetime.now(UTC),
        question_plan=[{"_brief_version": 2}],
    )
    last_turn = SessionTurn(
        id=uuid.uuid4(),
        session_id=session.id,
        turn_index=1,
        question_area="Core",
        question="Q1?",
        question_type="conceptual",
    )
    monkeypatch.setattr(interview_service, "_owned_session", AsyncMock(return_value=session))
    monkeypatch.setattr(interview_service, "session_lock", AsyncMock())
    monkeypatch.setattr(interview_service, "_latest_turn", AsyncMock(return_value=last_turn))

    for missing in (None, {"track": {}, "brief": None}, {"track": {}}):
        last_turn.answer = None
        db = Mock(refresh=AsyncMock(), rollback=AsyncMock(), commit=AsyncMock())
        monkeypatch.setattr(
            interview_service, "get_track_with_brief", AsyncMock(return_value=missing)
        )
        with pytest.raises(LookupError, match="brief_not_found"):
            await interview_service.submit_answer(db, user, session.id, "my answer")
        db.rollback.assert_awaited_once()

    # Dict brief without "content" passes {} to _decide instead of raising KeyError.
    last_turn.answer = None
    db = Mock(refresh=AsyncMock(), rollback=AsyncMock(), commit=AsyncMock())
    monkeypatch.setattr(
        interview_service,
        "get_track_with_brief",
        AsyncMock(return_value={"track": {}, "brief": {"version": 2}}),
    )
    decide_mock = AsyncMock(return_value=_decision("Q2?"))
    monkeypatch.setattr(interview_service, "_decide", decide_mock)

    async def _fake_run_phase(_phase, fn, **_kw):
        return SimpleNamespace(value=await fn(None))

    monkeypatch.setattr(interview_service, "run_phase", _fake_run_phase)
    monkeypatch.setattr(interview_service, "_turns", AsyncMock(return_value=[last_turn]))
    monkeypatch.setattr(interview_service, "_count_turns_for_cap", AsyncMock(return_value=1))
    monkeypatch.setattr(
        interview_service,
        "_append_turn",
        AsyncMock(
            return_value=SessionTurn(
                session_id=session.id,
                turn_index=2,
                question_area="Core",
                question="Q2?",
                question_type="conceptual",
            )
        ),
    )
    monkeypatch.setattr(interview_service, "_emit_session", Mock())
    res = await interview_service.submit_answer(db, user, session.id, "my answer")
    assert res["completed"] is False
    assert decide_mock.await_args.args[2] == {}
