# Adaptive Interviewer — Design

Date: 2026-11-30 · Status: draft for approval · Context: `docs/HLD DOC.md`, `docs/audits/FULL_AGENT_INTELLIGENCE_AUDIT.md`

## 1. Intent

The interview should feel like a real person across the table, in text. A real interviewer has a
rough agenda but improvises: digs deeper when an answer is shaky, jumps to a neighbouring concept
(arrays → two pointers → sliding window), or changes subject entirely. They don't accept vague
answers as correct, but they also expect candidates to be imperfect. And whether the candidate is
"selected" depends on the company's bar, not on everything the interviewer happened to probe.

Today the interview is mostly scripted: a pre-authored question bank per track, a fixed N-slot
`question_plan`, Q1 served straight from the bank, and the model proposing only within slots.
Onboarding extracts vault items but its probing is largely template-driven and doesn't dig into
the resume for un-written work and achievements.

## 2. Goals

- **G-A Explorative interviewer.** The track creator authors a starting agenda and baseline
  questions; the in-session interviewer writes its own questions, chooses to go deeper, move to a
  neighbouring concept, or switch concept altogether — at its own judgement, like a person.
- **G-B Strict but humane evaluation.** Vague answers are not accepted as correct; the
  interviewer presses until understanding is shown or ruled out. Mistakes reduce confidence; they
  don't end the conversation.
- **G-C Hidden concept confidence.** Every concept touched gets a confidence score with evidence.
  Never shown to the candidate in strict mode; shown at end of session in guided mode; fully
  visible to admins.
- **G-D Company bar + hidden hire signal.** Each concept carries a required depth for the track's
  company/role. A per-session "selected / not selected" signal is computed **only against the
  bar**. Failing beyond-bar exploration does not count against selection (but is recorded).
  Never shown to the candidate; admin-only.
- **G-E Deep onboarding.** After resume upload, the onboarding agent interviews the student about
  what isn't in the resume — actual work done, achievements, ownership, numbers, challenges — and
  saves it to the vault for the interviewer to use.
- **G-F Providers.** Keep Groq + Gemini; add OpenRouter and local OpenAI-compatible servers
  (Ollama / LM Studio / vLLM) via config. Per-model prompt tuning ("prompt profiles").
- **G-G Fix known defects** (audit): RC-S1, RC-M1, RC-P1, RC-P2 (see §7).
- **G-H Admin visibility.** Admin can see per-session concept confidence, bar results, hire
  signal, exploration path, provider/model used, and onboarding enrichment.

## 3. Non-goals

- Coding sandbox, code execution, diagram generation/illustrative UI (later phase).
- Voice/video. Showing hire signal to candidates. Changing auth, storage topology, or NATS design.

## 4. Anti-goals (failure even if it "works")

- Interviewer that feels like a quiz: fixed order, same questions for every student.
- Accepting buzzword answers as correct; or being so harsh one slip ends the topic.
- Leaking confidence/hire signal to the candidate in strict mode.
- Hire signal penalising beyond-bar exploration.
- Breaking existing flows (sessions, reports, progression, guided unlock) or the existing test suite.
- Provider-specific behaviour hard-coded in agent logic instead of config/profiles.

## 5. Approaches considered

| | Approach | Trade-off |
|---|---|---|
| **A (chosen)** | **Concept graph + confidence.** Track creator authors a concept graph (nodes with neighbours, bar depth, seed questions). Each turn: evaluate → update concept confidence → interviewer *freely* chooses next move (deepen / neighbour / switch / wrap) with the graph and confidence state as context; it writes the question itself. | One extra authoring step; gives "nearest neighbour" structure, makes confidence & bar measurable. |
| B | Model decides everything from history | Least code; unmeasurable, inconsistent across providers. |
| C | Keep slots, add follow-up depth | Smallest change; still feels scripted. |

