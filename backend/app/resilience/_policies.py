"""Per-phase retry budgets. Env RESILIENCE_<PHASE>_* overrides a copy."""

import os

from app.resilience.contracts import Phase, RetryPolicy

RETRYABLE = frozenset({"rate_limit", "timeout", "schema", "upstream_5xx", "connection"})

_ENV_FIELDS: dict[str, tuple[str, type]] = {
    "MAX_ATTEMPTS": ("max_attempts", int),
    "BASE_DELAY_S": ("base_delay_s", float),
    "MAX_DELAY_S": ("max_delay_s", float),
    "TOTAL_BUDGET_S": ("total_budget_s", float),
}


def _policy(
    max_attempts: int,
    base_delay_s: float,
    max_delay_s: float,
    total_budget_s: float,
    *,
    use_model_fallback: bool,
    use_repair_mode: bool,
) -> RetryPolicy:
    return RetryPolicy(
        max_attempts=max_attempts,
        base_delay_s=base_delay_s,
        max_delay_s=max_delay_s,
        total_budget_s=total_budget_s,
        retry_on=RETRYABLE,
        use_model_fallback=use_model_fallback,
        use_repair_mode=use_repair_mode,
    )


_INTERACTIVE = _policy(3, 0.4, 2.0, 8.0, use_model_fallback=True, use_repair_mode=True)
_BACKGROUND = _policy(5, 2, 60, 600, use_model_fallback=True, use_repair_mode=True)
_INFRA = _policy(4, 0.2, 5, 20, use_model_fallback=False, use_repair_mode=False)

POLICIES: dict[Phase, RetryPolicy] = {
    Phase.INTERVIEW_TURN: _INTERACTIVE,
    Phase.INTERVIEW_OPENING: _INTERACTIVE,
    Phase.ONBOARDING_TURN: _INTERACTIVE,
    Phase.ASSISTANCE: _INTERACTIVE,
    Phase.STRUCTURED_PARSE: _INTERACTIVE,
    Phase.BRIEF_AUTHORING: _BACKGROUND,
    Phase.CONCEPT_GRAPH_AUTHORING: _BACKGROUND,
    Phase.FEEDBACK_REPORT: _BACKGROUND,
    Phase.ANALYTICS_ROLLUP: _policy(5, 2, 60, 600, use_model_fallback=False, use_repair_mode=False),
    Phase.EMBEDDING: _INFRA,
    Phase.VECTOR_UPSERT: _INFRA,
    Phase.NATS_PUBLISH: _INFRA,
    Phase.S3_UPLOAD: _INFRA,
    Phase.DB_WRITE: _INFRA,
}


def policy_for(phase: Phase) -> RetryPolicy:
    """Base policy with process env applied. The POLICIES table itself stays fixed."""
    base = POLICIES[phase]
    updates: dict[str, int | float] = {}
    prefix = f"RESILIENCE_{phase.name}_"
    for suffix, (field, caster) in _ENV_FIELDS.items():
        raw = os.environ.get(prefix + suffix)
        if raw is None or raw == "":
            continue
        updates[field] = caster(raw)
    if not updates:
        return base
    return base.model_copy(update=updates)
