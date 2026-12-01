# resilience.incidents

## Owns

Open failure incidents. Repeated failures with the same phase, module, cause, and entity keys share one document.

## Public API

`Incident`, `record`, `resolve_matching`, `summary`, `list_incidents`.

## Inputs

`record` takes a phase, module, cause, optional entity dict, the exception, and whether the ladder is exhausted.

## Outputs

`summary` returns `{open, exhausted, by_module}`. `list_incidents` returns `Incident` rows, including `recent_entities` (the last 20 entity maps). `resolve_matching` returns how many rows it closed. A new row emits `incident_opened`. A close emits `incident_resolved`. Admin reads them at `GET /api/v1/admin/incidents` and `GET /api/v1/admin/incidents/summary`.

## Storage

Mongo collection `incidents`. Unique partial index on `fingerprint` where status is `open` or `exhausted`. TTL 90 days on `resolved_at`. The last 20 entity id maps are kept on `recent_entities`. The fingerprint hashes keys only.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| 1,000 failures become 1,000 rows | entity keys differ, so the fingerprint differs |
| A resolved incident stays on the banner | `resolved_at` was not set, so status is still open |
| Admin list is 401 | the request has no access cookie or bearer token |
