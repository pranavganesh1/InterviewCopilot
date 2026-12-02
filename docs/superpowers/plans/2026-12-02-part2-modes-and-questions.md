# Part 2 — Guided Mode and Dynamic Questions on One Engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One adaptive interview engine where interviews 1–3 on a track are Strict, the 4th onward opens in Guided with code-enforced coaching, and every question (including the opener) is generated per session.

**Architecture:** Policy stays in code: `progression_policy` owns unlock, the agenda guard owns the `coach` move and its per-concept cap, the turn engine owns opening and per-turn generation. The legacy question loop and `FLAG_EXPLORATIVE_INTERVIEWER` are removed after the adaptive engine gains cross-session history and a difficulty target.

**Tech Stack:** FastAPI, SQLAlchemy async, Pydantic 2, prompt templates in `app/llm/prompts/templates`, React 19, Playwright, pytest.

**Spec:** `docs/superpowers/specs/2026-12-02-ui-providers-guided-mode-web-search-design.md` (Part 2, §2.1–2.4)
**Depends on:** Part 1 plan complete (all LLM calls go through `app.llm_access`).

## Global Constraints

- Guided unlocks when `strict_completed >= 3` on the track; only sessions ending `completed` count; Guided sessions never count.
- Once unlocked, Guided is pre-selected; Strict stays selectable. Admins may pick either mode at any time.
- Guided coaching never gives the full answer; at most 2 coach turns per concept, then move on; coach turns count toward time, not toward `interview_max_turns`.
- Opening question is model-generated; starter seed only on failure.
- Track card shows no question or concept count.
- Work on `main`, one commit per task, never push.

## Review Focus

1. **Student gives a blank or "I don't know" answer in Guided** — must coach (hint/approach), not move on silently. Test in Task 2: `test_guided_idk_answer_coaches`.
2. **Model ignores the guard and reveals the answer in a coach turn** — the code-side check must strip it; reply contains no line from the concept's reference answer. Test in Task 2: `test_coach_reply_never_contains_expected_answer`.
3. **Opening question call times out** — session still starts with the seed question within the start budget. Test in Task 3: `test_opening_falls_back_to_seed_on_timeout`.
4. **Student repeats a track for the 5th time** — no question repeats one asked in earlier sessions on that track. Test in Task 4: `test_no_question_repeats_across_sessions`.
5. **A Strict session abandoned mid-way** — does not advance the unlock counter. Test in Task 1: `test_abandoned_strict_does_not_count`.

---

### Task 1: Unlock after 3 completed Strict sessions; admins unrestricted

**Files:**
- Modify: `backend/app/services/progression_policy.py`, `backend/app/services/interview_service.py:465` (guided lock check), the progression API route that feeds `progression.data` (find with `grep -rn "guided_state" backend/app/api`)
- Create: `backend/alembic/versions/b2d3e4f5a6c7_guided_unlock_by_count.py` (down_revision `a1c2e3f4b5d6` from Part 1; data migration: `UPDATE progression_state SET guided_state='UNLOCKED' WHERE strict_completed >= 3`)
- Modify: `frontend/src/features/start-interview/useStartInterviewController.ts`, `SetupPhase.tsx`
- Test: `backend/tests/test_progression_unlock.py`, `frontend/e2e/startChoice.spec.ts` (extend)

**Interfaces:**
- Produces: `apply_progression(...)` unlocks on `strict_completed >= GUIDED_UNLOCK_AFTER` (3), no level condition; `_recent_levels` and `STRUGGLING_LEVELS` removed.
- Produces: progression API adds `strict_completed: int` and `guided_available: bool` (true when unlocked or user is admin).
- Frontend: `guided_available` → Guided enabled and pre-selected; locked copy exactly `Guided unlocks after 3 strict interviews ({n} of 3 done).`

- [ ] **Step 1: Tests**: `test_unlocks_on_third_completed_strict` (3 completed strict, all strong levels → UNLOCKED), `test_abandoned_strict_does_not_count` (Review Focus 5: session ended `abandoned`/discarded → counter unchanged), `test_guided_session_does_not_count`, `test_admin_can_start_guided_when_locked`; e2e `guided pre-selected when available`, `locked guided shows progress count`.
- [ ] **Step 2: Run** `uv run pytest tests/test_progression_unlock.py -q` → fail. Confirm where `apply_progression` is called and that only `completed` sessions reach it; if abandoned ones do, gate the call there.
- [ ] **Step 3: Implement + migration.** Update existing tests that assumed the struggling rule (`test_feedback_service.py::test_strong_performance_keeps_guided_locked` becomes the opposite assertion, renamed `test_strong_performance_unlocks_after_three`).
- [ ] **Step 4: Run** `make test`; `cd frontend && npm run build && npx playwright test e2e/startChoice.spec.ts` → pass.
- [ ] **Step 5: Commit** `feat(progression): guided unlocks after three completed strict sessions`

