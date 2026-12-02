# Agent workflow for InterviewCopilot

How AI agents build features in this repo. Set by the repo owner on 2026-12-02.

## Build pipeline: builder + tester

Implementation plans in `docs/superpowers/plans/` are built by **at most two subagents**, both on
**Sonnet at high effort**, coordinated by the main (controller) session:

1. **Agent 1 — Builder.** Builds the plans task by task, part by part, in plan order. Commits each
   finished task on `main` (one commit or a few focused commits per task) and hands it to the tester.
2. **Agent 2 — Tester.** Verifies each finished task: runs the task's tests and the full suites,
   reviews the diff against the spec and plan, and checks the live app where the task needs it.
3. **Issues go through the controller.** The tester reports problems to the controller. The controller
   sends the builder a fix request. Every fix is a **root-cause fix**, never a temporary workaround.
   The fixed task goes back to the tester. Same loop until clean.
4. **No idle agent.** The work is pipelined: while the tester checks task N, the builder is already
   building task N+1. The builder handles fix requests for earlier tasks as they arrive.
5. **Use the machine's full power** for building and testing: parallel test runs, the full docker
   stack, Playwright, live checks.

## Isolation rules so the two agents never collide

- The tester checks each task in its own git worktree at that task's commit (never in the builder's
  working tree, never editing files).
- Separate test databases: the tester sets `IC_TEST_DB` and
  `IC_TEST_MONGO_DB` both to `interviewcopilot_tester_test` (settings tests require the same name, ending in `_test`).
- Separate Playwright preview port for the tester when the builder may be running e2e.

## Git

- Work directly on `main`. Commit per task. **Never push**: the owner tests the app and pushes.
- Stage only the files you changed (`git add <paths>`), never `git add -A`.

## Engineering rules

- Fix bugs at the root cause. No workarounds, no symptom patches.
- Follow the module rules: public APIs only, module READMEs, the module-boundary test.
- Provider keys never come from `.env` (see the 2026-12-02 providers spec).
- The dev API hot-reloads code from the main working tree. When a builder adds or changes a
  migration, it applies it to the dev database in the same step as the model change, from the host
  (the `migrate` container uses baked-in code):
  `cd backend && set -a && . ../.env && set +a && DATABASE_URL="postgresql+asyncpg://$POSTGRES_USER:$POSTGRES_PASSWORD@localhost:5433/$POSTGRES_DB" uv run alembic upgrade head`.
  Otherwise live requests fail with "column ... does not exist".
- **All business logic lives in the backend.** The API returns decided values (e.g. `guided_available`,
  access/eligibility flags); the frontend only renders them and sends input. Never re-derive rules in the UI.
