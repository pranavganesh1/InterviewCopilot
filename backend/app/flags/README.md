# flags

## Owns

Environment-backed feature flags and the admin read-only snapshot of them.

## Public API

`Flag`, `is_enabled`, `all_flags`, `override_for_tests`.

## Inputs

`Settings.app_env` and `FLAG_<ENUM_NAME>` (`true`/`false`/`1`/`0`/`yes`/`no`, case-insensitive). Invalid values fall back to the default and log `flag_invalid_env`.

## Outputs

`is_enabled(flag) -> bool`. `all_flags()` maps each flag value to a bool. `GET /api/v1/admin/flags` returns that dict for admins.

## Storage

None. Overrides exist only in process for tests.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| A new behaviour is unexpectedly off outside local | `app_env` and `FLAG_*` in the environment; defaults live in `_registry._default` |
| Admin flags page 403 | `ADMIN_EMAILS` and `require_admin` |
| Tests leak flag state | `override_for_tests` not exited; it restores on the way out |
