"""P6: user identity is threaded from callers into the LLM gateway for BYOK.

These tests patch the gateway function at the agent module boundary and assert
that a real user id reaches it. No key material is involved here.
"""

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.agents import feedback_agent, onboarding, track_creator
from app.agents.feedback_agent import FeedbackReportContent, _EvidenceList
from app.agents.interviewer import TurnDecision
from app.agents.onboarding import OnboardingTurn
from app.agents.question_plan import build_question_plan as real_build_question_plan
from app.agents.track_creator import InterviewBriefContent
from app.services import readiness as readiness_service

UID = uuid.UUID("9e1c4d2f-3b7a-4c18-9f02-6a5d8e0b1c34")


def _decision() -> TurnDecision:
    return TurnDecision(
        evaluation={"coverage": "good", "strengths": ["s"], "gaps": []},
        decision="follow_up",
        next_question="What is the average lookup complexity of a hashmap?",
        question_area="Hashmaps",
    )


def _interview_payload() -> dict:
    return {
        "mode": "strict",
        "last_answer": (
            "A hashmap stores key-value pairs and gives average O(1) lookup "
            "by hashing the key into buckets."
        ),
        "asked_questions": [],
        "remaining_areas": [],
        "covered_areas": [],
        "questions_remaining": 9,
    }


@pytest.mark.asyncio
async def test_turn_engine_forwards_user_id_to_gateway(monkeypatch):
    from app.agents.interviewer import AnswerEvaluation
    from app.interview.agenda import Agenda, AgendaEntry
    from app.interview.concept_graph import ConceptGraph, ConceptNode
    from app.interview.turn_engine import ExplorativeDecision, run_explorative_turn

    seen: list[uuid.UUID | None] = []

    async def fake_structured(*, user_id=None, **_kwargs):
        seen.append(user_id)
        return ExplorativeDecision(
            evaluation=AnswerEvaluation(coverage="good", strengths=["s"], gaps=[]),
            decision="follow_up",
            next_question="What is the average lookup complexity of a hashmap?",
            question_area="Hashmaps",
            move="deepen",
            target_concept="hashmaps",
        )

    nodes = [
        ConceptNode(id="hashmaps", name="Hashmaps", area="Hashmaps", bar_depth=2, weight=1),
        ConceptNode(id="n1", name="N1", area="N1", bar_depth=2, weight=1),
        ConceptNode(id="n2", name="N2", area="N2", bar_depth=2, weight=1),
        ConceptNode(id="n3", name="N3", area="N3", bar_depth=2, weight=1),
        ConceptNode(id="n4", name="N4", area="N4", bar_depth=2, weight=1),
        ConceptNode(id="n5", name="N5", area="N5", bar_depth=2, weight=1),
    ]
    graph = ConceptGraph(nodes=nodes, edges=[])
    agenda = Agenda(
        entries=[AgendaEntry(concept_id="hashmaps", reason="bar", priority=2)],
        time_budget_min=60,
        opening_concept_id="hashmaps",
        created_from="graph",
    )
    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake_structured)

    await run_explorative_turn(
        session=SimpleNamespace(id=uuid.uuid4(), user_id=UID),
        graph=graph,
        states={},
        agenda=agenda,
        turns=[{"concept_id": "hashmaps", "question": "Explain hashmaps."}],
        last_answer="A hashmap stores key-value pairs and gives average O(1) lookup.",
        meta={"current_id": "hashmaps", "time_left_ratio": 0.8, "mode": "strict"},
        mongo_db=None,
    )

    assert seen == [UID]


@pytest.mark.asyncio
async def test_interview_service_decide_forwards_user_id(monkeypatch):
    from app.services import interview_service

    seen: list[uuid.UUID | None] = []

    async def fake_decide(db, session, brief_content, *, last_answer, mongo_db=None):
        seen.append(getattr(session, "user_id", None))
        return _decision()

    monkeypatch.setattr("app.interview.turn_engine.decide_explorative", fake_decide)

    session = SimpleNamespace(
        id=uuid.uuid4(),
        user_id=UID,
        track_id=uuid.uuid4(),
        mode="strict",
        question_plan=None,
        status="in_progress",
    )
    await interview_service._decide(
        None, session, brief_content={}, last_answer="a substantive answer"
    )

    assert seen == [UID]


