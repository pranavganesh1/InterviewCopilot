# Plan 3 — Resume Deep-Dive Onboarding Implementation Plan

> **For agentic workers:** Execute task-by-task without pausing. Follow `2026-11-30-00-INDEX-adaptive-interviewer.md`. Plans 0–2 must be complete.

**Goal:** After a resume is uploaded, the onboarding agent interviews the student about what the resume doesn't say (personal contribution, impact, challenges, decisions, unlisted achievements), saves it to the vault, and makes it available to the interviewer — optional, skippable, never blocking.

**Architecture:** New module `app/onboarding/deep_dive` owns a deep-dive *plan* (which vault items to enrich, which facets are still missing), the per-turn decision of what to ask next (deterministic), and extraction of answers into vault `details`. It runs as the existing onboarding agent in a dedicated conversation (`conversation_mode="deep_dive"`) using a `deep_dive` prompt template. Enriched items are embedded into Qdrant (`vault_items`) for retrieval during interviews.

**Tech Stack:** FastAPI, Motor, SQLAlchemy, existing onboarding LangGraph turn, `app/llm/prompts`, `app/retrieval`, React.

**Spec:** spec §6.5, §9 (user decision: optional, one-time dashboard prompt, runs on every new resume upload)

## Global Constraints

- Deep-dive is **optional** and never blocks starting tracks or interviews.
- Existing onboarded users see a **one-time** dashboard prompt; dismiss = never shown again until a new resume upload.
- Runs (offers itself) on **every new resume upload**.
- New vault `details` keys: `contribution`, `impact`, `challenges`, `decisions`, `achievements`, `unlisted_notes`; new vault category `achievement`.
- Phase ends when each major item (projects, internships, work roles; max 6 items, most recent first) has ≥ 1 enriched facet, or the student skips.
- No new agent: same onboarding agent, new template `deep_dive`.
- Coach replies pass `guard_coach_reply` (Plan 1 Task 7).

## Review Focus

- Student answers "skip" / "I don't remember" for an item → move to the next item, item marked `skipped`, never re-asked in the same run (Task 2).
- Student mentions an achievement not tied to any resume item → created as a new `achievement` vault item, not dropped (Task 3).
- Resume re-uploaded mid deep-dive → current run closed, new run created from the new resume items; already-enriched facets are kept (Task 4).
- Resume with zero projects/roles (e.g. fresh student) → deep-dive asks 2 general questions (proudest work, an achievement) instead of erroring (Task 2).
- Student writes a very long answer (3,000 chars) → extraction still works (truncate to 2,000 chars for the prompt) and full text stays in the conversation (Task 3).

---

### Task 1: Deep-dive contracts, plan builder (pure) and storage

**Files:**
- Create: `backend/app/onboarding/deep_dive/{__init__.py,contracts.py,_plan.py,_store.py,README.md}`
- Modify: `backend/tests/platform/test_module_boundaries.py` (`NEW_MODULES` += `"app/onboarding/deep_dive"`)
- Test: `backend/tests/onboarding/deep_dive/test_plan.py`, `test_store.py`

