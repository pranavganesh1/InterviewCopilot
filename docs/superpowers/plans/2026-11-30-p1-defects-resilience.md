# Plan 1 — Known Defects + Self-Healing Resilience Implementation Plan

> **For agentic workers:** Execute task-by-task without pausing. Follow `2026-11-30-00-INDEX-adaptive-interviewer.md`. Plan 0 must be complete.

**Goal:** Fix audit defects RC-S1, RC-M1, RC-P1, RC-P2 and add a deterministic, self-healing retry system (`app/resilience`) with a background healer and admin-visible incidents, so no failure ever needs human intervention.

**Architecture:** `app/resilience` wraps every fallible step in `run_phase()` with per-phase policies and an escalation ladder (retry → next model → repair mode → deterministic fallback → incident). A healer worker role re-drives stuck work. Incidents live in Mongo and surface as an admin banner + page. Defect fixes reuse `cache.session_lock` (Plan 0).

**Tech Stack:** Python 3.13, FastAPI, SQLAlchemy async, Motor, NATS, React 19 + TanStack Query.

**Spec:** `docs/superpowers/specs/2026-11-30-adaptive-interviewer-design.md` (§7, §9 RC-S1/RC-M1 decisions, §11)

## Global Constraints

- RC-S1 decision: on LLM failure, **roll back to the pre-answer state**; client gets a retryable error and keeps the typed answer. No `pending_eval` status.
- RC-M1 decision: no multi-conversation UI; coach context is scoped by `(user_id, conversation_id)` using the existing `active_conversation_id`; existing data migrates to the user's current active conversation.
- Interactive phases total retry budget ≈ **8 s**; background phases generous (minutes).
- Retryable causes: `rate_limit`, `timeout`, `schema`, `upstream_5xx`, `connection`. Not retryable: `auth`, `validation`, `bad_request`.
- Candidates never see raw errors: at most "taking a moment…" then the deterministic fallback.
- Healer runs every **60 s** in worker role `healer` (and `all`); capped heal attempts per entity (default 5).
- Incidents: Mongo `incidents` with fingerprint dedupe; auto-resolve on later success; admins only observe.

## Review Focus

- Double-click submit (two concurrent POSTs for the same turn) → exactly one evaluation and one next turn; second request gets the same result or 409, never a duplicate turn (test in Task 2).
- LLM fails on *every* model for a turn → candidate gets a deterministic next question (not a 5xx), the answer is evaluated with the deterministic fallback, and an incident is recorded (test in Task 5).
- Healer and a live request touch the same session simultaneously → no duplicate report/turn (healer takes the same lock; test in Task 6).
- Incident flood (same failure 1,000×) → one incident doc with `count=1000`, not 1,000 docs (test in Task 4).
- User starts a new onboarding conversation → coach context starts empty; switching back restores the old one (test in Task 3).

---

### Task 1: `app/resilience` core — policies, escalation ladder, `run_phase`

**Files:**
- Create: `backend/app/resilience/__init__.py`, `_policies.py`, `_runner.py`, `_classify.py`, `contracts.py`, `README.md`
- Modify: `backend/tests/platform/test_module_boundaries.py` (append `"app/resilience"` to `NEW_MODULES`)
- Test: `backend/tests/resilience/test_runner.py`, `test_policies.py`, `test_classify.py`