---

### Task 2: Guided `coach` move, enforced by the engine guard

**Files:**
- Modify: `backend/app/interview/turn_engine/contracts.py` (`move` literal adds `"coach"`; `_LEGACY["coach"] = "follow_up"`), `backend/app/interview/agenda/_guard.py`, `backend/app/interview/turn_engine/_engine.py`, `_session.py`, `backend/app/llm/prompts/templates/interviewer_explorative.md`
- Modify: `backend/app/services/interview_service.py` (turn-cap count excludes `move == "coach"` turns; coach turns set `assisted=True`)
- Test: `backend/tests/interview/turn_engine/test_guided_coach.py`

**Interfaces:**
- Produces: `guard_move(..., mode: Literal["strict", "guided"], last_depth: int | None, last_vague: bool, coach_count: int, max_coach: int = 2) -> tuple[str, str | None, str | None]`. Rule (checked before the existing rules): if `mode == "guided"` and an answer was just given and (`last_depth is not None and last_depth <= 1` or `last_vague`) and `coach_count < max_coach` → `("coach", current_id, "guided_coach")`. In Strict, a model-proposed `coach` is rewritten to `deepen` (reason `"coach_not_in_strict"`).
- Produces: per-concept coach counts stored in `session.concept_state["_coach_counts"][concept_id]`.
- Prompt: `interviewer_explorative.md` split into a shared head plus `---STRICT---` and `---GUIDED---` sections, rendered with `render_prompt("interviewer_explorative", ..., section=session.mode)`. GUIDED section ports the legacy guided rules from `interviewer.md` (`---GUIDED---` block) and adds: "When move is coach: give one hint or an outline of how to approach the problem (what to consider first, which property matters), never the full answer or final code, then ask the student to try again." STRICT keeps "Do not praise or give the answer."
- When the guard forces `coach` but the model returned another move, the engine makes one follow-up structured call with the coach instruction; on failure it uses the deterministic text `"Here is a hint: start from {concept} and think about {first probe}. Try again."` built from the node's `probes`.
- Answer-leak check: if the coach reply contains any sentence from the turn's `expected_answer_explanation` (case-insensitive, ≥8 words overlap), replace it with the deterministic hint.

- [ ] **Step 1: Tests** (pure guard + engine with stubbed `structured_completion`):

```python
def test_guided_weak_answer_forces_coach(): ...          # depth 1, guided -> move "coach", reason guided_coach
def test_guided_idk_answer_coaches(): ...                # Review Focus 1: answer "I don't know" -> depth 0 -> coach
def test_coach_capped_at_two_per_concept(): ...          # coach_count 2 -> normal move
def test_strict_never_coaches(): ...                     # model proposes coach in strict -> deepen
def test_coach_reply_never_contains_expected_answer(): ...  # Review Focus 2
def test_coach_turns_do_not_count_toward_turn_cap(): ...   # interview_max_turns=3, 2 coach turns -> session not finished at turn 3
def test_coach_turn_marked_assisted(): ...
```

- [ ] **Step 2: Run** `uv run pytest tests/interview/turn_engine/test_guided_coach.py -q` → fail.
- [ ] **Step 3: Implement.** **Step 4: Run** `make test` → pass.
- [ ] **Step 5: Commit** `feat(turn-engine): guided coach move enforced by the guard`

---

### Task 3: Model-generated opening question

**Files:**
- Modify: `backend/app/interview/turn_engine/_session.py` (`start_explorative`), `_engine.py` (expose an opening path), `_payload.py`
- Test: `backend/tests/interview/turn_engine/test_opening.py`

**Interfaces:**
- Produces: `run_explorative_turn(..., opening: bool = False)`: with `opening=True` there is no last answer, `meta["move_hint"] = "opening"`, the guard is skipped, and the result's move is `"opening"`. `start_explorative` calls it with the agenda's opening concept and a 12-second `timeout_s`; on any exception or empty question it falls back to `seed_question(...)` (existing).
- Payload for opening includes `candidate_snapshot`, `persona_id`, `mode`, `opening_concept`, and `prior_questions` (Task 4).

- [ ] **Step 1: Tests**: `test_opening_question_comes_from_model` (stub returns "Q-model" → first turn text "Q-model"), `test_opening_falls_back_to_seed_on_timeout` (Review Focus 3), `test_opening_targets_agenda_opening_concept`.
- [ ] **Step 2: Run** → fail. **Step 3: Implement.** **Step 4: Run** `uv run pytest tests/interview -q` → pass.
- [ ] **Step 5: Commit** `feat(turn-engine): generate the opening question per session`

---

### Task 4: Parity — cross-session history and difficulty target

