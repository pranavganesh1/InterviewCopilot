# cache

## Owns

Shared ephemeral state: TTL values, rolling rate-limit windows, model cooldowns, and Postgres locks.

## Public API

`get_cache`, `read_through`, `session_lock`, `advisory_lock`, `set_cooldown`, `cooldown_remaining`, `note_cooldown`, `peek_cooldown`, `clear_cooldown_mirror`, `schedule_cooldown_persist`, `isolated_cooldown_mirror`, `use_cooldown_db`.

## Inputs

`CACHE_BACKEND=memory|mongo|redis`. `redis` raises `NotImplementedError` (deferred). Cooldown reads use the in-process mirror first, then Mongo `llm_cooldowns`.

## Outputs

Cache values, window counts, cooldown seconds remaining, and transaction-scoped locks.

## Storage

Mongo collections `cache_entries`, `cache_windows`, and `llm_cooldowns` (TTL index on `until`). Session locks are `SELECT … FOR UPDATE` on `interview_sessions`. Nothing here is the system of record for interviews.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Rate limit not shared across API replicas | `CACHE_BACKEND` is `memory` |
| Cooldown visible on one process only | `schedule_cooldown_persist` / `llm_cooldowns` |
| `get_cache()` raises on startup | `CACHE_BACKEND=redis` is still deferred |
| Two submits both commit | `session_lock` was not taken inside the transaction |
