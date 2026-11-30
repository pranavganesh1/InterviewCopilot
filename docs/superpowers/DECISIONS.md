# Decisions log

One line per decision. Format: `- [task/context] decision — reason`.

- [setup] Work directly on `main`, not a dedicated `hardening/foundations` branch — user explicitly overrode the brief's branch instruction; all commits land on `main`, never pushed.
- [task 1] Use agent teams for implementation after Task 1 — user explicitly requested teams; lead integrates each teammate's work into `main`.
- [task 1] Prod validation now requires six core keys plus OAuth credentials; `test_prod_accepts_strong_secrets` setup supplies them — the spec explicitly tightened validation, its assertion is unchanged.
- [task 1] Removed the unsupported `request_id` kwarg from the `create_track_with_brief` call — pre-existing TypeError broke the suite; correlation IDs land properly in Task 3.
- [task 1] Healthz tests now patch the shared gateway HTTP client instead of `app.main.httpx` — pre-existing drift after the shared-client performance change.
- [task 2] `test_repo_root_resolution` no longer asserts the checkout folder name — worktrees/copies have arbitrary names; `.git` presence still proves correct resolution.
- [task 2] `make counts` is an inline definition count for now — Task 12 replaces it with `backend/scripts/count_tests.py`.
- [docs reorg] Add a final Task 14 after Tasks 12/13 to reorganize `docs/`: completed plans/specs into an archive folder, current/relevant docs into clearly named folders — user requested this; do it last so file moves don't disturb in-flight tasks.
- [task 4] Prod overlay requires FRONTEND_URL, GOOGLE_REDIRECT_URI and MONGO_DB via ${VAR:?} in addition to secrets; pass dummy values when validating config locally.
- [providers] BYOK is in scope: users save their own keys, admins set global defaults; resolution order is user → global → env fallback.
- [providers spike] LiteLLM accepts a per-request `api_key` body field alongside the unchanged proxy master-key Authorization header — no config rewrite/reload. For BYOK calls, suppress cross-provider fallbacks (a Groq key must not be sent to a Gemini fallback); document the caveat in gateway README.
- [providers P3] Gateway exposes optional user_id on chat_completion/structured_completion. All agent callers must thread the real user_id through or BYOK keys will never apply — track as a required follow-up task before declaring BYOK end-to-end complete.
- [workflow] User wants speed: targeted tests per task, ONE full verification pass at the end (backend suite, frontend build/lint, Playwright, compose checks), and the whole app running for manual testing. Full suite is no longer a per-task gate.
- [scope] Do NOT implement the adaptive interviewer plans P0–P5. Scope is the hardening brief + user-requested BYOK/provider work + docs reorganization + side bug fixes only.
- [scope] Adaptive plans will overlap this build: P0 T10 vs Task 7 token lifecycle, P0 T5 vs Task 9 limits, P2 vs our provider module/gateway, P4 vs admin/routes, P5 vs frontend. If plans resume later, rebase on this main and EXTEND (not duplicate) the existing surfaces.
- [task 5] Upload errors map through stable codes (file_too_large / unsupported_media_type) via the Task 3 envelope; nginx body limit is 12m for the 10 MB app limit.
- [task 8] CSRF enforcement gated on versioned sessions; legacy unversioned cookie tokens exempt for compatibility (existing test suite uses create_access_token without lifecycle claims). Empty-bearer (bare "Bearer ") no longer exempts CSRF. Empty-bearer fix + versioned gating together restore the full suite.
