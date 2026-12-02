# Part 1 — UI-driven LLM Providers Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every LLM key, model and fallback order comes from the UI; paid users and admins run on admin keys, unpaid users on their own keys, with admin-controlled free onboarding.

**Architecture:** A new `app/llm_access` module owns the policy (who may use which keys, in which order) as a pure function plus a thin DB loader. The gateway (`app/gateway/llm.py`, `structured.py`) stops using env-gated aliases and asks `llm_access` for an ordered list of `{litellm_model, api_key, api_base}` entries, sending each as a per-request key to LiteLLM's wildcard routes. Keys stay in `provider_credentials` (`app/providers`).

**Tech Stack:** FastAPI, SQLAlchemy 2 async + Alembic, Pydantic 2, LiteLLM proxy, React 19 + TanStack Query, Playwright, pytest.

**Spec:** `docs/superpowers/specs/2026-12-02-ui-providers-guided-mode-web-search-design.md` (Part 1, §1.1–1.7)

## Global Constraints

- No provider key, provider model or local base URL is read from `.env`. `LLM_MODE=mock` stays an env switch.
- Admins (email in `ADMIN_EMAILS`) are superusers: admin keys + admin order, onboarding, every mode, no daily budget cap, never blocked.
- Resolution per user: own key for a provider if configured; else admin key only if paid/admin; unpaid without own key → entry skipped.
- Free onboarding (onboarding chat, deep-dive, resume parsing) may use admin keys when `free_onboarding_enabled` (default true) and the user's `onboarding_access` is not `blocked`; `allowed` grants it even when the global switch is off.
- Nothing usable → `AppError(code="llm_not_configured", status_code=409)`.
- Daily budget (`app.llm.budget`) applies only to calls served by admin keys; "degrade" moves to the last enabled entry.
- Embedding model is the admin's choice, 768-d only; key resolved with the background-job rule.
- Plaintext keys never logged or returned. Module boundaries: import `app.llm_access` / `app.providers` public APIs only; module READMEs updated; no file over ~400 lines.
- Work on `main`, one commit per task, never push.

## Review Focus

1. **Paid user whose own key fails (401) mid-chain** — the gateway must continue to the next entry (admin key), not stop. Test in Task 3: `test_chain_continues_after_auth_failure`.
2. **User deletes their only key while a track is authoring** — the job ends `needs_key`, not `failed`, and the UI shows "Add a key". Test in Task 5: `test_authoring_without_keys_sets_needs_key`.
3. **Admin blocks onboarding for a user who has their own key** — their own key still works; only admin keys are withheld. Test in Task 2: `test_blocked_onboarding_still_uses_own_key`.
4. **Model order references a provider whose key was deleted** — entry silently skipped, order stays saved; UI marks the row "no key". Test in Task 2 `test_entry_without_key_skipped` and Task 8 e2e `model order marks rows without key`.
5. **Local provider entry with a base URL but no key** — call goes out with `api_base` and no `api_key`, not rejected as "no key". Test in Task 2: `test_local_entry_needs_base_url_not_key`.

---

### Task 1: Schema — paid flag, onboarding access, model orders, app settings, local provider

**Files:**
- Create: `backend/alembic/versions/a1c2e3f4b5d6_llm_access.py` (down_revision `c3e8a1b74d90`)
- Create: `backend/app/models/llm_access.py`
- Modify: `backend/app/models/user.py`, `backend/app/models/__init__.py` (register `llm_access`), `backend/app/models/provider_credential.py`
- Modify: `backend/app/providers/contracts.py`, `_catalog.py`, `_store.py`, `README.md`
- Test: `backend/tests/providers/test_local_provider.py`, `backend/tests/test_llm_access_models.py`

