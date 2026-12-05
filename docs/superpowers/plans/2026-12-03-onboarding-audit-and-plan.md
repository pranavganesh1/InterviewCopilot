# InterviewCopilot onboarding audit and implementation plan

Audited on 3 December 2026 against local Docker Compose at commit `ea66e38`. This is a plan for the next implementation pass. The audit used temporary synthetic candidates, including a commerce student targeting a finance internship.

## Product judgment

The product is for students who need realistic practice, evidence of what they can explain, and a useful next attempt. Its distinctive asset is continuity. A candidate tells the coach what they personally did, corrects the record, and later recognizes that experience in an interview question. A report should then use their actual answer to recommend the next exercise. That is the loop described in `docs/design/InterviewCopilot_Product_Overview_and_User_Journey.md`.

Onboarding earns its place when it turns a candidate’s goal and one piece of evidence into a relevant first question. Today a new student can spend the session figuring out how to configure AI, why a profile is at 0%, or how to recover a conversation. The strongest working moment in my test came from a small amount of information. With no résumé and no vault items, a saved placement goal produced a **Finance intern** interview offer, and completion persisted across requests. Make that path obvious.

## What the tests established

| Check | Observation | Scope |
| --- | --- | --- |
| Running stack | Readiness returned OK for PostgreSQL, MongoDB, NATS, LiteLLM, S3, and Qdrant. | Service connectivity. Individual candidate model access has its own outcome. |
| Frontend | Production build passed. All 41 unit tests and 166 Playwright tests passed. Lint exited successfully with one unused catch variable warning. | Browser tests cover narrow layouts, uploads, retries, finishing, interviews, and reports. Onboarding specs intercept API requests. |
| Backend test entry point | The standard suite stopped during collection. The provider adapter test imports `KEY_PREFIXES` and other names outside the current public module. | The live profile router uses the newer provider catalog/store API. A collection error alone does not establish a provider outage. |
| Backend suite, continuing past collection errors | 1,251 passed, 14 failed, one skipped, one collection error. All 78 cases in onboarding-named test modules passed. The skipped test requires an opt-in live evaluation. | Ran the repository harness with dedicated PostgreSQL and MongoDB test databases. The failure groups below account for all 14 failures. |
| Fresh candidate, mobile Chromium | At 375px the live page fit the viewport. The initial actions included upload, chat, Change topic and Skip this question. The candidate had no goal picker on the initial chat screen. | Real UI and API via the local web proxy. A synthetic test session supplied identity. |
| Chat without a model | A finance-project message received `409 llm_not_configured`. The app showed a working error surface and an add-key link. The network trace showed one stream POST and one ordinary POST for that single click, both returning 409. | This candidate had no usable model. Other accounts may have different access. |
| Goal and handoff | Finish before choosing a goal returned 409. Saving a placement goal plus “Finance intern” also returned 409, but finish immediately returned 200 with that role. Reloaded state and the identity endpoint both confirmed completion. | Real API with no résumé and no usable model. The interview offer was verified through its response. |
| Résumé | A text file received the expected 415. A valid one-page synthetic PDF produced a 409 for model setup after the file had already been stored. | PDF intake and the missing-model path. The synthetic PDF and temporary accounts were cleaned up. |
| Recovery | After a failed turn, refreshing the live page retained the student’s message but lost the retry control. In a controlled browser fixture, the same unanswered history showed zero retry buttons with a conversation ID and one with that field omitted. | Reproduced live and isolated in the browser. The existing recovery fixture omits the ID returned by the service. |
| Optional deep dive | In a fresh general run, an ordinary chat POST with “ok” produced a generic prep question. Status still showed 0/2. The start endpoint used by Continue then returned a different run ID. | Real service calls plus the dashboard button’s handler. This case used a general run with no vault items. |

Google consent, paid or user-key model quality, successful AI résumé extraction on the live deployment, and a live graded interview through to a report remain unverified. Browser mocks and unit-level extraction tests cover parts of those paths. No external keys or personal résumés were used.

## Work in delivery order

### 0. Fix logout before a wider rollout

**Release blocker · Independently testable.** Two backend tests fail on the normal logout path. In `backend/app/api/deps.py`, a second definition of `get_optional_user` shadows the first and calls the request resolver with a missing argument. Logout raises before the handler can clear its cookies and revoke the session.

- [ ] Consolidate the duplicate definitions around the current resolver signature. Preserve optional authentication and the existing session revocation behavior.
- [ ] Run `tests/auth/test_token_lifecycle.py` and `tests/test_csrf.py` on the dedicated database. Add a browser-to-API sign-out check using a disposable account. The user must land on sign-in and still be signed out after reload.

