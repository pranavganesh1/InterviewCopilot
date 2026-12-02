"""Explorative turn engine."""

from types import SimpleNamespace

import pytest

from app.agents.interviewer import AnswerEvaluation
from app.interview.agenda import Agenda, AgendaEntry
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.interview.confidence import ConceptConfidence
from app.interview.turn_engine import ExplorativeDecision, run_explorative_turn


def _nodes():
    return [
        ConceptNode(
            id="arrays",
            name="Arrays",
            area="Arrays",
            bar_depth=2,
            weight=1,
            seed_questions=["What makes an array random-access?"],
        ),
        ConceptNode(id="two", name="Two pointers", area="Two pointers", bar_depth=2, weight=1),
        ConceptNode(id="hash", name="Hash maps", area="Hash maps", bar_depth=2, weight=1),
        ConceptNode(id="trees", name="Trees", area="Trees", bar_depth=2, weight=1),
        ConceptNode(id="graphs", name="Graphs", area="Graphs", bar_depth=2, weight=1),
        ConceptNode(
            id="heap",
            name="Heaps",
            area="Heaps",
            bar_depth=3,
            weight=3,
            seed_questions=["When is a heap the right structure?"],
        ),
    ]


def _graph():
    return ConceptGraph(nodes=_nodes(), edges=[])


def _agenda():
    return Agenda(
        entries=[AgendaEntry(concept_id="arrays", reason="bar", priority=2)],
        time_budget_min=60,
        opening_concept_id="arrays",
        created_from="graph",
    )


def _decision(**kwargs) -> ExplorativeDecision:
    base = dict(
        evaluation=AnswerEvaluation(coverage="partial", gaps=["thin"]),
        decision="follow_up",
        next_question="How does that change the complexity?",
        question_area="Arrays",
        move="deepen",
        target_concept="arrays",
    )
    base.update(kwargs)
    return ExplorativeDecision(**base)


def _meta(**kwargs):
    meta = {
        "current_id": "arrays",
        "time_left_ratio": 0.8,
        "consecutive_same": 0,
        "remaining_turns": 5,
        "turns_in_area": 0,
        "track_id": "track-1",
        "mode": "strict",
    }
    meta.update(kwargs)
    return meta


@pytest.mark.asyncio
async def test_engine_maps_moves_to_legacy_decisions(monkeypatch):
    seen = {}

    async def fake(**kwargs):
        return seen["decision"]

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake)
    expected = {"deepen": "follow_up", "neighbour": "next_area", "wrap": "complete"}
    for move, legacy in expected.items():
        seen["decision"] = _decision(
            move=move,
            target_concept="two" if move == "neighbour" else "arrays",
            decision="complete" if move == "wrap" else "follow_up",
            next_question="" if move == "wrap" else "How does that change the complexity?",
            evaluation=AnswerEvaluation(
                coverage="good" if move == "neighbour" else "partial",
                strengths=["I used two pointers from both ends"] if move == "neighbour" else [],
                gaps=[] if move == "neighbour" else ["thin"],
            ),
        )
        result = await run_explorative_turn(
            session=SimpleNamespace(id="s", user_id="u"),
            graph=_graph(),
            states={"arrays": ConceptConfidence(concept_id="arrays", attempts=1)},
            agenda=_agenda(),
            turns=[{"concept_id": "arrays", "question": "q"}],
            last_answer="I used two pointers from both ends and stopped at the middle.",
            meta=_meta(
                time_left_ratio=0.1 if move == "wrap" else 0.8,
                turns_in_area=2 if move == "neighbour" else 0,
            ),
            mongo_db=None,
        )
        assert result.decision.decision == legacy


@pytest.mark.asyncio
async def test_engine_synthesises_update_when_missing(monkeypatch):
    async def fake(**kwargs):
        return _decision(
            concept_updates=[],
            evaluation=AnswerEvaluation(
                coverage="good",
                strengths=["A full walk-through of indexing and slices"],
            ),
        )

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake)
    result = await run_explorative_turn(
        session=SimpleNamespace(id="s", user_id="u"),
        graph=_graph(),
        states={},
        agenda=_agenda(),
        turns=[],
        last_answer="A full walk-through of indexing and slices with one concrete example.",
        meta=_meta(),
        mongo_db=None,
    )
    assert result.states["arrays"].attempts == 1
    assert result.states["arrays"].depth_estimate == 2


