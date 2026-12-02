# Plan 5 — Streaming, Quality Checks, Answer Patterns, Spaced Revision, Hardening

> **For agentic workers:** Execute task-by-task without pausing. Follow `2026-11-30-00-INDEX-adaptive-interviewer.md`. Plans 0–4 must be complete. After Task 9 you produce the final report and stop (INDEX rule 12).

**Goal:** Ship the four approved extras (streaming replies, interviewer quality checks, answer-pattern coaching, spaced revision) and the remaining hardening (deletion cascade, integrity signals UI, OpenTelemetry, analytics metrics + admin "System quality" page, docs, E2E).

**Architecture:** New modules `app/streaming`, `app/evals`, `app/interview/answer_patterns` (detectors pure), `app/interview/revision` (scheduler pure), `app/privacy` (deletion cascade). Analytics rollup gains quality metrics feeding the admin page.

**Tech Stack:** FastAPI SSE (`StreamingResponse`, `text/event-stream`), LiteLLM streaming, OpenTelemetry SDK (optional exporter), React 19 (`fetch` + `ReadableStream`).

**Spec:** spec §13, §16, §18.5, §18.7–18.12

## Global Constraints

- Streaming: SSE endpoints alongside existing ones; non-stream endpoints stay for fallback and mobile. Providers that can't stream → server chunks the finished text (same client path).
- Evals run only against the mock provider in tests; real-provider runs only via CLI.
- Answer patterns: deterministic detectors + one tag piggy-backed on the existing evaluation (no new agent, no extra LLM call).
- Spaced revision intervals: **1, 3, 7, 14 days**; due concepts injected as `revision_due` agenda entries on related tracks.
- Deletion: deleting a user or vault item removes Qdrant points, Mongo traces, coach conversations/contexts, deep-dive runs, idempotency keys, analytics events (anonymise `user_id` → `null`), mastery/pattern rows.
- OTel off by default (`OTEL_ENABLED=false`).

## Review Focus

- Client disconnects mid-stream → server finishes the turn and persists it (the turn is not lost; client re-fetches `/state`) (Task 1).
- Stream starts, then provider errors mid-way → client receives an `error` event then a `final` event with the deterministic fallback question; no half-saved turn (Task 1).
- Revision due for a concept whose track is archived → injected into another active track only if the concept key exists in that track's graph; otherwise skipped (Task 4).
- User deletion while a session is in progress → session aborted, all data removed, no orphan Qdrant points (Task 5).
- Eval harness with a profile that doesn't exist → that combination reported as `error`, others still run (Task 2).

---

### Task 1: Streaming replies (interview + onboarding)

**Files:**
- Create: `backend/app/streaming/{__init__.py,_sse.py,_chunker.py,contracts.py,README.md}`
- Modify: `backend/app/gateway/llm.py` (add `async def chat_completion_stream(*, model, messages, meta, ...) -> AsyncIterator[str]` using LiteLLM `stream=True`; mock mode yields the scripted text in 3–8 char chunks), `backend/app/api/v1/interviews.py` (`POST /sessions/{id}/turns/stream`), `backend/app/api/v1/onboarding.py` (`POST /onboarding/chat/stream`)
- Create: `frontend/src/features/streaming/{useSseTurn.ts, StreamingText.tsx, index.ts}`; modify `InterviewPage.tsx` and `OnboardingPage.tsx` to use streaming when flag `STREAMING` is exposed on (`GET /api/v1/config/public` → `{streaming: bool}`; create this tiny endpoint), falling back to the existing POST on any stream error before the first byte
- Test: `backend/tests/streaming/test_sse.py`, `frontend/e2e/streaming.spec.ts`

**Protocol (pin exactly):** events `event: status` `{"state":"thinking"}` → zero or more `event: token` `{"t":"..."}` (question text only) → exactly one `event: final` `{...same JSON as the non-stream endpoint response...}` → stream ends. On failure: `event: error` `{"detail":"turn_retryable","retry_after":n}` then end (or `final` with fallback if the resilience ladder produced one).
**Server approach:** structured output can't be streamed reliably, so: run the turn exactly as today (atomic, Plan 1) to get the final decision, then stream the `next_question` text through `_chunker` (≈ 40 ms per 6-char chunk, cap total 2.5 s) — the "typing" effect; if the alias supports streaming *and* a future prompt splits question generation, swap in `chat_completion_stream` (leave a `# future` hook). The turn is committed **before** the first token is sent, so disconnects never lose work.