**Interfaces:**
- Produces: `User.is_paid: bool` (default False), `User.onboarding_access: str` (`"default" | "allowed" | "blocked"`, default `"default"`).
- Produces: `LlmModelOrderRow(id, user_id: UUID | None, entries: list[dict], embedding: dict | None, updated_at)` table `llm_model_orders`, unique `user_id` + partial unique index on `user_id IS NULL`.
- Produces: `AppSettingRow(key: str PK, value: JSONB, updated_at)` table `app_settings`.
- Produces: `ProviderId.LOCAL = "local"`; `ProviderCredential.api_key: str | None` (required unless provider is `local`); `ProviderCredential.base_url: str | None` (required for `local`, must be `http(s)://`); `MaskedCredential.base_url: str | None`; `provider_credentials.base_url TEXT NULL`; `encrypted_key` nullable for `local`.
- Produces: `load_secret(...)` unchanged; new `load_base_url(db, *, user_id, provider) -> str | None`.
- Catalog: `ProviderMeta(id=LOCAL, display_name="Local / OpenAI-compatible", default_alias="local/llama3.1:8b", key_prefixes=(), docs_url="https://ollama.com")`.

- [ ] **Step 1: Write failing tests**

```python
# tests/providers/test_local_provider.py
def test_local_credential_requires_base_url_not_key():
    cred = ProviderCredential(provider="local", base_url="http://host.docker.internal:11434/v1")
    assert cred.api_key is None
    with pytest.raises(ValidationError):
        ProviderCredential(provider="local")
    with pytest.raises(ValidationError):
        ProviderCredential(provider="gemini", base_url="http://x")  # key required for non-local

async def test_local_round_trip(db):
    await upsert_credential(db, credential=ProviderCredential(provider="local", base_url="http://h:11434/v1"))
    assert await load_base_url(db, user_id=None, provider="local") == "http://h:11434/v1"
    assert await load_secret(db, user_id=None, provider="local") is None

# tests/test_llm_access_models.py
async def test_user_defaults(db, user):
    assert user.is_paid is False and user.onboarding_access == "default"

async def test_one_admin_order_row(db):
    db.add(LlmModelOrderRow(user_id=None, entries=[])); await db.commit()
    db.add(LlmModelOrderRow(user_id=None, entries=[]))
    with pytest.raises(IntegrityError):
        await db.commit()
```

- [ ] **Step 2: Run and confirm failure** — `cd backend && uv run pytest tests/providers/test_local_provider.py tests/test_llm_access_models.py -q` → import/attribute errors.
- [ ] **Step 3: Implement models, contracts, store and migration.** The migration also performs §1.7 data copy: for each scope (each user, then global) with credentials, insert an `llm_model_orders` row whose `entries` are enabled credentials ordered gemini, openrouter, nim, groq, each `{"provider": p, "model": model_alias-without-provider-prefix or catalog default, "enabled": true}`; admin row gets `embedding = {"provider": "gemini", "model": "text-embedding-004"}`. Downgrade drops the new tables/columns.
- [ ] **Step 4: Run** `make test` (repo root, `KEEP_INFRA=1`) → all pass; `uv run alembic downgrade -1 && uv run alembic upgrade head` against the test DB succeeds.
- [ ] **Step 5: Commit** `feat(llm-access): schema for paid users, model orders, app settings, local provider`

---

### Task 2: `app/llm_access` — the resolution policy

**Files:**
- Create: `backend/app/llm_access/__init__.py`, `contracts.py`, `_policy.py` (pure), `_load.py` (DB I/O), `README.md`
- Test: `backend/tests/llm_access/test_policy.py`, `backend/tests/llm_access/test_load.py`

