"""Public API for provider credentials (BYOK).

Other modules import from ``app.providers`` only — never from its private
``_catalog`` / ``_crypto`` / ``_store`` modules.
"""

from ._catalog import ProviderMeta, all_providers, get_provider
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
    get_credential,
    list_credentials,
    load_base_url,
    load_materials,
    load_secret,
    upsert_credential,
)
from .contracts import (
    CredentialMaterial,
    CredentialSource,
    MaskedCredential,
    ProviderCredential,
    ProviderId,
    ProviderStatus,
    ResolvedCredential,
)

__all__ = [
    "CIPHER_VERSION",
    "CredentialMaterial",
    "CredentialSource",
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
    "derive_dev_key",
    "encrypt_credential",
    "get_credential",
    "get_provider",
    "key_hint",
    "list_credentials",
    "load_base_url",
    "load_materials",
    "load_secret",
    "upsert_credential",
]
