# Career Readiness | Phases 8 and 9

Implementation on local main, based on 6168bf2. The checkout contained the legacy evidence index, candidate snapshot, resume readiness, project defence and preparation tools. I found no separate persistent manual role editor on this branch. The new editor starts from onboarding and saves a readiness-specific override. It leaves the onboarding conversation and earlier evidence intact.

## Phase 8 — Evidence and alignment

### Why weighted evidence

[ETS on assessment as evidential reasoning](https://www.ets.org/Media/Research/pdf/gorin_assessment_evidential_reasoning.pdf) describes connecting a claim to observable performance and tasks. The product already grades each answer on four ordered levels. A weighted mean over those grades is inspectable and can retain legacy labels. It assumes the point spacing below is useful for feedback. The spacing, discounts and cutoffs are product policy and have not been calibrated against an external criterion.

| Alternative | Fit to these data |
| --- | --- |
| Beta-binomial Bayesian updating | Would need a definition of success, a prior and an independence assumption. Binary outcomes discard partial credit. Follow-ups and repeated tasks are correlated. |
| Item response theory | Requires item parameters and enough comparable responses. Adaptive, often unique questions have no calibrated item bank. See the [IRT and Rasch overview](https://pmc.ncbi.nlm.nih.gov/articles/PMC5875705/). |
| Bayesian knowledge tracing | Models learning with initial knowledge, transition, slip and guess parameters. We lack a fitted sequence of equivalent practice opportunities. See [Corbett and Anderson](https://doi.org/10.1007/BF01099821). |

### Calculation

For each owner, domain and normalized competency, take completed, answered, scored questions in order. Ignore known evaluator failures and repeat turn IDs or normalized question text. Case, whitespace and trailing sentence punctuation are ignored. A small alias list joins JS with JavaScript and Postgres with PostgreSQL while preserving C, C# and C++. An unanswered prompt, a claim or an inferred gap is never a scored answer.

- Grade points q are 0, 50, 75 and 100 for none, partial, good and excellent. A scored miss differs from missing evidence.
- Recency r = 2^(-age in whole days / 180), or 0.25 with no timestamp. The answer time takes precedence over the question time.
- Independence a = 1 for recorded independent work, 0.4 for assistance, 0.6 for unknown. Historical false defaults without move or assistance tracking stay unknown.
- Metadata quality d = 1 for known difficulty and 0.8 otherwise. w = r × a × d. Total weight W = Σw. Answer strength = Σ(w × q) / W. No answers gives a null strength. Display rounding follows classification.
- Only independent evidence within 180 days counts toward the three-answer, two-session minimum. W must also reach 1.8. With answers below that gate, confidence is low and the state is insufficient evidence.
- Above the gate, an average below 55 plus two recent independent misses or partial answers means needs improvement. At least 75 plus three recent independent good or excellent answers, including two intermediate or advanced, means demonstrated strength. Remaining sufficient cases are developing.
- Confidence is moderate above the gate and high only at W ≥ 4 with no mixture of recent independent successes and misses and at least three challenging successes or three misses. Confidence describes evidence support, including support for a weakness. It is an ordinal heuristic.
- Coverage = 100 × sufficiently assessed requirements / distinct requirements, rounded to the nearest integer. No requirements gives null. Weaknesses with adequate evidence count. Task completion and hiring likelihood do not enter the formula.

### Worked examples

| Observations | Result |
| --- | --- |
| One independent advanced excellent today | 100/100 answer strength, W = 1, low confidence, insufficient evidence |
| Three independent foundational excellent answers today in two sessions | 100/100, W = 3, developing. No intermediate or advanced successes |
| Three advanced excellent answers plus one advanced miss, all independent today across two sessions | (100 + 100 + 100 + 0) / 4 = 75. Strength remains demonstrated, confidence moderate because results conflict |
| Independent good today, assisted excellent today, independent partial 180 days ago with unknown difficulty | (75 + 40 + 20) / (1 + 0.4 + 0.4) = 75. Only two independent answers, so insufficient evidence |
| Three of six role requirements have sufficient evidence, including one weakness | 50% coverage regardless of the strength average |

### Data flow

1. Authenticated GET /api/v1/me/career-intelligence loads the shared candidate snapshot, owned reports, session turns, active briefs and cached claim seeds. The legacy response remains available. The additive assessment object contains per-domain evidence, role coverage, state counts, history and ordered actions.
2. POST /api/v1/me/career-intelligence/suggest takes a role and optional description. It returns reviewable keyword matches or a backend, frontend, data analyst or software engineer template. PUT /api/v1/me/career-intelligence/target stores only the reviewed role and deduplicated requirements under career_target in the signed-in user's existing onboarding_conversations document. The raw description is transient. Saved targets override onboarding. Editing the role and requirement list together replaces the active alignment.
3. The dashboard renders server decisions. React Query is scoped to the account and invalidates career intelligence after a save. Prepare and Tracks link to the skill picker. The existing modal checks open sessions and sends an optional assessment object with domain and name to POST /api/v1/tracks/{track_id}/sessions.
4. The server checks track ownership, available model, strict mode and session conflicts. It selects a different opening scenario and the latest known difficulty, moving up from foundational after two independent successes. It stores the focus, rubric and prior turn ID in question_plan and question_meta. The ordinary adaptive session continues after the opening. For ordinary model questions, the generation target is recorded only for unchanged prompts. It is intended difficulty, not a calibrated measure.
5. The existing interviewer evaluates the submitted answer with task criteria and the existing quote requirement. The normal completion and feedback worker paths remain in use. Completed focused answers are compared to the linked prior response. A stronger result requires equal known difficulty, independent answers and increases in both grade and weighted average. Earlier states are reconstructed using the evidence available at each comparison date.

## Phase 9 — Assessment and development

Ten practical tasks cover programming, SQL writing, API and system design, debugging, deployment, architecture, technical choices, personal contribution and internship responsibilities. Code is reviewed statically. The existing runner is disabled. Project and internship documentation records missing scope, role and outcome separately. It cannot establish ability.

Seven workplace tasks cover communication, teamwork, leadership, professionalism, critical thinking, adaptability and workplace problem-solving. Each task identifies observable actions. No relevant evidence earns none, incomplete action or reasoning earns partial, supported specific actions with rationale earn good, and verification plus trade-offs support excellent. Only explicitly targeted workplace questions contribute to these dimensions. The structure draws on [OPM structured interview guidance](https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews).

The plan prioritizes assessed role weaknesses, other role needs and project clarification, then other evidence gaps. It checks for matching profile skill labels, reuses project-defence findings and links to Targeted Practice, Profile Validation and the roadmap. A profile mismatch is a prompt to review a claim. The user can inspect exact questions, grading feedback, assistance, dates, IDs and comparisons.

## Files and storage

| Area | Changes |
| --- | --- |
| New backend file | backend/app/services/competency.py separates the deterministic scoring, prompt catalog and alignment rules from legacy reporting. |
| Existing backend | backend/app/services/career_intelligence.py and interview_service.py, api/v1/feedback.py and interviews.py, interview/turn_engine/_engine.py and _session.py |
| New frontend file | frontend/src/components/ReadinessDashboard.tsx contains the role editor, evidence browser and plan. The legacy panel remains the fallback for older responses. |
| Existing frontend under frontend/src | pages/ReadinessPage.tsx, pages/TracksPage.tsx, components/StartInterviewModal.tsx, components/ui/ProgressRing.tsx, features/dashboard/PrepareWorkspace.tsx, features/dashboard/useDashboardQueries.ts, features/start-interview/useStartInterviewController.ts, lib/api/types/career.ts and interview.ts |
| Contracts and tests | docs/api/openapi.json and frontend/src/lib/api.gen.ts regenerated. Expanded backend/tests/test_career_intelligence.py and frontend/e2e/readiness.spec.ts. |
| Review artifacts | This report and nine PNGs in docs/readiness document the model and actual browser rendering. |

No new agent, dependency in package manifests, database, service, table, column or migration. Additional fields use existing document and JSON storage. Older consumers ignore them. No commit, push, container recreation or database maintenance was performed.

## Screenshots

Chrome, local Vite build with intercepted API responses and in-memory example turns scored by the backend. These are review fixtures and do not represent a real candidate.

[1920](1920.png) · [1440](1440.png) · [1280](1280.png) · [1024](1024.png) · [768](768.png) · [430](430.png) · [390](390.png) · [360](360.png) · [Expanded evidence](evidence.png)

## Verification and performance

- Backend — 78 passed, 19 deselected across career intelligence, snapshot, preparation review, turn engine, module boundaries, weakness and readiness suites. The selection excluded persistent database fixtures and some entire files that mix persistent and isolated tests. The focused test uses an in-memory SQLAlchemy session object, mocked database calls and a stubbed model. It exercises opening, turn metadata and rubric delivery through the real interviewer code. Ownership tests check SQL predicates and Mongo filters, without inserting candidates.
- Frontend — 64 Vitest tests passed. TypeScript project build and Vite production build succeeded after restoring missing local dependencies with npm install --no-save. The production readiness chunk was about 9.5 kB gzip. Vite flagged large bundles including Monaco. No manifest or lockfile change.
- Browser — 42 Playwright tests passed on the production preview in installed Chrome. Suites covered readiness, dashboard, Prepare, Progress, open sessions, startup choices, viewport, smoke, weaknesses and explorative interviews. Browser fixtures intercept APIs. The new test exercises role editing, keyboard access, navigation, evidence inspection, session request and error recovery. All eight widths passed the document-width check. Additional screenshot checks found no overflow in visible sections, headings, paragraphs, buttons or summaries.
- Changed-file Ruff and Oxlint checks passed. Repo-wide Ruff reported pre-existing errors in agents/interviewer.py, interview/length_policy.py and Concept Studio simulations. Repo-wide frontend lint reported an existing set-state-in-effect error in Concept Studio engine/clock.ts and unused variables. These unrelated files were left untouched.
- One batch query for the latest briefs replaces up to six individual lookups. Target lookup adds one projected Mongo read. The model reuses the owned history already loaded for legacy scoring, with no additional model call on dashboard read. The independent resume audit retains its existing cache and refresh behavior. A 100-iteration in-memory run over 12 answers averaged approximately 1.3 ms per dashboard composition on this machine. Database, network, snapshot generation and rendering were excluded.
- Live API readiness returned ready and the live OpenAPI schema contained both new role routes. No signed-in live write, live provider call, production deployment, database reset or migration was performed.

## Limits and verification steps

Difficulty on generated prompts is a target. The model does not measure actual item difficulty. Equivalent names outside the alias list require review, and paraphrases can evade text deduplication. The task catalog offers 12 prompt variants per level, then declines an exact repeat. A reassessment targets the opening question of an existing strict interview. Follow-ups about the focused node do not independently raise its assessment count. Explicit practical and professional evidence is separated in the new view. Legacy aggregates retain their previous behavior.

Long histories still require a full turn read. Historical comparisons recompute prefixes for focused attempts and can become expensive at high volume. No cross-user cache is introduced. A reviewed target stays active until edited. Matching against profile skill labels is literal after normalization. It does not verify resume truth, parse arbitrary job language or predict hiring. Real model grading reliability and cross-browser rendering beyond Chrome remain unverified.

1. Use http://localhost:5173/readiness for the running development client. Sign in, inspect the proposed role, paste a description, review the draft, save and reload. Change requirements and verify earlier questions remain under the original skills.
2. Choose an active track with a ready brief and configured model. Open a competency, start a focused strict interview and complete it. Reopen readiness. Inspect the session, question, assistance flag, grade and date. Repeat the skill and compare the new prompt and history. Check that completing a Prepare task alone does not change the grade.
3. To update the Docker frontend on port 8080 after approval, run these from the repository root in PowerShell. The backend already hot-reloads the main tree.

```powershell
docker compose --env-file .env -f infra/docker-compose.yml build frontend
docker compose --env-file .env -f infra/docker-compose.yml up -d --no-deps --force-recreate frontend
```

Then open http://localhost:8080/readiness and check http://localhost:8000/readyz. The Docker frontend was left at its earlier build.
