# Adaptive Interviewer Programme — Plan Index and Execution Rules

**Spec:** `docs/superpowers/specs/2026-11-30-adaptive-interviewer-design.md` (read it fully before Plan 0)
**HLD (current system):** `docs/HLD DOC.md`

Execute the plans **strictly in this order**. Each plan leaves the system working and green.

| # | Plan file | Delivers |
|---|---|---|
| 0 | `2026-11-30-p0-platform-foundations.md` | Qdrant, cache/retrieval/analytics/flags modules, mock LLM, health, worker roles, migrate service, k8s, mobile-ready API |
| 1 | `2026-11-30-p1-defects-resilience.md` | RC-S1/M1/P1/P2 fixes, `resilience/` retry ladder, healer, incidents + admin warnings |
| 2 | `2026-11-30-p2-providers-prompts.md` | OpenRouter + local providers, capability flags, prompt profiles, versioning, cost budgets, injection hardening |
| 3 | `2026-11-30-p3-deep-onboarding.md` | Resume deep-dive phase, enriched vault, dashboard prompt |
| 4 | `2026-11-30-p4-explorative-interviewer.md` | Concept graph, agenda, confidence, hire signal, turn engine, mastery, admin + guided views, coding consolidation, backfill |
| 5 | `2026-11-30-p5-extras-hardening.md` | Streaming, eval harness, answer patterns, spaced revision, deletion cascade, OTel, docs, E2E |

## Non-negotiable execution rules (apply to every task in every plan)

1. **Never stop to ask.** If something is ambiguous, pick the option most consistent with the spec,
   write the decision as a one-line entry in `docs/superpowers/DECISIONS.md` (create if missing:
   `- [plan/task] decision — reason`), and continue.
2. **TDD loop per task:** write the failing test → run it, see it fail → implement → run it, see it
   pass → run the **full backend suite** → commit. Never commit with a red suite.
3. **Commands** (run from repo root unless stated):
   - Infra for tests: `docker compose -f infra/docker-compose.yml up -d postgres mongo nats qdrant`
     (`qdrant` exists only after Plan 0 Task 1).
   - Backend tests: `cd backend && uv run pytest -q` (single test: `uv run pytest tests/<path>::<name> -v`).
   - Lint/format: `cd backend && uv run ruff check app tests && uv run ruff format app tests`.
   - Migrations: `cd backend && uv run alembic revision -m "<msg>"` then `uv run alembic upgrade head`.
     Also run the upgrade against the test DB:
     `DATABASE_URL=postgresql+asyncpg://interview:interview@localhost:5433/interviewcopilot_test uv run alembic upgrade head`.
   - Frontend: `cd frontend && npm run build && npm run lint`; E2E `npx playwright test`.
4. **When a test fails 3 times in a row with the same error:** stop changing code blindly. Read the
   full traceback, read the code under test, write down the hypothesis in a comment in DECISIONS.md,
   fix the root cause. Never delete or `skip` an existing test to get green. Never weaken an
   assertion unless the spec explicitly changed that behaviour (and log it in DECISIONS.md).
5. **Never call a real LLM in tests.** Use the `mock` provider (Plan 0 Task 4) or monkeypatch
   `structured_completion` / `chat_completion` as existing tests do.
6. **Module rules (spec §10):** every new package under `backend/app/` has `__init__.py` exporting
   its public API, private files prefixed `_`, `contracts.py` for Pydantic types, `README.md`
   (Owns / Inputs / Outputs / "If X breaks look at Y"), and tests in `backend/tests/<module>/`
   (with an empty `__init__.py`). Other modules import only from the package root.
   Pure-logic modules (`confidence`, `hire_signal`, `concept_graph` core, `answer_patterns`
   detectors, `revision` scheduler) must not import `sqlalchemy`, `motor`, `httpx` or `app.gateway`.
   Plan 0 Task 2 adds a test that enforces this.
7. **Logging:** use `structlog` (`app.core.logging`) and always bind `module="<package>"`.
8. **Commits:** Conventional commits (`feat(scope):`, `fix(scope):`, `test(scope):`, `chore(scope):`),
   one per task minimum. **Work and commit directly on `main`** (every task ends in a commit, done by
   you, the agent). Run every plan end to end without pausing. **Never `git push`.** When all six
   plans are done, print the final report (see rule 12) and tell the user: "All work is committed
   on `main`. Please review and push to GitHub with `git push origin main`."
9. **Don't break existing behaviour.** Existing endpoints, response fields and the current
   backend/Playwright suites (see `make counts` for live totals) must keep passing. New behaviour
   goes behind feature flags (Plan 0 Task 3), default **on in local/dev**, overridable by env.
10. **Size discipline:** no new file over ~400 lines; split by responsibility.
11. **At the end of each plan:** run full backend suite, `npm run build`, `npm run lint`,
    `npx playwright test` (frontend needs `npm run dev` or the compose stack — follow
    `frontend/playwright.config.*`), update the module READMEs, append a "Plan N done" summary to
    `docs/superpowers/PROGRESS.md` (create if missing) listing tasks, commits and any DECISIONS entries.
12. **Final report (after Plan 5):** list plans completed, commit count (`git log --oneline main
    ^<start-sha> | wc -l`, record `<start-sha>` = `git rev-parse HEAD` before Plan 0 in PROGRESS.md),
    test counts (backend + Playwright), every DECISIONS.md entry, any open incidents/known gaps, and
    the push instruction above.
