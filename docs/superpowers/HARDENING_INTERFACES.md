# Hardening pass — shared interface contract

Read this file (absolute path below) before making cross-cutting decisions. It is the shared
hand-off between parallel teammates. **Communicate directly via `team_message` to the named
teammate when your task produces or consumes one of these interfaces. Never edit a file owned
by another teammate — send a message instead.**

Shared file path:
`/Users/saicharanbk/Documents/Github Projects/InterviewCopilot/docs/superpowers/HARDENING_INTERFACES.md`

## Active teammates and ownership

| Teammate | Task | Owns (do not edit outside this) |
|---|---|---|
| `harness-builder` | 2 | `Makefile`, `backend/scripts/test.sh`, `backend/scripts/doctor.py`, `backend/tests/conftest.py`, `README.md` |
| `debuggability-builder` | 3 | `backend/app/core/errors.py`, `backend/app/core/security_headers.py`, `backend/app/core/middleware.py`, `backend/app/core/logging.py`, `backend/app/main.py`, `backend/app/api/v1/admin_diagnostics.py`, `backend/tests/test_errors.py`, `backend/tests/test_request_id.py`, `backend/tests/test_admin_diagnostics.py`, `docs/DEBUGGING.md` |
| `frontend-decomposer` | 11 | `frontend/**` only |

Later tasks (spawn as slots free): 4 prod compose, 5 uploads, 6 HTTP edge, 7 token lifecycle,
8 CSRF, 9 limits, 10 admin performance, 12 docs/counts, 13 final verification.

## Cross-cutting interfaces

### Error envelope (Task 3 → everyone)
- `AppError(code, message, status_code, retry_after=None, details=None)`.
- JSON error body always contains `detail`, `code`, `correlation_id`; optional `retry_after`.
- `detail` stays a plain string wherever an existing test asserts on it.
- `correlation_id` equals the request's `X-Request-ID` (the value echoed in the response header).
- Frontend `frontend/src/lib/api.ts` already parses a `code` field into `ApiError.code`; keep that
  field name intact. If you add `correlation_id` parsing, keep it optional and backward compatible.

### Request ID (Task 3 → frontend/docs)
- Incoming `X-Request-ID`: accepted if UUID or safe token `[A-Za-z0-9_.:-]{8,64}`; otherwise replaced
  with `uuid4`. Always echoed in `X-Request-ID` response header and bound to structlog context.
- `frontend-decomposer`: do not rely on a specific request-ID header value in UI code.

### Logging (Task 3)
- `module`, `event`, `request_id`, `duration_ms` on `request_completed`.
- Never log secrets/tokens/resumes/answers/connection strings. Error labels are class names only.

### Make targets (Task 2 → everyone)
`make test`, `test-backend`, `test-frontend`, `lint`, `fmt`, `dev-up`, `dev-down`, `migrate`,
`doctor`, `counts`. `KEEP_INFRA=1` keeps services after tests.
- `frontend-decomposer`: tell `harness-builder` if Vitest needs a new make target or if
  `npm run lint` flags change.
- `debuggability-builder`: `docs/DEBUGGING.md` may reference `make doctor`; do not edit `README.md`.

### Redaction (Task 2 doctor, Task 3 diagnostics)
Never print values of: `JWT_SECRET`, `SESSION_SECRET`, `LITELLM_MASTER_KEY`, `S3_SECRET_KEY`,
`GOOGLE_CLIENT_SECRET`, `POSTGRES_PASSWORD`, `DATABASE_URL`, `MONGO_URL`, any `*_KEY`/`*_TOKEN`.
Report presence/absence, key names, versions and booleans only.

### Provider/BYOK API contract (P2 → P4 UI)
All paths under `/api/v1`. Feature flag off → 404 on all. Provider ids: `groq|gemini|openrouter|nim`
(P1 catalog is authoritative — NOT `nvidia`); key prefixes: `gsk_|AIza|sk-or-v1-|nvapi-`.
- Every PUT body: `{api_key: string (required, catalog prefix), model_alias?: string|null, enabled?: bool=true}`.
  `POST .../test` body is the same but `api_key` is OPTIONAL — when omitted, the stored key is loaded
  via `load_secret` (`user_id=None` for global).
- Masked credential object (no plaintext ever): `{provider, key_hint (raw last 4 chars, e.g. "9876"), model_alias, enabled, created_at, updated_at}`.
- GET lists: `{credentials: [credential, ...]}`. PUT returns the credential object (200). DELETE returns `{status:"deleted"}` (200) or 404.
- POST test: `{provider, ok: bool, error_label: string|null}` — error_label is class-name-only or generic `ConnectionError`, never provider text.
- Error envelope: `{detail, code, correlation_id}`; codes: `unauthorized`, `forbidden`, `not_found`, `user_not_found`, `provider_not_found`, `credential_not_found`, `invalid_key_prefix` (422), `validation_error` (422).
- Admin per-user paths take a UUID `user_id`. Full endpoint list is in spec §6.

### Test DB
`conftest.py` forces `DATABASE_URL=.../interviewcopilot_test` and `MONGO_DB=interviewcopilot_test`.
Backend full suite is currently 500 passed / 1 skipped. Other backend teammates may run it
concurrently — retry unexplained DB failures once before changing code. Never weaken a test.

## Required direct messages

- `debuggability-builder` → `frontend-decomposer`: confirm the exact error envelope field names
  the frontend should expect.
- `frontend-decomposer` → `harness-builder`: confirm frontend verification commands / new targets.
- `harness-builder` → `debuggability-builder`: confirm `make doctor` env-key list matches the
  secrets enforced by config and diagnostics redaction.
