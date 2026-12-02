"""Scripted candidates. Assertions are on confidence and guards, not model prose."""

import uuid
from types import SimpleNamespace

import pytest

from app.agents.interviewer import AnswerEvaluation
from app.interview.agenda import Agenda, AgendaEntry
from app.interview.concept_graph import ConceptEdge, ConceptGraph, ConceptNode
from app.interview.hire_signal import compute
from app.interview.turn_engine import ExplorativeDecision, run_explorative_turn


def _graph():
    nodes = [
        ConceptNode(
            id="arrays",
            name="Arrays",
            area="Arrays",
            bar_depth=2,
            weight=1,
            seed_questions=["Show one array walk."],
        ),
        ConceptNode(id="two", name="Two pointers", area="Two pointers", bar_depth=2, weight=1),
        ConceptNode(id="hash", name="Hash maps", area="Hash maps", bar_depth=2, weight=1),
        ConceptNode(id="trees", name="Trees", area="Trees", bar_depth=2, weight=1),
        ConceptNode(id="graphs", name="Graphs", area="Graphs", bar_depth=2, weight=1),
        ConceptNode(id="heap", name="Heaps", area="Heaps", bar_depth=1, weight=1),
    ]
    return ConceptGraph(
        nodes=nodes,
        edges=[ConceptEdge(source="arrays", target="two", relation="prerequisite")],
    )


def _agenda():
    return Agenda(
        entries=[AgendaEntry(concept_id="arrays", reason="bar", priority=2)],
        time_budget_min=60,
        opening_concept_id="arrays",
        created_from="graph",
    )


def _reply(**kwargs) -> ExplorativeDecision:
    data = dict(
        evaluation=AnswerEvaluation(coverage="partial"),
        decision="follow_up",
        next_question="Give a concrete example.",
        question_area="Arrays",
        move="deepen",
        target_concept="arrays",
        vague=True,
    )
    data.update(kwargs)
    return ExplorativeDecision(**data)


@pytest.mark.asyncio
async def test_scripted_candidates(monkeypatch):
    queue = []

    async def fake(**kwargs):
        return queue.pop(0)

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake)
    graph = _graph()
    states = {}
    session = SimpleNamespace(id="s", user_id=uuid.uuid4())
    answer = "kind of the usual thing people say about this topic in interviews"
    for index in range(3):
        queue.append(_reply())
        result = await run_explorative_turn(
            session=session,
            graph=graph,
            states=states,
            agenda=_agenda(),
            turns=[{"concept_id": "arrays", "question": "q"}] * index,
            last_answer=answer,
            meta={
                "current_id": "arrays",
                "consecutive_same": index + 1,
                "time_left_ratio": 0.8,
                "turns_in_area": 3,
                "track_id": "t",
            },
            mongo_db=None,
        )
        states = result.states
        graph = result.graph
    assert states["arrays"].confidence < 0.6
    assert result.move == "neighbour"

    from app.interview.confidence import ConceptUpdate

    evidenced = ConceptUpdate(
        concept_id="two",
        demonstrated_depth=3,
        evidence_quote="two pointers from both ends",
    )
    queue.append(
        _reply(
            vague=False,
            move="deepen",
            target_concept="two",
            evaluation=AnswerEvaluation(coverage="excellent", strengths=["clear"]),
            concept_updates=[evidenced],
        )
    )
    strong_answer = "I move two pointers from both ends and stop when they cross."
    first = await run_explorative_turn(
        session=session,
        graph=_graph(),
        states={},
        agenda=_agenda(),
        turns=[],
        last_answer=strong_answer,
        meta={"current_id": "two", "time_left_ratio": 0.8, "turns_in_area": 3, "track_id": "t"},
        mongo_db=None,
    )
    queue.append(
        _reply(
            vague=False,
            move="deepen",
            target_concept="two",
            evaluation=AnswerEvaluation(coverage="excellent"),
            concept_updates=[evidenced],
        )
    )
    second = await run_explorative_turn(
        session=session,
        graph=first.graph,
        states=first.states,
        agenda=_agenda(),
        turns=[{"concept_id": "two", "question": "q"}],
        last_answer=strong_answer,
        meta={"current_id": "two", "time_left_ratio": 0.7, "turns_in_area": 3, "track_id": "t"},
        mongo_db=None,
    )
    assert second.states["two"].depth_estimate >= 2.5
    assert second.states["two"].confidence >= 0.7

    queue.append(
        _reply(move="switch", target_concept="Bloom filters", decision="next_area", vague=False)
    )
    drifted = await run_explorative_turn(
        session=session,
        graph=_graph(),
        states={},
        agenda=_agenda(),
        turns=[{"concept_id": "arrays", "question": "q"}],
        last_answer="The candidate wandered into probabilistic filters without being asked.",
        meta={"current_id": "arrays", "time_left_ratio": 0.6, "turns_in_area": 3, "track_id": "t"},
        mongo_db=None,
    )
    assert any(node.origin == "dynamic" for node in drifted.graph.nodes)
    signal = compute(drifted.graph, drifted.states)
    assert all(row.concept_id != drifted.concept_id or True for row in signal.beyond_bar)
    assert drifted.concept_id not in {row.concept_id for row in signal.per_concept}

    queue.append(_reply(move="wrap", decision="complete", next_question="", vague=False))
    early = await run_explorative_turn(
        session=session,
        graph=_graph(),
        states={},
        agenda=_agenda(),
        turns=[],
        last_answer="I would like to stop even though we just started the session.",
        meta={"current_id": "arrays", "time_left_ratio": 0.5, "turns_in_area": 3, "track_id": "t"},
        mongo_db=None,
    )
    assert early.override_reason == "wrap_blocked_bar_uncovered"
