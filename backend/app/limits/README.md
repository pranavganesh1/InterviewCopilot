# Rate limits (`app.limits`)

Atomic, configurable fixed-window counters for expensive endpoints.

## Policies

| Policy | Default | Scope | Endpoint |
| --- | --- | --- | --- |
| `onboarding_chat` | 20 / 60s | user | `POST /api/v1/onboarding/chat` |
| `track_create` | 10 / 3600s | user | `POST /api/v1/tracks` |
| `readiness` | 5 / 3600s | user | `POST /api/v1/vault/readiness` |
| `turn_submit` | 60 / 3600s | user | `POST /api/v1/sessions/{id}/turns` |
| `auth_refresh` | 30 / 60s | IP | `POST /api/v1/auth/refresh` (policy registered; route wiring owned by auth) |

`auth_refresh` is registered in `POLICIES` but the route lives in
`app/api/v1/auth.py`, which is outside this module's ownership; wire
`rate_limit(PolicyName.AUTH_REFRESH, scope=LimitScope.IP)` there when that file is
available.

## Backend

`_backend.incr_window()` uses Mongo `findOneAndUpdate` with `$inc` + upsert on a
`rate_limit_windows` document keyed by `policy:scope:identity:bucket`. Every
worker shares the counter, so concurrent requests cannot lose increments. A TTL
index on `expire_at` removes old buckets. If `app.cache.incr_window` is ever
added, only `_backend.py` changes. There is no in-memory-only counter in
production.

Rejected requests still consume a token (a small penalty for hammering), and
never extend a session's work: the limit check happens in a FastAPI dependency
before the endpoint body.

## 429 response

`AppError(code="rate_limited", status_code=429, retry_after=N)` is raised, so
Task 3's handler produces `{detail, code, correlation_id, retry_after}` with a
`Retry-After: N` header. `detail` keeps the onboarding client's legacy shape
(`{message, cause: "rate_limited", retry_after_seconds}`) via
`rate_limit_error()`, so no client contract is broken.

If the lifespan Mongo handle is missing, the dependency logs a warning and
skips throttling (availability beats rate limiting). There is no in-memory
fallback counter.

## Configuration

Two additive settings in `app/core/config.py`:

- `RATE_LIMIT_TRUSTED_PROXIES` — comma-separated IPs or CIDRs allowed to set
  `X-Forwarded-For`. Everyone else is identified by the socket peer only.
- `RATE_LIMIT_OVERRIDES` — JSON object:
  ```json
  {
    "policies": {"track_create": {"limit": 2, "window_seconds": 60}},
    "users": {"<user-uuid>": {"track_create": 5}},
    "ips": {"203.0.113.7": {"auth_refresh": {"limit": 10}}}
  }
  ```
  Identity overrides win over global policy overrides, which win over defaults.
  Invalid JSON is logged and ignored (no secrets or payloads are logged).

## Compatibility

`check_chat_rate_limit(mongo_db, user_id, *, limit=20, window_seconds=60)` keeps
the old `conversation_store` signature and returns `retry_after` seconds or
`None`; it now delegates to the atomic backend.
