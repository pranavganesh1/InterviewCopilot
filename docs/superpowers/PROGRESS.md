# Hardening & foundations pass — progress

**Branch:** `main` (per user instruction; 45 commits ahead of origin/main; never pushed)
**Start commit:** `df74bff`
**Final commit:** see `git log --oneline -1`

## Tasks completed

| # | Task | Commit(s) |
|---|---|---|
| 1 | Config and environment contract | `99488bf`, `0ac4ee0` |
| 2 | Local test harness and developer ergonomics | `064c2c0` |
| 3 | Debuggability foundation | `86d69a0` |
| 4 | Production deployment profile | `cbf2097` |
| 5 | Upload hardening | `9150022` |
| 6 | HTTP edge hardening | `6ecd85f` |
| 7 | Cookie token lifecycle | `6cd0f5c` |
| 8 | CSRF protection | `f6f2a7f`, `5dfdb26` |
| 9 | Rate limits and quotas | `d9706dc` |
| 10 | Admin analytics performance | `fc1538a` |
| 11 | Frontend decomposition, error boundaries, lint | `97c5bd6` |
| 12 | Documentation truth, LICENSE, counts | `7940cdb` |
| 13 | Final verification | (this pass) |
| 14 | Docs reorganization (user-requested) | `42cb0ad` |
| P1-P6 | Provider credentials + BYOK (user-requested) | `b5db546`, `f6f2a7f`, `071869e`, `812049f` |
| P4 | Admin providers + BYOK UI | `b05740e` |
| P5/P6 cleanup | Audit-driven fixes | `fe214d5`, `5dfdb26`, `42932b9`, `fc1538a`, `6b03450` |

## Verification (final pass)

- Backend: `uv run pytest -q` → **704 passed, 1 skipped** (1 skipped = pre-existing live test).
- Backend lint: `uv run ruff check app tests scripts` → **All checks passed!**
- Backend format: `uv run ruff format --check app tests scripts` → clean.
- Frontend: `npm run build` → PASS; `npm run lint` → 0 errors (warnings only, all justified); `npx vitest run` → 7 files, 36 tests passed.
- Playwright: **117 passed, 4 failed** (all 4 pre-existing flaky failures present on baseline at commit `742448d` — dashboardReadiness, onboardingChat, orphanApis x2, tokenRefresh). No new regressions introduced.
- Compose: dev profile `config -q` PASS; prod overlay `config -q` PASS (with env).
- `make doctor` → all passes except optional provider API keys (GROQ/GEMINI/NVIDIA) and ENABLE_DOCS=false.
- `make counts` → 646 backend test definitions, 95 backend test files, 26 e2e specs, 118 e2e test blocks.
- `make docs-check` → OK.
- Security headers verified present on both API and SPA; `/api/v1/auth/csrf` issues cookie; HSTS/CSP correct.
- App running at http://localhost:8080 (frontend) and http://localhost:8000 (API).

## Known gaps

1. **Large pre-existing files** (>400 lines) that the brief told us NOT to rewrite:
   `backend/app/agents/onboarding.py` (1970), `interviewer.py` (1653), `interview_service.py` (1775, Plan 1 owns), `candidate_intelligence.py` (1236), `preparation_review.py` (968), `readiness.py` (809), `probe.py` (968), `career_intelligence.py` (1226), `conversation_store.py` (745), `vault_service.py` (670), `track_creator.py` (499), `question_quality.py` (613), `question_plan.py` (472), `onboarding_service.py` (1236), `admin_service.py` (406), `feedback_worker.py` (439), `gateway/llm.py` (689), `frontend/src/components/VaultSidebar.tsx` (1048), `GoalDiscovery.tsx` (622). New modules all ≤400 lines.
2. **4 Playwright specs** pre-existing failures (not introduced by this pass; present on baseline). Should be triaged by the test owners.
3. **No CI added** (explicitly out of scope).
4. **Adaptive interviewer plans P0–P5** are NOT implemented here; another agent/system owns them and will rebase onto this main. Overlap map recorded in `docs/superpowers/DECISIONS.md`.
5. **OpenRouter runtime usage** is opt-in: save a key in `/admin/providers` or `/profile#api-keys`, then set the model alias to an `openrouter/*` alias (or `*-openrouter-byok`). Existing traffic stays on Groq→Gemini. `OPENROUTER_API_KEY`/`OR_SITE_URL`/`OR_APP_NAME` must be in `.env` for the env path.
6. **Secrets**: `GROQ_API_KEY`, `GEMINI_API_KEY`, `NVIDIA_NIM_API_KEY` are still empty in the user's `.env` — LLM calls will fail until filled; app boots fine either way.
7. **SeaweedFS** had volume exhaustion earlier (infra issue, not code); restarted cleanly. Recheck if S3 tests act up.
8. **In-process admin cache** is per-worker only (acceptable for analytics).

## Deliverables

- All 13 hardening tasks committed with conventional commits (plus 14 docs reorg, provider/BYOK work, audit-driven fixes).
- New modules: `app/uploads`, `app/security`, `app/limits`, `app/providers`, `app/providers_gateway`, `app/core/errors`, `app/core/security_headers`, `app/api/v1/admin_diagnostics`, `app/api/v1/admin_providers`, `app/api/v1/providers`.
- `LICENSE` (MIT), `Makefile`, `backend/scripts/{test.sh,doctor.py,count_tests.py,docs_check.py}`, `docs/DEBUGGING.md`, `docs/README.md`, `docs/SESSION_IMPLEMENTATION_NOTES.md`, `docs/superpowers/HARDENING_INTERFACES.md`.
- Nothing pushed; no CI files added.

## Files still >400 lines (pre-existing, out of scope for this pass)

See list above. New modules respect the limit.
