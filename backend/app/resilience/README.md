# resilience

## Owns

Per-phase retry policy, error classification, and the escalation ladder (`run_phase`). Incident storage is `app.resilience.incidents`. The background healer is `app.resilience.healer`.

## Public API

`Phase`, `RetryPolicy`, `POLICIES`, `policy_for`, `classify`, `AttemptCtx`, `PhaseResult`, `run_phase`.

## Inputs

A phase, an async attempt function that receives `AttemptCtx`, and an optional async fallback. Policies are overridable with `RESILIENCE_<PHASE>_MAX_ATTEMPTS`, `_BASE_DELAY_S`, `_MAX_DELAY_S`, and `_TOTAL_BUDGET_S`.

## Outputs

`PhaseResult` with the value, attempt count, ladder level (`direct`, `retry`, `model_fallback`, `repair`, `deterministic_fallback`), and cause list. Exhausted runs and fallbacks call `record_incident`. A success after at least one failure calls `resolve_incident`. Every terminal outcome emits analytics event `phase_result`.

## Storage

Incidents live in Mongo via `app.resilience.incidents`.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| A phase never retries | `classify` cause is outside `retry_on` |
| Retries blow the request budget | `POLICIES` for that phase and `RESILIENCE_*` env |
| Tests hang on backoff | patch `app.resilience._runner.sleeper` and `clock` |
