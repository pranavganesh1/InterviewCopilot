# Cookie token lifecycle

Scope: versioned access/refresh cookies, server-side refresh rotation, reuse
detection. This module owns the claim vocabulary and the refresh-row store;
`app/services/token_service.py` owns the DB side of the lifecycle.

## Claims

Both token types are HS256 JWTs signed with `JWT_SECRET` and carry:

| Claim | Meaning |
| --- | --- |
| `sub` | user UUID (string) |
| `type` | `access` or `refresh` |
| `ver` | mirrors `users.token_version`; mismatch invalidates the token |
| `jti` | unique token id; refresh `jti`s are persisted in `refresh_tokens` |
| `fam` | refresh family id; rotation preserves it, reuse revokes it |
| `iat` / `exp` | issued-at / expiry (unix seconds) |

Legacy tokens minted by `app.core.security` have no `ver`/`jti`/`fam`. They are
accepted implicitly at version 0 for backwards compatibility with existing
integrations and tests. Every token issued by the login/refresh endpoints is
version-bound.

## State machine

1. **Login** — `token_service.issue_session()` mints a new family, persists the
   refresh `jti`, and sets both cookies.
2. **Authenticated request** — `deps.get_current_user()` verifies signature,
   type, expiry, user existence and `claims.ver == user.token_version`.
3. **Refresh** — `token_service.rotate_refresh()` reads the refresh row with a
   row lock; on success the old `jti` is marked revoked with `replaced_by` set,
   a new `jti` is inserted in the *same* family, and a new pair is issued.
4. **Replay** — presenting an already-revoked `jti` bumps `token_version`,
   revokes every row in that family, and returns 401 with
   `code = "refresh_reuse_detected"`. All access tokens in the family are
   invalidated by the version bump.
5. **Logout** — bumps `token_version` and revokes all refresh rows for the
   user, then clears both cookies. Logout is idempotent: it succeeds even with
   missing/expired cookies.

## HTTP surface (for Task 8 / CSRF)

- Cookie names: `app.security.tokens.IC_ACCESS_COOKIE`, `IC_REFRESH_COOKIE`
  (re-exported from `app.core.security`).
- Auth dependencies: `app.api.deps.get_current_user` (401 when unauthenticated)
  and `app.api.deps.get_optional_user` (`User | None`, never raises for bad
  cookies — used by logout). Both consume only the access cookie.
- Error codes: `refresh_reuse_detected` (401), `refresh_invalid` (401).
- Cookie flags are set in one place, `app.api.v1.auth._set_auth_cookies`:
  `HttpOnly`, `SameSite=Lax`, `Path=/`, and `Secure` when `APP_ENV != "local"`.

## Safety

No token, cookie value, `jti` or `fam` is ever logged. Security log events use
`module="security"` and carry only non-secret identifiers such as `user_id`
and, for CSRF diagnostics, a boolean result.