@pytest.mark.asyncio
async def test_onboarding_turn_forwards_user_id_to_gateway(monkeypatch):
    seen: list[uuid.UUID | None] = []

    async def fake_structured(client=None, *, user_id=None, **_kwargs):
        seen.append(user_id)
        return OnboardingTurn(reply="Tell me about a project you enjoyed.")

    monkeypatch.setattr(onboarding, "structured_completion", fake_structured)

    await onboarding.run_onboarding_turn(message="hi", history=[], vault_summary=[], user_id=UID)

    assert seen == [UID]


@pytest.mark.asyncio
async def test_onboarding_graph_passes_user_id_to_turn_runner():
    seen: list[uuid.UUID | None] = []

    async def turn_runner(*, message, user_id=None, **_kwargs):
        seen.append(user_id)
        return OnboardingTurn(reply="What did you work on recently?")

    graph = onboarding.build_onboarding_graph(turn_runner=turn_runner)
    await graph.ainvoke({"message": "hi", "user_id": UID})

    assert seen == [UID]


@pytest.mark.asyncio
async def test_track_authoring_forwards_user_id_to_gateway(monkeypatch):
    seen: list[uuid.UUID | None] = []

    async def fake_structured(client=None, *, user_id=None, **_kwargs):
        seen.append(user_id)
        return InterviewBriefContent(summary="Arrays and hashing")

    monkeypatch.setattr(track_creator, "structured_completion", fake_structured)

    await track_creator.run_track_creator_turn(
        objective={"subject": "Arrays"}, vault_summary=[], user_id=UID
    )

    assert seen == [UID]


@pytest.mark.asyncio
async def test_track_creator_graph_passes_user_id_to_author_runner():
    seen: list[uuid.UUID | None] = []

    async def turn_runner(*, objective, user_id=None, **_kwargs):
        seen.append(user_id)
        return InterviewBriefContent(summary="Arrays and hashing")

    graph = track_creator.build_track_creator_graph(turn_runner=turn_runner)
    await graph.ainvoke({"objective": {"subject": "Arrays"}, "user_id": UID})

    assert seen == [UID]


@pytest.mark.asyncio
async def test_track_service_passes_owner_id_into_authoring(monkeypatch):
    from app.services import track_service

    seen: dict = {}

    async def fake_build(**kwargs):
        seen.update(kwargs)
        return {"summary": "Arrays"}

    async def no_vault(*_args, **_kwargs):
        return []

    async def fail_snapshot(*_args, **_kwargs):
        raise RuntimeError("no snapshot")

    class FakeDb:
        def __init__(self) -> None:
            self.track = SimpleNamespace(
                id=uuid.uuid4(),
                user_id=UID,
                track_type="topic",
                subject="Arrays",
                company=None,
                jd_text=None,
                brief_status="authoring",
            )

        async def get(self, _model, _track_id):
            return self.track

        async def flush(self) -> None:
            return None

        async def commit(self) -> None:
            return None

        async def refresh(self, obj) -> None:
            obj.created_at = datetime.now(UTC)
            return None

        def add(self, _obj) -> None:
            return None

    monkeypatch.setattr(track_service, "build_track_creator_brief", fake_build)
    monkeypatch.setattr(track_service, "vault_summary", no_vault)
    monkeypatch.setattr(
        "app.services.candidate_intelligence.get_candidate_intelligence_for_user", fail_snapshot
    )

    # Concept-graph authoring runs after the brief; it must bill the same owner.
    from app.interview import concept_graph
    from app.interview.concept_graph.contracts import ConceptGraph, ConceptNode

    graph_user_ids: list[uuid.UUID | None] = []

    async def fake_graph_completion(*, user_id=None, **_kwargs):
        graph_user_ids.append(user_id)
        # Authored graphs need 6-30 nodes to validate.
        nodes = [ConceptNode(id=f"c{i}", name=f"Concept {i}", area="Arrays") for i in range(6)]
        return ConceptGraph(nodes=nodes)

    async def noop(*_args, **_kwargs):
        return None

    monkeypatch.setattr(
        "app.interview.concept_graph._author.structured_completion", fake_graph_completion
    )
    monkeypatch.setattr(concept_graph, "save_graph", noop)
    monkeypatch.setattr(concept_graph, "index_graph_vectors", noop)

    result = await track_service.author_brief_for_track(FakeDb(), uuid.uuid4())

    assert result["brief"]["content"]["summary"] == "Arrays"
    assert seen.get("user_id") == UID
    assert graph_user_ids == [UID]