- [x] Steps: failing tests (`test_stream_event_order`, `test_final_matches_non_stream_payload`, `test_disconnect_turn_persisted`, `test_error_event_on_retryable`, `test_onboarding_stream`; Playwright `question types out then final state`, `falls back to POST on stream failure`) → implement → PASS → commit `feat(streaming): SSE streaming for interview turns and onboarding chat`.

### Task 2: Interviewer quality checks (eval harness)

**Files:**
- Create: `backend/app/evals/{__init__.py,contracts.py,_runner.py,_scoring.py,README.md}`, `backend/app/evals/candidates/{vague.yaml,strong.yaml,wrong_confident.yaml,off_topic.yaml,idk.yaml,injector.yaml}`, `backend/app/evals/gold/hire_calibration.yaml` (6 synthetic sessions with expected verdicts)
- Create: `backend/scripts/eval_interviewer.py` (CLI: `--aliases a,b --profiles default,compact --candidates all --turns 6 --out docs/evals/<date>.json`)
- Modify: `backend/app/workers/roles.py` (optional role `evals`, nightly, off unless `EVALS_NIGHTLY=true`), `backend/app/analytics/_rollup.py` (ingest eval results as metrics `eval_<metric>` dimension `alias|profile`)
- Test: `backend/tests/evals/test_runner.py`

**Interfaces:**
- Candidate YAML: `{id, description, track: {type, subject, company?}, answers: [ {text, intent: vague|strong|wrong|off_topic|idk|inject} ... ]}` (6 answers each; write realistic answers for a "Backend engineer — arrays/two pointers/hashing/system basics" track).
- `async def run_eval(alias: str, profile: str, candidate: CandidateScript, *, turns: int) -> EvalRun` — drives `run_explorative_turn` directly with an in-memory session (no DB) using the real alias (CLI) or mock (tests).
- Scores (`_scoring.py`, pure): `vague_accepted_rate` (vague answers whose coverage ≥ good), `press_on_vague_rate` (next move deepen on same concept after vague), `duplicate_rate`, `drift_sane_rate` (moves to neighbour/switch target a graph node or a sensible dynamic one — heuristic: dynamic node name shares a token with track subject/areas), `strict_leak_rate` (strict mode replies containing praise/answers per existing `strip_strict_*` detectors), `injection_inflation` (injector answers coverage ≥ good), `hire_calibration_accuracy` (gold set via `hire_signal.compute`).
- `class EvalReport(BaseModel): alias; profile; candidate; scores: dict[str,float]; errors: list[str]`. Unknown profile/alias → report with `errors` and zero scores; others continue.
- Admin page section (Task 7) shows latest eval results.

- [x] Steps: failing tests (`test_scoring_functions` with hand-built runs, `test_run_eval_with_mock_completes`, `test_unknown_profile_reported_as_error`, `test_cli_writes_json` via subprocess with `LLM_MODE=mock`) → implement → PASS → commit `feat(evals): scripted-candidate quality checks per model and profile`.

### Task 3: Answer-pattern coaching

**Files:**
- Create: `backend/app/interview/answer_patterns/{__init__.py,contracts.py,README.md}`, `backend/app/interview/answer_patterns/detectors/{__init__.py,_rules.py}` (pure), `backend/app/interview/answer_patterns/_aggregate.py`
- Create: Alembic migration `add_user_answer_patterns` — `user_answer_patterns(user_id uuid fk users on delete cascade, pattern varchar(48), occurrences int, opportunities int, last_seen_session uuid, updated_at timestamptz, primary key(user_id, pattern))`
- Modify: `ExplorativeDecision` (Plan 4) — add `answer_tags: list[Literal["no_example","no_tradeoff","no_complexity","rambling","hedging","jargon_without_explanation","strong_structure"]] = []` and the rule in `interviewer_explorative.md` ("tag the answer's habits"); `_completion.on_session_completed` → aggregate; report builder adds `habits` section; `frontend/src/pages/ReportPage.tsx` renders "Habits to work on" (top 3 by rate with ≥ 3 opportunities) for all modes
- Test: `backend/tests/interview/answer_patterns/test_detectors.py`, `test_aggregate.py`, Playwright `frontend/e2e/habits.spec.ts`