### 1. Give a fresh candidate a reliable first action

**Priority 1 · Goal saving and first-run UX.** The goal is already durable before the coach call. In `backend/app/services/onboarding_service.py`, `save_goals` persists preferences and explicitly rethrows the missing-model error. The frontend refreshes onboarding state on a successful mutation. A user can therefore see a failed save for a preference that is already usable. The live app also uses an error followed by another HTTP attempt to discover a permanent model configuration issue.

- [ ] Add an integration case for an empty vault and no usable model. Submit placement plus “Finance intern”, read the state, finish, then reload. Require a successful save, the exact selected role, a model-setup explanation, and the same role in the offer. Keep the existing rejection for finishing with no interests.
- [ ] Return saved preferences independently of the optional conversational follow-up. Reuse the deterministic follow-up in the existing service, expose coaching availability explicitly, and update `useOnboardingMutations.ts` from that result. Preserve the model requirement on actions that actually generate an interview.
- [ ] In `ChatMessages.tsx` and `ChatComposer.tsx`, make **Choose a practice goal** available from an empty profile. Offer résumé upload and sharing one example as optional alternatives. If a key is needed, offer the existing Profile link alongside the available manual path. Make the next action reachable from the mobile Chat pane.
- [ ] In `frontend/src/features/streaming/useSseTurn.ts`, retain structured application errors such as missing-model and daily-limit responses. Keep fallback for a genuinely unavailable streaming transport. Assert exactly one submission on a definitive configuration failure and a useful inline recovery action.
- [ ] Make the résumé result explicit when storage succeeds and extraction cannot run. Reuse the stored file for reprocessing after setup. Test one PDF upload, one setup failure, one retry, one logical résumé, and no duplicate vault items. Relevant paths are `backend/app/services/resume_service.py`, `backend/app/api/v1/vault.py` and `frontend/src/features/onboarding/ResumeUpload.tsx`.

**Acceptance:** A student with no résumé or model key can save a goal from the first screen, reload, and see the same goal. A model-dependent action explains what setup is required before suggesting a retry.

### 2. Preserve a candidate’s place in chat and deep dives

**Priority 1 · Conversation continuity.** `useOnboardingSync.ts` marks trailing user turns for recovery, then clears the recovery state when initializing the active conversation ID. The recovery flag is shared across conversations. In the deep dive, the UI sends Start for both Start and Continue, and the backend supersedes the previous active run. Both chat endpoints omit the explicit mode argument used by the service’s deep-dive dispatcher.

- [ ] Extend `frontend/e2e/onboardingChat.spec.ts` with a conversation ID and one unanswered user turn. Cover reload, switching away and back, and retry. Initialize the conversation before deriving recovery, scope that state to the conversation, and keep a stable turn identifier through retry. Expect one student message and one eventual assistant reply.
- [ ] Make both chat transports resolve the active conversation mode on the server. In `backend/app/services/onboarding_service.py` and `backend/app/onboarding/deep_dive/`, return and persist the next deep-dive question, apply verified extracted details to the candidate’s vault, and record progress consistently. The current facet-application helper has direct tests but no application call site found in this checkout.
- [ ] Change the active-run action in `DeepDivePrompt.tsx` to resume the existing run and conversation. Make repeated start requests safe while the same run is active. Test Start → answer → Finish later → Continue → reload using the same run ID, conversation ID, saved answer and next question.
- [ ] Share progress calculation between the turn response and status endpoint. In general mode the turn helper counts completed answers while the lifecycle status helper always reports zero. Use “Question 2 of 2” for general questions and a named project label for actual projects. Verify both JSON and stream paths and the status header after refresh.
- [ ] Add one acceptance case where a student says “I owned the reconciliation step.” After a deep dive, confirm the detail in the vault and in the interview context assembled for the target track. Repeat the turn with the same ID and confirm the detail appears once. Use the existing injectable model boundary for reproducibility.

**Acceptance:** Leaving and returning preserves the next question and all accepted evidence. A candidate can tell which turn needs attention and retry it without retyping.

### 3. Simplify the first session

**Priority 2 · Product change to validate with students.** The current progress calculation awards 25 points each for project, skill, education and résumé. A student with extensive manually entered evidence tops out at 75%. An empty profile says “Add a project to reach 100%”, even though that step alone gives 25%. The mobile page calls this “Onboarding progress” while the server allows onboarding to finish with a goal alone.

