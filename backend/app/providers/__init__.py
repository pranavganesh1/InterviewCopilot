"""Public API for provider credentials (BYOK).

Other modules import from ``app.providers`` only — never from its private
``_catalog`` / ``_crypto`` / ``_store`` modules.
"""

from ._catalog import (
    KEY_PREFIXES,
    PROVIDER_IDS,
    ProviderMeta,
    all_providers,
    get_provider,
)
from ._crypto import (
    CIPHER_VERSION,
    UnsupportedCipherVersion,
    decrypt_credential,
    derive_dev_key,
    encrypt_credential,
    key_hint,
)
from ._store import (
    delete_credential,
    delete_for_user,
    delete_global,
    get_credential,
    get_effective_credential,
    get_for_user,
    get_global,
    get_global_credential,
    get_user_credential,
    list_credentials,
    list_for_user,
    list_global,
    load_secret,
    upsert_credential,
    upsert_for_user,
    upsert_global,
)
from .contracts import (
    CredentialSource,
    MaskedCredential,
    ProviderCredential,
    ProviderId,
    ProviderStatus,
    ResolvedCredential,
)

__all__ = [
    "CIPHER_VERSION",
    "CredentialSource",
    "KEY_PREFIXES",
    "PROVIDER_IDS",
    "MaskedCredential",
    "ProviderCredential",
    "ProviderId",
    "ProviderMeta",
    "ProviderStatus",
    "ResolvedCredential",
    "UnsupportedCipherVersion",
    "all_providers",
    "decrypt_credential",
    "delete_credential",
    "delete_for_user",
    "delete_global",
    "derive_dev_key",
    "encrypt_credential",
    "get_effective_credential",
    "get_credential",
    "get_for_user",
    "get_global",
    "get_global_credential",
    "get_provider",
    "get_user_credential",
    "key_hint",
    "list_credentials",
    "list_for_user",
    "list_global",
    "load_secret",
    "upsert_credential",
    "upsert_for_user",
    "upsert_global",
]