**Interfaces:**
- Consumes: Task 1 models; `app.providers.load_secret/load_base_url/get_credential`; `get_settings().admin_email_set`.
- Produces (contracts):
  - `Purpose = Literal["default", "onboarding", "background"]`
  - `OrderEntry(provider: ProviderId, model: str, enabled: bool = True)`
  - `ResolvedEntry(provider: str, litellm_model: str, api_key: str | None, api_base: str | None, source: Literal["user", "admin"])` with redacting `__repr__`
  - `AccessProfile(user_id: UUID | None, is_admin: bool, is_paid: bool, onboarding_access: str)`
  - `class LlmNotConfigured(AppError)` → `code="llm_not_configured"`, `status_code=409`, message "No AI model is configured for your account. Add a key in Profile → AI providers." (admin/paid variant: "No AI model is configured. An admin must add providers in Admin → Providers.")
- Produces (pure): `select_entries(profile, *, purpose, user_order: list[OrderEntry], admin_order: list[OrderEntry], user_keys: dict[str, KeyMaterial], admin_keys: dict[str, KeyMaterial], free_onboarding: bool) -> list[ResolvedEntry]` where `KeyMaterial(api_key: str | None, base_url: str | None)`.
- Produces (I/O): `async resolve_chain(user_id: UUID | None, *, purpose: Purpose = "default") -> list[ResolvedEntry]` (raises `LlmNotConfigured` when empty); `async resolve_embedding(user_id: UUID | None) -> ResolvedEntry | None`; `async get_app_setting(key, default)`, `async set_app_setting(key, value)`; `async load_order(user_id) -> list[OrderEntry]`, `async save_order(user_id, entries, embedding=None)`.
- `litellm_model` rule: `f"{provider}/{model}"`, except `local` → `f"openai/{model}"` (with `api_base`) and `nim` → `f"nim/{model}"`.

Policy rules (`_policy.select_entries`), in order:
1. Order to walk: user order if non-empty, else admin order. (Unpaid users with an empty user order walk nothing for `default`/`background`.)
2. `may_use_admin = is_admin or is_paid or (purpose == "onboarding" and onboarding_access != "blocked" and (free_onboarding or onboarding_access == "allowed"))`; for `purpose == "onboarding"` with an empty user order and `may_use_admin`, walk the admin order.
3. For each enabled entry: user key material for that provider if present (source `user`); else admin key material if `may_use_admin` (source `admin`); else skip. `local` is usable with `base_url` and no key; other providers need `api_key`.
4. `user_id is None` (system) → admin order, admin keys.

- [ ] **Step 1: Write the failing policy matrix tests** (`tests/llm_access/test_policy.py`), one per row of spec §1.1 plus Review Focus 3–5:

```python
def test_unpaid_uses_only_own_keys(): ...           # user order [gemini, groq], user key gemini only -> [gemini/user]
def test_unpaid_without_keys_is_empty(): ...         # -> []
def test_paid_without_order_uses_admin_order(): ...  # -> admin order, source admin
def test_paid_own_key_wins_admin_fills_gaps(): ...   # user order [gemini, groq], user key gemini, admin key groq -> [gemini/user, groq/admin]
def test_admin_superuser_like_paid(): ...
def test_system_call_uses_admin(): ...
def test_free_onboarding_uses_admin_for_unpaid(): ...         # purpose onboarding, free on -> admin entries
def test_free_onboarding_off_blocks_unpaid(): ...              # -> []
def test_onboarding_allowed_overrides_global_off(): ...
def test_blocked_onboarding_still_uses_own_key(): ...          # Review Focus 3
def test_onboarding_does_not_cover_default_purpose(): ...      # unpaid, purpose default -> []
def test_entry_without_key_skipped(): ...                      # Review Focus 4
def test_local_entry_needs_base_url_not_key(): ...             # Review Focus 5: litellm_model "openai/llama3.1:8b", api_base set, api_key None
def test_disabled_entries_skipped(): ...
```

