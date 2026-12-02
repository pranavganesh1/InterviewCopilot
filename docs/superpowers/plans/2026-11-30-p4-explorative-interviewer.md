# Plan 4 — Explorative Interviewer, Confidence, Hire Signal, Coding Consolidation

> **For agentic workers:** Execute task-by-task without pausing. Follow `2026-11-30-00-INDEX-adaptive-interviewer.md`. Plans 0–3 must be complete. This is the core plan; read spec §5, §6.1–6.4, §9, §10, §12, §17 before starting.

**Goal:** Replace scripted slot-by-slot interviewing with a human-like explorative interviewer. The track creator authors a concept graph with a company bar and seed questions. Each turn the interviewer evaluates strictly, updates hidden per-concept confidence (in code), and freely chooses to deepen, move to a neighbour, switch, revisit or wrap. Completion computes an admin-only hire signal against the bar, persists metrics and mastery, and shows guided-mode candidates a confidence summary.

**Architecture:** Pure modules `interview/concept_graph/core`, `interview/confidence`, `interview/hire_signal`, plus `interview/agenda` (soft agenda + wrap guard) and `interview/turn_engine` (orchestrates evaluate → update → move → existing `apply_local_policy`). `interview_service` routes **new** sessions to the turn engine when flag `EXPLORATIVE_INTERVIEWER` is on; sessions without `concept_state` stay on the legacy loop. Same 5 agents; no new agent.

**Tech Stack:** FastAPI, SQLAlchemy async + Alembic, Motor, Qdrant via `app/retrieval`, `app/resilience`, `app/llm/prompts`, React 19.

**Spec:** spec §5, §6.1–6.4, §9, §10, §12, §17

## Global Constraints

- **Drift is allowed:** the graph informs, never constrains. The interviewer may go deeper, move to a neighbour, switch entirely, or introduce a concept not in the graph (added to the session graph as `dynamic`).
- **Dynamic concepts are always `beyond_bar`**; they never count toward bar coverage.
- **Strict evaluation:** vague/buzzword answers are not accepted as correct; the interviewer presses (example, walk-through, edge case) before moving on; 1–2 recovery chances per concept; mistakes lower confidence but don't end the topic.
- **Hard limits stay:** deadline (primary), turn cap (`interview_max_turns`), dedupe, single-focus, strict spoiler stripping, guided locks. Max consecutive turns on one concept: `MAX_CONSECUTIVE_SAME_CONCEPT=3` (config).
- **Wrap guard:** if bar-required concepts are uncovered and remaining time ≥ **20%**, policy rejects `wrap` and redirects to an uncovered bar concept; below 20% it only nudges via payload.
- **Hire signal:** computed by **code only** at completion; stored in admin-only `interview_sessions.hire_signal`; **never** in feedback reports or any candidate-facing serializer; analytics only (does not affect progression, guided unlock, or recommendations).
- **Flat-graph (fallback) sessions** → verdict `insufficient_evidence`.
- **Guided summary** shows per-concept confidence + plain-language strengths/gaps only — no `bar_depth`, met/not-met, or verdict. Strict mode shows nothing new.
- In-flight legacy sessions finish on the legacy loop (detected by `concept_state IS NULL`).
- Existing tracks are regenerated in the background (Task 4) so they get a `concept_graph`.
- The question bank stays only as a **stall fallback**, not as the script.
- Coding: move/adapt, don't rewrite; behaviour unchanged; static review only; `CodeRunner` and `DiagramArtifact` are interfaces/fields only.

## Review Focus

- Interviewer returns a `target_concept` that is a near-duplicate name of an existing node ("Two Pointer" vs "two-pointers") → resolved to the existing node via key normalisation + Qdrant similarity ≥ 0.85, not a new dynamic node (Task 1/8).
- Candidate gives three vague answers on the same concept → confidence stays low, depth not raised, interviewer moves on after the third (max consecutive) and the concept is recorded `not_met`/low-confidence, not `met` (Task 5/8).
- Session ends by deadline with zero bar concepts touched → verdict `insufficient_evidence` (bar_coverage 0), not `no_hire` (Task 6).
- Old track whose regeneration failed → session runs on the flat graph, works end-to-end, verdict `insufficient_evidence` (Task 3/9).
- Candidate-facing endpoints (`GET /sessions/{id}`, `/state`, turns, reports, guided summary, SSE later) never include `hire_signal`, `bar_depth`, `met`, `verdict` keys (Task 11 recursive key scan).

---

### Task 1: `interview/concept_graph` — contracts and pure core

**Files:**
- Create: `backend/app/interview/__init__.py` (empty `__all__ = []`), `backend/app/interview/concept_graph/{__init__.py,contracts.py,README.md}`, `backend/app/interview/concept_graph/core/{__init__.py,_keys.py,_graph.py,_flat.py}`
- Modify: `backend/tests/platform/test_module_boundaries.py` (`NEW_MODULES` += every new `app/interview/*` package of this plan)
- Test: `backend/tests/interview/concept_graph/test_core.py`

