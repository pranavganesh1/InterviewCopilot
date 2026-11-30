"""Fernet encryption for provider keys (pure).

No SQLAlchemy / Motor / httpx / gateway imports. The key comes from
``CREDENTIAL_ENCRYPTION_KEY``; in local, when that is empty, a dev key is derived
from ``SESSION_SECRET`` with a fixed HKDF info string. Stored ciphertext is
prefixed with a version marker so the key can be rotated later.
"""

import base64
import binascii

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.core.config import Settings, get_settings

CIPHER_VERSION = "v1"
_HKDF_INFO = b"interviewcopilot/provider-credentials/encryption-key/v1"


class UnsupportedCipherVersion(ValueError):
    """Stored ciphertext declares a version this build cannot decrypt."""


def derive_dev_key(session_secret: str) -> bytes:
    """Deterministic local-only Fernet key derived from ``SESSION_SECRET``."""
    if not session_secret:
        raise ValueError("SESSION_SECRET is required to derive the local credential key")
    raw = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=_HKDF_INFO).derive(
        session_secret.encode("utf-8")
    )
    return base64.urlsafe_b64encode(raw)


def _key_from_secret(raw: str) -> bytes:
    """A real Fernet key is used as-is; any other passphrase is expanded via HKDF."""
    try:
        decoded = base64.urlsafe_b64decode(raw.encode("ascii"))
    except (binascii.Error, UnicodeEncodeError, ValueError):
        decoded = b""
    if len(decoded) == 32:
        return base64.urlsafe_b64encode(decoded)
    return base64.urlsafe_b64encode(
        HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=_HKDF_INFO).derive(
            raw.encode("utf-8")
        )
    )


def _fernet_key(settings: Settings | None) -> bytes:
    resolved = settings if settings is not None else get_settings()
    raw = resolved.credential_encryption_key
    if raw:
        return _key_from_secret(raw)
    if resolved.app_env == "local":
        return derive_dev_key(resolved.session_secret)
    raise RuntimeError("CREDENTIAL_ENCRYPTION_KEY is required outside local")


def encrypt_credential(plaintext: str, *, settings: Settings | None = None) -> bytes:
    """Return ``b\"v1:\" + Fernet token``. Caller stores the bytes in BYTEA."""
    token = Fernet(_fernet_key(settings)).encrypt(plaintext.encode("utf-8"))
    return f"{CIPHER_VERSION}:".encode("ascii") + token


def decrypt_credential(ciphertext: bytes, *, settings: Settings | None = None) -> str:
    """Reverse :func:`encrypt_credential`; raises on tampering or unknown version."""
    version, separator, token = ciphertext.partition(b":")
    if not separator or version.decode("ascii", errors="replace") != CIPHER_VERSION:
        raise UnsupportedCipherVersion(f"unsupported credential cipher version: {version!r}")
    return Fernet(_fernet_key(settings)).decrypt(token).decode("utf-8")


def key_hint(plaintext: str) -> str:
    """Only the last four characters of a key are ever shown or stored as a hint.

    A key with four or fewer characters has no safe hint; return ``""`` rather
    than echo the key back in full. A hint is never the full key.
    """
    if len(plaintext) <= 4:
        return ""
    return plaintext[-4:]
