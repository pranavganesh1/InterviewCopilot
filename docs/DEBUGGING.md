# Debugging Guide

This guide covers the backend observability foundation: one ID per request,
uniform error envelopes, readiness inspection, and safe failure reproduction.

## 1. Trace one request end-to-end

Every response carries an `X-Request-ID` header. Every error body carries the
same value as `correlation_id`. That single ID is bound to all structlog events
emitted while the request runs, so you can jump from a user report to logs.

```bash
# Supply your own ID so it is easy to grep (8-64 chars, [A-Za-z0-9_.:-], or a UUID).
curl -i -H 'X-Request-ID: incident-12345' http://localhost:8000/healthz

# Find the matching log lines (local console renderer shown; JSON logs in staging/prod).
grep 'incident-12345' /path/to/backend/logs
```

Incoming IDs are validated: safe tokens (8-64 chars from `[A-Za-z0-9_.:-]`) and
UUIDs are echoed verbatim. Anything else (spaces, angle brackets, over-long
values) is discarded and a fresh `uuid4` is minted, so log lines cannot be
poisoned by untrusted input. The generated ID is still echoed in the response
header and bound to logs.

An error response looks like this:

```json
{
  "detail": "The model is busy. Retry shortly.",
  "code": "model_busy",
  "correlation_id": "incident-12345",
  "retry_after": 7,
  "details": {"component": "llm"}
}
```

- `detail` is user-safe. Existing string details are preserved verbatim; codes
  are added alongside them, never instead of them.
- `code` is a stable machine-readable label. HTTP errors derive one from the
  status (`not_found`, `conflict`, `rate_limited`, ...).
- `correlation_id` always equals the `X-Request-ID` response header.
- Unhandled exceptions return `500` with `detail: "Internal server error"` and
  `code: "internal_error"`. Raw exception messages and tracebacks never reach
  the client.

Related modules:

| Module | What it provides |
| --- | --- |
| `backend/app/core/middleware.py` | Validates/mints the request ID, stores it on `request.state`, echoes the header, emits one `request_completed` event. |
| `backend/app/core/errors.py` | `AppError` plus handlers that build the envelope and preserve existing detail shapes. |
| `backend/app/main.py` | Registers the handlers (`register_exception_handlers`) and the diagnostics router. |

## 2. Inspect readiness

| Endpoint | Purpose |
| --- | --- |
| `GET /healthz` | Liveness only. Does not touch Postgres/Mongo/NATS/LiteLLM/S3. |
| `GET /readyz` | Runs short, read-only probes of all five dependencies. `200` = ready, `503` = degraded. Failure values are class-only labels such as `error: TimeoutError`, never connection strings. |
| `GET /api/v1/admin/diagnostics` | Admin-only (`require_admin`), read-only snapshot: app version, `app_env`, alembic migration head, readiness summary, feature flags and dependency versions. No env values, secrets or connection strings. |

Example:

```bash
curl -s http://localhost:8000/readyz | jq .
curl -s -b cookies.txt http://localhost:8000/api/v1/admin/diagnostics | jq .
```

The `readiness` block in diagnostics is a lightweight configuration/runtime
summary (labels only) and deliberately performs **no** active probes — use
`/readyz` for live dependency status.

## 3. Reproduce common dependency failures

All probes time out after ~3 seconds, so `/readyz` stays usable when a
dependency hangs. Reproduce locally by breaking the dependency, then compare
`/readyz` and the error envelope.

- **Postgres** — point `DATABASE_URL` at an unused port (or stop the Postgres
  container). `/readyz` reports `postgres: "error: ..."`; DB-backed routes
  surface an error envelope with a correlation ID.
- **MongoDB** — stop Mongo or set `MONGO_URL` to a closed port. `/readyz`
  reports `mongo: "error: ..."` or `error: Unavailable`; the vault/chat routes
  that need Mongo return a `503` envelope.
- **NATS** — stop NATS. `/readyz` reports `nats: "disconnected"`; feedback jobs
  stop publishing and are retried by the worker when NATS returns.
- **LiteLLM / LLM** — point `LITELLM_URL` at a closed port or make it return
  `5xx`. `/readyz` reports `litellm: "error: ..."` or `http_503`; LLM-backed
  routes return `503` with a retryable envelope (`code: "model_unavailable"`).

Never paste a real connection string, token, resume or answer into a ticket or
log. Error bodies and probe labels are already redacted for this reason.

## 4. Run the environment doctor

From the repository root:

```bash
make doctor
```

`make doctor` (provided by the local test-harness task) checks the config
contract, dependency reachability and migration state. If `make` is not yet
available in your checkout, run the backend suite directly:

```bash
cd backend && uv run pytest -q
```

## 5. Where things log

All modules use `structlog` via `app.core.logging.get_logger()` and bind a
`module` field. Never add secrets, tokens, resumes, answers or raw exception
text to a log call — use the exception's class name instead.

| Module | Events / fields |
| --- | --- |
| `app.core.middleware` | `request_completed` — exactly one per request: `method`, `path`, `status`, `duration_ms`, `request_id`. |
| `app.core.errors` | `request_failed` — `code`, `status`, `method`, `path`, `correlation_id` (plus `error_class` on 500). No payloads. |
| `app.main` | `readyz_check_failed` — `check` and `error_class` only. |
| `app.api.v1.vault` | `resume_upload_unhandled` — `stage`, `error_class`, `user_id`, `correlation_id`. |
| `app.api.v1.admin_diagnostics` | `admin_diagnostics_viewed` — access audit line, no user data. |
| Workers and services | Domain events (e.g. feedback pipeline stages); correlate with the request ID when one is present. |

In local development `app_env=local` uses the coloured console renderer;
staging/prod use JSON logs. Both include the same event names and fields, so
the grep-based tracing workflow above works in either environment.
