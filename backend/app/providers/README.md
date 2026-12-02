# app/providers

## Owns
- Provider catalog metadata (display name, default model alias, expected key prefix, docs URL).
- Fernet encryption/decryption of provider API keys and the last-four-char key hint.
- Postgres CRUD for global and per-user provider credentials, with masking at the boundary.
- Pydantic contracts shared by the provider APIs and the gateway resolver.

`_catalog.py` and `_crypto.py` are pure: no SQLAlchemy, Motor, httpx or gateway imports.
`_store.py` is the only I/O module. Plaintext keys are never logged; structlog events
carry only `module=providers`, provider id, scope and outcome.

## Public API
Import from `app.providers` only:
- Contracts: `ProviderId` (`groq|gemini|openrouter|nim|local`), `CredentialSource`
  (`user|global|env`), `ProviderCredential` (write: `provider`, `api_key`, `base_url`,
  `model_alias`, `enabled`; `api_key` is required except for `local`, `base_url` is
  required for and only allowed on `local` and must be `http(s)://`), `MaskedCredential`
  (read: `provider`, `key_hint`, `base_url`, `model_alias`, `enabled`, `created_at`,
  `updated_at`), `ProviderStatus`
  (`provider`, `ok`, `error`, `checked_at`), `ResolvedCredential` (`provider`,
  `api_key`, `model_alias`, `source` — internal only).
- Catalog: `ProviderMeta`, `all_providers()`, `get_provider(provider)`.
- Crypto: `CIPHER_VERSION`, `encrypt_credential(plaintext, *, settings=None) -> bytes`,
  `decrypt_credential(ciphertext, *, settings=None) -> str`, `derive_dev_key(secret)`,
  `key_hint(plaintext)`, `UnsupportedCipherVersion`.
- Store (all async, take an `AsyncSession`, commit themselves):
  `upsert_credential(db, *, credential, user_id=None) -> MaskedCredential`,
  `get_credential(db, *, user_id, provider) -> MaskedCredential | None`,
  `list_credentials(db, *, user_id) -> list[MaskedCredential]`,
  `delete_credential(db, *, user_id, provider) -> bool`,
  `load_secret(db, *, user_id, provider) -> str | None` (internal resolution only;
  `None` for a missing row or a keyless `local` row),
  `load_base_url(db, *, user_id, provider) -> str | None`,
  `load_materials(db, *, user_ids) -> list[CredentialMaterial]` (one query for several scopes,
  `None` = global; internal resolution only, plaintext).

`user_id=None` always denotes the global row. No private cross-module imports.

## Inputs
- A validated `ProviderCredential` (plaintext key, write-only) and an optional user UUID.
- An `AsyncSession` from `app.db.sqlalchemy.SessionFactory`.
- Stored ciphertext bytes (`b"v1:" + Fernet token`) read back from Postgres BYTEA.

## Outputs
- `MaskedCredential` for every API-facing read — no `api_key`, `encrypted_key`
  or plaintext field exists on the model.
- `str | None` plaintext from `load_secret`, for in-memory gateway use only.
- Encrypted bytes with a version prefix; tampering raises `cryptography.fernet.InvalidToken`.

## Storage
- Table `provider_credentials`: `id` UUID PK, `user_id` UUID NULL → `users.id`
  ON DELETE CASCADE, `provider` TEXT, `encrypted_key` BYTEA NULL (NULL only for `local`),
  `key_hint` TEXT (empty for a keyless `local` row), `base_url` TEXT NULL (`local` only),
  `model_alias` TEXT NULL, `enabled` BOOL, `created_at` / `updated_at` TIMESTAMPTZ.
- `UNIQUE(user_id, provider)` plus a partial unique index on `provider` where
  `user_id IS NULL` (Postgres treats NULLs as distinct).
- Reversible Alembic migrations `b4d7e91f2c30` (down_revision `aa795f6bc0c0`) and
  `a1c2e3f4b5d6` (adds `base_url`, makes `encrypted_key` nullable; its downgrade deletes
  `local` rows). `a1c2e3f4b5d6` also creates `llm_model_orders` / `app_settings` and the
  `users.is_paid` / `users.onboarding_access` columns (see `app/models/llm_access.py`).
- Encryption key: `CREDENTIAL_ENCRYPTION_KEY`; in local, HKDF-SHA256 over
  `SESSION_SECRET` with info `interviewcopilot/provider-credentials/encryption-key/v1`.

## If X breaks look at Y
- 500 on save/test/provider routes: `app/core/config.py` prod validation for
  `CREDENTIAL_ENCRYPTION_KEY`, then `_crypto._fernet_key`.
- Wrong hint or leaked key in a response: `_crypto.key_hint`, `MaskedCredential`
  and the API serialisation in `app/api/v1`.
- Duplicate-key IntegrityError: the partial unique index in migration
  `b4d7e91f2c30` and `ProviderCredentialRow.__table_args__`.
- Orphan rows after user deletion: the FK `ON DELETE CASCADE` in the migration.
- Decryption failures after a key rotation: `CIPHER_VERSION` prefix and
  `_crypto._key_from_secret`; only the current key is supported so far.
- Tests: `backend/tests/providers/`.