**Interfaces:**
- `class Phase(StrEnum)`: `INTERVIEW_TURN, INTERVIEW_OPENING, ONBOARDING_TURN, ASSISTANCE, STRUCTURED_PARSE, BRIEF_AUTHORING, CONCEPT_GRAPH_AUTHORING, FEEDBACK_REPORT, EMBEDDING, VECTOR_UPSERT, NATS_PUBLISH, S3_UPLOAD, DB_WRITE, ANALYTICS_ROLLUP`.
- `class RetryPolicy(BaseModel): max_attempts: int; base_delay_s: float; max_delay_s: float; total_budget_s: float; jitter: float = 0.2; retry_on: frozenset[str]; use_model_fallback: bool; use_repair_mode: bool`.
- `POLICIES: dict[Phase, RetryPolicy]` — interactive (`INTERVIEW_*`, `ONBOARDING_TURN`, `ASSISTANCE`): `max_attempts=3, base_delay_s=0.4, max_delay_s=2.0, total_budget_s=8.0`; background (`BRIEF_AUTHORING`, `CONCEPT_GRAPH_AUTHORING`, `FEEDBACK_REPORT`, `ANALYTICS_ROLLUP`): `max_attempts=5, base_delay_s=2, max_delay_s=60, total_budget_s=600`; infra (`EMBEDDING`, `VECTOR_UPSERT`, `NATS_PUBLISH`, `S3_UPLOAD`, `DB_WRITE`): `max_attempts=4, base_delay_s=0.2, max_delay_s=5, total_budget_s=20`. Overridable by env `RESILIENCE_<PHASE>_MAX_ATTEMPTS` etc.
- `def classify(exc: BaseException) -> str` → one of `rate_limit, timeout, schema, upstream_5xx, connection, auth, validation, bad_request, unknown` (maps `LLMGatewayError.cause`, `httpx` errors, `pydantic.ValidationError`→`schema` when raised from structured parse, `sqlalchemy.exc.OperationalError`→`connection`).
- `async def run_phase(phase: Phase, attempt_fn: Callable[[AttemptCtx], Awaitable[T]], *, fallback: Callable[[], Awaitable[T]] | None = None, entity: dict | None = None, policy: RetryPolicy | None = None) -> PhaseResult[T]`.
  - `class AttemptCtx(BaseModel): attempt: int; model_index: int; repair_mode: bool` — the attempt function uses `model_index` to pick from the alias fallback chain and `repair_mode` to switch to prompt-only JSON.
  - `class PhaseResult(BaseModel, Generic[T]): value: T; attempts: int; ladder_level: Literal["direct","retry","model_fallback","repair","deterministic_fallback"]; causes: list[str]`.
  - Ladder order: attempt 1 direct → retries with backoff (honour `retry_after` from `LLMGatewayError`, capped by remaining budget) → if `use_model_fallback`, increment `model_index` → if `use_repair_mode`, set `repair_mode=True` → `fallback()` if provided → else re-raise last error. Non-retryable cause skips straight to fallback.
  - Every exhausted run (fallback used or raised) calls `incidents.record(...)` (Task 4; before Task 4 exists, call through a module-level hook that defaults to no-op). Every success after ≥1 failure calls `incidents.resolve_matching(...)`.
  - Emits `analytics.emit("phase_result", phase=..., ladder_level=..., attempts=...)` (add `phase_result` to `EventName`).
- Sleep via injectable `sleeper` (module attr) so tests don't wait.

- [ ] **Step 1: Failing tests:** `test_success_first_try_direct`, `test_retry_then_success_level_retry`, `test_non_retryable_goes_to_fallback_immediately`, `test_model_fallback_increments_model_index`, `test_repair_mode_after_model_fallback`, `test_deterministic_fallback_when_all_fail`, `test_raises_when_no_fallback`, `test_budget_respected` (fake clock; with total 8 s and retry_after 30 s → no sleep beyond budget), `test_classify_maps_known_errors` (parametrized), `test_env_override_policy`.
- [ ] **Step 2:** FAIL → implement → PASS → full suite → commit `feat(resilience): phase runner with escalation ladder and policies`.

### Task 2: RC-S1 — atomic answer + decide + persist, with session lock

**Files:**
- Modify: `backend/app/services/interview_service.py:836-980` (`submit_answer`) and its helpers; `backend/app/api/v1/interviews.py` (error mapping)
- Test: `backend/tests/interview/test_submit_atomic.py` (create `backend/tests/interview/__init__.py`)