| Keep | Change or remove from the first screen | Reason |
| --- | --- | --- |
| Optional résumé, editable vault, conversational entry | Replace percentage bars and rings with the actual next step and a short list of saved facts. | Candidates need to know what they can practise and what the coach knows. A missing PDF says little about either. |
| Topic, role and company preparation paths | Ask what the student is preparing for first. Ask one relevant follow-up and preview the proposed practice. | A commerce intern and a CS project candidate should immediately see different next steps. |
| Skip and change-topic controls when applicable | Hide Skip until a question exists. Show Change topic only if it opens choices. In the empty-state browser fixture, clicking it changed no visible text. | A fresh student is currently invited to skip a question nobody asked. |
| Optional deep dive and conversation history | Move deep-dive invitations behind the initial goal or the first practice. Offer history when there is a prior conversation to revisit. | A first-time candidate can understand a follow-up once they have seen a relevant question. |
| Keyboard input, accessible status and failure recovery | Remove the dedicated emoji picker and timed idle nudges from the initial experience. Retain suggested replies that answer the current question. | These controls occupy limited mobile space. Their value for reaching a first question is unmeasured. |

- [ ] Update `frontend/src/features/onboarding/helpers.ts`, `ResumeUpload.tsx`, `MobilePaneSwitcher.tsx`, `ChatComposer.tsx`, and the vault sidebar header around the new next-step copy. Preserve the editable vault after completion.
- [ ] Test desktop, 375px mobile, keyboard-only navigation, and refresh with three candidates: a commerce student with no CV, an engineering student with a project PDF, and a returning candidate correcting their contribution. Require a visible next action in each state and a candidate-confirmed correction that survives reload.
- [ ] Validate the copy and feature removals in five observed first-use sessions before removing controls across the rest of the product. Record where students hesitate, whether they can explain what was saved, and whether the first question fits their goal.

### 4. Restore a trustworthy release check and measure the outcome

- [ ] Reconcile `backend/tests/providers/test_adapters.py` with the supported contract in `backend/app/providers/__init__.py` and the actual consumers in `backend/app/api/v1/providers.py`. Keep tests for credential scope and round-trip behavior. Run `pytest --collect-only -q` before the full backend suite.
- [ ] Triage the eight provider/gateway assertion failures in `tests/providers/test_gateway_model_alias_scope.py`, `tests/providers_gateway/test_config_assets.py`, and `tests/providers_gateway/test_gateway_injection.py`. They expect environment keys, earlier aliases or ownerless model calls. Compare each with the current per-account model policy. Replace obsolete fixtures and retain current tests proving correct model selection and credential isolation. A successful configured-account smoke is the acceptance check.
- [ ] Fix the three failures in `tests/websearch/test_concept_notes.py` that stop at the unknown `explorative_interviewer` test flag. Exercise the current interview engine and verify first lookup, cache reuse and disabled search. The observed failures occur before the search assertions.
- [ ] Recheck the production Compose missing-secret test with environment-file discovery isolated. In this workspace removing the variable from the test environment still let Compose render, although the overlay contains an explicit required-variable expression. Determine whether the local env file supplied the value before changing the production configuration.
- [ ] Repair clean local startup in `infra/docker-compose.yml`. Earlier in this session the migration job tried localhost for NATS and needed a runtime override. Wire the service address and dependency into the dev profile. Test on a separate Compose project and volumes, with an existing schema as a second case.
- [ ] Add one browser-to-real-API journey to complement the mocked browser suite. Use dedicated test databases, a fresh synthetic identity and deterministic model replies. Exercise résumé-free goal → optional claim and correction → interview → answer → report → next practice. Assert persistence after refresh and the presence of a candidate-specific detail in the question or brief.
- [ ] Add a separately runnable model-backed smoke using an explicitly configured test account and a synthetic résumé. Score attribution to the right person, relevance to the chosen goal, absence of invented accomplishments, and whether the feedback cites an actual answer. Run engineering and non-engineering examples. A healthy model gateway alone cannot establish any of these properties.
- [ ] Use the existing analytics module to measure new candidates who see a first question, submit their first answer, and return for a second practice. Track time from first authenticated visit to first question, goal-save errors, model-setup exits, and recovery after refresh. Segment by résumé versus manual entry and model availability. Keep event payloads free of résumé text and chat contents.

**Release decision:** Fix logout, then make the no-key goal flow and conversation continuity pass against the real API. Verify one configured-model journey through feedback. Baseline the first-question and first-answer metrics before polishing the dashboard or adding more onboarding modes.
