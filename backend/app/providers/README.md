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
- Contracts: `ProviderId` (`groq|gemini|openrouter|nim`), `CredentialSource`
  (`user|global|env`), `ProviderCredential` (write: `provider`, `api_key`,
  `model_alias`, `enabled`), `MaskedCredential` (read: `provider`, `key_hint`,
  `model_alias`, `enabled`, `created_at`, `updated_at`), `ProviderStatus`
  (`provider`, `ok`, `error`, `checked_at`), `ResolvedCredential` (`provider`,
  `api_key`, `model_alias`, `source`, `enabled` — internal only).
- Catalog: `ProviderMeta`, `all_providers()`, `get_provider(provider)`.
- Crypto: `CIPHER_VERSION`, `encrypt_credential(plaintext, *, settings=None) -> bytes`,
  `decrypt_credential(ciphertext, *, settings=None) -> str`, `derive_dev_key(secret)`,
  `key_hint(plaintext)`, `UnsupportedCipherVersion`.
- Store (all async, take an `AsyncSession`, commit themselves):
  `upsert_credential(db, *, credential, user_id=None) -> MaskedCredential`,
  `get_credential(db, *, user_id, provider) -> MaskedCredential | None`,
  `list_credentials(db, *, user_id) -> list[MaskedCredential]`,
  `delete_credential(db, *, user_id, provider) -> bool`,
  `load_secret(db, *, user_id, provider) -> str | None` (internal resolution only),
  `get_effective_credential(provider, user_id, db=None) -> ResolvedCredential | None`
  (DB-only precedence: enabled user row → enabled global row → `None`; env fallback
  is the caller's job; `db` optional so a two-argument call opens its own session).
  Scoped variants for fallthrough logging: `get_user_credential(provider, user_id, db=None)`
  and `get_global_credential(provider, db=None)` return `ResolvedCredential | None`
  *including disabled rows* (`enabled=False`, plaintext `api_key`, `model_alias`,
  `source`); never log the returned object.

API-route adapters (same storage semantics; accept string provider/user ids and
raw api keys): `list_global(db)`, `get_global(db, provider)`,
`upsert_global(db, *, provider, api_key, model_alias=None, enabled=True)`,
`delete_global(db, provider)`, and `list_for_user(db, user_id)`,
`get_for_user(db, user_id, provider)`,
`upsert_for_user(db, *, user_id, provider, api_key, model_alias=None, enabled=True)`,
`delete_for_user(db, user_id, provider)`. Invalid provider strings raise `ValueError`.
Flat constants: `PROVIDER_IDS` (frozenset of strings) and `KEY_PREFIXES`
(dict of first expected prefix per provider).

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
  ON DELETE CASCADE, `provider` TEXT, `encrypted_key` BYTEA, `key_hint` TEXT,
  `model_alias` TEXT NULL, `enabled` BOOL, `created_at` / `updated_at` TIMESTAMPTZ.
- `UNIQUE(user_id, provider)` plus a partial unique index on `provider` where
  `user_id IS NULL` (Postgres treats NULLs as distinct).
- Reversible Alembic migration `b4d7e91f2c30` (down_revision `aa795f6bc0c0`).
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