**Interfaces:**
- Consumes: `cache.session_lock(db, session_id)` (Plan 0), `resilience.run_phase(Phase.INTERVIEW_TURN, ...)`.
- New flow of `submit_answer` (same signature and return shape):
  1. `await session_lock(db, session.id)` at the start of the transaction (re-load session and latest turn **after** the lock).
  2. If latest turn already has `evaluation_coverage` and its `answer` equals the submitted answer → return the already-computed result (idempotent replay of a double-submit), built from the existing turn + next turn. If evaluated with a different answer → `LookupError("no_open_question")` (unchanged).
  3. Set answer fields on the turn **without committing**; call `_decide` inside `run_phase` (fallback = deterministic decision from Task 5).
  4. Write evaluation + next turn; **single `await db.commit()`**.
  5. On any exception before commit: `await db.rollback()`; raise `InterviewRetryableError(cause)` → API maps to HTTP 503 `{"detail":"turn_retryable","retry_after": n}` (frontend keeps text; existing frontend already keeps the textarea on error — verify in `InterviewPage.tsx` and keep it so).
  - Remove the two early `await db.commit()` calls at lines ~854 and ~861. Keep the legacy branch for turns where `answer` is set but `evaluation_coverage is None` (data written by the old code): treat as "open" and proceed through the same atomic path.

- [ ] **Step 1: Failing tests:** `test_llm_failure_rolls_back_answer` (monkeypatch `_decide` to raise → afterwards turn.answer is `None` in a fresh DB session, API returns 503 `turn_retryable`), `test_success_commits_answer_eval_and_next_turn_once` (count commits via spy), `test_concurrent_double_submit_yields_one_next_turn` (`asyncio.gather` two submits with separate DB sessions → exactly `n+1` turns, both responses equal or one is 409), `test_replay_same_answer_returns_same_result`, `test_legacy_answer_without_eval_is_recoverable`.
- [ ] **Step 2:** FAIL → implement → PASS. Run `tests/test_interview.py tests/test_interviewer_engine.py tests/test_human_interview_simulation.py tests/test_open_sessions.py` explicitly; then full suite.
- [ ] **Step 3:** Commit `fix(interview): atomic answer submission with session lock (RC-S1)`.

### Task 3: RC-M1 — coach context scoped per conversation

**Files:**
- Modify: `backend/app/services/conversation_store.py:192-305` (`get/set/merge_coach_context`), `start_new_conversation` (:485), `activate_conversation` (:556), `delete_conversation` (:648)
- Create: `backend/app/onboarding/coach_state/__init__.py`, `_store.py`, `contracts.py`, `README.md` (new module; `conversation_store` coach functions become thin wrappers calling it, so existing call sites in `onboarding_service.py` keep working)
- Create: `backend/scripts/migrate_coach_context.py` (idempotent) + call it from a startup hook guarded by Mongo marker doc `migrations: {name: "coach_context_v2"}`
- Test: `backend/tests/onboarding/test_coach_state.py` (create `backend/tests/onboarding/__init__.py`)

**Interfaces:**
- Storage: Mongo collection `coach_contexts {user_id, conversation_id, context, updated_at}`, unique index `(user_id, conversation_id)`.
- `async def get(mongo_db, user_id: str, conversation_id: str | None = None) -> dict` — `None` → resolve `ensure_active_conversation_id`.
- `async def set(mongo_db, user_id, context: dict, conversation_id=None) -> dict`, `async def merge(mongo_db, user_id, patch: dict, conversation_id=None) -> dict`, `async def delete_for_conversation(mongo_db, user_id, conversation_id) -> None`, `async def delete_for_user(mongo_db, user_id) -> None`.
- Migration: for each `conversations` doc with a `coach_context` field → write it to `coach_contexts` under that doc's `active_conversation_id` (create one via `ensure_active_conversation_id` if missing), then `$unset` the old field. Re-running is a no-op.

- [ ] **Step 1: Failing tests:** `test_new_conversation_starts_with_empty_context`, `test_switching_back_restores_context`, `test_delete_conversation_deletes_its_context`, `test_migration_moves_legacy_context_once` (run twice → one doc), `test_existing_onboarding_tests_still_pass` (run `tests/test_onboarding*.py tests/test_conversation_lifecycle.py tests/test_mongo_isolation.py`).
- [ ] **Step 2:** FAIL → implement → PASS → commit `fix(onboarding): scope coach context per conversation (RC-M1)`.

### Task 4: Incidents store + admin warning API

**Files:**
- Create: `backend/app/resilience/incidents/__init__.py`, `_store.py`, `contracts.py` (sub-package of resilience)
- Create: `backend/app/api/v1/admin_incidents.py` (`GET /api/v1/admin/incidents?status=open|exhausted|auto_resolved&module=&limit=`, `GET /api/v1/admin/incidents/summary`)
- Modify: `backend/app/main.py` (register router), `backend/app/resilience/_runner.py` (hook real incident functions)
- Test: `backend/tests/resilience/test_incidents.py`, `backend/tests/resilience/test_admin_incidents_route.py`

