# admin

## Owns

Admin read models that are not part of the request services.

## Public API

`ProviderStat`, `provider_stats`.

## Inputs

Mongo `llm_call_logs`.

## Outputs

Provider stats for `GET /api/v1/admin/insights/providers`.

## Storage

Reads `llm_call_logs`.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Stats missing one alias | `admin.insights` grouping on `model` |