**Interfaces:**
- `Facet = Literal["contribution","impact","challenges","decisions","achievements"]`; `FACET_ORDER: tuple[Facet,...] = ("contribution","impact","challenges","decisions","achievements")`.
- `class DeepDiveItem(BaseModel): vault_item_id: str; title: str; category: str; missing: list[Facet]; asked: list[Facet] = []; status: Literal["pending","active","done","skipped"] = "pending"`.
- `class DeepDiveRun(BaseModel): run_id: str; user_id: str; conversation_id: str; resume_id: str | None; items: list[DeepDiveItem]; general_mode: bool; status: Literal["active","completed","skipped","superseded"]; created_at: datetime; completed_at: datetime | None`.
- `def build_plan(vault_items: list[dict], *, max_items: int = 6) -> tuple[list[DeepDiveItem], bool]` (pure): pick categories `project`, `internship`, `experience`/`work` (use whatever category strings the vault already uses — grep `category=` in `services/vault_service.py` and `agents/onboarding.py` and list them in the README), most recent first (`details.end_date`/`updated_at`), `missing` = facets whose `details` key is empty. Returns `general_mode=True` and an empty list when there are no such items.
- `def next_question_target(run: DeepDiveRun) -> tuple[DeepDiveItem | None, Facet | None]` (pure): first `active`/`pending` item, first facet in `FACET_ORDER` that's missing and not asked; at most **2 facets asked per item** before moving on (keeps it light); item becomes `done` when ≥1 facet filled and either 2 asked or none missing.
- Store (Mongo `deep_dive_runs`, index `(user_id, status)`): `async def get_active(mongo_db, user_id) -> DeepDiveRun | None`, `async def save(mongo_db, run) -> None`, `async def supersede_active(mongo_db, user_id) -> None`, `async def mark_prompt_dismissed(mongo_db, user_id) -> None`, `async def prompt_state(mongo_db, user_id) -> Literal["show","hidden"]` (show when there's no completed/skipped run for the latest resume and not dismissed for that resume).

- [x] **Step 1: Failing tests:** `test_build_plan_picks_projects_and_roles_most_recent_first`, `test_build_plan_caps_at_6`, `test_build_plan_missing_facets_from_details`, `test_build_plan_general_mode_when_no_items`, `test_next_target_two_facets_per_item_then_moves_on`, `test_next_target_none_when_all_done`, `test_store_roundtrip`, `test_supersede_active`, `test_prompt_state_show_then_hidden_after_dismiss`, `test_prompt_state_shows_again_after_new_resume`.
- [x] **Step 2:** FAIL → implement → PASS → commit `feat(deep-dive): plan builder and run store`.

### Task 2: Deep-dive turn — question generation via onboarding agent + deterministic control

**Files:**
- Create: `backend/app/onboarding/deep_dive/_turn.py`, `backend/app/llm/prompts/templates/deep_dive.md`
- Modify: `backend/app/services/onboarding_service.py` (`chat`: when `conversation_mode == "deep_dive"`, delegate to `deep_dive.handle_message`), `backend/app/agents/onboarding.py` (reuse `is_negative_or_skip`, `wants_stop_session`, `is_ack_only` — import, don't copy)
- Test: `backend/tests/onboarding/deep_dive/test_turn.py`

**Interfaces:**
- `class DeepDiveReply(BaseModel): reply: str; extracted: list[ExtractedFacet]; new_achievements: list[NewAchievement]; done: bool`.
- `class ExtractedFacet(BaseModel): vault_item_id: str; facet: Facet; value: str (≤ 600 chars)`; `class NewAchievement(BaseModel): title: str; details: dict`.
- `async def handle_message(*, db, mongo_db, user, message: str, run: DeepDiveRun, request_id: str | None) -> dict` → returns the same response shape `onboarding_service.chat` returns today (so the frontend chat works unchanged) plus `deep_dive: {run_id, progress: {done, total}, current_item_title}`.
- Control flow (deterministic first, then one structured LLM call via `run_phase(Phase.ONBOARDING_TURN)`):
  1. `wants_stop_session(message)` → run `skipped`, reply "No problem — you can continue anytime from your dashboard."
  2. `is_negative_or_skip(message)` → current item `skipped`, advance.
  3. Otherwise LLM call with template `deep_dive` (vars: current item title/category/details, target facet, last 6 messages, candidate answer wrapped with `wrap_untrusted`) returning `DeepDiveReply` schema: extract facet values from the answer and write the next question **for the next target chosen by code** (pass the next target in the payload; the LLM must not choose the target).
  4. Fallback (`resilience`): extraction = none, reply = deterministic question from `FACET_QUESTION_TEMPLATES[facet].format(title=...)` (5 templates, one per facet, plain friendly wording, e.g. contribution: "On {title}, which parts did you personally build or decide — not the team?").
  5. General mode (no items): ask "What's the piece of work you're proudest of, and what was your part in it?" then "Any achievement, award or result you're proud of that isn't on your resume?" — answers become `achievement` items.
- Reply passes `guard_coach_reply`.

- [x] **Step 1: Failing tests** (mock LLM via Plan 0 mock registry, `agent="onboarding"`, `contains="deep_dive"`): `test_skip_marks_item_and_advances`, `test_stop_ends_run`, `test_llm_extraction_flows_to_next_target_chosen_by_code` (LLM tries a different facet in its reply → code's target still recorded as asked), `test_llm_down_uses_template_question`, `test_general_mode_two_questions_then_done`, `test_response_shape_compatible_with_chat` (same top-level keys as a normal chat response).
- [x] **Step 2:** FAIL → implement → PASS → commit `feat(deep-dive): deterministic deep-dive turn with LLM extraction`.

### Task 3: Apply extractions to the vault + embed into Qdrant

**Files:**
- Create: `backend/app/onboarding/deep_dive/_apply.py`
- Modify: `backend/app/services/vault_service.py` (accept new `achievement` category and the new `details` keys in validation/serialisers; expose `async def upsert_vault_vectors(db, user_id, item_ids: list[str]) -> None` that calls `retrieval.upsert` with text = title + category + details values)
- Modify: frontend vault display (`frontend/src/components/VaultSidebar.tsx`, `ResumeVaultManager.tsx`) to render the new keys with labels ("Your contribution", "Impact", "Challenges", "Key decisions", "Achievements", "Notes") and the `achievement` category
- Test: `backend/tests/onboarding/deep_dive/test_apply.py`, `backend/tests/test_vault.py` (extend)

**Interfaces:**
- `async def apply_reply(db, user_id, reply: DeepDiveReply, *, source: str = "deep_dive") -> list[str]` → updated/created vault item ids. Append (don't overwrite) when a facet already has text: `"{old}\n• {new}"`, dedupe identical sentences, cap 1,500 chars per facet. Ownership check: ignore `vault_item_id`s not owned by the user (log warning). Single transaction.
- After commit: `upsert_vault_vectors` (failures → resilience incident, never raise).
- Answers longer than 2,000 chars are truncated **only** in the LLM payload.

- [x] **Step 1: Failing tests:** `test_apply_sets_facet`, `test_apply_appends_existing_facet_and_dedupes`, `test_apply_creates_achievement_item`, `test_apply_ignores_foreign_item_id`, `test_apply_caps_length`, `test_vectors_upserted_after_apply` (fake store), `test_qdrant_down_does_not_fail_apply`.
- [x] **Step 2:** FAIL → implement → PASS → `npm run build` → commit `feat(deep-dive): persist enrichments to vault and vector index`.

### Task 4: Lifecycle — start, skip, resume-upload trigger, status API

**Files:**
- Create: `backend/app/api/v1/deep_dive.py` (router prefix `/api/v1/onboarding/deep-dive`)
- Modify: `backend/app/services/resume_service.py:226` (`process_resume` success → `deep_dive.on_resume_processed(user_id, resume_id)`), `backend/app/main.py` (register router)
- Create: `backend/app/onboarding/deep_dive/_lifecycle.py`
- Test: `backend/tests/onboarding/deep_dive/test_lifecycle_api.py`

**Endpoints (all `response_model`s declared; flag `DEEP_DIVE` off → 404):**
- `GET /status` → `{prompt: "show"|"hidden", active_run: {run_id, progress:{done,total}, current_item_title} | null}`.
- `POST /start` → supersedes any active run, creates a new onboarding conversation via `conversation_store.start_new_conversation` with mode `deep_dive`, builds the plan from current vault, posts the first assistant question into that conversation, returns `{run_id, conversation_id, first_message}`.
- `POST /skip` → marks active run `skipped` (or records dismissal if none) → prompt hidden.
- `POST /dismiss-prompt` → hides the dashboard prompt without starting.
- `on_resume_processed`: supersede active run (keep enriched facets — they're already in the vault), reset prompt state to `show` for the new resume. Does **not** auto-start a conversation.
- Emit analytics `onboarding_deep_dive_item` per facet filled (`props: {facet, category}`) and notifications `deep_dive_reminder` once on resume upload.

- [x] **Step 1: Failing tests:** `test_status_show_for_existing_user_without_run`, `test_start_creates_conversation_and_first_question`, `test_skip_hides_prompt`, `test_dismiss_hides_prompt`, `test_resume_upload_supersedes_and_shows_prompt_again`, `test_flag_off_404`, `test_interview_start_not_blocked_by_deep_dive` (start a session while a run is active → 201).
- [x] **Step 2:** FAIL → implement → PASS → OpenAPI + `api.gen.ts` → commit `feat(deep-dive): lifecycle API and resume trigger`.

### Task 5: Frontend — dashboard prompt and deep-dive chat

**Files:**
- Create: `frontend/src/features/onboarding-deep-dive/{DeepDivePrompt.tsx, DeepDiveProgress.tsx, api.ts, index.ts}`
- Modify: `frontend/src/pages/DashboardPage.tsx` (render `<DeepDivePrompt/>` card when status `prompt==="show"` or there's an active run → "Continue"), `frontend/src/pages/OnboardingPage.tsx` (when active conversation mode is `deep_dive`, show `<DeepDiveProgress/>` "Project 2 of 5: <title>" above chat and a "Finish later" button that just navigates to the dashboard, and a "Skip deep-dive" button that calls `/skip`)
- Create: `frontend/e2e/deepDive.spec.ts`

**Copy:** card title "Tell us more about your work"; body "Your resume shows what you did. A few quick questions about how you did it make your mock interviews much more personal. Takes about 5 minutes."; buttons "Start" / "Not now".

- [x] **Step 1:** Playwright specs (API mocked): `prompt shows and Start opens deep-dive chat`, `Not now hides card permanently`, `progress header updates after reply`, `Skip deep-dive returns to dashboard and hides card`, `continue card shown for active run`.
- [x] **Step 2:** FAIL → implement → build/lint/e2e PASS → commit `feat(frontend): deep-dive dashboard prompt and progress`.

### Task 6: Interviewer consumes enrichments

**Files:**
- Modify: `backend/app/services/candidate_intelligence.py` (include enriched facets + achievements in the snapshot fed to `track_creator` and interviewer payload; keep size bounded — per item ≤ 400 chars, top 8 items by relevance)
- Create: `backend/app/onboarding/deep_dive/_retrieve.py` → exported `async def relevant_experience(user_id: str, query: str, limit: int = 4) -> list[dict]` — Qdrant search on `vault_items` filtered by `user_id`; fallback keyword overlap on vault titles/details when store is null.
- Test: `backend/tests/onboarding/deep_dive/test_retrieve.py`, extend `backend/tests/test_candidate_intelligence.py`

- [x] **Step 1: Failing tests:** `test_snapshot_includes_contribution_and_impact`, `test_snapshot_size_bounded`, `test_relevant_experience_qdrant_ranking` (fake store), `test_relevant_experience_keyword_fallback`.
- [x] **Step 2:** FAIL → implement → PASS → commit `feat(deep-dive): feed enrichments into candidate intelligence`. (Plan 4's turn engine calls `relevant_experience` per concept.)

### Task 7: Plan 3 close-out

- [ ] All checks green (INDEX rule 11). README for `onboarding/deep_dive` lists categories, facets, and "If deep-dive questions repeat → `_plan.next_question_target`; if extraction is empty → template `deep_dive.md` + `_turn.py`; if vault not updated → `_apply.py`".
- [ ] Update `docs/HLD DOC.md` §9 with a "Resume deep-dive" subsection (sequence diagram in mermaid, like §9.1).
- [ ] "Plan 3 done" in PROGRESS.md; commit `docs: plan 3 progress`.
