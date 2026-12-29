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

## Sequential verification

Work proceeded one phase at a time on `development/project-modernization`. The application retains the existing agent roles, authentication and SQL schema. No migration or provider change was required.

- B1 binds confirmation to the reviewed vault contents. The client sends the current revision when confirming and sends `X-Resume-Consent: process` after confirming PDF storage and processing or reprocessing. The owner download contains profile fields, vault items, tracks, sessions and transcript text. Uploaded files, reports, credentials, coaching chats and internal evaluation data are outside its scope.
- B2 serializes edits on the owned track, rejects stale submissions, and stores the brief version in the session plan through opening agenda creation. Legacy sessions use version one. Edits cover summary and practice focus. Question bank and graph regeneration are outside this edit.
- B3 separates prompts seen from scored answers. Independent retest evidence requires successful answers in different completed sessions, matching concepts and a new question. The duplicate check is heuristic. Assistance, skipped questions and unfinished sessions cannot provide positive evidence. The original two regression failures led to preserving question text and assistance through the candidate summary and correcting the cross-session fixtures.
- B4 includes keyboard editing, profile contrast, per-account caches and mobile downloads. One independent static reviewer examined the changes since 24b126d, flagged three issues and rechecked their fixes in e95e748 and b4d7b64. The browser cancels pending exports, rechecks identity and listens for account changes. Profile edits and exports include an expected account ID. The backend checks the header when present. Retest comparisons include prompts seen under other areas within the history being evaluated.

### Local evidence

| Check | Outcome |
|---|---|
| Fresh Docker stack, non-live backend | 1,326 passed in 460.76 seconds, four live or Qdrant deselections, 406 warnings |
| Production client build | Passed with bundle size warnings |
| Unit tests | 64 passed across 16 files |
| Chromium preview with synthetic responses | 182 passed with one worker in 2.7 minutes. Nine focused checks passed again after correcting sample report data |
| API generation, documentation and Git whitespace | Passed |

[Profile](docs/verification/sequential/profile.png) · [Brief editor](docs/verification/sequential/brief.png) · [Report](docs/verification/sequential/report.png)

Use the [README](README.md) for setup and [verification workflow](.github/workflows/verify.yml) for command order. Run the backend checks from backend with `uv run --locked python scripts/verify.py` and Docker running. The test runner owns its temporary services.

### Open release decisions

Hosted CI, a full independent release audit, real-provider quality and cost measurements, live candidate journey, load and recovery rehearsal, and staging remain open. No paid inference, real candidate data, public deployment, push, PR or merge occurred. Provider-specific retention, fallback and billing consent and full self-service erasure still require work. The practice download is a scoped export. The owner must confirm publication of the earlier local commits and preserved lock change before pushing this branch.

## Post-merge release checks for PR 57

[PR 57](https://github.com/pranavganesh1/InterviewCopilot/pull/57) merged as 6168bf2. [GitHub verification](https://github.com/pranavganesh1/InterviewCopilot/actions/runs/50619305449) succeeded for 52d5cc0. Both trees match. The remote kushal-fix tip 6ef890b was already included through PR 56. Keep the duration policy and lesson implementations. The Vite error log is a generated local file and is now ignored.

- 99 checks passed for length policy, Concept Studio, resilience, replay and completion dispatch. The client production build passed with large bundle warnings. All 64 unit checks and three focused browser tests passed. Scene checks cover the default choices at three points of every step in all 100 lessons.
- From backend, run `uv run python scripts/verify.py tests/feedback_load.py -s -x` for synthetic feedback bursts. Ten users took 0.817 s at p50 and 0.845 s at p95. Then 25 users took 1.698 s at p50 and 1.745 s at p95. Each report matched its account and track, each track received one credit, and another account could not read the report. These are direct worker timings with a simulated 50 ms grader. They exclude HTTP, queue delivery, simultaneous interview starts and real model costs.
- From backend, run `uv run python scripts/verify.py --rehearse-restore`. A custom PostgreSQL archive restored into a fresh disposable database with matching migration version, public column names and types, and synthetic marker. Temporary services were removed. This covers SQL only.
- Open gates include full-stack load, coordinated restore across stores, staging rollback, live provider and privacy approvals, and the remaining release audit. No deployment was performed.
