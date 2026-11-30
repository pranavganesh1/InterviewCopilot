# Session implementation notes — temporary working document

> **Temporary:** this is a live record for the current hardening + provider-integration session.
> It will be folded into permanent docs (or archived) at the end. Not a product spec.

**Session date:** 2026-11-30
**Branch:** `main` (per explicit user instruction — no worktree, no push)
**Start commit:** `df74bff`
**Latest commit:** see `git log --oneline -1` (updated continuously below)

## User's goals this session

1. Close the 13 production-readiness gaps in the hardening brief (TDD, one commit per task, no CI).
2. Work directly on `main`, using agent teams with agents talking to each other.
3. After the hardening pass, reorganize `docs/` — completed plans/specs into an archive, current
   important docs into a clear structure. (Tracked as Task 14.)
4. Add model-provider integration to the admin page: OpenRouter connection, API keys saved from the
   UI and stored securely in the DB, including BYOK (user-owned keys). (Design approved; spec written.)
5. Keep this session doc updated with everything done.

## Decisions made

Authoritative log: `docs/superpowers/DECISIONS.md`. Highlights:

- Work on `main`, not a branch — user override.
- Agent teams with direct `team_message` collaboration on a shared interface contract
  (`docs/superpowers/HARDENING_INTERFACES.md`).
- Prod validation enforces six required keys + OAuth credentials when enabled; `SESSION_SECRET`
  must differ from `JWT_SECRET`.
- Isolated per-agent test DBs via `IC_TEST_DB` / `IC_TEST_MONGO_DB` to avoid concurrent-suite
  contention; hard-coded `interviewcopilot_test` assertions relaxed.
- Docs reorganization is last so file moves don't disturb in-flight tasks.
- BYOK: user key → global key → env fallback. LiteLLM supports per-request `api_key` body override;
  mixed-provider fallbacks must be suppressed for BYOK calls (Groq key must not hit Gemini fallback).

## Completed work (all committed on `main`)

| # | Commit | Summary |
|---|---|---|
| 1 | `99488bf` | Task 1 — `repo_root()`, SESSION_SECRET, fail-fast prod validation, compose URL params, HLD env |
| — | `0ac4ee0` | Decision log created |
| — | `b3535ec` | Shared interface contract for agents |
| 2 | `064c2c0` | Task 2 — `make test` et al, bounded TCP preflight, secret-safe doctor, README |
| 3 | `86d69a0` | Task 3 — AppError envelopes, request-ID validation, admin diagnostics, DEBUGGING.md |
| — | `cc13c98`, `fed62aa` | Isolated test DB support + assertion fixes for parallel agents |
| — | `910a7db` | Docs reorg tracked as Task 14 |
| — | `11fca05` | This session doc created |
| 4 | `cbf2097` | Task 4 — dev-only compose label, prod overlay with secret gating + one-shot migrate, Dockerfile no reload, platform contract tests |
| — | `9150022` | Task 5 — bounded chunked upload reads, PDF magic check, nginx 12m + security headers |
| — | `2a51b89` | Provider/BYOK design spec written and committed |
| — | `d9f6fa9` | LiteLLM BYOK spike result recorded |

**Verification so far:** full backend suite green at 520 passed / 1 skipped after Task 4;
Task 5 targeted tests 10/10; ruff check/format clean; dev + prod compose `config -q` both pass.
SeaweedFS had exhausted writable volumes (infra, not code) — restarted cleanly; final full suite pending.

## In flight (agent teams)

### Hardening tasks
| Agent | Task | Owns |
|---|---|---|
| `frontend-decomposer` | 11 — frontend | `frontend/**` |

### Provider/BYOK feature (spec: `docs/superpowers/specs/2026-11-30-provider-credentials-byok-design.md`)
| Agent | Task | Owns |
|---|---|---|
| `providers-core-builder` | P1 | `app/providers/**`, model, migration, config flag/key |
| `providers-api-builder` | P2 | admin + BYOK API routes, authz, masking |
| `providers-gateway-builder` | P3 | gateway resolution, OpenRouter, fallback safety |
| `litellm-spike` | done | Confirmed per-request `api_key` override works |

P4 (admin providers UI + user BYOK section) waits for Task 11 frontend decomposition to merge.

## Provider/BYOK design summary (approved)

- **Storage:** new `provider_credentials` table (global rows `user_id NULL`, per-user rows set);
  Fernet ciphertext in `BYTEA`, key from `CREDENTIAL_ENCRYPTION_KEY` (HKDF from `SESSION_SECRET`
  locally). No plaintext in logs, responses, diagnostics or files.
- **APIs:** admin list/upsert/delete/test global + per-user overrides; user `/providers/me` BYOK APIs.
- **Gateway:** resolution user → global → env; per-request `api_key` injected into LiteLLM body;
  mixed-provider fallbacks suppressed for BYOK calls; OpenRouter added as an available option only.
- **UI:** new `/admin/providers` page with provider cards and masked keys; user BYOK section in profile.
- **Flag:** `PROVIDER_CREDENTIALS_ENABLED` gates routes/UI; on locally.

## Known gaps / residual risks

- Frontend Task 11 and provider P1–P4 still in flight.
- SeaweedFS volume exhaustion caused an intermittent S3 test timeout — infra restarted; recheck at final verification.
- Task 12 docs truth, Task 13 final verification and Task 14 docs reorganization remain.
- No CI files added; nothing pushed.

## How to update this doc

Append a row per commit/task, note test counts, and record any residual risks. At session end, replace
or archive this file and point permanent docs at the resulting structure.