**Interfaces:**
- `class Incident(BaseModel): id: str; fingerprint: str; phase: str; module: str; cause: str; entity_ids: dict[str,str]; sample_error: str (≤500 chars, no PII — strip emails, keep exception type+message); count: int; attempts: int; first_seen: datetime; last_seen: datetime; status: Literal["open","exhausted","auto_resolved"]`.
- `fingerprint = sha1(f"{phase}|{module}|{cause}|{sorted entity keys}")` — entity *ids* are not part of the fingerprint (so 1,000 sessions failing the same way = one incident; keep last 20 entity ids in `recent_entities`).
- `async def record(phase, module, cause, *, entity: dict | None, error: BaseException, exhausted: bool) -> None` (upsert `$inc count`, `$set last_seen`, status `exhausted` if exhausted else `open`; emit `incident_opened` on insert).
- `async def resolve_matching(phase, module) -> int` — sets `auto_resolved` + `resolved_at` for open/exhausted incidents of that phase+module (emit `incident_resolved`).
- `async def summary() -> {"open": int, "exhausted": int, "by_module": dict[str,int]}`.
- Mongo indexes: unique on `fingerprint` among non-resolved (`partialFilterExpression: {status: {$in: ["open","exhausted"]}}`), TTL 90 days on `resolved_at`.

- [ ] **Step 1: Failing tests:** `test_record_dedupes_by_fingerprint` (1,000 calls → 1 doc, count 1000), `test_resolve_matching_auto_resolves`, `test_new_incident_after_resolve_creates_new_doc`, `test_sample_error_redacts_email`, `test_summary_counts`, `test_admin_routes_require_admin`, `test_admin_list_filters_by_status`.
- [ ] **Step 2:** FAIL → implement → PASS → commit `feat(resilience): incident store with dedupe, auto-resolve and admin API`.

### Task 5: Apply `run_phase` across fallible steps + deterministic fallbacks

**Files:**
- Modify: `backend/app/gateway/structured.py:77` (`structured_completion` accepts `ctx: AttemptCtx | None`; when given, picks model by `model_index` from `FALLBACK_CHAINS` and uses repair mode when `ctx.repair_mode`)
- Create: `backend/app/gateway/chains.py` — `FALLBACK_CHAINS: dict[str, list[str]] = {"interview-chat": ["interview-chat","interview-chat-gemini"], "structured-json": ["structured-json","structured-json-gemini"]}` (Plan 2 makes it config-driven)
- Modify: `backend/app/agents/interviewer.py:1448` (`run_interviewer_turn`), `backend/app/services/onboarding_service.py:~492` (LLM branch), `backend/app/agents/assistance.py`, `backend/app/agents/track_creator.py`, `backend/app/workers/feedback_worker.py` (`process_event`, `author_pending_tracks`), `backend/app/services/events.py` (publish), `backend/app/services/resume_service.py` (S3 upload)
- Create: `backend/app/resilience/fallbacks.py`
- Test: `backend/tests/resilience/test_fault_injection.py`

**Interfaces (`resilience.fallbacks`):**
- `def interview_turn_fallback(payload: dict) -> TurnDecision` — evaluation from deterministic heuristics already used in `interviewer.py` for IDK/short answers (reuse `guarded` helpers; coverage `"partial"` if answer ≥ `eval_min_answer_chars`, else `"none"`; strengths/gaps empty, `notes_for_report="deterministic_fallback"`), next question via existing `_fallback_unique_question(payload, area)`; if none → `decision="complete"`.
- `def onboarding_reply_fallback(action_ctx: dict) -> dict` — uses `render_coach_action_reply` with the action from `decide_conversational_action` (never empty; use `ensure_nonempty_reply`).
- `def assistance_fallback(question_kind: str, level: int) -> str` — static generic hint per level.
- Feedback report: fallback = build report from saved per-turn evaluations (existing enrichment path in `feedback_report_builder.py`), mark `report.source="turn_evaluations_fallback"`.
- Brief authoring: no deterministic fallback; exhausted → track stays `authoring`, incident `exhausted`; healer retries later (Task 6). Do **not** flip to `failed` unless heal attempts ≥ 5.