User chose A, with the explicit amendment: **drift is allowed** — the graph informs, it does not
constrain. The interviewer may switch concepts entirely, including concepts not in the graph
(they get added to the session graph dynamically).

## 6. Design

### 6.1 Concept graph (authored with the brief)

Track creator (`agents/track_creator.py`) adds to the brief `content`:

```
concept_graph: {
  nodes: [{ id, name, area, bar_depth: 0-3, weight, seed_questions: [..2-3], probes: [..] }],
  edges: [{ from, to, relation: "prerequisite"|"extends"|"related" }]
}
```
- `bar_depth` = depth the target company/role actually requires (0 = not required,
  1 = awareness, 2 = working knowledge, 3 = deep). For `topic` tracks with no company, bar defaults
  from role seniority/difficulty in the brief.
- Seed questions replace the role of the existing `question_bank` as the **baseline**; the bank stays
  as a stall-fallback when the model is slow/rate-limited (latency guarantee, not the script).
- Old briefs without `concept_graph`: derive a flat graph from existing question areas at session
  start (no edges, bar_depth=2) so nothing breaks.

### 6.2 Session agenda (replaces rigid slots)

`question_plan` becomes a soft **agenda**: an ordered list of entry concepts (bar-weighted,
weak-area-biased, project-defense aware — reuse existing biasing), plus time budget. The
interviewer is told the agenda and the remaining time; it is not forced to follow it. Local policy
still enforces: deadline, turn cap, dedupe, single-focus, strict spoiler stripping, guided locks.
Soft nudge only: if bar-required concepts remain untouched as time runs low, the payload flags
them as "must cover before wrap-up".

### 6.3 Turn loop

Each turn (one structured LLM call, as today):
1. **Evaluate** answer → coverage, strengths, gaps, plus `concept_updates: [{concept_id,
   demonstrated_depth 0-3, evidence_quote, vague: bool}]`.
2. **Confidence update (code, deterministic):** per concept keep `{depth_estimate, confidence 0-1,
   evidence[], attempts}`. Vague/buzzword answers raise attempts but not depth; contradicted
   claims lower confidence. Formula lives in a pure module with unit tests.
3. **Next move** chosen by the model: `deepen | neighbour | switch | revisit | wrap`, with
   `target_concept` (existing id or new name) and the question text. Prompt instructs: press on
   vagueness ("can you walk me through…", ask for an example/edge case) before moving on;
   don't accept unsupported claims; allow 1-2 recovery chances; vary moves like a human.
4. **Policy** (existing `apply_local_policy`) bounds it: dedupe, closing rules, difficulty clamps,
   max consecutive probes on one concept (configurable, default 3).

Stall path: if the LLM fails/times out, serve a seed question from the graph neighbourhood
(fallback to bank) — never a blank screen.

### 6.4 Confidence + hire signal

- Session-level state `concept_state` (JSONB on `interview_sessions`) and per-turn
  `concept_updates` in `evaluation_detail`.
- **Hire signal** computed at completion (code, not LLM) from bar-required concepts only:
  each required concept → met / partially met / not met / not assessed by comparing
  `depth_estimate` (weighted by confidence) to `bar_depth`. Output
  `{verdict: strong_hire|hire|lean_no|no_hire|insufficient_evidence, bar_coverage, per_concept[],
  beyond_bar[]}`. Stored on the session (or feedback report); thresholds in config.
- Strict mode: neither shown to candidate. Guided mode: concept confidence summary shown on the
  report page at session end (not the hire verdict).
- Admin: new admin endpoint(s) + page section per session: exploration path (turn → move →
  concept), concept confidence table, bar results, hire signal, model/provider per turn.

### 6.5 Deep onboarding

