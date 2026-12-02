"""Crypto contract tests: round-trip, tamper, hints, no plaintext (pure module)."""

import base64

import pytest
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import Settings
from app.providers import (
    CIPHER_VERSION,
    ProviderCredential,
    ResolvedCredential,
    decrypt_credential,
    derive_dev_key,
    encrypt_credential,
    key_hint,
)

_SECRET = "gsk_SUPERSECRETVALUE1234abcd"


def _local(**overrides) -> Settings:
    values = {
        "app_env": "local",
        "session_secret": "s" * 48,
        "credential_encryption_key": "",
    }
    values.update(overrides)
    return Settings(**values)


def test_round_trip_with_dev_key():
    token = encrypt_credential(_SECRET, settings=_local())
    assert isinstance(token, bytes)
    assert decrypt_credential(token, settings=_local()) == _SECRET


def test_ciphertext_has_version_prefix():
    token = encrypt_credential(_SECRET, settings=_local())
    assert token.startswith(f"{CIPHER_VERSION}:".encode("ascii"))


def test_tampered_ciphertext_is_rejected():
    token = bytearray(encrypt_credential(_SECRET, settings=_local()))
    token[-1] ^= 0x01
    with pytest.raises(InvalidToken):
        decrypt_credential(bytes(token), settings=_local())


def test_unknown_version_is_rejected():
    with pytest.raises(ValueError, match="version"):
        decrypt_credential(b"v99:not-a-token", settings=_local())


def test_no_plaintext_in_ciphertext():
    token = encrypt_credential(_SECRET, settings=_local())
    assert _SECRET.encode() not in token
    assert "SUPERSECRETVALUE1234" not in str(token)


def test_key_hint_is_last_four_chars_only():
    assert key_hint("gsk_1234567890wxyz") == "wxyz"
    assert key_hint("abcde") == "bcde"


def test_key_hint_never_returns_full_short_key():
    """Keys shorter than four chars must never be echoed back in full."""
    # Strictly: no hint for keys of length <= 4; never the whole key.
    assert key_hint("") == ""
    assert key_hint("a") == ""
    assert key_hint("ab") == ""
    assert key_hint("abc") == ""
    assert key_hint("abcd") == ""


def test_dev_key_is_deterministic_and_secret_bound():
    first = derive_dev_key("one-secret")
    assert first == derive_dev_key("one-secret")
    assert first != derive_dev_key("two-secret")
    assert len(base64.urlsafe_b64decode(first)) == 32


def test_local_without_key_derives_from_session_secret():
    token = encrypt_credential(_SECRET, settings=_local(session_secret="a" * 48))
    assert decrypt_credential(token, settings=_local(session_secret="a" * 48)) == _SECRET
    with pytest.raises(InvalidToken):
        decrypt_credential(token, settings=_local(session_secret="b" * 48))


def test_explicit_fernet_key_is_used():
    key = Fernet.generate_key().decode()
    settings = _local(credential_encryption_key=key)
    token = encrypt_credential(_SECRET, settings=settings)
    assert decrypt_credential(token, settings=settings) == _SECRET


def test_wrong_explicit_key_cannot_decrypt():
    token = encrypt_credential(
        _SECRET, settings=_local(credential_encryption_key=Fernet.generate_key().decode())
    )
    with pytest.raises(InvalidToken):
        decrypt_credential(
            token,
            settings=_local(credential_encryption_key=Fernet.generate_key().decode()),
        )


def test_repr_never_prints_plaintext():
    credential = ProviderCredential(provider="groq", api_key=_SECRET)
    resolved = ResolvedCredential(provider="groq", api_key=_SECRET, source="user")
    assert "SUPERSECRETVALUE1234" not in repr(credential)
    assert "SUPERSECRETVALUE1234" not in repr(resolved)