- [ ] **Step 1: Failing tests** (parametrize over phases; inject a fake attempt function that fails N times): `test_interview_turn_fails_once_recovers`, `test_interview_turn_always_fails_gets_deterministic_question_and_incident` (API returns 200 with a next question; incident exists), `test_onboarding_llm_down_returns_rule_reply`, `test_assistance_llm_down_returns_static_hint`, `test_feedback_llm_down_builds_from_turn_evaluations`, `test_nats_publish_retries_then_incident`, `test_s3_upload_retries`.
- [ ] **Step 2:** FAIL → implement → PASS → full suite → commit `feat(resilience): wrap fallible phases and add deterministic fallbacks`.

### Task 6: Healer worker role

**Files:**
- Create: `backend/app/resilience/healer/__init__.py`, `_jobs.py`, `README.md`
- Modify: `backend/app/workers/roles.py` (healer task runs `heal_once()` every `HEALER_INTERVAL_S`=60), `backend/app/workers/feedback_worker.py` (remove/redirect the old `_periodic_catch_up` into healer so there's one mechanism; keep `catch_up_once` callable for existing tests)
- Create: Alembic migration `add_heal_attempts` (`tracks.heal_attempts int default 0`, `interview_sessions.heal_attempts int default 0`)
- Test: `backend/tests/resilience/test_healer.py`

**Interfaces:**
- `async def heal_once(now: datetime | None = None) -> HealReport` — `class HealReport(BaseModel): briefs_retried: int; reports_retried: int; evals_retried: int; vectors_reindexed: int; skipped_locked: int`.
- Jobs (each takes `pg_try_advisory_lock(hashtext('heal:<entity>'))`; skip if not acquired):
  1. Tracks `brief_status="authoring"` older than 5 min → republish authoring job; `heal_attempts += 1`; at 5 → `brief_status="failed"` + incident `exhausted`.
  2. Sessions `completed` older than 2 min with no `FeedbackReport` → republish feedback job (reuse `catch_up_once` logic).
  3. Turns with `answer` not null, `evaluation_coverage` null, older than 5 min (legacy data) → run deterministic evaluation fallback and write it.
  4. If retrieval enabled and Qdrant collections missing → call `retrieval.ensure_collections()` and enqueue reindex (Plan 4 adds the reindex job; until then just ensure collections).
  5. Every successful heal calls `incidents.resolve_matching`.
- `HEALER_INTERVAL_S`, `HEALER_MAX_ATTEMPTS` (5) settings.

- [ ] **Step 1: Failing tests:** `test_heals_stuck_brief`, `test_brief_marked_failed_after_max_attempts`, `test_heals_missing_report`, `test_heals_unevaluated_legacy_turn`, `test_skips_when_lock_held`, `test_heal_resolves_incident`, `test_existing_feedback_worker_tests_pass`.
- [ ] **Step 2:** FAIL → implement → migrate → PASS → commit `feat(resilience): background healer for stuck work`.

### Task 7: RC-P1 — coach LLM replies always pass the deterministic action validator

**Files:**
- Modify: `backend/app/services/onboarding_service.py` (LLM branch ~492-560)
- Create: `backend/app/onboarding/coach_state/_reply_guard.py` (exported as `guard_coach_reply`)
- Test: `backend/tests/onboarding/test_reply_guard.py`

**Interfaces:**
- `def guard_coach_reply(llm_reply: str, *, action: dict, coach_ctx: dict, last_assistant: str) -> tuple[str, str]` → `(final_reply, reason)`; reason ∈ `{"llm_ok","replaced_requires_deterministic","replaced_repeat","replaced_empty","replaced_off_action"}`.
- Rules: compute `action = decide_conversational_action(...)` **before** the LLM call for every turn (today it's only computed on some branches). If `coach_action_requires_deterministic_reply(action["action"])` → use `render_coach_action_reply`. If the LLM reply repeats the last assistant question (same `_question_fingerprint`) → replace with `continue_topic_reply`. If empty → `ensure_nonempty_reply`. If action is `advance`/`change_topic` but the LLM reply asks about the locked topic (`_last_ask_targets_locked_topic` logic on the reply) → replace with `skip_move_on_reply`. Log reason with `module="onboarding.coach_state"`.

- [ ] **Step 1: Failing tests:** one per reason, plus `test_llm_reply_kept_when_consistent`, and re-run `tests/test_conversational_reasoning.py tests/test_sql_to_api_focus_shift.py tests/test_onboarding_quality.py`.
- [ ] **Step 2:** FAIL → implement → PASS → commit `fix(onboarding): enforce deterministic action policy on LLM replies (RC-P1)`.

### Task 8: RC-P2 — no duplicate questions after repair exhaustion

**Files:**
- Modify: `backend/app/agents/interviewer.py:1177-1275` (`_fallback_unique_question`, `force_unique_decision`)
- Test: `backend/tests/interview/test_unique_after_exhaustion.py`

**Rules:** final fallback order: (a) unused brief seed/bank question in the current area, (b) unused one in any remaining area, (c) deterministic **template generator** that composes a new question from area name + a rotating list of 12 generic probe frames (e.g. "Walk me through a time you used {area} in a real project — what broke?"), checked against `question_dedupe` fingerprints, (d) only then `complete`. Never return a question whose fingerprint is in `asked_questions`.

- [ ] **Step 1: Failing tests:** `test_adversarial_asked_list_never_repeats` (asked list contains every bank question and every repair output → returns template question not in asked), `test_template_frames_rotate_without_repeat` (call 12× with growing asked list → 12 distinct), `test_completes_only_when_all_frames_used`.
- [ ] **Step 2:** FAIL → implement → PASS → commit `fix(interview): guarantee unique fallback questions (RC-P2)`.

### Task 9: Admin UI — warning banner + Incidents page; candidate "taking a moment" state

**Files:**
- Create: `frontend/src/features/admin-incidents/{IncidentBanner.tsx, IncidentsPage.tsx, api.ts, index.ts}`
- Modify: `frontend/src/App.tsx` (route `/admin/incidents`), `frontend/src/pages/AdminOverviewPage.tsx`, `AdminUsersPage.tsx`, `AdminUserDetailPage.tsx` (render `<IncidentBanner/>` at top), `frontend/src/pages/InterviewPage.tsx` (on 503 `turn_retryable` auto-retry up to 2× with the `retry_after` delay, show "Taking a moment…" text, keep the answer in the box; after that show "Please try again" button), same pattern for onboarding chat in `OnboardingPage.tsx`
- Create: `frontend/e2e/adminIncidents.spec.ts`, `frontend/e2e/turnRetry.spec.ts`

**Requirements:** banner polls `/api/v1/admin/incidents/summary` every 60 s (TanStack Query `refetchInterval`), hidden when `open+exhausted == 0`, amber for open, red if any exhausted; links to `/admin/incidents`. Incidents page: table (module, phase, cause, count, first/last seen, status, sample error, recent entity ids), filter by status/module. Read-only. Match the existing admin page styling (copy class patterns from `AdminOverviewPage.tsx`). Types come from `src/lib/api.gen.ts` (re-run `npm run gen:api` after exporting OpenAPI).

- [ ] **Step 1:** Write Playwright specs (mock API with `page.route`, as existing specs do): `banner hidden with zero incidents`, `banner shows count and links`, `incidents page lists and filters`, `interview shows taking-a-moment then recovers on second response`, `answer text preserved after retry failure`.
- [ ] **Step 2:** Run → FAIL. Implement → `npm run build && npm run lint && npx playwright test` → PASS.
- [ ] **Step 3:** Update OpenAPI snapshot + `api.gen.ts`. Commit `feat(admin): incident banner and incidents page; resilient turn retry UX`.

### Task 10: Plan 1 close-out

- [ ] Full backend + frontend checks green (INDEX rule 11). Update READMEs (`resilience`, `resilience/incidents`, `resilience/healer`, `onboarding/coach_state`), `docs/audits/FULL_AGENT_INTELLIGENCE_AUDIT.md` §11 statuses → RC-S1/RC-M1/RC-P1/RC-P2 **Fixed** with commit refs.
- [ ] Append "Plan 1 done" to `PROGRESS.md`. Commit `docs: plan 1 progress`.