**Files:**
- Modify: `backend/app/interview/turn_engine/_session.py`, `_payload.py`, `_engine.py`; reuse `interview_service._track_history` by moving it to `backend/app/interview/history.py` (public `async track_history(db, user_id, track_id, exclude_session_id=None) -> list[dict]`) and re-pointing its existing caller
- Test: `backend/tests/interview/turn_engine/test_parity.py`

**Interfaces:**
- Produces: payload keys `prior_questions: list[str]` (last 40 questions on this track from other sessions) and `difficulty_target: Literal["foundational", "intermediate", "advanced"]` from the target concept's confidence band (`low` → foundational, `medium` → intermediate, `high` → advanced).
- Duplicate guard: if the model's `next_question` `is_duplicate_question(...)` against session turns + `prior_questions`, make one retry call with the duplicate listed; if still duplicate, use `seed_question` with all those texts as `asked`.
- Turn cap: already enforced for both engines in `submit_answer` (`turns_so_far >= interview_max_turns`); add a regression test only.

- [ ] **Step 1: Tests**: `test_no_question_repeats_across_sessions` (Review Focus 4), `test_difficulty_target_follows_confidence`, `test_turn_cap_applies_to_adaptive_engine`.
- [ ] **Step 2: Run** → fail. **Step 3: Implement.** **Step 4: Run** `make test` → pass.
- [ ] **Step 5: Commit** `feat(turn-engine): cross-session history and difficulty target`

---

### Task 5: Remove the legacy engine

**Files:**
- Modify: `backend/app/services/interview_service.py` (remove `_opening_from_question_bank`, the legacy branch in `start_session`, legacy `_decide` body → always `decide_explorative`; new sessions set `engine="explorative"`), `backend/app/agents/interviewer.py` (remove the legacy question-loop prompt/decision path; keep evaluation helpers, `TurnDecision`, fallback-unique helpers still imported by the engine — verify with grep), `backend/app/flags/contracts.py` (remove `EXPLORATIVE_INTERVIEWER`), `backend/tests/conftest.py` (drop `FLAG_EXPLORATIVE_INTERVIEWER=false`)
- Create: `backend/scripts/finish_legacy_sessions.py` and call it from the `migrate` service command after `alembic upgrade head` (idempotent)
- Test: port tests in `backend/tests/` that drive the legacy loop; delete tests that only cover removed code
- Modify: `backend/app/interview/turn_engine/README.md`, `docs/HLD DOC.md`

**Interfaces:**
- Produces: `finish_legacy_sessions(db) -> tuple[int, int]` — for `engine="legacy"` and `status="in_progress"`: with ≥1 answered turn → `_finish` (status `completed`, feedback job published); with none → status `discarded`. Returns `(completed, discarded)`.
- Tracks without a graph: `start_explorative` already falls back to `flat_graph_from_brief`; additionally publish a graph backfill for that track.

- [ ] **Step 1:** List tests that set or depend on the legacy path: `grep -rln "question_bank\|_opening_from_question_bank\|FLAG_EXPLORATIVE\|engine=\"legacy\"" backend/tests`. Record port/delete decision per file in the commit body.
- [ ] **Step 2: Tests**: `test_new_sessions_use_adaptive_engine`, `test_finish_legacy_sessions_completes_answered_and_discards_empty`, `test_no_explorative_flag` (`"explorative_interviewer" not in [f.value for f in Flag]`).
- [ ] **Step 3: Implement removals and the finisher; port tests.**
- [ ] **Step 4: Run** `make test`; `grep -rn "_opening_from_question_bank\|EXPLORATIVE_INTERVIEWER" backend/app` → empty.
- [ ] **Step 5: Commit** `refactor(interview): adaptive engine is the only engine`

---

### Task 6: Track card shows no question count

**Files:**
- Modify: `frontend/src/features/dashboard/TrackCard.tsx:91` (remove the `{DEFAULT_MAX_QUESTIONS} Questions` span; drop the constant import if unused)
- Test: `frontend/e2e/` dashboard spec that asserted "15 Questions" (update to assert absence)

- [ ] **Step 1:** Update the e2e assertion to `await expect(card.getByText(/Questions|concepts/)).toHaveCount(0)`.
- [ ] **Step 2: Run** → fail. **Step 3:** Remove the span. **Step 4: Run** `npm run build && npx playwright test` → pass.
- [ ] **Step 5: Commit** `feat(dashboard): hide question count on track cards`

---

### Task 7: Live verification

- [ ] On the docker stack: complete 3 Strict interviews on one track (short duration); the 4th start dialog pre-selects Guided; a weak answer gets a hint and a retry prompt; after 2 coach turns the interviewer moves on; the opening question differs between two new sessions; worker logs show `move=coach` traces. Commit any fixes as separate `fix:` commits.
