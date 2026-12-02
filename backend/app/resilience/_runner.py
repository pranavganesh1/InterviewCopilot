"""Escalation ladder. Sleep and clock are module attributes so tests can fake time."""

import random
import time
from collections.abc import Awaitable, Callable

from app.analytics import emit
from app.core.logging import get_logger
from app.llm_access import LlmNotConfigured
from app.resilience._classify import classify
from app.resilience._policies import policy_for
from app.resilience.contracts import AttemptCtx, Phase, PhaseResult, RetryPolicy

log = get_logger(__name__)

sleeper: Callable[[float], Awaitable[None]]
clock: Callable[[], float]


async def _default_sleeper(seconds: float) -> None:
    import asyncio

    await asyncio.sleep(seconds)


sleeper = _default_sleeper
clock = time.monotonic


async def record_incident(
    phase: str,
    module: str,
    cause: str,
    *,
    entity: dict | None,
    error: BaseException,
    exhausted: bool,
) -> None:
    from app.resilience.incidents import record

    await record(phase, module, cause, entity=entity, error=error, exhausted=exhausted)


async def resolve_incident(phase: str, module: str) -> int:
    from app.resilience.incidents import resolve_matching

    return await resolve_matching(phase, module)


def _schedule(policy: RetryPolicy) -> list[tuple[int, bool]]:
    """(model_index, repair_mode) per attempt.

    The first slots stay on the primary model so a single failure is a retry.
    Model fallback needs a third slot. Repair is the last slot once four fit.
    """
    count = max(policy.max_attempts, 1)
    slots = [(0, False)] * count
    cursor = count
    if policy.use_repair_mode and policy.use_model_fallback and count >= 4:
        cursor -= 1
        slots[cursor] = (1, True)
    elif policy.use_repair_mode and not policy.use_model_fallback and count >= 2:
        cursor -= 1
        slots[cursor] = (0, True)
    if policy.use_model_fallback and cursor >= 3:
        cursor -= 1
        slots[cursor] = (1, False)
    return slots


def _level(attempt: int, model_index: int, repair_mode: bool) -> str:
    if repair_mode:
        return "repair"
    if model_index > 0:
        return "model_fallback"
    if attempt > 1:
        return "retry"
    return "direct"


def _delay(
    policy: RetryPolicy, failures: int, retry_after: float | None, remaining: float
) -> float:
    backoff = min(policy.base_delay_s * (2**failures), policy.max_delay_s)
    if policy.jitter:
        backoff *= 1 + random.uniform(-policy.jitter, policy.jitter)
        backoff = min(backoff, policy.max_delay_s)
    delay = retry_after if retry_after is not None else backoff
    return max(0.0, min(delay, policy.max_delay_s, remaining))


def _retry_after(exc: BaseException) -> float | None:
    raw = getattr(exc, "retry_after_seconds", None)
    if raw is None:
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


async def _run_phase_body[T](
    phase: Phase,
    attempt_fn: Callable[[AttemptCtx], Awaitable[T]],
    *,
    fallback: Callable[[], Awaitable[T]] | None = None,
    entity: dict | None = None,
    policy: RetryPolicy | None = None,
) -> PhaseResult[T]:
    chosen = policy or policy_for(phase)
    module = str((entity or {}).get("module") or phase.value)
    started = clock()
    causes: list[str] = []
    last_error: BaseException | None = None
    slots = _schedule(chosen)

    for index, (model_index, repair_mode) in enumerate(slots):
        if index > 0 and clock() - started >= chosen.total_budget_s:
            break
        ctx = AttemptCtx(attempt=index + 1, model_index=model_index, repair_mode=repair_mode)
        try:
            value = await attempt_fn(ctx)
        except LlmNotConfigured:
            # Not a failure to retry, degrade or record: no model is set up for this
            # caller. Skip the ladder and every deterministic fallback; the API turns
            # it into a 409 that tells the user what to configure.
            raise
        except Exception as exc:
            last_error = exc
            cause = classify(exc)
            causes.append(cause)
            if cause not in chosen.retry_on or index == len(slots) - 1:
                break
            remaining = chosen.total_budget_s - (clock() - started)
            if remaining <= 0:
                break
            delay = _delay(chosen, len(causes) - 1, _retry_after(exc), remaining)
            if delay > 0:
                await sleeper(delay)
            continue
        level = _level(ctx.attempt, ctx.model_index, ctx.repair_mode)
        if causes:
            await resolve_incident(phase.value, module)
        _emit(phase, level, ctx.attempt)
        return PhaseResult(value=value, attempts=ctx.attempt, ladder_level=level, causes=causes)

    if fallback is not None:
        value = await fallback()
        await _record(phase.value, module, causes, entity, last_error, exhausted=False)
        _emit(phase, "deterministic_fallback", len(causes))
        return PhaseResult(
            value=value,
            attempts=len(causes),
            ladder_level="deterministic_fallback",
            causes=causes,
        )

    await _record(phase.value, module, causes, entity, last_error, exhausted=True)
    _emit(phase, _level(len(causes), 0, False), len(causes))
    if last_error is None:
        raise RuntimeError(f"phase {phase.value} produced no result")
    raise last_error


async def run_phase[T](
    phase: Phase,
    attempt_fn: Callable[[AttemptCtx], Awaitable[T]],
    *,
    fallback: Callable[[], Awaitable[T]] | None = None,
    entity: dict | None = None,
    policy: RetryPolicy | None = None,
) -> PhaseResult[T]:
    from app.core.tracing import span

    with span(f"phase:{phase.value.lower()}") as current:
        try:
            result = await _run_phase_body(
                phase,
                attempt_fn,
                fallback=fallback,
                entity=entity,
                policy=policy,
            )
        except Exception:
            if current is not None:
                current.set_attribute("phase", phase.value.lower())
                current.set_attribute("attempt", 0)
                current.set_attribute("ladder_level", "error")
            raise
        if current is not None:
            current.set_attribute("phase", phase.value.lower())
            current.set_attribute("attempt", result.attempts)
            current.set_attribute("ladder_level", result.ladder_level)
        return result


async def _record(
    phase: str,
    module: str,
    causes: list[str],
    entity: dict | None,
    error: BaseException | None,
    *,
    exhausted: bool,
) -> None:
    if error is None:
        return
    try:
        await record_incident(
            phase,
            module,
            causes[-1] if causes else "unknown",
            entity=entity,
            error=error,
            exhausted=exhausted,
        )
    except Exception as exc:
        log.warning("resilience_record_failed", module="resilience", error_class=type(exc).__name__)


def _emit(phase: Phase, ladder_level: str, attempts: int) -> None:
    try:
        emit(
            "phase_result",
            phase=phase.value,
            ladder_level=ladder_level,
            attempts=attempts,
        )
    except Exception as exc:
        log.warning("resilience_emit_failed", module="resilience", error_class=type(exc).__name__)