After resume ingestion, onboarding enters a **resume deep-dive** phase: for each significant
resume item (projects, internships, roles), the coach asks targeted questions about what isn't
written: personal contribution vs team, measurable impact, hardest problem, tech decisions and
why, achievements/awards not listed. Answers are extracted into the vault item `details`
(new keys: `contribution`, `impact`, `challenges`, `decisions`, `achievements`, `unlisted_notes`)
plus new `achievement` items. Phase ends when each major item has ≥1 enrichment or the student
skips. The interviewer payload already reads vault via candidate intelligence; include enriched
details so project-defense and behavioural questions use them. Coach LLM output must go through
the deterministic action renderer (fixes RC-P1).

### 6.6 Providers and prompt profiles

- LiteLLM config: add OpenRouter aliases (`openrouter/...`, `OPENROUTER_API_KEY`) and a local
  alias (`openai/<model>` with `api_base` from env, e.g. Ollama `http://host.docker.internal:11434/v1`).
  Fallback chain configurable via env/config, not code.
- Gateway: capability flags per alias (supports_json_schema, supports_json_mode, max_context,
  timeout) so `structured.py` picks schema-mode vs prompt-only JSON + repair per model (local
  models often lack schema mode).
- **Prompt profiles:** `app/agents/prompts/profiles/<profile>.yaml` mapping alias → profile with
  overrides (system prompt preamble, verbosity, JSON reminder style, temperature). Agents call
  `render_prompt(agent, model_alias, ...)`; default profile = current prompts, so behaviour is
  unchanged unless configured.
- Log model alias + profile on every call (already logs model) and on each turn's metadata.

## 7. Known defects to fix first

| ID | Fix |
|---|---|
| RC-S1 | `submit_answer` commits the answer before `_decide`. Make decide+persist atomic: persist answer + evaluation + next turn in one transaction; on LLM failure, roll back to the pre-answer state (or keep answer with explicit `pending_eval` status that retry resolves idempotently). Concurrency guard (row lock `SELECT … FOR UPDATE` on session) so double-submit can't create two turns. |
| RC-M1 | Coach context scoped by `user_id`. Scope by conversation id (`user_id` + `conversation_id`), migrate existing docs to a default conversation. |
| RC-P1 | Coach LLM path can bypass deterministic action policy — route all coach replies through the action renderer / validator. |
| RC-P2 | Duplicate questions after repair exhaustion — final fallback must pick an unseen seed/neighbour question; add adversarial test. |

## 8. Delivery order (separate plans)

0. Platform foundations: Qdrant container (Redis deferred), `cache/`, `retrieval/`, `analytics/`
   skeleton, `flags/`, mock LLM provider, health/readiness, worker roles, migrate service, k8s
   manifests, mobile-ready auth/idempotency/OpenAPI client (§12–15, §18.1–2)
1. Defect fixes (§7) + resilience module, healer, incidents and admin warnings (§11)
2. Providers + prompt profiles + versioning, cost budgets, injection hardening (§6.6, §18.3–6)
3. Deep onboarding (§6.5)
4. Concept graph, explorative turn loop, confidence, hire signal, mastery, admin + guided views,
   coding workspace consolidation (§6.1–6.4, §17)
5. Streaming, interviewer quality checks, answer-pattern coaching, spaced revision, deletion
   cascade, observability, docs + E2E (§16, §18.7–12)

Each plan: TDD, existing test suite stays green, Alembic migrations for schema changes, mocks for
LLM in tests.

## 9. Decisions (resolved after builder check)

**User decisions**
- **Existing tracks:** a one-time background job (NATS authoring stream, rate-spaced) regenerates
  briefs for all active, non-archived tracks so each has a `concept_graph`. Until a track's
  regeneration finishes, it uses the flat-graph fallback.