- [ ] **Step 2: Run** `uv run pytest tests/llm_access -q` → fails (module missing).
- [ ] **Step 3: Implement** `contracts.py`, `_policy.py` (pure, no imports from db/settings), `_load.py` (one `SessionFactory` session per call; profile from `User` row + `admin_email_set`).
- [ ] **Step 4: Write `test_load.py`** against the test DB: `resolve_chain` for a seeded unpaid user with a Gemini key returns one `ResolvedEntry` whose `api_key` equals the saved plaintext; with no keys raises `LlmNotConfigured`; `resolve_embedding` for an unpaid user without a Gemini key returns `None`.
- [ ] **Step 5: Run** `uv run pytest tests/llm_access tests/platform/test_module_boundaries.py -q` → pass.
- [ ] **Step 6: Commit** `feat(llm-access): resolution policy for paid, unpaid, admin and onboarding`

---

### Task 3: Gateway runs on resolved entries

**Files:**
- Modify: `backend/app/gateway/llm.py` (chat path, `generation_params`, `_chat_once`), `backend/app/gateway/structured.py`
- Delete: `backend/app/providers_gateway.py`, `backend/app/gateway/chains.py`, `backend/app/llm/providers/` (registry, `aliases.yaml`) — move the still-needed capability lookup into `backend/app/gateway/_capabilities.py`
- Modify: `backend/app/llm/__init__.py`, `backend/app/llm/budget/_budget.py`, `backend/app/llm/README.md`, `backend/app/gateway/README.md` (if present)
- Modify call sites to pass `purpose="onboarding"`: `app/agents/onboarding.py` (5 calls), `app/onboarding/deep_dive/_turn.py`, `app/services/resume_service.py` (2 calls)
- Test: `backend/tests/gateway/test_resolved_chain.py`; update/delete tests of removed modules (`tests/**/test_providers_gateway*.py`, alias-registry tests)

