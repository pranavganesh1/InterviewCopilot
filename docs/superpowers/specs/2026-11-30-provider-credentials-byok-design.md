# Provider credentials & BYOK — Design

**Date:** 2026-11-30 · **Status:** approved in chat by user; written spec for implementation
**Context:** hardening pass on `main`; admin-only surface; OpenRouter added as an available provider.

## 1. Intent

Let admins configure global model-provider credentials and let every user bring their own key
(BYOK), from the UI, with keys stored securely in the database and never exposed in plaintext.
Add OpenRouter as an available provider without changing which model serves existing traffic.

**Success criteria**
- Admin can save/delete/test global keys for Groq, Gemini, OpenRouter and NVIDIA NIM in `/admin/providers`.
- Any user can save/delete/test their own key (BYOK) via a self-service UI section and API.
- Resolution order per request: **user key → global key → environment fallback**.
- No plaintext key appears in any API response, log, diagnostics endpoint, error body or file.
- Existing endpoints, response shapes, cookie auth and migrations stay compatible.

## 2. Non-goals

- Changing the default provider/model used by existing sessions (OpenRouter is opt-in).
- A secrets manager (Vault/KMS) integration — encryption at rest in Postgres is sufficient for this phase.
- Billing, per-key quotas or provider-side metadata beyond model alias/enabled flag.

## 3. Architecture

New pure module `backend/app/providers/` following spec §10 module rules:

| File | Responsibility | Purity |
|---|---|---|
| `__init__.py` | Exports public API only | — |
| `contracts.py` | `ProviderId`, `ProviderCredential`, `ProviderStatus`, `MaskedCredential` Pydantic types | pure |
| `_catalog.py` | Provider metadata: display name, default model aliases, key prefix, docs URL | pure |
| `_crypto.py` | Fernet encrypt/decrypt + key hint; key derived from `CREDENTIAL_ENCRYPTION_KEY` (HKDF from `SESSION_SECRET` in local) | pure |
| `_store.py` | Postgres CRUD via SQLAlchemy for global + per-user credentials | I/O |
| `_resolver.py` | Resolution precedence (user → global → env) and per-call LiteLLM override | I/O-light |
| `README.md` | Owns / Public API / Inputs / Outputs / Storage / If X breaks look at Y | — |

Tests in `backend/tests/providers/`. Other modules import only `app.providers`. No module-private
imports across boundaries. No new file over ~400 lines.

## 4. Data model

New SQLAlchemy model + reversible Alembic migration:

```
provider_credentials(
  id UUID PK,
  user_id UUID NULL REFERENCES users(id) ON DELETE CASCADE,
  provider TEXT NOT NULL,              -- provider id from catalog
  encrypted_key BYTEA NOT NULL,        -- Fernet ciphertext, never plaintext
  key_hint TEXT NOT NULL,              -- e.g. "…abcd", last 4 chars only
  model_alias TEXT NULL,               -- optional per-credential alias override
  enabled BOOLEAN NOT NULL DEFAULT true,
  created_at / updated_at TIMESTAMPTZ
)
UNIQUE(user_id, provider)  -- NULL user_id rows are global; add partial unique index for globals
```

`downgrade()` drops the table and index only. No destructive data operation.

## 5. Security

- `CREDENTIAL_ENCRYPTION_KEY` required in staging/prod (fail-fast like Task 1); local derives a dev
  key via HKDF from `SESSION_SECRET` with a fixed, documented info string.
- Ciphertext stored in `BYTEA`; Fernet tokens include a version prefix so keys can be rotated later.
- API responses include only `provider`, `key_hint`, `model_alias`, `enabled`, timestamps and status —
  never `encrypted_key` or plaintext.
- Pydantic response models exclude secret fields; structlog logs only provider id and outcome.
- Test-connection calls use the decrypted key in memory only, with a short timeout, and return a
  boolean status + class-name-only error label — never provider response text.

## 6. API surface

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/v1/admin/providers` | admin | List global credentials (masked) |
| PUT | `/api/v1/admin/providers/{provider}` | admin | Upsert global key |
| DELETE | `/api/v1/admin/providers/{provider}` | admin | Delete global key |
| POST | `/api/v1/admin/providers/{provider}/test` | admin | Test global key |
| GET | `/api/v1/admin/providers/users/{user_id}` | admin | List a user's overrides (masked) |
| PUT | `/api/v1/admin/providers/users/{user_id}/{provider}` | admin | Upsert user override |
| DELETE | `/api/v1/admin/providers/users/{user_id}/{provider}` | admin | Delete user override |
| GET | `/api/v1/providers/me` | user | List own keys (masked) |
| PUT | `/api/v1/providers/me/{provider}` | user | Upsert own key (BYOK) |
| DELETE | `/api/v1/providers/me/{provider}` | user | Delete own key |
| POST | `/api/v1/providers/me/{provider}/test` | user | Test own key |

All errors use the Task 3 envelope (`detail`, `code`, `correlation_id`).

## 7. Gateway wiring

- `_resolver.resolve(api_alias, user_id)` returns a `ResolvedCredential`: user key, else global key,
  else env var from settings/config, plus the model alias to use.
- Gateway injects the resolved `api_key` as a per-request LiteLLM override on the shared HTTP client;
  no config file rewrite, no reload. OpenRouter aliases (`openrouter/...`) added to LiteLLM config
  with env placeholders; the DB key overrides them per call.
- Precedence is explicit so BYOK wins over admin defaults. If a user key is disabled/invalid, the
  gateway falls through to global then env, logging `provider_fallback` with class-name-only reasons.
- Feasibility spike first: confirm installed LiteLLM accepts a per-request `api_key` override. If it
  does not, fall back to calling the provider API directly for DB-backed keys while keeping LiteLLM
  for env-backed traffic; record the ruling in `DECISIONS.md`.

## 8. Frontend

- New `/admin/providers` route in `App.tsx` behind `AdminOnly`, page under
  `frontend/src/features/admin-providers/` with a provider card per provider: status, masked key,
  model alias, enabled toggle, Save / Test / Delete.
- User self-service BYOK section on `ProfilePage` (`frontend/src/features/providers/`) using the
  `/providers/me` endpoints.
- All API calls go through `lib/api.ts` (compatibility re-export from Task 11); CSRF header from
  Task 8 is used automatically for mutations. No key value is ever rendered after save — only hints.
- Playwright specs mock the provider APIs; no real provider keys in tests.

## 9. Testing

- Crypto: round-trip, tamper detection, key-hint correctness, no plaintext in ciphertext.
- Store: global vs per-user isolation, upsert, delete, cascade, unique constraints.
- API: admin authorization, user ownership, masking, invalid key prefixes, envelope codes.
- Resolver: precedence order, disabled fallback, env fallback, no plaintext logging.
- Frontend: save/test/delete happy paths with mocked APIs; no key echoed in DOM after save.
- TDD per task; full backend suite and frontend build/lint/e2e green before each commit.

## 10. Feature flag

`PROVIDER_CREDENTIALS_ENABLED` (bool, default on in local) gates the new routes and UI. When off,
routes return 404 and the UI links are hidden. Recorded in config alongside other settings.

## 11. Execution outline

1. Module + migration + crypto/store tests (backend).
2. Provider APIs + redaction + authz tests (backend).
3. Gateway resolution + OpenRouter config + spike (backend/infra).
4. Admin providers page + user BYOK section (frontend).
5. E2E + docs + final verification.

Each step is its own conventional commit, implemented by a dedicated teammate, with direct
coordination on the interfaces above. No push. No CI files.
