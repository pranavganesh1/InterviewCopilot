# admin.insights

## Owns

Per-alias LLM stats for the admin overview.

## Public API

`ProviderStat`, `provider_stats`, `QualityReport`, `quality_series`, session insight types.

## Inputs

`llm_call_logs` documents from the last `days` (default 7). A call counts as a fallback when `fallback` is true or `model_index` is greater than 0. `status` other than `ok` counts as an error.

## Outputs

`list[ProviderStat]` with `alias`, `calls`, `error_rate`, `p50_ms`, `p95_ms`, `cost_usd`, `fallback_share`.

## Storage

Reads Mongo `llm_call_logs`. Writes nothing.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| The providers table is empty | `llm_call_logs.created_at` is outside the window, or the admin route is not mounted |
| Error rate stays 0 | failed calls are not inserted into `llm_call_logs` (only successful calls are logged today) |
