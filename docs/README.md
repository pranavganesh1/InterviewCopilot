# Documentation index

Where to find what. See also `docs/DEBUGGING.md` for tracing requests and reproducing failures.

## Start here

- **`docs/HLD DOC.md`** — High-Level Design: architecture, data model, deployment and operations.
- **`README.md`** (repo root) — quickstart, deployment profiles, testing.

## Current / active

| Area | Location |
|---|---|
| Operational debugging | `docs/DEBUGGING.md` |
| Hardening progress | `docs/superpowers/PROGRESS.md` |
| Decisions log (one line each) | `docs/superpowers/DECISIONS.md` |
| Session notes (temporary) | `docs/SESSION_IMPLEMENTATION_NOTES.md` |
| Shared agent contract | `docs/superpowers/HARDENING_INTERFACES.md` |
| Active plans | `docs/superpowers/plans/` (the `2026-11-30` adaptive programme) |
| Active specs | `docs/superpowers/specs/` |
| Per-module READMEs | `backend/app/**/README.md`, `backend/app/*/README.md` |

## Archive (completed work, reference only)

- `docs/superpowers/archive/plans/` — completed `2026-11-02`…`2026-11-07` plans.
- `docs/superpowers/archive/specs/` — superseded `2026-11-02` v1 build design.

## Audits & reference

- `docs/audits/` — product audit, agent-intelligence audit, post-audit roadmap (snapshots; not active plans).
- `docs/design/` — detailed product/LLD designs and earlier high-level-design variants.

## Classification rule

Dated plans/specs older than the current active programme are treated as **completed/archived**.
Audits are **reference snapshots**. Anything under `docs/superpowers/active` plans + this session's
files is **current**. Nothing in `docs/audits/` or `docs/superpowers/archive/` should drive new work.