@pytest.mark.asyncio
async def test_engine_wrap_blocked_redirects_with_seed_question(monkeypatch):
    async def fake(**kwargs):
        return _decision(
            move="wrap", decision="complete", next_question="", target_concept="arrays"
        )

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake)
    result = await run_explorative_turn(
        session=SimpleNamespace(id="s", user_id="u"),
        graph=_graph(),
        states={},
        agenda=_agenda(),
        turns=[],
        last_answer="A reasonably long answer about arrays and their layout in memory.",
        meta=_meta(time_left_ratio=0.5),
        mongo_db=None,
    )
    assert result.override_reason == "wrap_blocked_bar_uncovered"
    assert result.concept_id == "heap"
    assert "heap" in result.decision.next_question.lower()


@pytest.mark.asyncio
async def test_engine_idk_short_circuit_no_llm(monkeypatch):
    async def fake(**kwargs):
        raise AssertionError("llm should not be called")

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake)
    result = await run_explorative_turn(
        session=SimpleNamespace(id="s", user_id="u"),
        graph=_graph(),
        states={},
        agenda=_agenda(),
        turns=[],
        last_answer="idk",
        meta=_meta(),
        mongo_db=None,
    )
    assert result.move == "deepen"
    assert result.states["arrays"].depth_estimate == 0


@pytest.mark.asyncio
async def test_engine_llm_down_uses_stall_seed_and_incident(monkeypatch):
    monkeypatch.setenv("RESILIENCE_INTERVIEW_TURN_MAX_ATTEMPTS", "1")
    monkeypatch.setenv("RESILIENCE_INTERVIEW_TURN_BASE_DELAY_S", "0")
    opened = []

    async def boom(**kwargs):
        raise TimeoutError("down")

    async def fake_record(*args, **kwargs):
        opened.append(args[2])

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", boom)
    monkeypatch.setattr("app.interview.turn_engine._engine.record", fake_record)
    result = await run_explorative_turn(
        session=SimpleNamespace(id="s", user_id="u"),
        graph=_graph(),
        states={},
        agenda=_agenda(),
        turns=[],
        last_answer="A long enough answer that still cannot be scored by the model today.",
        meta=_meta(),
        mongo_db=None,
    )
    assert result.ladder_level == "deterministic_fallback"
    assert "array" in result.decision.next_question.lower()
    assert opened


@pytest.mark.asyncio
async def test_trace_written_and_failure_tolerated(monkeypatch):
    async def fake(**kwargs):
        return _decision()

    async def explode(mongo, doc):
        raise RuntimeError("mongo down")

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake)
    monkeypatch.setattr("app.interview.turn_engine._engine.write_trace", explode)
    result = await run_explorative_turn(
        session=SimpleNamespace(id="s", user_id="u"),
        graph=_graph(),
        states={},
        agenda=_agenda(),
        turns=[],
        last_answer="A long enough answer about arrays to pass the short-answer guard.",
        meta=_meta(),
        mongo_db=object(),
    )
    assert result.trace["trace_error"] is True


@pytest.mark.asyncio
async def test_drift_event_emitted_on_concept_change(monkeypatch):
    events = []

    async def fake(**kwargs):
        return _decision(move="neighbour", target_concept="two", decision="next_area")

    def fake_emit(name, **kwargs):
        events.append(name)

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake)
    monkeypatch.setattr("app.interview.turn_engine._engine.emit", fake_emit)
    await run_explorative_turn(
        session=SimpleNamespace(id="s", user_id="u"),
        graph=_graph(),
        states={
            "arrays": ConceptConfidence(
                concept_id="arrays", attempts=2, depth_estimate=2, confidence=0.8
            )
        },
        agenda=_agenda(),
        turns=[{"concept_id": "arrays", "question": "q"}],
        last_answer="I compared pairs from both ends until the pointers met in the middle.",
        meta=_meta(),
        mongo_db=None,
    )
    assert "concept_drift" in events
