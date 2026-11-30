# Plan 0 — Platform Foundations Implementation Plan

> **For agentic workers:** Execute task-by-task, top to bottom, without pausing for confirmation. Follow the execution rules in `2026-11-30-00-INDEX-adaptive-interviewer.md`. Steps use checkbox (`- [ ]`) syntax; tick them as you go.

**Goal:** Add the infrastructure and cross-cutting modules every later plan depends on: Qdrant, feature flags, a deterministic mock LLM, cache/retrieval/analytics/notifications modules, worker roles, health/metrics, a migrate step, Kubernetes manifests and a mobile-ready API surface.

**Architecture:** New self-contained packages under `backend/app/` (`flags`, `cache`, `retrieval`, `analytics`, `notifications`), each with a public `__init__.py`, `contracts.py`, `README.md` and its own test folder. Existing code is touched only to wire them in (settings, `main.py`, `deps.py`, worker entrypoint, compose).

**Tech Stack:** Python 3.13, FastAPI, SQLAlchemy 2 async, Motor, nats-py, `qdrant-client` (async), `prometheus-client`, Docker Compose, Kustomize. Frontend: React 19 + TS, `openapi-typescript`.

**Spec:** `docs/superpowers/specs/2026-11-30-adaptive-interviewer-design.md` (§10, §12, §13, §14, §15, §18.1, §18.2)

## Global Constraints

- Redis is **deferred**: do not add a Redis container or dependency. `cache/` must have a backend interface so Redis can be plugged in later by config only.
- Qdrant runs as its own compose service `qdrant` (image `qdrant/qdrant:v1.12.4` or newer 1.x), with a named volume and healthcheck. Qdrant is *derived* data; if it is down the app degrades and never fails requests.
- All config via env vars through `app.core.config.Settings`. No hard-coded hosts.
- No PII in analytics events: user ids only, never answer or resume text.
- Bearer auth must coexist with the existing cookie auth; the web app keeps working unchanged.
- Every new package follows the INDEX module rules (public `__init__`, `contracts.py`, `README.md`, `tests/<module>/`).

## Review Focus

- Qdrant container down at startup → `/readyz` reports `qdrant: degraded`, API still serves, retrieval returns `[]` (test in Task 6).
- Analytics emit while NATS is down → request still succeeds, event dropped with a warning log (test in Task 7).
- Bearer token and cookie both present but for different users → bearer wins and is used consistently (test in Task 10).
- Same `Idempotency-Key` replayed with a different body → 409 `idempotency_key_reused`, not a silent replay (test in Task 11).
- Flags env value typo (`EXPLORATIVE_INTERVIEWER=ture`) → treated as default, warning logged, no crash (test in Task 3).

---

### Task 1: Qdrant service, settings and readiness probe

**Files:**
- Modify: `infra/docker-compose.yml` (add `qdrant` service + `qdrant_data` volume; add `QDRANT_URL: http://qdrant:6333` to `backend-api` and `backend-worker` env)
- Modify: `backend/app/core/config.py` (new settings)
- Modify: `backend/app/main.py` (`_probe_qdrant`, include in `collect_readyz_checks`)
- Modify: `backend/pyproject.toml` (add `qdrant-client>=1.12`, `prometheus-client>=0.21`)
- Modify: `.env.example` (document every new env var added in this plan)
- Test: `backend/tests/platform/test_readyz_qdrant.py`

**Interfaces:**
- Produces settings: `qdrant_url: str = "http://localhost:6333"`, `qdrant_api_key: str = ""`, `embedding_model: str = "embedding"`, `embedding_dim: int = 768`.
- Produces `async def _probe_qdrant(url: str) -> str` returning `"ok"` or `"degraded: <reason>"`.