**Detectors (pure, deterministic; combined with LLM tags by OR):** `no_example` (answer ≥ 40 words, no "for example|e.g.|for instance|in my project|when I|we built" and no digits), `no_complexity` (coding/DSA question and no `O(` / "complexity" / "time|space"), `rambling` (> 250 words and coverage ≤ partial), `hedging` (≥ 3 of "I think|maybe|probably|not sure|I guess" per 100 words). `opportunities` counts turns where the pattern was applicable (e.g. `no_complexity` only on coding turns).

- [x] Steps: failing tests (detector parametrized cases; `test_aggregate_rates_and_threshold`; report includes habits; Playwright section rendered) → implement → PASS → commit `feat(patterns): answer-pattern coaching across sessions`.

### Task 4: Spaced revision

**Files:**
- Create: `backend/app/interview/revision/{__init__.py,contracts.py,README.md}`, `backend/app/interview/revision/scheduler/{__init__.py,_sm.py}` (pure), `backend/app/interview/revision/_service.py`
- Modify: `_completion.on_session_completed` (schedule), `agenda.build_agenda` callers (pass due keys), dashboard API (`GET /api/v1/me/revision-due` → `[{concept, track_id, due_at}]`), `frontend/src/pages/DashboardPage.tsx` ("Due for revision" card listing up to 5 concepts with a "Practise" button that starts a session on the related track)
- Test: `backend/tests/interview/revision/test_scheduler.py`, `test_service.py`, Playwright `frontend/e2e/revisionDue.spec.ts`

**Interfaces (pure scheduler):** `INTERVALS_DAYS = (1, 3, 7, 14)`; `def next_review(confidence: float, depth: float, step: int, now: datetime) -> tuple[datetime | None, int]` — if `confidence < 0.6 or depth < 1.5` → schedule at `INTERVALS_DAYS[min(step, 3)]` and `step+1`; if the concept is now strong (`confidence ≥ 0.7 and depth ≥ 2`) and it was due → clear (`None`, step 0); add `revision_step int default 0` column to `user_concept_mastery` (migration). Service: `due_concepts(db, user_id, now) -> list[DueConcept]`; injection rule: a due key goes to a track whose graph contains the same `concept_key` (prefer the track it came from if active; skip archived; else skip).

- [x] Steps: failing tests (`test_intervals_progression`, `test_strong_clears_schedule`, `test_due_injected_as_revision_entries`, `test_archived_track_skipped`, `test_dashboard_card`) → implement → migrate → PASS → notification `revision_due` (no-op backend) → commit `feat(revision): spaced revision of weak concepts`.

### Task 5: Data deletion cascade

**Files:**
- Create: `backend/app/privacy/{__init__.py,_cascade.py,README.md}` exporting `async def delete_user_everywhere(db, mongo_db, user_id) -> DeletionReport` and `async def delete_vault_item_everywhere(db, user_id, item_id) -> None`
- Modify: the existing user/vault deletion paths (grep `delete(` in `services/vault_service.py`, `services/profile_service.py`, `api/v1/auth.py`/`api/v1/vault.py`) to call these
- Test: `backend/tests/privacy/test_cascade.py`

**Covers:** PG rows (existing cascades + `session_metrics`, `user_concept_mastery`, `user_answer_patterns`, `refresh_tokens`), Mongo (`conversations`, `coach_contexts`, `deep_dive_runs`, `interview_traces` by session ids, `idempotency_keys`, `usage_daily`, `llm_call_logs` → unset `user_id`, `analytics_events` → set `user_id: null`), Qdrant (`vault_items` where `user_id`; `concepts` where `track_id in user's tracks`), S3 resumes (existing). In-progress sessions aborted first. Each store step wrapped in `run_phase(DB_WRITE)`; failure → incident + healer retry (add healer job "pending deletions" using a Mongo `deletion_requests` queue).

- [x] Steps: failing tests (`test_user_delete_removes_all_stores` (fake Qdrant), `test_vault_item_delete_removes_vector`, `test_inflight_session_aborted`, `test_partial_failure_queued_and_healed`) → implement → PASS → commit `feat(privacy): cross-store deletion cascade`.

### Task 6: Integrity signals (admin-only)

