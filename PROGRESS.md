# InterviewCopilot progress

See [master plan](PROJECT_MASTER_PLAN.md), [task board](TASK_BOARD.md) and the [historical decision log](docs/superpowers/DECISIONS.md).

## 2026-12-20 · Core implementation

The owner approved the student and early-career text workflow. Changes are local to `development/project-modernization`. Preserve main and the previously unpublished Google, Monaco and onboarding commits. The original unstaged lock update was reviewed and preserved as `47cf7b6` before changing dependency versions. Remote publication of earlier local work awaits confirmation.

The first wave uses separate file owners and fresh PostgreSQL/Mongo databases for turn, evidence and controller tests. Data is synthetic. The agents cross-review each other's critical changes. The API contract includes an optional expected turn index so identical answers to consecutive questions can be distinguished from network retries.

Baseline results and reproduction details remain in the master plan. Before the report delivery fix, six of seven new progression regression cases failed. Failures included duplicate delivery, concurrent distinct sessions, empty submissions and an interruption between report and projection.

No paid inference, private candidate data, public deployment or destructive migration is part of these tests. Mock results are engineering checks only.

## Sequential verification

After the owner requested one task at a time, the controller continued without parallel agents. The branch now includes A1–A7. The unique ready report is the credit for a completed Strict session with a nonblank submission. Recomputing the projection preserves prior unlocks. A pending report carries an expiring claim during inference. Historical rows are checked against saved turns when reading an individual report.

- Clean npm install, production build and 64 unit tests passed. Vite still warns about large chunks, especially the lazy coding editor.
- Chromium ran all 177 Playwright checks with one worker. All passed against the preview, which uses simulated API responses.
- Fresh PostgreSQL, MongoDB, NATS and SeaweedFS services supported the sequential integration run. The first full backend pass exposed a stale grade fixture. Commit cb81fc4 preserves the 75-point assertion and adds contradictory evidence. The repeat run passed 1,321 tests in 518.77 seconds, with 398 warnings and four deselections under `-m "not live and not qdrant"`.
- Scope remaining includes CI, durable recovery beyond feedback, complete self-service privacy flows, editable track revisions, transfer assessment, independent release review and real-provider validation. No remote push, public deployment or merge has occurred.

## CI and development reliability

- 697af4e adds sequential CI and a portable test runner. The focused pass ran 23 checks. The full disposable-stack run passed 1,321 tests in 416.24 seconds with four live or Qdrant exclusions and 398 warnings. Compose removed the temporary services.
- Local workflow syntax, documentation checks and lint passed. Hosted CI and independent review remain outstanding.