- [ ] **Step 1:** Confirm you are on `main` with a clean tree except docs (`git status`). Record `git rev-parse HEAD` as `<start-sha>` at the top of `docs/superpowers/PROGRESS.md`. Then commit the planning docs: `git add "docs/HLD DOC.md" docs/superpowers && git commit -m "docs: adaptive interviewer spec and plans"`.
- [ ] **Step 2: Write failing tests** `test_readyz_includes_qdrant_ok` (monkeypatch probe → `"ok"`, assert `checks["qdrant"] == "ok"` and overall status 200) and `test_readyz_qdrant_down_is_degraded_not_failing` (probe raises `httpx.ConnectError` → `checks["qdrant"].startswith("degraded")` and HTTP status still 200 when the other probes are ok).
- [ ] **Step 3:** Run `uv run pytest tests/platform/test_readyz_qdrant.py -v` → FAIL.
- [ ] **Step 4:** Implement. The probe does `GET {qdrant_url}/readyz` with 2s timeout via the shared client. Readiness rule: postgres/mongo/nats failures keep their current behaviour; qdrant (and later embeddings) are "degradable" and never flip readiness to failing. Add compose service:
  ```yaml
  qdrant:
    image: qdrant/qdrant:v1.12.4
    ports: ["6333:6333"]
    volumes: [qdrant_data:/qdrant/storage]
    healthcheck:
      test: ["CMD-SHELL", "bash -c ':> /dev/tcp/127.0.0.1/6333' || exit 1"]
      interval: 10s
      timeout: 3s
      retries: 10
  ```
- [ ] **Step 5:** `uv sync`, run tests → PASS. `docker compose -f infra/docker-compose.yml up -d qdrant` then `curl -s localhost:6333/readyz` prints `all shards are ready`.
- [ ] **Step 6:** Full suite green → commit `feat(infra): add qdrant service and degradable readiness probe`.

### Task 2: Module boundary enforcement

**Files:**
- Create: `backend/tests/platform/test_module_boundaries.py`
- Create: `docs/superpowers/MODULE_TEMPLATE.md` (the README template: `# <module>`, `## Owns`, `## Public API`, `## Inputs`, `## Outputs`, `## Storage`, `## If X breaks, look at Y`)

**Interfaces:**
- Produces constants in the test: `PURE_MODULES = ["app/interview/confidence", "app/interview/hire_signal", "app/interview/concept_graph/core", "app/interview/answer_patterns/detectors", "app/interview/revision/scheduler"]`, `FORBIDDEN_IN_PURE = ("sqlalchemy", "motor", "httpx", "app.gateway", "app.db")`, `NEW_MODULES = ["app/flags","app/cache","app/retrieval","app/analytics","app/notifications"]` (later plans append to this list).

- [ ] **Step 1: Write tests** using `ast` over files on disk:
  - `test_pure_modules_have_no_io_imports`: for each existing path in `PURE_MODULES` (skip missing paths so it passes before they exist), no `import`/`from` of any `FORBIDDEN_IN_PURE` prefix.
  - `test_new_modules_have_readme_and_public_api`: each existing path in `NEW_MODULES` has `README.md` and `__init__.py` with an `__all__`.
  - `test_no_private_cross_module_imports`: no file outside package `X` imports `app.X._anything` (private module), for every package in `NEW_MODULES` + `PURE_MODULES` roots.