- **Deep onboarding for existing users:** optional. A one-time dashboard prompt ("tell us more
  about your projects") appears. It is skippable and never blocks interviews. The deep-dive also
  runs on every new resume upload.
- **Hire signal:** admin analytics only. It does not affect progression, guided unlock or
  recommendations.

**Builder calls (correct if wrong)**
- **RC-S1:** on LLM failure, roll back to the pre-answer state. The client gets a retryable error
  and the frontend keeps the typed answer in the box. No `pending_eval` status. Add a session row
  lock against double-submit.
- **Hire signal storage:** a new admin-only column `interview_sessions.hire_signal` (JSONB). Never
  put it on the feedback report or in candidate-facing serializers. Add a test asserting that
  candidate endpoints never include it.
- **In-flight sessions** created before deploy finish on the legacy slot loop, detected by the
  absence of `concept_state`. New sessions use the agenda loop. Remove the legacy path once no
  open legacy sessions remain (follow-up).
- **Flat-graph (fallback) sessions** give the hire verdict `insufficient_evidence`.
- **Hard limits stay:** deadline, turn cap, dedupe and guided locks. When bar-required concepts
  remain uncovered and at least 20% of the time is left, policy rejects `wrap` and redirects to an
  uncovered bar concept. Below 20% it only nudges.
- **Concepts added mid-session** are always `beyond_bar` and never count toward bar coverage.
- **Guided mode** uses the same explorative loop. Its end-of-session summary shows per-concept
  confidence and plain-language strengths and gaps only, with no bar_depth, met/not-met or verdict.
- **RC-M1:** there's no conversation concept in the UI today, so don't add one. The backend adds
  `conversation_id` to coach docs and a new id starts when onboarding is restarted or a deep-dive
  begins. The API carries one implicit active conversation, and a Mongo migration tags existing
  docs `default`.

## 10. Module boundaries (requirement)

Every new capability lives in its own package with one public entry file and a README, so when
something breaks you go straight to one place. Rules:

- Each module exposes a small public API in `__init__.py`; other code imports only that. Internals
  are private (`_name.py`).
- Pure logic (confidence math, hire signal, graph traversal) has no DB or LLM imports. I/O sits in
  a thin service layer.
- Modules talk through typed Pydantic contracts (`contracts.py`), not raw dicts.
- Each module has its own test folder `backend/tests/<module>/`, and a `README.md` stating what it
  owns, its inputs and outputs, and "if X breaks, look at Y".
- Every log line and LLM call carries a `module` field so admin logs point to the owner.
- Large existing files (`agents/interviewer.py` at 1.6k lines, `agents/onboarding.py` at 2k,
  `services/interview_service.py` at 1.7k) are split only where this work touches them. There's no
  big-bang refactor.

| Module (new path) | Owns | Depends on |
|---|---|---|
| `app/llm/providers/` (extends `gateway/`) | provider aliases, capability flags, fallback chain | config |
| `app/llm/prompts/` | prompt profiles and `render_prompt` | providers (alias → profile) |
| `app/interview/concept_graph/` | graph schema, flat fallback, neighbour lookup, backfill job | — |
| `app/interview/agenda/` | session agenda (replaces slot plan for new sessions), wrap guard | concept_graph |
| `app/interview/confidence/` | per-concept confidence update (pure) | contracts only |
| `app/interview/hire_signal/` | bar comparison and verdict (pure) | confidence, concept_graph |
| `app/interview/turn_engine/` | evaluate → update → next move → policy orchestration, stall fallback | all of the above, prompts |
| `app/onboarding/deep_dive/` | resume deep-dive phase, enrichment extraction | vault service, prompts |
| `app/onboarding/coach_state/` | conversation-scoped coach context (RC-M1) | conversation_store |
| `app/admin/insights/` | admin endpoints and aggregation for confidence, path, verdict, providers | read-only on the above |
| `frontend/src/features/admin-insights/`, `features/guided-summary/`, `features/onboarding-deep-dive/` | UI per feature | API client |

Existing `agents/*` and `services/*` call into these modules through their public API. The
legacy slot loop remains in place until it's retired.

## 11. Self-healing and retries (requirement)

The system should recover without a human. When a step fails, deterministic code retries that
step. If it still fails, the system degrades gracefully and raises a warning on the admin page.

New module `app/resilience/` with a public API:
- `run_phase(phase_name, fn, policy)` wraps every fallible step: the LLM call, structured parse,
  DB write, NATS publish, S3 upload and authoring sub-steps. It's deterministic code with no LLM
  in the loop.
- **Per-phase retry policies** in config (`resilience/policies.py`): max attempts, exponential
  backoff with jitter, honour retry-after, and which error causes are retryable (rate_limit,
  timeout, schema → yes; auth, validation → no). Interactive phases use a tight budget of about
  8s total. Background phases are generous.
- **Escalation ladder per phase:** retry same model → next model in fallback chain → repair mode
  (prompt-only JSON) → deterministic fallback (seed or bank question, saved-evaluation coverage,
  rules-based coach reply) → record an incident.
- **Idempotency:** every retried write is keyed (turn id, message id, job id), so a retry can never
  duplicate a turn, vault item or report.
- **Background healer** (in the existing worker process, every 60s): finds stuck work such as
  briefs stuck in `authoring`, completed sessions without a report, failed backfill jobs, and
  turns without evaluation. It re-drives them through the same `run_phase` path with a capped
  number of heal attempts.
- **Incidents:** a Mongo `incidents` collection
  `{phase, module, cause, entity_ids, attempts, first_seen, last_seen, status: open|auto_resolved|exhausted}`.
  Identical failures are deduplicated by fingerprint. When a later heal succeeds, the incident
  is auto-resolved.
- **Admin UI:** a warning banner on admin pages showing the count of open or exhausted
  incidents, plus an Incidents page listing them by module and phase with sample errors. It's
  read-only; nothing requires an admin action to recover.
- **Candidate UI:** never shows raw errors. The candidate sees at most a "taking a moment…"
  state while retries run, then the deterministic fallback.
- Tests: fault-injection tests per phase (fails once → recovers; always fails → fallback +
  incident), and a healer test for each stuck-work type.

## 12. Data placement (requirement)

Rule of thumb: **Postgres for anything we query, join, report on or must keep consistent; MongoDB
for append-heavy, variable-shape conversational and trace data; pgvector for "find similar".** No
new database server. pgvector is a Postgres extension (image swap to `pgvector/pgvector:pg16`).

| Data | Store | Shape / why |
|---|---|---|
| Users, tracks, briefs, sessions, turns, vault, reports, progression | Postgres (existing) | relational, owned, transactional |
| `concept_graph` | Postgres, brief `content` JSONB (existing) + `concept_nodes` table | table makes nodes queryable for admin and mastery joins |
| Session `concept_state`, `hire_signal`, `agenda` | Postgres JSONB on `interview_sessions` | written with the turn in one transaction (RC-S1 atomicity) |
| **Per-user concept mastery** `user_concept_mastery(user_id, concept_key, depth_estimate, confidence, last_session_id, updated_at)` | Postgres table | rolled forward after each completed session. It powers admin views, weak-area biasing and the next session's agenda with cheap indexed queries instead of replaying transcripts |
| **Session metrics** `session_metrics(session_id, user_id, track_id, verdict, bar_coverage, avg_confidence, turns, moves_by_type, provider_mix, latency_p50/p95, retries, fallbacks_used, created_at)` | Postgres table, one row per completed session | flat columns so admin dashboards are simple `GROUP BY`; replaces on-demand scans (HLD §16.3 bottleneck) |
| Onboarding / coach conversations + `coach_context` (per `conversation_id`) | MongoDB (existing) | variable shape, append-only messages |
| **Per-turn interview trace** (prompt profile, model, raw decision, concept updates, policy changes, retry ladder steps) | MongoDB `interview_traces`, one doc per turn, indexed `{session_id, turn_index}` | debugging and admin "exploration path"; heavy and variable, so kept out of Postgres. TTL 180 days (config) |
| LLM call logs | MongoDB `llm_call_logs` (existing), add `module`, `phase`, `profile` | existing analytics |
| Incidents | MongoDB `incidents` (§11) | variable error payloads, dedup by fingerprint |
| Resume files | SeaweedFS S3 (existing) | blobs |
| **Embeddings** for concept nodes and vault items (`embedding vector(N)`) | Postgres + pgvector | "nearest neighbour" concept retrieval (literally KNN) when the interviewer drifts to a new concept, and finding the vault items most relevant to the current concept for personalised questions. Embedding model goes through the gateway; a local model is allowed. **Optional, with graceful degradation:** if embeddings are unavailable, fall back to graph edges and keyword match |

Access rule: each module owns its tables and collections and exposes repository functions. No
other module queries them directly (§10). Admin `insights` reads only through those repositories
or the `session_metrics` and `user_concept_mastery` read models.

**Update (user decision): a dedicated vector DB in its own Docker container is approved; Redis is deferred.**
- **Qdrant** (container `qdrant`) replaces pgvector for embeddings. Collections are `concepts`
  and `vault_items`, with a payload filter on `user_id`/`track_id`. It sits behind
  `app/retrieval/` (a `VectorStore` interface; a pgvector adapter can be swapped in), and
  degrades to graph edges and keyword match when Qdrant is down (§11 incident).
- **Redis: DEFERRED (user decision).** Do not add the container now. Build `app/cache/` as an
  interface with the current backends (Mongo for rate limits and idempotency, PG advisory lock or
  row lock for session locks, Mongo-backed cooldown map so it's shared across replicas, in-process
  TTL cache for reads). A `RedisBackend` gets plugged in later by config only, with no caller
  changes. The intended future use is kept below for reference.
- *(Future)* **Redis** would handle hot, ephemeral state only: rate limiters (moved from
  Mongo), per-session locks (complementing the PG row lock), the model cooldown map (shared
  across API replicas, which in-process state isn't today), short-TTL caches (brief, concept
  graph, vault summary) and idempotency keys. Nothing durable goes in Redis; losing it must only
  cost performance. All access goes through `app/cache/`.
- Alternatives still rejected: ClickHouse/Timescale (premature).

## 13. Platform analytics (requirement)

The goal is data for judging **how good the system is and how to improve it**, separate from
candidate reports.

- Module `app/analytics/`: `emit(event_name, props)`. It's fire-and-forget to the NATS subject
  `analytics.events` and never blocks or fails a request. A worker consumer batches events into
  MongoDB `analytics_events` (time-series collection, versioned event schema `v`).
- Events: `session_started/completed/aborted`, `turn_answered` (latency, model, profile,
  move type, retries, fallback level, vague flag), `question_served` (source:
  llm|seed|bank|fallback, dedupe rewrite?), `concept_drift` (from → to, relation, in-graph?),
  `assistance_used`, `onboarding_deep_dive_item` (enriched fields count), `report_generated`
  (latency), `incident_opened/resolved`, `prompt_profile_used`, and candidate feedback where it
  exists.
- Nightly rollup job writes Postgres `analytics_daily(date, metric, dimension, value)` covering
  per-model/profile quality (vague-acceptance rate, repair rate, fallback rate, latency),
  question-source mix, drift patterns, completion and abort rates, incident rates. The admin
  "System quality" page reads only from this table.
- No PII in events: user ids only, no answer text (that stays in turns and traces).

## 14. Deployment: Docker now, Kubernetes-ready

Docker Compose remains the primary target. Add a `qdrant` service (Redis deferred) with named volumes
and healthchecks. All code must also run on Kubernetes without changes:

- Stateless API and workers: no local disk state, no in-process caches that must be shared (shared state goes through `cache/`;
  no Redis yet), and any number of replicas is safe (locks and idempotency are in PG/Mongo via `cache/`).
- All config via env vars, with secrets only from env (K8s Secrets later). No hard-coded hosts.
- `/healthz` (liveness) and `/readyz` (readiness, checking PG/Mongo/NATS and Qdrant as
  degraded-not-failed). Graceful shutdown on SIGTERM: drain in-flight requests and NATS acks.
- Migrations run as a separate one-shot command (K8s Job / compose `migrate` service), not on
  every API boot.
- The worker process is split by role flag (`WORKER_ROLE=feedback|authoring|healer|analytics|all`)
  so K8s can scale each separately; compose uses `all`.
- JSON logs to stdout, plus Prometheus `/metrics` endpoint on API and worker.
- Add `infra/k8s/` with basic Kustomize manifests (Deployments, Services, ConfigMap,
  Secret templates, migrate Job, probes). These aren't required to be production-hardened, but
  they must `kubectl apply --dry-run=client` cleanly.

## 15. Mobile-ready API (no app now)

No Android/iOS app in this phase, but the backend must not block one (future: React Native /
Expo, reusing TypeScript types). Requirements:

- **API-first:** every feature is reachable through `/api/v1` JSON. No logic lives only in the web
  frontend. New endpoints have Pydantic response models so OpenAPI is complete. Commit
  `openapi.json` and generate the TS client from it (`frontend` uses the generated types), so a
  mobile app gets the same client for free.
- **Auth for non-browser clients:** keep HttpOnly cookies for web, and add a bearer-token mode:
  `POST /auth/token/google` exchanges a Google ID token (from native sign-in) for access and
  refresh tokens. Add `POST /auth/token/refresh` with refresh-token rotation and reuse detection.
  `deps.py` accepts either the cookie or `Authorization: Bearer`.
- **Network-tolerant turns:** answers and chat already carry client ids. Make every mutating
  endpoint accept an `Idempotency-Key` header (works with §11), so flaky mobile retries are safe.
- **Resumable state:** `GET /sessions/{id}/state` returns everything needed to resume a session
  on another device.
- **Notification hooks:** an `app/notifications/` module with an interface only and a no-op
  backend for now (report ready, brief ready, deep-dive reminder). Push (FCM/APNs) gets plugged in
  later.
- **Payloads:** paginate list endpoints, and add `?fields=` or compact variants where responses
  are large.
- **API versioning:** breaking changes go to `/api/v2`. Add a `min_client_version` header check
  (no-op now) so old mobile builds can be told to update.

## 16. Extra features (user-approved for this round)

- **Streaming replies.** SSE endpoint `POST /sessions/{id}/turns:stream` (and the coach
  equivalent). The interviewer's question text streams token by token, and the structured
  evaluation is sent as a final event. The non-stream endpoint stays for fallback and mobile.
  When a provider can't stream, the server streams the finished text in chunks so the UI path
  stays the same. Module: `app/streaming/`, frontend `features/streaming/`.
- **Interviewer quality checks.** `app/evals/` holds scripted synthetic candidates (vague,
  strong, wrong-confident, off-topic, IDK, prompt-injector) as YAML. A runner replays them
  against each model alias × prompt profile and scores: vague answers accepted, follow-up on
  vagueness, dedupe, drift sanity, strict leaks, hire-signal calibration on a small gold set.
  Results go to `analytics_daily` and the admin "System quality" page. It runs via CLI
  (`scripts/eval_interviewer.py`) and optionally a nightly worker role. Tests run against the
  mock provider (§18).
- **Answer-pattern coaching.** `app/interview/answer_patterns/` uses deterministic detectors
  plus one LLM tag per answer piggy-backed on the existing evaluation, not a new agent. It
  finds habits like no concrete example, no trade-offs, no complexity stated, rambling, or
  hedging. Patterns are aggregated across sessions in Postgres `user_answer_patterns` and shown
  in the report as "habits to work on" (all modes).
- **Spaced revision.** `app/interview/revision/` takes concepts below the confidence threshold in
  `user_concept_mastery` and schedules them (SM-2-like intervals: 1, 3, 7, 14 days). The agenda
  builder injects due concepts into the next session on a related track as "revisit" entries.
  The dashboard shows "due for revision".

## 17. Coding workspace (restructure, no execution yet)

Coding today is spread across `frontend/src/components/CodingWorkspace.tsx`,
`lib/codeTemplates.ts`, `lib/questionKind.ts`, `InterviewPage.tsx` and backend
`interviewer.py`, `question_quality.py`, `assistance.py`, `track_creator.py`,
`question_plan.py`, `feedback_report_builder.py`. Consolidate:

- Backend `app/interview/coding/`: question-kind classification, coding evaluation rubric
  (static review), coding assistance ladder, templates. Other modules call its public API.
- Frontend `features/coding-workspace/`: editor, templates, kind detection, submit.
- **Approach:** move and adapt the existing code. Rewrite from scratch only the pieces that
  don't fit the module contract. Behaviour stays the same and existing tests and Playwright
  specs stay green.
- **Future hooks (interfaces only, no-op):** a `CodeRunner` interface following
  `docs/design/coding-sandbox-requirements.md` (never executes in-process), and a
  `DiagramArtifact` field on turns (`question_assets` / `answer_assets` JSON) so the later
  diagram/illustration phase can attach Mermaid/Excalidraw without a schema change.

## 18. Gaps covered (things not asked for but needed)

1. **Feature flags** (`app/flags/`, env + admin-visible): `explorative_interviewer`,
   `deep_dive`, `streaming`, `qdrant_retrieval`, per-provider enable. New behaviour ships behind
   flags so it can be turned off without a deploy if quality drops.
2. **Mock LLM provider** (`mock` alias, deterministic scripted responses) for local dev, tests,
   evals and the autonomous agent. No real keys are needed to run the suite.
3. **Prompt and schema versioning:** every turn and trace records `prompt_profile@version` and
   `schema_version`, so analytics can compare versions.
4. **Prompt-injection hardening:** answers and resume text are delimited and labelled as
   untrusted in prompts. Evaluator output that claims "perfect" without evidence quotes is
   capped by code. The eval set includes an injector candidate. The hire signal is computed by
   code only.
5. **Hidden integrity signals (admin-only):** paste events and answer-timing anomalies are
   captured by the frontend as metrics, never used to block.
6. **Cost and usage budgets:** per-user daily token budget and per-model cost tracking (extends
   `gateway/pricing.py`). On reaching the budget the system degrades to cheaper models, then
   shows a friendly limit message, and an admin warning is raised.
7. **Data deletion cascade:** deleting a user or vault item also removes Qdrant points, Mongo
   traces, coach conversations, analytics rows (or anonymises them) and mastery/pattern rows.
   This is tested.
8. **Qdrant is derived data:** a reindex job rebuilds it from Postgres. No backup needed. It's
   also triggered by the healer if the collections are missing.
9. **Concurrency:** two tabs or devices on one session are serialised by the session lock, and a
   stale tab gets a 409 with the resumable state.
10. **Observability:** OpenTelemetry spans API → module → gateway (exporter optional, off by
    default), plus Prometheus metrics (§14).
11. **Docs:** update `docs/HLD DOC.md` and add each module README at the end of each plan.
12. **E2E:** Playwright specs for deep-dive, explorative interview with mock provider, guided
    summary, admin insights, incidents page and streaming.

## 19. Later (not this round)

Mobile apps, code execution sandbox, diagram/illustration generation, Redis backend, voice.

## 20. Left to the builder

Exact confidence formula and hire thresholds (keep in config, document them); prompt wording;
admin UI layout (match existing admin pages); Mongo vs Postgres placement of per-turn concept
traces (default Postgres JSONB); migration naming; how many seed questions per node.
