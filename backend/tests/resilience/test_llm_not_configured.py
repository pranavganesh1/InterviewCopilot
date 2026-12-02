"""LlmNotConfigured must reach the API: no retries, no fallbacks, no swallowing."""

import uuid

import pytest

from app.agents import track_creator
from app.core.errors import AppError
from app.interview.concept_graph import author_concept_graph
from app.llm_access import LlmNotConfigured
from app.resilience import Phase, classify, run_phase


@pytest.fixture(autouse=True)
def _no_real_sleep_or_analytics(monkeypatch):
    async def _sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr("app.resilience._runner.sleeper", _sleep)
    monkeypatch.setattr("app.resilience._runner.emit", lambda *args, **kwargs: None)


def test_classify_names_the_cause():
    assert classify(LlmNotConfigured()) == "not_configured"


async def test_run_phase_does_not_retry_fall_back_or_record(monkeypatch):
    calls = {"attempt": 0, "fallback": 0, "incident": 0}

    async def attempt(_ctx):
        calls["attempt"] += 1
        raise LlmNotConfigured()

    async def fallback():
        calls["fallback"] += 1
        return "rules"

    async def incident(*args, **kwargs):
        calls["incident"] += 1

    monkeypatch.setattr("app.resilience._runner.record_incident", incident)
    with pytest.raises(LlmNotConfigured) as exc:
        await run_phase(Phase.ONBOARDING_TURN, attempt, fallback=fallback)
    assert exc.value.code == "llm_not_configured"
    assert isinstance(exc.value, AppError)
    assert calls == {"attempt": 1, "fallback": 0, "incident": 0}


async def test_run_phase_without_fallback_also_propagates():
    async def attempt(_ctx):
        raise LlmNotConfigured(admin_side=True)

    with pytest.raises(LlmNotConfigured):
        await run_phase(Phase.INTERVIEW_TURN, attempt)


async def test_concept_graph_authoring_propagates_instead_of_flat_graph(monkeypatch):
    async def none_configured(**kwargs):
        raise LlmNotConfigured()

    monkeypatch.setattr(
        "app.interview.concept_graph._author.structured_completion", none_configured
    )
    with pytest.raises(LlmNotConfigured):
        await author_concept_graph(
            {"question_areas": ["Hashmaps"], "question_bank": []},
            {"company": "Acme", "id": "t"},
            None,
        )


async def test_question_pool_extension_propagates(monkeypatch):
    async def builder(**kwargs):
        raise LlmNotConfigured()

    monkeypatch.setattr(track_creator, "run_bank_builder_turn", builder)
    monkeypatch.setattr(track_creator, "BANK_CALL_SPACING_S", 0)
    with pytest.raises(LlmNotConfigured):
        await track_creator.extend_question_pool(brief={}, objective={"subject": "x"})


async def test_bank_verification_propagates():
    async def verify_runner(**kwargs):
        raise LlmNotConfigured()

    with pytest.raises(LlmNotConfigured):
        await track_creator._verified_indexes(
            verify_runner, {"subject": "x"}, [{"question": "q"}], {}, user_id=uuid.uuid4()
        )


async def test_pool_topup_task_swallows_it_deliberately(monkeypatch):
    """Fire-and-forget top-up has no caller to inform; it must not crash the task."""
    from app.services import interview_service

    async def boom(**kwargs):
        raise LlmNotConfigured()

    monkeypatch.setattr(interview_service, "extend_question_pool", boom)
    await interview_service._run_pool_topup(uuid.uuid4())  # no track: returns quietly


async def test_question_plan_stays_deterministic_when_llm_is_not_configured(monkeypatch):
    from app.agents.question_plan import build_question_plan

    async def boom(*a, **k):
        raise LlmNotConfigured()

    monkeypatch.setattr("app.agents.question_plan.structured_completion", boom)
    slots = await build_question_plan(
        {"question_areas": [{"topic": "Arrays", "guidance": "x"}]}, 4, allow_llm=True
    )
    assert len(slots) == 4


async def test_readiness_enrichment_is_optional(monkeypatch):
    from app.services import readiness

    async def boom(*a, **k):
        raise LlmNotConfigured()

    monkeypatch.setattr(readiness, "structured_completion", boom)
    out = await readiness._llm_enrich(
        client=None, items=[], drafts={}, mongo_db=None, user_id=str(uuid.uuid4())
    )
    assert out is None
