# llm_access

## Owns
- The policy deciding which model routes (provider, model, key, base URL) a caller may use, and the decided access flags (`AccessDecision`) the API returns so clients never re-derive rules.
- Saved model orders (per user and the admin default, plus the admin embedding choice) and app settings (`app_settings`, e.g. `free_onboarding_enabled`).

`_policy.py` is pure (no DB, settings or HTTP imports). `_load.py` is the only I/O module; it reads keys only through the public `app.providers` API.

## Public API
Import from `app.llm_access` only.
- Owners: every resolution takes an `Owner`: a user's UUID or the explicit `SYSTEM` marker (admin order, admin keys only). `None` raises `OwnerRequired`, so a call that forgets its owner fails loudly instead of silently using the admin's keys.
- Contracts: `Purpose` (`default|onboarding|background`), `OrderEntry`, `EmbeddingChoice`, `KeyMaterial`, `ResolvedEntry` (`provider`, `litellm_model`, `api_key`, `api_base`, `source=user|admin`; redacting repr), `OnboardingAccess`, `AppSettingValue`, `AccessProfile`, `AccessDecision`, `LlmNotConfigured` (409, `llm_not_configured`).
- Pure: `select_entries(profile, *, purpose, user_order, admin_order, user_keys, admin_keys, free_onboarding)`, `decide_access(profile, *, free_onboarding)`, `litellm_model(provider, model)`.
- I/O (async): `resolve_chain(user_id, *, purpose="default")` (raises `LlmNotConfigured` when empty), `resolve_embedding(user_id) -> ResolvedEntry | None`, `get_access(user_id) -> AccessDecision`, `load_order`, `save_order(user_id, entries, embedding=None)` (None leaves the stored embedding unchanged; embedding only on the admin row), `load_embedding_choice`, `get_app_setting(key, default)`, `get_app_settings(keys)`, `set_app_setting(key, value)` (values are JSON: bool, int, float, str, list, dict), `set_onboarding_access(user_id, value)` (only `default|allowed|blocked`, also a DB check constraint), `set_paid(user_id, is_paid)`.

- Management (all rules decided here; routes only report them): `get_user_order_view` / `save_user_order` (`OrderView`: `entries`, `uses_admin_default`, `can_use_admin`, `selectable_providers`, `has_usable_model`), `get_admin_order_view` / `save_admin_order` (embedding must be one of `EMBEDDING_MODELS`, 768-d; at most `MAX_ORDER_ENTRIES` entries), `get_free_onboarding` / `set_free_onboarding`, `update_user_access` / `set_paid` (admin accounts are never restrictable), `resolve_single` (one entry, for the Test button).
- Jobs: `requeue_needs_key(user_id=None) -> int` (None = every owner who now resolves a model; the one entry point, called after a key save, order save, admin key/order/switch change and marking a user paid) re-queues the user's background work that stopped at `needs_key` (track briefs back to `authoring`, concept graphs to `queued`, feedback reports to `pending`) and publishes the jobs; returns 0 while the user still has no usable model. Rows are claimed atomically and a failed publish returns the row to `needs_key`.

## Rules (spec section 1.1)
- `user_id=None` (system) walks the admin order with admin keys only.
- Admins and paid users may use admin keys for every purpose; others only for onboarding when the user is not `blocked` and free onboarding is on or the user is `allowed`. Admins are never blocked.
- Walk the user's order if it has entries, else the admin order's shape (a user's own keys are always usable). Per entry: the user's own key first, else the admin key when admin keys are allowed, else skipped. Disabled entries and disabled credentials are skipped.
- A user's usable key always resolves: with no personal order (or an admin order naming other providers) the catalog default model is used for it.
- `local` needs a base URL and no key and routes via `openai/<model>` with `api_base`; other providers need a key. `nim` routes as `nim/<model>`.
- Embedding: the admin order row's choice, falling back to Gemini `text-embedding-004` when no admin row or choice exists (`load_embedding_choice`).
- Onboarding whose own order yields nothing falls back to the admin order.

## Inputs
`users` (`is_paid`, `onboarding_access`, email vs `ADMIN_EMAILS`), `llm_model_orders`, `app_settings`, credentials from `app.providers`.

## Outputs
Ordered `ResolvedEntry` lists, `AccessDecision`, typed `LlmNotConfigured`. Plaintext keys exist only inside `ResolvedEntry`; never log or serialise it.

## Storage
Tables `llm_model_orders` and `app_settings` (migration `a1c2e3f4b5d6`, models in `app/models/llm_access.py`). `feedback_reports.status` (`ready|pending|needs_key`, migration `c4f6a8b0d2e4`) and `tracks.brief_status` / `graph_status` = `needs_key` record stopped jobs. Migration `a1c2e3f4b5d6` also holds the `ck_users_onboarding_access` check.

## If X breaks look at Y
- 409 `llm_not_configured` for a user who has a key: their order may lack an entry for that provider, the entry or credential is disabled, or (local) the base URL is missing; see `_policy._walk`.
- Paid user not getting admin keys: `users.is_paid`, the admin order and admin credentials.
- Onboarding blocked unexpectedly: `free_onboarding_enabled` setting and `users.onboarding_access`; see `decide_access`.
- Tests: `backend/tests/llm_access/`.
