# resilience.healer

## Owns

One pass that retries work left behind: briefs still authoring, completed sessions with no report, answered turns that never received an evaluation, and a Qdrant collection check when retrieval is enabled.

## Public API

`heal_once(now=None) -> HealReport`, `HealReport`.

## Inputs

Postgres rows older than the age cutoff, plus the `HEALER_MAX_ATTEMPTS` setting (default 5). The worker calls `heal_once` every `HEALER_INTERVAL_S` seconds (default 60).

## Outputs

`HealReport` counts briefs republished, reports republished, evaluations written, collection checks, and jobs skipped because another worker holds the lock.

## Storage

`tracks.heal_attempts` and `interview_sessions.heal_attempts`. A brief that reaches the attempt cap is marked `failed`. Each job takes `pg_try_advisory_lock(hashtext('heal:<entity>'))`.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| A brief stays `authoring` forever | its `created_at` is newer than 5 minutes, or `heal_attempts` already hit the cap |
| Two healers process the same row | the advisory lock was not taken (`skipped_locked`) |
| A legacy answer stays unscored | `answered_at` is missing or newer than 5 minutes |