- [ ] **Step 2:** Run → PASS trivially (modules don't exist yet). This is intended; the test becomes binding as modules land.
- [ ] **Step 3:** Commit `test(platform): enforce module boundaries`.

### Task 3: Feature flags module `app/flags`

**Files:**
- Create: `backend/app/flags/__init__.py`, `backend/app/flags/_registry.py`, `backend/app/flags/contracts.py`, `backend/app/flags/README.md`
- Create: `backend/app/api/v1/admin_flags.py` (`GET /api/v1/admin/flags`, admin-only, read-only)
- Modify: `backend/app/main.py:160` `register_routes`
- Test: `backend/tests/flags/test_flags.py`, `backend/tests/flags/test_admin_flags_route.py`

**Interfaces:**
- Produces: `class Flag(StrEnum)` with members `EXPLORATIVE_INTERVIEWER="explorative_interviewer"`, `DEEP_DIVE="deep_dive"`, `STREAMING="streaming"`, `QDRANT_RETRIEVAL="qdrant_retrieval"`, `ANALYTICS="analytics"`, `ANSWER_PATTERNS="answer_patterns"`, `SPACED_REVISION="spaced_revision"`, `BEARER_AUTH="bearer_auth"`.
- Produces: `def is_enabled(flag: Flag) -> bool`, `def all_flags() -> dict[str, bool]`, `def override_for_tests(**values: bool) -> contextlib.AbstractContextManager`.
- Defaults: every flag `True` when `app_env == "local"`, otherwise `False`, except `ANALYTICS` and `BEARER_AUTH` default `True` everywhere. Env override `FLAG_<NAME>=true|false` (case-insensitive; `1/0/yes/no` accepted).

- [ ] **Step 1: Failing tests:** `test_local_defaults_all_on`, `test_prod_defaults_off_except_analytics_and_bearer`, `test_env_override_false`, `test_invalid_env_value_falls_back_to_default_and_warns` (use `caplog`/structlog capture; value `"ture"`), `test_override_for_tests_restores`, `test_admin_flags_route_requires_admin` (non-admin 403) and `test_admin_flags_route_lists_all` (admin → dict containing all 8 keys).
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement (read env at call time, not import time, so tests can monkeypatch). **Step 4:** Run → PASS; full suite green.
- [ ] **Step 5:** Append `"app/flags"` already in `NEW_MODULES`; write README. Commit `feat(flags): add feature flag module and admin read endpoint`.

### Task 4: Deterministic mock LLM provider

**Files:**
- Create: `backend/app/gateway/mock/__init__.py`, `backend/app/gateway/mock/_scripts.py`, `backend/app/gateway/mock/README.md`
- Modify: `backend/app/gateway/llm.py` (`chat_completion`: short-circuit to mock), `backend/app/core/config.py`
- Create: `backend/tests/fixtures/mock_llm/` (YAML/JSON script files, see below)
- Test: `backend/tests/gateway/test_mock_provider.py`

**Interfaces:**
- Setting: `llm_mode: str = "live"` (`live | mock`). Env `LLM_MODE=mock`.
- Produces: `def register_mock_response(match: MockMatch, response: str | Callable[[list[dict], dict], str]) -> None`, `def clear_mock_responses() -> None`, `class MockMatch(BaseModel): agent: str | None = None; model: str | None = None; contains: str | None = None`.
- Behaviour: when `llm_mode == "mock"` or `model.startswith("mock")`, `chat_completion` returns the first registered response whose `agent` equals `meta.get("agent")` (and optional `contains` substring in the last user message), else falls back to a **default per agent** loaded from `tests/fixtures/mock_llm/<agent>.json` (if present) else to a generic valid JSON `{}`/text `"OK"`. It still writes the normal `llm_call_logs` entry with `provider="mock"`.
- Embeddings (used by Task 6): `async def mock_embedding(text: str, dim: int) -> list[float]` — deterministic: sha256 of normalised lowercase tokens hashed into a `dim` bag-of-words vector, L2-normalised (so similar texts share tokens and score closer).

- [ ] **Step 1: Failing tests:** `test_mock_mode_never_calls_http` (monkeypatch the http client to raise; call `chat_completion(model="interview-chat", meta={"agent":"interviewer"}, messages=[...])` with `LLM_MODE=mock` → no raise), `test_registered_response_by_agent`, `test_contains_match_beats_agent_only` (registration order irrelevant; more specific match wins), `test_mock_logged_with_provider_mock` (mongomock), `test_mock_embedding_deterministic_and_normalised` (same text → identical vectors; norm ≈ 1.0 ± 1e-6; "two pointers array" closer to "array two pointer technique" than to "photosynthesis" by cosine).
- [ ] **Step 2:** FAIL → implement → PASS → full suite.
- [ ] **Step 3:** Ensure every existing agent call passes `meta={"agent": "<onboarding|track_creator|interviewer|assistance|feedback|question_plan|question_quality>"}`; grep `structured_completion(` and `chat_completion(` call sites in `backend/app/agents` and `backend/app/services` and add the `agent` key where missing (merge into existing `meta`). Add test `test_all_agent_calls_tag_agent` that greps source with `ast` for those calls and asserts a `meta` kwarg exists.
- [ ] **Step 4:** Commit `feat(gateway): deterministic mock LLM provider for dev and tests`.

### Task 5: `app/cache` (Redis-ready interface, Mongo/PG/in-memory backends)

**Files:**
- Create: `backend/app/cache/__init__.py`, `_backend.py` (Protocol), `_memory.py`, `_mongo.py`, `_locks.py`, `contracts.py`, `README.md`
- Modify: `backend/app/gateway/llm.py:169-210` — move cooldown map behind `cache` (shared across replicas via Mongo collection `llm_cooldowns` with TTL index on `until`)
- Test: `backend/tests/cache/test_cache.py`, `backend/tests/cache/test_locks.py`, `backend/tests/cache/test_cooldown_shared.py`

**Interfaces (all async):**
- `get_cache() -> CacheBackend`; `CacheBackend` methods: `get(key) -> Any | None`, `set(key, value, ttl_s: int) -> None`, `delete(key) -> None`, `incr_window(key, window_s: int) -> int` (rate-limit counter).
- Settings: `cache_backend: str = "mongo"` (`memory | mongo | redis`); `redis` raises `NotImplementedError("redis backend deferred; see spec §12")` at construction.
- `async def session_lock(db: AsyncSession, session_id: uuid.UUID) -> None` — `SELECT ... FOR UPDATE` on `interview_sessions` row (used in Plan 1 RC-S1). Also `@asynccontextmanager async def advisory_lock(db, key: str)` using `pg_advisory_xact_lock(hashtext(:key))`.
- `async def read_through(key: str, ttl_s: int, loader: Callable[[], Awaitable[T]]) -> T`.
- Cooldowns: `async def set_cooldown(model: str, seconds: float) -> None`, `async def cooldown_remaining(model: str) -> float`. Keep in-process mirror for speed; Mongo is source of truth.

- [ ] **Step 1: Failing tests:** `test_memory_set_get_ttl_expiry` (freeze time via monkeypatched `time.monotonic`), `test_mongo_set_get_delete` (mongomock), `test_incr_window_counts_and_resets`, `test_redis_backend_not_implemented`, `test_read_through_calls_loader_once`, `test_session_lock_serialises_two_transactions` (two sessions/connections against the test DB; second waits until first commits — use `asyncio.wait_for` with 0.5s timeout expecting `TimeoutError` while first holds the lock), `test_cooldown_visible_across_instances` (two fresh in-process mirrors both see cooldown set via Mongo).
- [ ] **Step 2:** FAIL → implement → PASS. Keep `gateway/llm.py` public names (`clear_model_cooldowns` etc.) working — existing `tests/test_gateway.py` must stay green.
- [ ] **Step 3:** Move onboarding chat rate limiter (`conversation_store.check_chat_rate_limit`) to call `cache.incr_window`; keep its signature.
- [ ] **Step 4:** Commit `feat(cache): pluggable cache with mongo backend, pg locks, shared cooldowns`.

### Task 6: `app/retrieval` (vector store over Qdrant with graceful degradation)

**Files:**
- Create: `backend/app/retrieval/__init__.py`, `_qdrant.py`, `_null.py`, `_embed.py`, `contracts.py`, `README.md`
- Modify: `infra/litellm/config.yaml` (add `embedding` alias: `gemini/text-embedding-004`, dim 768)
- Test: `backend/tests/retrieval/test_retrieval.py`

**Interfaces:**
- `class VectorDoc(BaseModel): id: str; collection: Literal["concepts","vault_items"]; text: str; payload: dict` (payload must include `user_id` for `vault_items`, `track_id` for `concepts`).
- `class Hit(BaseModel): id: str; score: float; payload: dict`.
- `async def embed(texts: list[str]) -> list[list[float]]` — via gateway `embedding` alias (`POST /embeddings` on LiteLLM; add `async def embedding_completion(texts, model) -> list[list[float]]` to `gateway/llm.py`); mock mode uses `mock_embedding`.
- `async def upsert(docs: list[VectorDoc]) -> None`, `async def search(collection: str, text: str, *, filters: dict, limit: int = 8) -> list[Hit]`, `async def delete_where(collection: str, filters: dict) -> None`, `async def ensure_collections() -> None`.
- `get_store()` returns `QdrantStore` when flag `QDRANT_RETRIEVAL` on and Qdrant reachable, else `NullStore` (all ops no-op, `search` returns `[]`). Every failure is caught, logged with `module="retrieval"`, and (after Plan 1) reported as an incident.
- Point ids: `uuid5(NAMESPACE_URL, f"{collection}:{id}")`.

- [ ] **Step 1: Failing tests** (use a fake in-memory store implementing the same Protocol for unit tests; one integration test marked `@pytest.mark.qdrant` that runs only if `localhost:6333` reachable): `test_null_store_when_flag_off`, `test_search_degrades_to_empty_when_qdrant_down` (point `qdrant_url` to closed port → `[]`, no raise), `test_upsert_then_search_returns_closest` (integration; mock embeddings; "sliding window technique" query returns the sliding-window doc first), `test_user_filter_isolates_users` (integration), `test_delete_where_user` (integration).
- [ ] **Step 2:** Register marker `qdrant` in `pyproject.toml` `[tool.pytest.ini_options] markers`. FAIL → implement → PASS (with qdrant container up). Call `ensure_collections()` in app lifespan (non-fatal).
- [ ] **Step 3:** Commit `feat(retrieval): qdrant vector store with null fallback`.

### Task 7: `app/analytics` (events, consumer, daily rollup)

**Files:**
- Create: `backend/app/analytics/__init__.py`, `_emit.py`, `_consumer.py`, `_rollup.py`, `contracts.py`, `README.md`
- Create: Alembic migration `add_analytics_daily` (table `analytics_daily(id uuid pk, day date not null, metric varchar(64) not null, dimension varchar(128) not null default '', value double precision not null, created_at timestamptz default now(), unique(day, metric, dimension))`)
- Create: `backend/app/models/analytics.py` (`AnalyticsDaily`)
- Test: `backend/tests/analytics/test_emit.py`, `test_consumer.py`, `test_rollup.py`

**Interfaces:**
- `class AnalyticsEvent(BaseModel): v: int = 1; name: str; ts: datetime; user_id: str | None; session_id: str | None; track_id: str | None; props: dict` — `props` validated: reject keys in `{"answer","text","resume","message","email"}` (raise in tests, drop+warn in prod).
- `def emit(name: str, *, user_id=None, session_id=None, track_id=None, **props) -> None` — **sync**, schedules publish to NATS subject `analytics.events` (stream `ANALYTICS`) with `asyncio.create_task`; never raises; no-op when flag `ANALYTICS` off.
- `async def consume_batch(msgs: list[bytes], mongo_db) -> int` — inserts into Mongo time-series collection `analytics_events` (`timeField="ts"`, `metaField="name"`, created by `ensure_analytics_collection(mongo_db)`; expire after 365 days).
- `async def rollup_day(day: date, mongo_db, db) -> int` — aggregates events of `day` into `analytics_daily` rows, idempotent upsert. Metrics to implement now (later plans add more): `sessions_started`, `sessions_completed`, `sessions_aborted`, `turns_answered`, `turn_latency_p50_ms` and `turn_latency_p95_ms` (dimension = model alias), `question_source_count` (dimension = source), `incidents_opened`.
- Event names catalogue lives in `contracts.py` as `EventName(StrEnum)`: `session_started, session_completed, session_aborted, turn_answered, question_served, concept_drift, assistance_used, onboarding_deep_dive_item, report_generated, incident_opened, incident_resolved, prompt_profile_used, integrity_signal`.

- [ ] **Step 1: Failing tests:** `test_emit_never_raises_when_nats_down`, `test_emit_rejects_pii_keys` (in test env raises `ValueError`), `test_consume_batch_inserts`, `test_rollup_idempotent` (run twice → same row count and values), `test_rollup_latency_percentiles` (10 events latencies 100..1000 → p50 550±50, p95 ≥ 900).
- [ ] **Step 2:** FAIL → implement → migration → PASS.
- [ ] **Step 3:** Wire first emitters: `session_started` in `interview_service.start_session`, `session_completed/aborted` in `_finish`/abort path, `turn_answered` (props: `latency_ms`, `model`, `turn_index`) in `submit_answer`. Add test asserting emit called once per path (monkeypatch `analytics.emit`).
- [ ] **Step 4:** Commit `feat(analytics): event emitter, mongo time-series consumer, daily rollup`.

### Task 8: Worker roles, graceful shutdown, migrate service, Prometheus metrics

**Files:**
- Modify: `backend/app/workers/feedback_worker.py` (`run_worker` reads `WORKER_ROLE`)
- Create: `backend/app/workers/roles.py`
- Create: `backend/app/core/metrics.py` (`/metrics` route + counters/histograms)
- Modify: `backend/app/main.py` (mount `/metrics`, SIGTERM drain via lifespan), `backend/entrypoint.sh` (stop running migrations when `RUN_MIGRATIONS=false`), `infra/docker-compose.yml` (add one-shot `migrate` service: same image, entrypoint `alembic upgrade head`, `restart: "no"`; `backend-api` and `backend-worker` `depends_on: migrate: condition: service_completed_successfully` and set `RUN_MIGRATIONS=false`)
- Test: `backend/tests/platform/test_worker_roles.py`, `backend/tests/platform/test_metrics_endpoint.py`

**Interfaces:**
- `class WorkerRole(StrEnum): FEEDBACK="feedback"; AUTHORING="authoring"; HEALER="healer"; ANALYTICS="analytics"; ALL="all"`.
- `def tasks_for_role(role: WorkerRole) -> list[str]` returns task names: feedback→`["feedback_consumer","feedback_catch_up"]`, authoring→`["authoring_consumer"]`, healer→`["healer"]` (registered as no-op placeholder now; Plan 1 fills it), analytics→`["analytics_consumer","analytics_rollup"]`, all→union.
- `app.core.metrics`: `REQUESTS = Counter("ic_http_requests_total", ..., ["route","status"])`, `LATENCY = Histogram("ic_http_request_seconds", ..., ["route"])`, `LLM_CALLS = Counter("ic_llm_calls_total", ..., ["alias","outcome"])`. Worker exposes metrics on `WORKER_METRICS_PORT` (default 9100) via `prometheus_client.start_http_server`.

- [ ] **Step 1: Failing tests:** `test_tasks_for_each_role`, `test_invalid_role_defaults_all_with_warning`, `test_metrics_endpoint_exposes_counters` (GET `/metrics` → 200, body contains `ic_http_requests_total`), `test_existing_worker_alignment_still_passes` (just run existing `tests/test_docker_worker_alignment.py` — update it only if it asserts the old entrypoint string; keep its intent).
- [ ] **Step 2:** FAIL → implement → PASS. Graceful shutdown: on SIGTERM the worker stops fetching, finishes in-flight messages (ack/nak), closes NATS, exits 0 within `WORKER_SHUTDOWN_GRACE_S` (default 25).
- [ ] **Step 3:** Verify compose: `docker compose -f infra/docker-compose.yml config -q` exits 0.
- [ ] **Step 4:** Commit `feat(platform): worker roles, metrics, graceful shutdown, migrate service`.

### Task 9: Kubernetes manifests (Kustomize)

**Files:**
- Create: `infra/k8s/base/{kustomization.yaml, namespace.yaml, configmap.yaml, secret.example.yaml, api-deployment.yaml, api-service.yaml, worker-feedback-deployment.yaml, worker-authoring-deployment.yaml, worker-healer-deployment.yaml, worker-analytics-deployment.yaml, migrate-job.yaml, frontend-deployment.yaml, frontend-service.yaml, qdrant-statefulset.yaml, qdrant-service.yaml}`, `infra/k8s/README.md`
- Test: `backend/tests/platform/test_k8s_manifests.py`

**Requirements:** API Deployment has `livenessProbe` on `/healthz`, `readinessProbe` on `/readyz`, `terminationGracePeriodSeconds: 30`, resources requests/limits, env from ConfigMap + Secret (no literal secrets). Workers set `WORKER_ROLE`. Postgres/Mongo/NATS/LiteLLM are referenced as external services by URL in the ConfigMap (README explains using managed services or Helm charts).

- [ ] **Step 1: Failing test** `test_k8s_manifests_parse_and_have_probes`: load every YAML with `yaml.safe_load_all`, assert each Deployment has probes (API only) / `WORKER_ROLE` (workers), and no `value:` env entry whose name ends in `SECRET`, `KEY` or `PASSWORD`. Add `pyyaml` to dev deps if missing.
- [ ] **Step 2:** FAIL → write manifests → PASS. If `kubectl` exists, also run `kubectl kustomize infra/k8s/base > /dev/null` (skip silently otherwise).
- [ ] **Step 3:** Commit `feat(infra): kustomize base manifests for k8s`.

### Task 10: Mobile-ready auth (bearer tokens, Google ID-token exchange, refresh rotation)

**Files:**
- Modify: `backend/app/api/deps.py:14-26` (`get_current_user` accepts `Authorization: Bearer` when flag `BEARER_AUTH` on)
- Modify: `backend/app/api/v1/auth.py` (new endpoints)
- Create: Alembic migration `add_refresh_tokens` (table `refresh_tokens(jti uuid pk, user_id uuid fk users on delete cascade, family_id uuid not null, issued_at timestamptz, expires_at timestamptz, revoked_at timestamptz null, replaced_by uuid null)`), `backend/app/models/auth_token.py`
- Create: `backend/app/services/token_service.py`
- Test: `backend/tests/auth/test_bearer_auth.py`

**Interfaces:**
- `POST /api/v1/auth/token/google` body `{id_token: str}` → verifies Google ID token (`google.oauth2.id_token` is *not* a dependency; use Google's JWKS via `authlib.jose` + `httpx`, audience = `google_client_id` or any id in new setting `google_mobile_client_ids: str` comma list) → `{access_token, refresh_token, token_type:"bearer", expires_in}`.
- `POST /api/v1/auth/token/refresh` body `{refresh_token}` → rotates: old jti revoked, new jti same `family_id`; **reuse of a revoked jti revokes the whole family** and returns 401 `refresh_reuse_detected`.
- `token_service`: `async def issue_pair(db, user_id) -> TokenPair`, `async def rotate(db, refresh_token: str) -> TokenPair`, `async def revoke_family(db, family_id) -> None`. Refresh JWT carries `jti` and `fam` claims (extend `core/security.create_refresh_token` with optional `jti`, `family_id` kwargs; existing cookie flow unchanged).
- Precedence: if a Bearer header is present it is used (cookie ignored).

- [ ] **Step 1: Failing tests:** `test_bearer_access_token_authenticates`, `test_bearer_wins_over_cookie_for_different_user`, `test_bearer_ignored_when_flag_off`, `test_google_token_exchange_issues_pair` (monkeypatch the verifier), `test_refresh_rotation_returns_new_pair`, `test_refresh_reuse_revokes_family` (use old token twice → second 401; then the newest token also 401), `test_cookie_flow_unchanged` (existing `tests/test_auth_flow.py` stays green).
- [ ] **Step 2:** FAIL → implement → migrate → PASS. Commit `feat(auth): bearer tokens and refresh rotation for mobile clients`.

### Task 11: Idempotency keys, resumable session state, pagination, client version, notifications stub

**Files:**
- Create: `backend/app/core/idempotency.py` (dependency), `backend/app/notifications/{__init__.py,_noop.py,contracts.py,README.md}`
- Modify: `backend/app/api/v1/interviews.py` (`GET /sessions/{id}/state`; idempotency on POST turns/assist/complete/start), `backend/app/api/v1/onboarding.py` (idempotency on chat — keep existing `message_id` behaviour; header is an alternative), `backend/app/api/v1/tracks.py`, `backend/app/api/v1/vault.py` (list pagination), `backend/app/core/middleware.py` (client version)
- Test: `backend/tests/platform/test_idempotency.py`, `test_session_state.py`, `test_pagination.py`, `test_client_version.py`, `backend/tests/notifications/test_noop.py`

**Interfaces:**
- `async def idempotent(request: Request, user=Depends(get_current_user)) -> IdempotencyCtx` — reads `Idempotency-Key` (optional). Mongo collection `idempotency_keys {key, user_id, route, body_hash, status_code, response, created_at}` TTL 24h. Same key+same body → stored response replayed with header `Idempotent-Replay: true`; same key+different body → 409 `{"detail":"idempotency_key_reused"}`; in-flight duplicate → 409 `idempotency_in_progress`.
- `GET /api/v1/sessions/{id}/state` → `SessionState { session, current_turn, answered_turns: [...], progress: {question_index, remaining_turns, minutes_remaining}, mode, persona }` built from existing helpers (reuse whatever `GET /sessions/{id}` returns today, plus progress).
- Pagination for list endpoints (tracks list, vault list, sessions list, admin users): query `?limit=` (default 50, max 200) and `?cursor=` (opaque base64 of `created_at|id`); response keeps the existing array shape when no params are passed (backward compatible) and returns `{items, next_cursor}` only when `limit` or `cursor` is provided.
- Middleware: if header `X-Client-Version` present and below setting `min_client_version` (default `"0.0.0"`, semver compare) → 426 `{"detail":"client_update_required"}`. Web never sends it.
- `notifications`: `class Notification(BaseModel): user_id: str; kind: Literal["report_ready","brief_ready","deep_dive_reminder","revision_due"]; data: dict`; `async def notify(n: Notification) -> None` (no-op backend logs at debug). Call it where reports finish (`feedback_worker.process_event` success) and briefs finish (authoring success).

- [ ] **Step 1: Failing tests** for every bullet above (one test per behaviour, names: `test_same_key_same_body_replays`, `test_same_key_different_body_409`, `test_no_key_behaves_as_before`, `test_session_state_resume_payload`, `test_tracks_list_legacy_shape_without_params`, `test_tracks_list_paginated_with_limit`, `test_client_version_too_old_426`, `test_notify_called_on_report_ready`).
- [ ] **Step 2:** FAIL → implement → PASS → commit `feat(api): idempotency keys, resumable state, pagination, client version gate, notifications stub`.

### Task 12: OpenAPI snapshot and generated TypeScript client

**Files:**
- Create: `backend/scripts/export_openapi.py` (writes `docs/api/openapi.json`, sorted keys)
- Create: `docs/api/openapi.json` (committed)
- Modify: `frontend/package.json` (devDep `openapi-typescript`, script `"gen:api": "openapi-typescript ../docs/api/openapi.json -o src/lib/api.gen.ts"`)
- Create: `frontend/src/lib/api.gen.ts` (generated, committed)
- Test: `backend/tests/platform/test_openapi_snapshot.py`

**Rules:** every route touched in this programme must declare `response_model`. The snapshot test fails when the live schema differs from `docs/api/openapi.json` and prints "run `uv run python scripts/export_openapi.py` and `npm run gen:api`". Do **not** rewrite existing frontend calls now; new frontend code in later plans imports types from `api.gen.ts`.

- [ ] **Step 1:** Write `test_openapi_snapshot_matches` → FAIL (file missing). **Step 2:** Implement script, generate both files → PASS; `npm run build` passes.
- [ ] **Step 3:** Commit `chore(api): commit openapi snapshot and generated TS types`.

### Task 13: Plan 0 close-out

- [ ] Full backend suite green; `ruff check` clean; `npm run build && npm run lint` clean; `npx playwright test` green.
- [ ] `docker compose -f infra/docker-compose.yml up -d --build` → `curl -s localhost:8000/readyz` shows `qdrant: ok`; `curl -s localhost:8000/metrics | head` shows metrics.
- [ ] READMEs present for `flags, cache, retrieval, analytics, notifications, gateway/mock`. Update `.env.example`.
- [ ] Append "Plan 0 done" to `docs/superpowers/PROGRESS.md`. Commit `docs: plan 0 progress`.