@pytest.mark.asyncio
async def test_feedback_agent_forwards_user_id_to_both_gateway_calls(monkeypatch):
    seen: list[uuid.UUID | None] = []

    async def fake_structured(client=None, *, user_id=None, schema=None, **_kwargs):
        seen.append(user_id)
        if schema is _EvidenceList:
            return schema(items=[{"turn_index": 1, "evidence_excerpt": "chaining"}])
        return schema(actions=[{"turn_index": 1, "strategy": "example"}])

    monkeypatch.setattr(feedback_agent, "structured_completion", fake_structured)

    saved = FeedbackReportContent(
        session_mode="strict",
        summary_overview="One independent answer.",
        coverage_status="PARTIAL",
        question_assessments=[
            feedback_agent.QuestionEvidence(
                turn_index=1,
                question="How do you handle a collision?",
                answer="I would use chaining.",
                coverage="partial",
                observation="Named a strategy.",
            )
        ],
    )
    await feedback_agent.run_feedback_agent(
        payload={"saved_report": saved.model_dump()}, user_id=UID
    )

    assert seen == [UID, UID]


@pytest.mark.asyncio
async def test_feedback_graph_passes_user_id_to_turn_runner():
    seen: list[uuid.UUID | None] = []

    async def turn_runner(*, payload, user_id=None, **_kwargs):
        seen.append(user_id)
        return FeedbackReportContent(
            session_mode="strict", summary_overview="ok", coverage_status="MINIMAL"
        )

    graph = feedback_agent.build_feedback_graph(turn_runner=turn_runner)
    await graph.ainvoke({"payload": {}, "user_id": UID})

    assert seen == [UID]


@pytest.mark.asyncio
async def test_readiness_forwards_parsed_user_id_to_gateway(monkeypatch):
    seen: list[uuid.UUID | None] = []

    async def fake_structured(client=None, *, user_id=None, **_kwargs):
        seen.append(user_id)
        raise RuntimeError("stop here")

    monkeypatch.setattr(readiness_service, "structured_completion", fake_structured)

    result = await readiness_service._llm_enrich(
        client=None, items=[], drafts={}, mongo_db=None, user_id=str(UID)
    )

    assert result is None
    assert seen == [UID]


@pytest.mark.asyncio
async def test_assistance_forwards_user_id_to_gateway(monkeypatch):
    from app.agents import assistance

    seen: list[uuid.UUID | None] = []

    async def fake_structured(client=None, *, user_id=None, **_kwargs):
        seen.append(user_id)
        return assistance.AssistanceContent(level=1, assistance_type="nudge", content="Try X.")

    monkeypatch.setattr(assistance, "structured_completion", fake_structured)

    await assistance.generate_assistance(payload={"level": 1, "coding": False}, user_id=UID)

    assert seen == [UID]


@pytest.mark.asyncio
async def test_question_plan_forwards_user_id_when_llm_enabled(monkeypatch):
    from app.agents import question_plan

    seen: list[uuid.UUID | None] = []

    async def fake_structured(client=None, *, user_id=None, **_kwargs):
        seen.append(user_id)
        raise RuntimeError("fall back to deterministic plan")

    monkeypatch.setattr(question_plan, "structured_completion", fake_structured)

    # conftest stubs build_question_plan for every test; call the real function.
    slots = await real_build_question_plan({}, 2, allow_llm=True, user_id=UID)

    assert seen == [UID]
    assert len(slots) == 2


@pytest.mark.asyncio
async def test_gateway_still_called_without_user_id(monkeypatch):
    """Env-backed path is unchanged when no caller identity exists."""
    seen: list[uuid.UUID | None] = []

    async def fake_structured(client=None, *, user_id=None, **_kwargs):
        seen.append(user_id)
        return OnboardingTurn(reply="hello")

    monkeypatch.setattr(onboarding, "structured_completion", fake_structured)

    await onboarding.run_onboarding_turn(message="hi", history=[], vault_summary=[])

    assert seen == [None]