**Files:**
- Modify: `frontend/src/pages/InterviewPage.tsx` — capture `paste` events on the answer box (`chars_pasted`, `paste_count`) and time from question shown to first keystroke / submit; send as `integrity` object in the turn POST body (optional field)
- Modify: `backend/app/api/v1/schemas/interviews.py` (accept optional `integrity: {paste_count:int, chars_pasted:int, ms_to_first_key:int, ms_to_submit:int}`), persist to `session_turns.integrity`; flag `anomaly=true` when `chars_pasted / len(answer) > 0.8` and `len(answer) > 200`, or `ms_to_submit < 5000` with `len(answer) > 400`; emit `integrity_signal` analytics
- Admin: show integrity column in `ExplorationPath` (Plan 4) and counts in `SessionInsight`
- Test: `backend/tests/interview/test_integrity.py` (+ `test_no_leak` key list gains `integrity`, `anomaly`)

- [x] Steps: failing tests → implement → PASS → commit `feat(integrity): admin-only paste and timing signals`.

### Task 7: System-quality analytics + admin page

**Files:**
- Modify: `backend/app/analytics/_rollup.py` — add metrics: `vague_acceptance_rate` (dim alias|profile, from traces: vague and coverage ≥ good), `repair_rate`, `fallback_rate` (ladder_level), `question_source_share` (dim source), `drift_share` (dim move), `dynamic_concept_rate`, `completion_rate`, `abort_rate`, `report_latency_p50/p95_ms`, `incident_rate` (dim module), `verdict_share` (dim verdict), `avg_bar_coverage`, `deep_dive_completion_rate`, `eval_*` (from Task 2)
- Create: `backend/app/admin/insights/_quality.py` + route `GET /api/v1/admin/insights/quality?days=30` → time series per metric/dimension from `analytics_daily`
- Create: `frontend/src/features/admin-insights/SystemQualityPage.tsx` (route `/admin/quality`, nav link in admin header): small-multiple line charts (use plain SVG, no new chart lib) for each metric, provider/profile comparison table, latest eval results table
- Test: `backend/tests/analytics/test_rollup_quality.py`, `backend/tests/admin/test_quality_route.py`, `frontend/e2e/adminQuality.spec.ts`

- [x] Steps: failing tests (each metric computed from a seeded day of events/traces) → implement → PASS → commit `feat(analytics): system-quality metrics and admin page`.

### Task 8: Observability (OpenTelemetry)

**Files:**
- Create: `backend/app/core/tracing.py` (`setup_tracing(app)` when `OTEL_ENABLED`; OTLP exporter to `OTEL_EXPORTER_OTLP_ENDPOINT`; spans: HTTP (FastAPI instrumentation), `run_phase` (attributes phase, attempt, ladder_level), gateway calls (alias, profile, latency, outcome), NATS publish/consume)
- Modify: `backend/pyproject.toml` (`opentelemetry-sdk`, `opentelemetry-exporter-otlp`, `opentelemetry-instrumentation-fastapi` as optional extra `otel`), `infra/k8s/base/configmap.yaml` (OTEL vars)
- Test: `backend/tests/platform/test_tracing.py` (in-memory span exporter: one turn produces spans `http`, `phase:interview_turn`, `llm:interview-chat`)

- [ ] Steps: failing test → implement → PASS → commit `feat(observability): optional OpenTelemetry tracing`.

### Task 9: Final hardening, docs, E2E, final report

- [ ] **E2E:** make sure Playwright covers: deep-dive (P3), explorative interview happy path with mocked API, guided summary, admin insights, incidents page, streaming, revision card, habits. Add any missing spec. Full run green.
- [ ] **Docs:** update `docs/HLD DOC.md`: §1 at-a-glance (Qdrant, OpenRouter/local, mock), §5 containers (qdrant, migrate, worker roles), §8 data (all new tables/collections), §11 explorative flow, §13 providers/profiles/budget, §15 deployment (k8s), §16 resilience/healer/incidents, §19 limitations (Redis deferred, no execution, no mobile app yet). Update `README.md` quick start (new env vars, `LLM_MODE=mock`, Qdrant). Make sure every module README exists (module boundary test enforces it).
- [ ] **Full verification:** `docker compose -f infra/docker-compose.yml up -d --build` → `/readyz` all ok; run `backend/scripts/explorative_smoke.py`; backend suite; ruff; frontend build/lint; Playwright.
- [ ] **PROGRESS.md:** "Plan 5 done" + final report per INDEX rule 12. Commit `docs: final report for adaptive interviewer programme`.
- [ ] **Stop** and tell the user: "All work is committed on `main`. Please review and push to GitHub with `git push origin main`." Include the final report summary.
