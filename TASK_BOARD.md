# InterviewCopilot modernization board

The controller integrates on `development/project-modernization`. Each row has one owner. Shared contract changes and release decisions stay with the controller. Test results are recorded in [PROGRESS.md](PROGRESS.md).

| Task | Agent | Dependencies | Status | Tests | Commit |
|---|---|---|---|---|---|
| A0 Baseline and preservation | Controller | None | Integrated | Git diff and lock hash | 4faff11, 47cf7b6 |
| A1 Reproducible frontend toolchain | Controller | A0 | Integrated | npm ci, build, 64 unit tests | a4830e5 |
| A2 Answer persistence, retry and completion | Turns | A0, turn index contract | Integrated | Atomic, SSE, expiry and leak checks | fba8e64, cb81fc4 |
| A3 SQL-grounded assessment | Evidence | A0 | Integrated | SQL evidence and assisted labels | b2c019b |
| A4 Feedback delivery and progression | Controller | A3 report contract | Integrated | 11 progression and 43 feedback checks | b2c019b |
| A5 Tracks, studio and report | Web | A1, A2, A3 | Integrated | 177 browser checks | ba864e9 |
| A6 Erasure recovery | Turns | A2 review | Integrated | 12 privacy and boundary checks | ffc2980 |
| A7 Model metering | Evidence | A3 review | Integrated | 19 pricing and budget checks | cf0f4d5 |
| A8 CI and development setup | Controller | A1 | Integrated | Fresh services and schemas | 697af4e |
| V1 Independent review and integrated regression | Cross-review | A1–A8 | In Progress | Full non-live tests and browser suite | — |
| B1 Profile confirmation, export and consent | Backend and web | A6, A7 | In Progress | Synthetic correction and erasure | — |
| B2 Editable track revisions and pinned sessions | Backend | B1 | Pending | Two role variants, historic report | — |
| B3 Interview recovery, calibrated evidence and retest | Backend and web | A2–A4, B2 | Pending | Different transfer item, assisted control | — |
| B4 Candidate journey and design review | Web | A5, B3 | Pending | Keyboard, responsive, cross-account | — |
| V2 Final independent audit and staging | Reviewers | V1, B4, external approvals | Blocked | Consented real provider, cost, load, recovery | — |
| Publish previous local work and milestones | Controller | Owner confirmation of prior work | Blocked | Remote ancestry and secret checks | — |

Voice and code execution remain separate, disabled extensions. No production rollout or merge is scheduled.