**Interfaces:**
- `class ConceptNode(BaseModel): id: str; name: str; area: str; bar_depth: int = Field(ge=0, le=3); weight: float = Field(default=1.0, ge=0.1, le=3.0); seed_questions: list[str] = Field(default_factory=list, max_length=4); probes: list[str] = Field(default_factory=list, max_length=6); origin: Literal["authored","flat","dynamic"] = "authored"`.
- `class ConceptEdge(BaseModel): source: str; target: str; relation: Literal["prerequisite","extends","related"]` (JSON field names `from`/`to` via `Field(alias=...)`, `populate_by_name=True`).
- `class ConceptGraph(BaseModel): version: int = 1; nodes: list[ConceptNode]; edges: list[ConceptEdge]; is_flat: bool = False` with validator: unique node ids; edges reference existing ids (drop dangling edges, don't raise); 6 ≤ authored nodes ≤ 30 (flat graphs exempt).
- `def concept_key(name: str) -> str` — lowercase, strip punctuation, collapse whitespace/hyphens, singularise trailing `s` for words > 3 chars, sort nothing (order kept). `"Two-Pointers"` and `"two pointer"` → `"two pointer"`.
- `def neighbours(g: ConceptGraph, node_id: str) -> list[tuple[ConceptNode, str]]` (node, relation) — both directions; `prerequisite` reversed reads as `"builds_on"`.
- `def flat_graph_from_brief(brief_content: dict) -> ConceptGraph` — one node per `question_areas[*]` (name = area name, `bar_depth=2`, seed questions from `question_bank` entries whose area soft-matches via `agents.session_pool.areas_soft_match`), no edges, `is_flat=True`, `origin="flat"`.
- `def resolve_or_add(g: ConceptGraph, name: str, *, area: str | None = None) -> tuple[ConceptGraph, ConceptNode, bool]` — match by `concept_key` equality first; else returns a new graph with a `dynamic` node (`bar_depth=0`, `weight=1.0`), `added=True`. (Similarity matching via Qdrant happens in the turn engine, Task 8, before calling this.)

- [x] **Step 1: Failing tests:** `test_concept_key_normalises_variants` (parametrize 6 pairs), `test_graph_drops_dangling_edges`, `test_graph_rejects_duplicate_ids`, `test_neighbours_both_directions_with_relation`, `test_flat_graph_from_brief_has_area_nodes_and_seeds`, `test_resolve_existing_by_key`, `test_resolve_adds_dynamic_node_bar_zero`.
- [x] **Step 2:** FAIL → implement → PASS → commit `feat(concept-graph): contracts and pure graph core`.

### Task 2: Track creator authors `concept_graph` (bar + seeds); persistence + vector index

**Files:**
- Modify: `backend/app/agents/track_creator.py` (add `concept_graph` to the brief schema and to the `track_creator` prompt template in `app/llm/prompts/templates/track_creator.md`; authoring makes **one extra structured call** `author_concept_graph(brief, track, candidate_snapshot) -> ConceptGraph` after the brief, wrapped in `run_phase(Phase.CONCEPT_GRAPH_AUTHORING)`; on exhaustion store `flat_graph_from_brief` and open an incident)
- Create: Alembic migration `add_concept_nodes` — table `concept_nodes(id uuid pk, track_id uuid fk tracks on delete cascade, brief_id uuid fk interview_briefs on delete cascade, node_id varchar(64), key varchar(160), name varchar(255), area varchar(255), bar_depth smallint, weight real, origin varchar(16), created_at timestamptz default now(), unique(brief_id,node_id))`, index `(track_id, key)`
- Create: `backend/app/models/concept.py` (`ConceptNodeRow`), `backend/app/interview/concept_graph/_repo.py` (exported `save_graph(db, track_id, brief_id, graph)`, `load_graph(db, track_id) -> ConceptGraph` (brief content first, else flat), `index_graph_vectors(track_id, graph)` → `retrieval.upsert` collection `concepts`, payload `{track_id, node_id, key, area, bar_depth}`)
- Test: `backend/tests/interview/concept_graph/test_authoring.py`, `test_repo.py`

**Authoring prompt requirements (put in the template):** 10–20 nodes covering the brief's question areas; edges capture natural interviewer jumps (e.g. arrays → two pointers → sliding window); `bar_depth` reflects **what this company/role actually requires** — use company + JD + role seniority from the track; topics clearly beyond the bar get `bar_depth 0` or `1` (e.g. a company that only needs two pointers: sliding window `bar_depth 1`); 2–3 seed questions per node personalised with the candidate snapshot where natural; `weight` 2–3 for core competencies. For `topic` tracks without company: bar from the brief's difficulty/seniority (`foundational` → 1–2, `advanced` → 2–3).

- [x] **Step 1: Failing tests** (mock LLM): `test_authoring_stores_graph_in_brief_and_rows`, `test_authoring_failure_stores_flat_graph_and_incident`, `test_company_bar_respected_in_payload` (assert the LLM payload contains company, jd excerpt ≤ 1,500 chars, seniority), `test_load_graph_prefers_brief_then_flat`, `test_index_graph_vectors_called` (fake store), `test_existing_track_tests_green` (`tests/test_tracks.py tests/test_question_bank.py tests/test_domain_profile.py`).
- [x] **Step 2:** FAIL → implement → migrate → PASS → commit `feat(track-creator): author concept graph with company bar and seeds`.

### Task 3: Backfill existing tracks + concept reindex job

**Files:**
- Create: `backend/app/interview/concept_graph/_backfill.py` exporting `async def enqueue_backfill(db, *, batch: int = 20) -> int` and `async def backfill_one(db, track_id) -> Literal["done","skipped","failed"]`
- Create: Alembic migration `add_track_graph_status` (`tracks.graph_status varchar(16) default 'none'` values `none|queued|ready|failed`)
- Modify: `backend/app/workers/roles.py` (authoring role also consumes subject `tracks.graph_backfill`; healer enqueues remaining `none` tracks — active, not archived — at most `BACKFILL_PER_TICK=5` per healer tick, spaced by `BACKFILL_SPACING_S=20` to respect free-tier limits), `backend/app/resilience/healer/_jobs.py` (job 4: reindex concepts/vault into Qdrant if collections were recreated: `retrieval.reindex_all()` defined here as iterate `concept_nodes` + vault items in pages of 200)
- Test: `backend/tests/interview/concept_graph/test_backfill.py`

**Rules:** `backfill_one` only authors the concept graph (not a whole new brief) via `author_concept_graph` with the existing brief; writes a new `interview_briefs` version only if the brief content schema requires it (prefer updating `content["concept_graph"]` in place on the latest brief row with a JSONB merge). Idempotent: `graph_status == "ready"` → `skipped`.

- [x] **Step 1: Failing tests:** `test_enqueue_marks_queued_and_publishes`, `test_backfill_one_sets_ready`, `test_backfill_one_idempotent`, `test_backfill_failure_sets_failed_after_max_heals`, `test_archived_tracks_not_backfilled`, `test_reindex_all_pages`.
- [x] **Step 2:** FAIL → implement → PASS → commit `feat(concept-graph): background backfill and vector reindex`.

### Task 4: `interview/confidence` (pure)

**Files:**
- Create: `backend/app/interview/confidence/{__init__.py,contracts.py,_update.py,README.md}`
- Test: `backend/tests/interview/confidence/test_update.py`

**Interfaces:**
- `class ConceptUpdate(BaseModel): concept_id: str; demonstrated_depth: int = Field(ge=0, le=3); evidence_quote: str = ""; vague: bool = False; contradiction: bool = False`.
- `class ConceptEvidence(BaseModel): turn_index: int; depth: int; quote: str; vague: bool; weight: float`.
- `class ConceptConfidence(BaseModel): concept_id: str; depth_estimate: float = 0.0; confidence: float = 0.0; weight_sum: float = 0.0; attempts: int = 0; vague_count: int = 0; evidence: list[ConceptEvidence] = []` (keep last 6 evidence entries).
- `class ConfidenceParams(BaseModel)` with defaults (overridable via settings `CONFIDENCE_*`): `w_evidenced=1.0, w_unquoted=0.6, w_vague=0.4, assisted_factor=0.5, saturation=1.5, max_confidence=0.95, contradiction_penalty=0.7, vague_depth_cap=1`.
- `def apply_update(state: ConceptConfidence, upd: ConceptUpdate, *, turn_index: int, answer: str, assisted: bool, params: ConfidenceParams = ConfidenceParams()) -> ConceptConfidence` — algorithm (pin exactly):
  ```
  quote_ok = upd.evidence_quote and normalise(upd.evidence_quote) in normalise(answer)
  depth = min(upd.demonstrated_depth, params.vague_depth_cap) if upd.vague else upd.demonstrated_depth
  w = params.w_vague if upd.vague else (params.w_evidenced if quote_ok else params.w_unquoted)
  if assisted: w *= params.assisted_factor
  new_ws = state.weight_sum + w
  depth_estimate = (state.depth_estimate*state.weight_sum + depth*w) / new_ws
  confidence = min(params.max_confidence, 1 - exp(-new_ws / params.saturation))
  if upd.contradiction or (state.attempts > 0 and depth < state.depth_estimate - 1.5):
      confidence *= params.contradiction_penalty
  attempts += 1; vague_count += upd.vague
  ```
- `def apply_updates(states: dict[str, ConceptConfidence], updates: list[ConceptUpdate], **kw) -> dict[str, ConceptConfidence]` (unknown concept ids create fresh states).

- [x] **Step 1: Failing tests** (exact numbers): `test_first_evidenced_depth3` (depth_estimate 3.0, confidence ≈ 1-e^(-1/1.5) = 0.4866 ± 1e-3), `test_vague_caps_depth_and_low_weight` (vague depth 3 → estimate 1.0, confidence ≈ 0.2343), `test_three_vague_answers_stay_low` (confidence < 0.6, depth ≤ 1), `test_unquoted_weight`, `test_quote_not_in_answer_counts_as_unquoted`, `test_assisted_halves_weight`, `test_contradiction_penalty`, `test_confidence_capped_095`, `test_evidence_list_keeps_last_6`.
- [x] **Step 2:** FAIL → implement → PASS → commit `feat(confidence): pure per-concept confidence model`.

### Task 5: `interview/hire_signal` (pure)

**Files:**
- Create: `backend/app/interview/hire_signal/{__init__.py,contracts.py,_compute.py,README.md}`
- Test: `backend/tests/interview/hire_signal/test_compute.py`

**Interfaces:**
- `class BarResult(BaseModel): concept_id: str; name: str; bar_depth: int; depth_estimate: float; confidence: float; status: Literal["met","partial","not_met","not_assessed"]; weight: float`.
- `class HireSignal(BaseModel): verdict: Literal["strong_hire","hire","lean_no","no_hire","insufficient_evidence"]; score: float; bar_coverage: float; per_concept: list[BarResult]; beyond_bar: list[BarResult]; graph_is_flat: bool; thresholds: dict; computed_at: datetime; version: str = "hire_signal@1"`.
- `class HireThresholds(BaseModel)` (settings `HIRE_*`): `min_confidence=0.5, met_slack=0.25, partial_slack=1.0, min_bar_coverage=0.5, strong_hire=0.85, hire=0.7, lean_no=0.5, critical_weight=2.0`.
- `def compute(graph: ConceptGraph, states: dict[str, ConceptConfidence], thresholds: HireThresholds = HireThresholds()) -> HireSignal`:
  - Required = authored/flat nodes with `bar_depth ≥ 1` (dynamic nodes and `bar_depth == 0` go to `beyond_bar`).
  - Status: no state or `attempts==0` → `not_assessed`; `depth ≥ bar − met_slack` and `confidence ≥ min_confidence` → `met`; `depth ≥ bar − partial_slack` → `partial`; else `not_met`.
  - `bar_coverage = Σ weight(assessed) / Σ weight(required)` (0 if none required).
  - `score = Σ weight·{met:1, partial:0.5, not_met:0} / Σ weight(assessed)` (0 if none assessed).
  - Verdict: `graph.is_flat` → `insufficient_evidence`; `bar_coverage < min_bar_coverage` → `insufficient_evidence`; `score ≥ strong_hire` and no `not_met` with `weight ≥ critical_weight` → `strong_hire`; `score ≥ hire` → `hire`; `score ≥ lean_no` → `lean_no`; else `no_hire`.
  - Beyond-bar results never affect score or coverage.

- [x] **Step 1: Failing tests:** `test_all_met_strong_hire`, `test_critical_not_met_blocks_strong_hire`, `test_beyond_bar_failure_does_not_lower_score` (the sliding-window example: two pointers met, sliding window `bar_depth 0` failed → still `strong_hire`/`hire`), `test_low_coverage_insufficient`, `test_zero_touched_insufficient`, `test_flat_graph_insufficient`, `test_dynamic_nodes_beyond_bar`, `test_partial_scoring_half`, `test_low_confidence_not_met_even_if_depth_high`.
- [x] **Step 2:** FAIL → implement → PASS → commit `feat(hire-signal): code-only verdict against company bar`.

### Task 6: Schema — session columns, metrics, mastery, traces

**Files:**
- Create: Alembic migration `explorative_session_state`:
  - `interview_sessions` add `concept_state jsonb null`, `agenda jsonb null`, `hire_signal jsonb null`, `engine varchar(16) not null default 'legacy'` (`legacy|explorative`).
  - `session_turns` add `move varchar(16) null` (`deepen|neighbour|switch|revisit|wrap|opening`), `concept_id varchar(64) null`, `question_assets jsonb null`, `answer_assets jsonb null`, `integrity jsonb null`.
  - New `session_metrics(session_id uuid pk fk interview_sessions on delete cascade, user_id uuid fk users on delete cascade, track_id uuid, engine varchar(16), mode varchar(16), verdict varchar(32), score real, bar_coverage real, avg_confidence real, turns int, moves_by_type jsonb, provider_mix jsonb, latency_p50_ms int, latency_p95_ms int, retries int, fallbacks_used int, vague_answers int, dynamic_concepts int, created_at timestamptz default now())`, indexes `(user_id)`, `(track_id)`, `(created_at)`, `(verdict)`.
  - New `user_concept_mastery(user_id uuid fk users on delete cascade, concept_key varchar(160), track_id uuid null, depth_estimate real, confidence real, sessions int default 0, last_session_id uuid, next_review_at timestamptz null, updated_at timestamptz default now(), primary key(user_id, concept_key))`, index `(user_id, next_review_at)`.
- Modify: `backend/app/models/interview.py` (new columns + `SessionMetrics`, `UserConceptMastery` models — put the two new models in `backend/app/models/metrics.py`)
- Mongo: `interview_traces` collection with index `(session_id, turn_index)` unique and TTL on `created_at` = `TRACE_TTL_DAYS` (180); created in lifespan via `app/interview/turn_engine/_trace.py: ensure_trace_indexes(mongo_db)`.
- Test: `backend/tests/interview/test_schema_explorative.py`

- [x] **Step 1: Failing tests:** `test_new_columns_exist` (insert a session with `concept_state` and read back), `test_session_metrics_cascade_on_user_delete`, `test_mastery_pk_upsert`, `test_trace_index_unique`.
- [x] **Step 2:** FAIL → migration (upgrade dev + test DB; downgrade works: run `alembic downgrade -1 && alembic upgrade head`) → PASS → commit `feat(db): explorative session state, metrics and mastery tables`.

### Task 7: `interview/agenda` — soft agenda + wrap guard

**Files:**
- Create: `backend/app/interview/agenda/{__init__.py,contracts.py,_build.py,_guard.py,README.md}`
- Test: `backend/tests/interview/agenda/test_agenda.py`

**Interfaces:**
- `class AgendaEntry(BaseModel): concept_id: str; reason: Literal["bar","weak_area","project_defense","revision_due","persona"]; priority: float`.
- `class Agenda(BaseModel): entries: list[AgendaEntry]; time_budget_min: int; opening_concept_id: str; created_from: Literal["graph","flat"]`.
- `def build_agenda(graph: ConceptGraph, *, duration_minutes: int, weak_concept_keys: list[str], project_defense: bool, revision_due_keys: list[str], persona_id: str | None, seed: str) -> Agenda` — priority = `bar_depth·weight` + 1.5 if weak + 1.0 if revision due (+ persona tilt reusing `agents/persona.py` area preferences); deterministic shuffle among ties by `seed`; entry count ≈ `target_subject_count(n, duration)` from `agents/question_plan.py`; opening = highest-priority node with `bar_depth ≤ 2` (warm start, not the hardest).
- `def uncovered_bar(graph, states) -> list[ConceptNode]` — required nodes with `attempts==0`.
- `def guard_move(move: str, target_id: str | None, *, graph, states, time_left_ratio: float, consecutive_same: int, current_id: str | None, max_consecutive: int = 3) -> tuple[str, str | None, str | None]` → `(move, target_id, override_reason)`:
  - `move=="wrap"` and `uncovered_bar` non-empty and `time_left_ratio ≥ 0.2` → `("switch", highest-priority uncovered id, "wrap_blocked_bar_uncovered")`.
  - `consecutive_same ≥ max_consecutive` and move in `deepen|revisit` on the same concept → `("neighbour", best neighbour (unvisited first, then highest priority) or highest-priority unvisited agenda entry, "max_consecutive")`.
  - else unchanged, `None`.
- `def nudges(graph, states, time_left_ratio) -> list[str]` — when `time_left_ratio < 0.35` and uncovered bar concepts exist → `["must cover before wrap-up: <names>"]`.

- [x] **Step 1: Failing tests:** `test_agenda_priorities_bar_weak_revision`, `test_agenda_deterministic_for_seed`, `test_opening_not_hardest`, `test_wrap_blocked_when_bar_uncovered_and_time_left`, `test_wrap_allowed_below_20_percent`, `test_max_consecutive_forces_neighbour`, `test_nudges_when_time_low`.
- [x] **Step 2:** FAIL → implement → PASS → commit `feat(agenda): soft agenda and wrap/consecutive guards`.

### Task 8: `interview/turn_engine` — explorative turn

**Files:**
- Create: `backend/app/interview/turn_engine/{__init__.py,contracts.py,_payload.py,_engine.py,_resolve.py,_stall.py,_trace.py,README.md}`
- Create: `backend/app/llm/prompts/templates/interviewer_explorative.md` (new template for the **same interviewer agent**)
- Test: `backend/tests/interview/turn_engine/test_engine.py`, `test_payload.py`, `test_resolve.py`, `test_stall.py`, `test_scripted_candidates.py`

**Interfaces:**
- `class ExplorativeDecision(TurnDecision)` adds `move: Literal["deepen","neighbour","switch","revisit","wrap"]`, `target_concept: str` (node id or new concept name), `concept_updates: list[ConceptUpdate]`, `vague: bool = False`, `press_reason: str = ""`. `SCHEMA_VERSION="explorative_turn@1"`. Mapping to legacy `decision`: `wrap → "complete"`, `deepen|revisit → "follow_up"`, `neighbour|switch → "next_area"` (so existing persistence, policy and frontend keep working).
- `def build_payload(*, graph, states, agenda, turns, last_answer, mode, persona_id, time_left_ratio, remaining_turns, candidate_snapshot, relevant_experience, nudges) -> dict` — includes: current concept + its neighbours (with relations and confidence), agenda summary (top 6 unvisited), visited concepts with confidence bands (`low <0.4`, `medium`, `high ≥0.7`) **without bar_depth numbers** (the interviewer sees "core for this role" yes/no only, so it can't leak numbers), last 6 turns (question, answer wrapped untrusted, move), asked questions list (for dedupe), nudges, time/turn left, relevant experience (from Plan 3 `relevant_experience(user_id, current concept name)`).
- `async def resolve_target(graph, target: str, track_id: str) -> tuple[ConceptGraph, ConceptNode, bool]` — exact id → key match (`resolve_or_add` key path) → `retrieval.search("concepts", target, filters={"track_id"}, limit=1)` score ≥ `0.85` → existing node; else dynamic node (also upsert its vector).
- `async def run_explorative_turn(*, session, graph, states, agenda, turns, last_answer, meta, mongo_db) -> EngineResult` where `class EngineResult(BaseModel): decision: TurnDecision; move: str; concept_id: str; states: dict[str, ConceptConfidence]; graph: ConceptGraph; override_reason: str | None; ladder_level: str; trace: dict`.
  Steps: (1) existing guarded short-circuit for empty/IDK/too-short answers (reuse `interviewer.py` guard) → treat as `ConceptUpdate(depth 0, vague False)` on current concept; (2) `run_phase(INTERVIEW_TURN)` structured call with `render_prompt("interviewer_explorative", alias)` and `ExplorativeDecision`; (3) `cap_unsupported_coverage` (Plan 2); (4) `apply_updates` for `concept_updates` (if empty, synthesise one for the current concept from coverage: none→0, partial→1, good→2, excellent→3, `vague` from decision); (5) `resolve_target`; (6) `guard_move`; if overridden, take the question from `_stall.seed_question(target)` unless the LLM question already targets it; (7) map to `TurnDecision` and run **existing** `apply_local_policy(decision, legacy_payload)` (dedupe, single focus, strict spoilers/praise, difficulty, closing); (8) build trace.
- `_stall.seed_question(graph, node_id, asked) -> str | None` — unused seed → unused probe formatted → bank question soft-matching area → RC-P2 template frames. Used as `run_phase` fallback (evaluation via `interview_turn_fallback`).
- Trace doc (`_trace.write(mongo_db, doc)`; failures never raise): `{session_id, turn_index, created_at, alias, profile, prompt_version, schema_version, ladder_level, attempts, move_proposed, move_final, override_reason, target_raw, concept_id, concept_added, concept_updates, confidence_after (current concept), policy_changes: [..], latency_ms}`. Emit `concept_drift` analytics when `concept_id` changes (`props: {from, to, relation or "switch", in_graph}`), and `question_served` with `source ∈ {llm, seed, bank, template, fallback}`.

**Prompt template requirements (`interviewer_explorative.md`) — write them as explicit rules:** act like a real interviewer in a text chat; one question at a time, single focus; **never accept vague or buzzword answers as correct** — when an answer is vague, set `vague=true` and press with a concrete ask (example, walk-through, edge case, "why that over X?") on the same concept (`move="deepen"`); give at most 2 recovery chances on a concept, then move on; vary moves naturally (go deeper when shaky but promising, jump to a neighbour when solid, switch when the thread is exhausted, revisit an earlier weak concept later); you may introduce concepts not listed if a real interviewer would; mistakes are normal — be firm, not harsh; don't praise or give answers in strict mode; set `demonstrated_depth` honestly (0 none, 1 awareness, 2 working, 3 deep) and quote the candidate's exact words in `evidence_quote`; use the candidate's projects/experience when relevant; obey nudges about core concepts when time is short.

- [x] **Step 1: Failing unit tests:** `test_payload_hides_bar_numbers`, `test_payload_includes_neighbours_and_nudges`, `test_resolve_exact_key_and_similarity_and_dynamic` (fake store returns 0.9 / 0.5), `test_engine_maps_moves_to_legacy_decisions`, `test_engine_synthesises_update_when_missing`, `test_engine_wrap_blocked_redirects_with_seed_question`, `test_engine_idk_short_circuit_no_llm`, `test_engine_llm_down_uses_stall_seed_and_incident`, `test_trace_written_and_failure_tolerated`, `test_drift_event_emitted_on_concept_change`.
- [x] **Step 2: Failing scripted-candidate tests** (`test_scripted_candidates.py`, mock LLM registered per turn to emulate a reasonable interviewer; assert on engine/code behaviour, not on LLM text): `vague_candidate` (3 vague answers on concept A → A confidence < 0.6, 3rd turn forces neighbour), `strong_candidate` (excellent evidenced answers → depth ≥ 2.5 and confidence ≥ 0.7 after 2 turns), `drifting_interviewer` (LLM proposes an off-graph concept → dynamic node added, beyond bar), `early_wrap` (LLM wraps at 50% time with bar uncovered → blocked).
- [x] **Step 3:** FAIL → implement → PASS → commit `feat(turn-engine): explorative evaluate-update-move turn with guards and traces`.

### Task 9: Wire engine into `interview_service` (start, submit, complete) with legacy coexistence

**Files:**
- Modify: `backend/app/services/interview_service.py` — `start_session` (:417), `submit_answer` (:836, already atomic from Plan 1), `_decide` (:1276), `complete_session` (:1262)/`_finish`
- Create: `backend/app/interview/turn_engine/_session.py` exporting `async def start_explorative(db, session, brief_content, *, user, mongo_db) -> TurnDecision` and `async def decide_explorative(db, session, brief_content, *, last_answer, mongo_db) -> TurnDecision`
- Test: `backend/tests/interview/test_service_explorative.py`

**Rules:**
- New session + flag on → `engine="explorative"`; load graph (`load_graph`), build agenda (weak keys from `services/weakness.py` mapped through `concept_key`; revision due from `user_concept_mastery.next_review_at ≤ now` (Plan 5 fills scheduling; for now column may be null)), store `agenda` + empty `concept_state` (`{}` not NULL) + keep `question_plan` populated with a compatible slot list derived from agenda (so legacy readers like progress counters still work).
- Opening question: seed question of `agenda.opening_concept_id` (no LLM round-trip, like today's `_opening_from_question_bank`), `move="opening"`.
- `_decide`: if `session.engine == "explorative"` → `decide_explorative` else legacy path unchanged. Persist on the turn: `move`, `concept_id`, `evaluation_detail["concept_updates"]`, `evaluation_detail["llm"]`; on the session: `concept_state` (serialised states) and graph additions (`concept_state["_dynamic_nodes"]` list) in the **same transaction** as the turn.
- Deadline/turn cap/guided locks/assistance: unchanged code paths.
- Flag off → everything legacy.

- [x] **Step 1: Failing tests:** `test_new_session_explorative_engine_and_agenda`, `test_opening_from_seed_no_llm`, `test_submit_updates_concept_state_atomically` (force failure after engine → nothing persisted), `test_legacy_session_stays_legacy_after_flag_on`, `test_flag_off_creates_legacy`, `test_turn_cap_and_deadline_still_complete`, `test_guided_assistance_still_works_on_explorative`, plus re-run all `tests/test_interview*.py tests/test_session_*.py tests/test_open_sessions.py tests/test_timer_quota.py`.
- [x] **Step 2:** FAIL → implement → PASS → commit `feat(interview): route new sessions through explorative engine`.

### Task 10: Completion — hire signal, session metrics, mastery roll-forward

**Files:**
- Create: `backend/app/interview/turn_engine/_completion.py` exporting `async def on_session_completed(db, session, *, mongo_db) -> None` (called from `_finish` for explorative sessions, inside the same transaction as status change; failures in metrics → incident, never block completion)
- Test: `backend/tests/interview/test_completion.py`

**Rules:**
- `hire_signal.compute(graph_with_dynamic, states)` → `session.hire_signal = signal.model_dump(mode="json")`.
- `session_metrics` row: `verdict, score, bar_coverage, avg_confidence (mean over assessed concepts), turns, moves_by_type (count per move), provider_mix (alias → turns from evaluation_detail.llm), latency_p50/p95 (from traces; if traces unavailable, from turn asked_at/answered_at deltas), retries (sum attempts−1), fallbacks_used (ladder_level deterministic_fallback count), vague_answers, dynamic_concepts`.
- `user_concept_mastery` upsert per concept touched: key = `concept_key(name)`; new depth/conf = weighted blend `0.6·session + 0.4·previous` (first time = session values); `sessions += 1`; `last_session_id`.
- Emit analytics `session_completed` with `{engine, verdict, score, bar_coverage}` (verdict is fine in analytics — admin-only data).

- [x] **Step 1: Failing tests:** `test_completion_writes_hire_signal_and_metrics`, `test_mastery_blend`, `test_metrics_failure_does_not_block_completion`, `test_aborted_session_no_signal`, `test_legacy_session_no_signal`.
- [x] **Step 2:** FAIL → implement → PASS → commit `feat(interview): hire signal, session metrics and mastery on completion`.

### Task 11: Leak protection — candidate serializers

**Files:**
- Modify: `backend/app/api/v1/schemas/interviews.py` (ensure response models don't declare the new admin fields), `backend/app/services/feedback_report_builder.py` (never read `hire_signal`)
- Test: `backend/tests/interview/test_no_leak.py`

- [x] **Step 1: Failing test** `test_candidate_endpoints_never_expose_admin_fields`: create a completed explorative session with a hire signal; call every candidate endpoint (`GET /sessions/{id}`, `/sessions/{id}/state`, `POST /turns` response, `/me/open-sessions`, `/tracks/{id}/open-session`, report endpoints, guided summary from Task 12); recursively scan JSON for keys `hire_signal, verdict, bar_depth, bar_coverage, per_concept, beyond_bar, met, score` and for string values `strong_hire|lean_no|no_hire` → none present. Also `test_strict_mode_has_no_confidence_fields`.
- [x] **Step 2:** Make it pass → commit `test(interview): guard candidate endpoints against admin-field leaks`.

### Task 12: Guided-mode end-of-session confidence summary

**Files:**
- Create: `backend/app/interview/turn_engine/_summary.py` → `def guided_summary(graph, states, turns) -> GuidedSummary` with `class GuidedConcept(BaseModel): name: str; confidence_band: Literal["low","medium","high"]; confidence_pct: int; strengths: list[str] (≤3); gaps: list[str] (≤3)`; `class GuidedSummary(BaseModel): concepts: list[GuidedConcept]` (sorted low→high, max 12; strengths/gaps aggregated from turn evaluations of that concept)
- Modify: `backend/app/api/v1/interviews.py` — `GET /api/v1/sessions/{id}/summary` → 200 for completed **guided explorative** sessions; 404 `summary_unavailable` for strict or legacy sessions
- Create: `frontend/src/features/guided-summary/{GuidedSummary.tsx, api.ts, index.ts}`; modify `frontend/src/pages/ReportPage.tsx` to render it (top section "How confident we are in each concept") only when the endpoint returns 200
- Test: `backend/tests/interview/test_guided_summary.py`, `frontend/e2e/guidedSummary.spec.ts`

**UI:** list of concepts with a horizontal bar per confidence (low = amber, medium = slate, high = emerald, reuse existing Tailwind tokens) and two short bullet lists. Copy: heading "Concept confidence", sub "Based on how clearly and specifically you explained each concept in this session."

- [ ] Steps: failing tests (`test_summary_guided_ok`, `test_summary_strict_404`, `test_summary_legacy_404`, `test_summary_has_no_bar_fields`; Playwright `guided report shows confidence`, `strict report has no confidence section`) → implement → PASS → OpenAPI/api.gen → commit `feat(guided): end-of-session concept confidence summary`.

### Task 13: Admin insights — per-session interview intelligence

**Files:**
- Create: `backend/app/admin/insights/_sessions.py` exporting `async def session_insight(db, mongo_db, session_id) -> SessionInsight` and `async def sessions_overview(db, *, days=30, limit=50, cursor=None) -> Page[SessionMetricRow]`; `async def user_mastery(db, user_id) -> list[MasteryRow]`
- Routes (admin-only): `GET /api/v1/admin/insights/sessions`, `GET /api/v1/admin/insights/sessions/{id}`, `GET /api/v1/admin/insights/users/{id}/mastery`
- `SessionInsight`: session meta (user, track, company, mode, engine, duration, status), `hire_signal` (full), `concepts` (graph nodes incl. dynamic with bar_depth, confidence, depth, attempts, status), `path` (per turn: index, move proposed/final, override_reason, concept, question, coverage, vague, alias, profile, ladder_level, latency_ms), `metrics` row, `integrity` signals.
- Frontend: `frontend/src/features/admin-insights/{SessionsTable.tsx, SessionInsightPage.tsx, ExplorationPath.tsx, ConceptTable.tsx, MasteryPanel.tsx}`; route `/admin/sessions/:id`; link sessions list from `AdminUserDetailPage.tsx` and a "Recent sessions" table on `AdminOverviewPage.tsx` (verdict badge, score, bar coverage, avg confidence). `ExplorationPath` is a vertical timeline: each turn node shows move icon/text, concept name, coverage chip, and override reason if any.
- Test: `backend/tests/admin/test_session_insights.py`, `frontend/e2e/adminSessionInsight.spec.ts`

- [ ] Steps: failing tests (`test_insight_requires_admin`, `test_insight_contains_path_concepts_signal`, `test_overview_paginates`, `test_user_mastery`; Playwright `admin sees verdict and path`) → implement → PASS → commit `feat(admin): session insights with exploration path, confidence and hire signal`.

### Task 14: Coding consolidation — backend module

**Files:**
- Create: `backend/app/interview/coding/{__init__.py,contracts.py,_kind.py,_review.py,_assist.py,_templates.py,_runner.py,README.md}`
- Modify (to import from `app.interview.coding` instead of local logic): `backend/app/agents/interviewer.py`, `agents/question_quality.py`, `agents/assistance.py`, `agents/track_creator.py`, `agents/question_plan.py`, `services/feedback_report_builder.py`, `services/career_intelligence.py`
- Test: `backend/tests/interview/coding/test_coding_module.py` (+ existing `tests/test_coding_review.py`, `tests/test_assistance.py` must stay green unchanged)

**Steps to locate code:** `grep -n -i "coding\|code_read\|complexity\|corrected_code\|starter code\|pseudocode" backend/app/agents/*.py backend/app/services/*.py` — move: question-kind classification, coding rubric/static review rules, the 5-level coding assistance ladder text, templates, complexity normalisation. Leave thin re-export shims at old function names for one release (`# deprecated: use app.interview.coding`).

**Interfaces:** `def classify_question_kind(text: str, question_type: str | None, domain_profile: dict | None) -> Literal["coding","code_read","conceptual","other"]`, `def coding_review_rules() -> str` (rubric text inserted into prompts), `def coding_assist_level_spec(level: int) -> str`, `class CodeRunner(Protocol): async def run(self, language: str, source: str, tests: list[dict]) -> RunResult` with `class NoopRunner` raising `NotImplementedError("execution sandbox not enabled; see docs/design/coding-sandbox-requirements.md")`; `class DiagramArtifact(BaseModel): kind: Literal["mermaid","excalidraw","image"]; content: str; caption: str = ""` (used for `question_assets` / `answer_assets` JSON — schema only).

- [ ] Steps: write `test_classify_matches_previous_behaviour` (parametrize ~15 examples captured from current functions **before** moving), `test_noop_runner_refuses`, `test_diagram_artifact_schema` → FAIL → move code → PASS (all old tests green) → commit `refactor(coding): consolidate coding logic into interview.coding module`.

### Task 15: Coding consolidation — frontend feature

**Files:**
- Create: `frontend/src/features/coding-workspace/{CodingWorkspace.tsx, templates.ts, questionKind.ts, codingReview.ts, index.ts}` (moved from `components/CodingWorkspace.tsx`, `lib/codeTemplates.ts`, `lib/questionKind.ts`, `lib/codingReview.ts`)
- Modify: imports in `InterviewPage.tsx`, `EvaluationFeedback.tsx`, `ReportPage.tsx`, `App.tsx`; delete old files after moving
- Create: `frontend/src/features/coding-workspace/README.md` (owns, public API, "if editor breaks look at…", future hooks: run button slot hidden behind `false` constant `RUNNER_ENABLED`, diagram slot)
- Test: existing `frontend/e2e/codingWorkspace.spec.ts` must pass unchanged

- [ ] Steps: move → `npm run build && npm run lint && npx playwright test` → PASS → commit `refactor(frontend): move coding workspace into feature module`.

### Task 16: Plan 4 close-out

- [ ] All checks green (INDEX rule 11). End-to-end smoke in mock mode: `LLM_MODE=mock`, create a company track → brief + concept graph ready → start strict session → 5 turns → complete → admin insight shows path and verdict; guided session shows summary. Script it as `backend/scripts/explorative_smoke.py` (uses ASGI client) and run it.
- [ ] Update `docs/HLD DOC.md` §11 (new turn loop diagram, state machine unchanged, new §11.8 "Concept graph, confidence and hire signal") and §8 data model.
- [ ] READMEs for all new modules. "Plan 4 done" in PROGRESS.md; commit `docs: plan 4 progress`.
