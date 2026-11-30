import pytest

from app.gateway.llm import LLMCause, LLMGatewayError
from app.resilience import Phase, RetryPolicy, policy_for, run_phase


@pytest.fixture(autouse=True)
def _no_real_sleep_or_analytics(monkeypatch):
    async def _sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr("app.resilience._runner.sleeper", _sleep)
    monkeypatch.setattr("app.resilience._runner.emit", lambda *args, **kwargs: None)


async def test_success_first_try_direct():
    async def attempt(ctx):
        assert ctx.attempt == 1
        assert ctx.model_index == 0
        assert ctx.repair_mode is False
        return "ok"

    result = await run_phase(Phase.INTERVIEW_TURN, attempt)
    assert result.value == "ok"
    assert result.attempts == 1
    assert result.ladder_level == "direct"
    assert result.causes == []


async def test_retry_then_success_level_retry():
    calls = []

    async def attempt(ctx):
        calls.append(ctx)
        if len(calls) == 1:
            raise LLMGatewayError("rl", cause=LLMCause.rate_limited)
        return "recovered"

    result = await run_phase(Phase.INTERVIEW_TURN, attempt)
    assert result.value == "recovered"
    assert result.attempts == 2
    assert result.ladder_level == "retry"
    assert result.causes == ["rate_limit"]
    assert calls[1].model_index == 0
    assert calls[1].repair_mode is False


async def test_non_retryable_goes_to_fallback_immediately():
    calls = {"attempt": 0, "fallback": 0}

    async def attempt(_ctx):
        calls["attempt"] += 1
        raise LLMGatewayError("nope", cause=LLMCause.auth_failed)

    async def fallback():
        calls["fallback"] += 1
        return "rules"

    result = await run_phase(Phase.ONBOARDING_TURN, attempt, fallback=fallback)
    assert result.value == "rules"
    assert result.ladder_level == "deterministic_fallback"
    assert calls == {"attempt": 1, "fallback": 1}
    assert result.causes == ["auth"]


async def test_model_fallback_increments_model_index():
    seen: list[int] = []

    async def attempt(ctx):
        seen.append(ctx.model_index)
        if ctx.model_index == 0:
            raise LLMGatewayError("timeout", cause=LLMCause.timeout)
        return "other-model"

    result = await run_phase(Phase.INTERVIEW_TURN, attempt)
    assert result.value == "other-model"
    assert result.ladder_level == "model_fallback"
    assert seen[0] == 0
    assert seen[-1] >= 1


async def test_repair_mode_after_model_fallback():
    seen: list[tuple[int, bool]] = []
    policy = policy_for(Phase.INTERVIEW_TURN).model_copy(update={"max_attempts": 4, "jitter": 0})

    async def attempt(ctx):
        seen.append((ctx.model_index, ctx.repair_mode))
        if not ctx.repair_mode:
            raise LLMGatewayError("schema", cause=LLMCause.schema_rejected)
        return "repaired"

    result = await run_phase(Phase.STRUCTURED_PARSE, attempt, policy=policy)
    assert result.ladder_level == "repair"
    assert result.value == "repaired"
    assert any(index >= 1 and not repair for index, repair in seen)
    assert seen[-1][1] is True


async def test_deterministic_fallback_when_all_fail():
    async def attempt(_ctx):
        raise LLMGatewayError("down", cause=LLMCause.timeout)

    async def fallback():
        return "bank-question"

    result = await run_phase(Phase.INTERVIEW_OPENING, attempt, fallback=fallback)
    assert result.value == "bank-question"
    assert result.ladder_level == "deterministic_fallback"
    assert result.attempts == policy_for(Phase.INTERVIEW_OPENING).max_attempts
    assert result.causes == ["timeout"] * result.attempts


async def test_raises_when_no_fallback():
    async def attempt(_ctx):
        raise LLMGatewayError("db", cause=LLMCause.network)

    with pytest.raises(LLMGatewayError):
        await run_phase(Phase.DB_WRITE, attempt)


async def test_budget_respected(monkeypatch):
    sleeps: list[float] = []
    now = {"t": 0.0}

    async def sleeper(seconds: float) -> None:
        sleeps.append(seconds)
        now["t"] += seconds

    monkeypatch.setattr("app.resilience._runner.sleeper", sleeper)
    monkeypatch.setattr("app.resilience._runner.clock", lambda: now["t"])
    policy = RetryPolicy(
        max_attempts=6,
        base_delay_s=0.4,
        max_delay_s=2.0,
        total_budget_s=8.0,
        jitter=0,
        retry_on=frozenset({"rate_limit"}),
        use_model_fallback=False,
        use_repair_mode=False,
    )

    async def attempt(_ctx):
        raise LLMGatewayError(
            "slow",
            cause=LLMCause.rate_limited,
            retry_after_seconds=30,
        )

    async def fallback():
        return "later"

    result = await run_phase(
        Phase.ASSISTANCE,
        attempt,
        fallback=fallback,
        policy=policy,
    )
    assert result.ladder_level == "deterministic_fallback"
    assert sleeps
    assert sum(sleeps) <= 8.0
    assert max(sleeps) <= 8.0
    assert max(sleeps) < 30