**Interfaces:**
- Consumes: Task 2 `resolve_chain`, `ResolvedEntry`, `LlmNotConfigured`.
- Produces: `chat_completion(..., user_id: UUID | None = None, purpose: Purpose = "default", start_index: int = 0) -> str` and `structured_completion(..., purpose: Purpose = "default")`. The `model` argument (`"interview-chat"` / `"structured-json"`) now only selects the call profile (temperature/JSON defaults) and the mock script; it never selects a provider.
- Produces: `_capabilities.capabilities_for(litellm_model: str) -> Capabilities` (known catalog → json_schema/json_mode flags; unknown → `json_mode=True, json_schema=False`).
- `structured_completion` with `ctx.model_index` passes it as `start_index` (resilience ladder escalates down the user's order).
- Cooldowns keyed by `litellm_model`. `_chat_once` sends `api_key` and, when set, `api_base` in the payload. `llm_model_used` records `litellm_model`.
- Budget: `apply_budget` is consulted only when the first entry's `source == "admin"` and the user is not admin; `degrade` → keep only the last enabled entry; `cheapest_alias` and `enabled_aliases` are removed.

- [ ] **Step 1: Write failing tests** (`tests/gateway/test_resolved_chain.py`, monkeypatching `resolve_chain` and `_chat_once`):

```python
async def test_sends_each_entry_key_in_order(): ...            # first entry 503 -> second called with its own api_key
async def test_chain_continues_after_auth_failure(): ...       # Review Focus 1: 401 on user entry -> admin entry called
async def test_local_entry_sends_api_base(): ...                # payload has api_base, no api_key
async def test_no_entries_raises_llm_not_configured(): ...      # resolve_chain raises -> AppError code llm_not_configured propagates
async def test_start_index_skips_earlier_entries(): ...
async def test_purpose_forwarded_to_resolver(): ...
async def test_mock_mode_skips_resolution(): ...                # LLM_MODE=mock never calls resolve_chain
```

- [ ] **Step 2: Run** `uv run pytest tests/gateway/test_resolved_chain.py -q` → fails.
- [ ] **Step 3: Implement**; delete `providers_gateway.py`, `chains.py`, `app/llm/providers/`; fix every import (`grep -rn "providers_gateway\|gateway.chains\|llm.providers" backend/app backend/tests` must be empty).
- [ ] **Step 4: Add `purpose="onboarding"`** at the 8 onboarding/resume call sites listed above.
- [ ] **Step 5: Run** `make test` → all pass (tests for the deleted modules removed or rewritten against `llm_access`).
- [ ] **Step 6: Commit** `feat(gateway): run every call on the user's resolved model order`

---

### Task 4: Embeddings use the admin model with resolved keys

**Files:**
- Modify: `backend/app/gateway/llm.py` (`embedding_completion`, `embeddings_available`), `backend/app/retrieval/__init__.py`, `_embed.py`, `_qdrant.py`, callers of `upsert`/`search` (pass `user_id`)
- Test: `backend/tests/retrieval/test_retrieval.py`

**Interfaces:**
- Consumes: Task 2 `resolve_embedding(user_id)`.
- Produces: `embedding_completion(texts, *, user_id: UUID | None) -> list[list[float]]` (raises `LlmNotConfigured` when `resolve_embedding` is `None`); `async embeddings_available(user_id) -> bool`; `get_store(user_id)`; `upsert(docs, *, user_id)`, `search(collection, query, *, filters, user_id)`.
- Replaces the env-based gate added in commit `0a8f608` (`requires_env` registry no longer exists).

- [ ] **Step 1: Update tests**: `test_null_store_when_no_embedding_key` (unpaid user, no Gemini key → `NullStore`), `test_paid_user_embeds_with_admin_key` (monkeypatched `resolve_embedding` returns admin entry → embedding POST carries that key and `model="gemini/text-embedding-004"`), mock-mode test unchanged.
- [ ] **Step 2: Run** → fail. **Step 3: Implement.** **Step 4: Run** `uv run pytest tests/retrieval tests/interview -q` → pass.
- [ ] **Step 5: Commit** `feat(retrieval): embeddings resolve keys per owner via llm_access`

---

### Task 5: Background jobs stop at `needs_key` and resume when a key is saved

**Files:**
- Modify: `backend/app/services/track_service.py` (`author_brief_for_track`), `backend/app/workers/feedback_worker.py` (authoring + feedback + backfill handlers), `backend/app/services/feedback_service.py`, `backend/app/interview/concept_graph/_backfill.py`, `backend/app/resilience/healer/_jobs.py` (skip `needs_key`)
- Modify: `backend/app/api/v1/providers.py` (`PUT /me/{provider}` and order save call `requeue_needs_key(user_id)`)
- Create: `backend/app/llm_access/_requeue.py` (exported `requeue_needs_key`)
- Test: `backend/tests/test_needs_key.py`

**Interfaces:**
- Consumes: `LlmNotConfigured` from Task 2.
- Produces: track `brief_status="needs_key"` and `graph_status="needs_key"`; feedback report status `"needs_key"` (same column the worker uses for `failed`); `async requeue_needs_key(user_id: UUID) -> int` publishes authoring/feedback/backfill jobs for that user's `needs_key` rows and sets them back to `authoring`/`pending`; returns count.
- `needs_key` is terminal for the healer (no retries, no incident).

- [ ] **Step 1: Tests**: `test_authoring_without_keys_sets_needs_key` (Review Focus 2), `test_feedback_without_keys_sets_needs_key`, `test_healer_ignores_needs_key`, `test_saving_key_requeues_needs_key_jobs` (PUT key → publish called for the track, status back to `authoring`).
- [ ] **Step 2: Run** → fail. **Step 3: Implement** (catch `LlmNotConfigured` explicitly; every other exception keeps today's `failed` path). **Step 4: Run** `make test` → pass.
- [ ] **Step 5: Commit** `feat(jobs): needs_key status for keyless owners and requeue on key save`

---

### Task 6: API — model orders, app settings, paid/onboarding controls, entry test

**Files:**
- Modify: `backend/app/api/v1/providers.py`, `backend/app/api/v1/admin_providers.py`, `backend/app/api/v1/admin.py`, `backend/app/api/v1/_common.py` (or the providers schemas module in use), `backend/app/api/v1/auth.py` (`/auth/me` adds `is_paid`, `onboarding_access`)
- Modify: `docs/api/openapi.json` (via `uv run python scripts/export_openapi.py`), `frontend/src/lib/api.gen.ts` (via `npm run gen:api`)
- Test: `backend/tests/api/test_model_order_api.py`, `backend/tests/api/test_admin_access_controls.py`

**Interfaces (routes, all JSON, CSRF-protected mutations):**
- `GET /api/v1/providers/me/order` → `{entries: OrderEntry[], uses_admin_default: bool, can_use_admin: bool}`
- `PUT /api/v1/providers/me/order` body `{entries: OrderEntry[]}` (≤10 entries; providers in `ProviderId`; model 1–200 chars) → same shape
- `POST /api/v1/providers/me/order/test` body `OrderEntry` → `ProviderStatus` (one-line prompt through `select_entries` for that single entry; error class only)
- `GET|PUT /api/v1/admin/providers/order` → `{entries, embedding: {provider, model}}`; PUT rejects embedding models not in the 768-d catalog (`gemini/text-embedding-004`, `local/nomic-embed-text`) with 422; a changed embedding triggers the existing reindex job.
- `GET|PUT /api/v1/admin/settings/llm` → `{free_onboarding_enabled: bool}`
- `PATCH /api/v1/admin/users/{user_id}` body `{is_paid?: bool, onboarding_access?: "default"|"allowed"|"blocked"}` → updated admin user detail; 422 when target is an admin email (superusers cannot be restricted).
- Existing key routes accept `base_url` for `local`.

- [ ] **Step 1: Tests** for each route: shape, validation (11 entries → 422; unknown provider → 422; non-768 embedding → 422), auth (non-admin → 403 on admin routes), CSRF (cookie mutation without header → 403), `PATCH` on an admin target → 422.
- [ ] **Step 2: Run** → fail. **Step 3: Implement.** **Step 4: Regenerate** `cd backend && uv run python scripts/export_openapi.py && cd ../frontend && npm run gen:api`.
- [ ] **Step 5: Run** `make test` and `cd frontend && npx tsc -b --noEmit` → pass.
- [ ] **Step 6: Commit** `feat(api): model order, admin LLM settings and user access controls`

---

### Task 7: Infra — remove env keys, wildcard-only LiteLLM

**Files:**
- Modify: `infra/litellm/config.yaml` (only `groq/*`, `gemini/*`, `openrouter/*`, `nim/*` → `openai/*` with NVIDIA `api_base`, `openai/*` for local; no `api_key: os.environ/...`, no named aliases, no router fallbacks)
- Modify: `infra/docker-compose.yml`, `infra/docker-compose.prod.yml`, `.env.example`, `backend/app/core/config.py` (remove `groq/gemini/nim/openrouter` key fields, `openrouter_*_model`, `local_llm_*`, `local_embed_model`, `llm_chain_*`; keep `litellm_master_key`, `llm_mode`, `embedding_dim`), `README.md`, `docs/HLD DOC.md`, `backend/scripts/doctor.py`, `backend/scripts/llm_check.py`
- Test: `backend/tests/platform/test_no_env_provider_keys.py`

- [ ] **Step 1: Test**:

```python
def test_no_provider_keys_in_compose_or_env_example():
    for path in ("infra/docker-compose.yml", "infra/docker-compose.prod.yml", ".env.example", "infra/litellm/config.yaml"):
        text = (REPO / path).read_text()
        for name in ("GROQ_API_KEY", "GEMINI_API_KEY", "NVIDIA_NIM_API_KEY", "OPENROUTER_API_KEY", "LOCAL_LLM_BASE_URL"):
            assert name not in text, (path, name)

def test_settings_have_no_provider_key_fields():
    assert not {"groq_api_key", "gemini_api_key", "openrouter_api_key", "nvidia_nim_api_key"} & set(Settings.model_fields)
```

- [ ] **Step 2: Run** → fail. **Step 3: Implement.** **Step 4: Run** `make test`, `uv run python scripts/docs_check.py`, `docker compose --env-file ../.env -f docker-compose.yml -f docker-compose.prod.yml config -q` with a prod env → pass.
- [ ] **Step 5: Commit** `chore(infra): provider keys come only from the database`

---

### Task 8: Frontend — model order editor, admin controls, local provider, error states

**Files:**
- Create: `frontend/src/features/providers/ModelOrderEditor.tsx`, `useModelOrder.ts`
- Modify: `frontend/src/features/providers/ByokSection.tsx`, `ProviderCard.tsx` (base URL field for `local`, key optional), `frontend/src/lib/api/providers.ts` (`ProviderId` adds `"local"`, order/settings calls)
- Modify: `frontend/src/features/admin-providers/AdminProvidersPage.tsx` (admin order + embedding select + Free onboarding switch), `frontend/src/pages/AdminUserDetailPage.tsx` (Paid switch, Onboarding access select; hidden for admin users)
- Modify: `frontend/src/lib/api/client.ts` or a shared error component so `code === "llm_not_configured"` renders the message with a link to `/profile#ai-providers`
- Modify: `frontend/src/features/dashboard/TrackCard.tsx` (`brief_status === "needs_key"` → "Add a key in Profile" link instead of Retry)
- Test: `frontend/e2e/modelOrder.spec.ts`, `frontend/e2e/adminAccess.spec.ts`, unit tests in `features/providers/helpers.test.ts`

**Interfaces:**
- Consumes: Task 6 routes and regenerated types.
- `ModelOrderEditor({ scope: "me" | "admin" })`: rows provider select · model text input with `<datalist>` of catalog suggestions · enabled checkbox · Test · up/down · remove; Add row; Save. Unpaid users' provider select lists only providers with a saved key; rows whose provider has no key show "no key" (`data-testid="order-row-nokey"`).
- Copy (exact): paid banner "Using models provided by your admin"; empty unpaid state "Add a key and a model to start interviewing"; admin switch label "Free onboarding on admin keys".

- [ ] **Step 1: e2e tests** (mocked API, existing style): `model order saves in the chosen order`, `unpaid provider select only lists providers with keys`, `model order marks rows without key` (Review Focus 4), `llm_not_configured shows add-a-key link`, `needs_key track shows Add a key instead of Retry`, `admin can mark a user paid and block onboarding`, `admin user rows hide access controls`.
- [ ] **Step 2: Run** `npm run build && npx playwright test e2e/modelOrder.spec.ts e2e/adminAccess.spec.ts` → fail.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `npx tsc -b --noEmit && npx oxlint src e2e && npx vitest run && npm run build && npx playwright test` → all pass.
- [ ] **Step 5: Commit** `feat(frontend): model order editor and admin LLM access controls`

---

### Task 9: Live verification on the docker stack

- [ ] **Step 1:** `cd infra && docker compose --env-file ../.env -f docker-compose.yml up -d --build`; remove provider keys from local `.env` (keep `S3_HOST_PORT`).
- [ ] **Step 2:** As the existing user (unpaid, Gemini BYOK key): create a track → brief reaches `ready`; start a Strict interview → first question arrives. Worker and LiteLLM logs show no auth errors.
- [ ] **Step 3:** Delete the user's keys → creating a track shows the add-a-key message; existing `authoring` job ends `needs_key`; re-adding the key requeues it to `ready`.
- [ ] **Step 4:** Mark the user paid from `/admin/users/:id` with admin keys configured and no user keys → interview works on admin keys.
- [ ] **Step 5:** Record results in the task's commit message body; commit any fixes found as separate `fix:` commits.
