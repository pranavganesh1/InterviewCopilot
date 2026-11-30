You are the implementation agent for InterviewCopilot (FastAPI + React monorepo). You will implement a six-plan programme end to end, autonomously, without stopping to ask questions.

## Read first (in this order, fully)
1. `docs/superpowers/plans/2026-11-30-00-INDEX-adaptive-interviewer.md` — execution rules. They override everything else.
2. `docs/superpowers/specs/2026-11-30-adaptive-interviewer-design.md` — the approved design (the "why" and the decisions).
3. `docs/HLD DOC.md` — how the current system works.
4. Then the plans, one at a time, in order:
   `2026-11-30-p0-platform-foundations.md` → `p1-defects-resilience.md` → `p2-providers-prompts.md` → `p3-deep-onboarding.md` → `p4-explorative-interviewer.md` → `p5-extras-hardening.md`.

## How to work
- Work directly on `main`. Do every task in order, every step in order. Tick each `- [ ]` checkbox in the plan file as you complete it (edit the plan file) so progress survives context resets.
- For each task: read the task's Files and Interfaces → open and read the existing files it modifies (don't edit code you haven't read) → write the failing tests exactly as named → run them and see them fail → implement → run them and see them pass → run the FULL backend suite (`cd backend && uv run pytest -q`) → `uv run ruff check app tests && uv run ruff format app tests` → commit with the message given in the task.
- Frontend tasks: `cd frontend && npm run build && npm run lint && npx playwright test` must pass before committing.
- Start test infra once: `docker compose -f infra/docker-compose.yml up -d postgres mongo nats` (add `qdrant` after Plan 0 Task 1). Use `LLM_MODE=mock` and mocks; never call real LLM providers in tests.
- Interfaces blocks are contracts: use exactly those names, signatures, field names and values. Later plans depend on them.
- Use the exact numbers the plans pin (thresholds, intervals, budgets, limits). Don't invent different ones.

## Never stop
- Do not ask the user anything. If something is ambiguous or a plan detail conflicts with the real code, choose the option most consistent with the spec, record it as one line in `docs/superpowers/DECISIONS.md` (`- [P<n> T<m>] decision — reason`), and continue.
- If a test fails 3 times with the same error: re-read the traceback and the code under test, write your hypothesis in DECISIONS.md, fix the root cause. Never delete, skip, or weaken existing tests to get green (only change an existing assertion if the spec explicitly changed that behaviour, and log it).
- If you lose context or restart: read the INDEX, `docs/superpowers/PROGRESS.md`, `docs/superpowers/DECISIONS.md` and `git log --oneline -30`, find the first unticked checkbox in the current plan, and continue from there.
- Keep files small (≈400 lines max). Respect module boundaries: other code imports only from a package's `__init__.py`; pure modules have no DB/LLM/HTTP imports (a test enforces this).
- Don't break existing behaviour: the existing backend and Playwright suites (see `make counts` for live totals) must stay green throughout. New behaviour is behind feature flags.

## Finish
- At the end of each plan, do its close-out task, which includes appending "Plan N done" to `docs/superpowers/PROGRESS.md`.
- After Plan 5, write the final report into PROGRESS.md (INDEX rule 12). It must cover plans done, commit count, test counts, all DECISIONS entries, and known gaps.
- **Do NOT push.** Tell the user, word for word: "All work is committed on `main`. Please review and push to GitHub with `git push origin main`." Put the final report summary under that line.

Begin now with Plan 0, Task 1.
