"""Shared provider-credential contracts.

Pure module: no database, HTTP client or gateway imports. The plaintext key only
ever travels through ``ProviderCredential`` (write) and ``ResolvedCredential``
(internal resolution); both redact it in ``repr`` so it cannot reach a log line.
"""

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class ProviderId(StrEnum):
    GROQ = "groq"
    GEMINI = "gemini"
    OPENROUTER = "openrouter"
    NIM = "nim"


class CredentialSource(StrEnum):
    """Where a resolved credential came from (resolution precedence)."""

    USER = "user"
    GLOBAL = "global"
    ENV = "env"


class ProviderCredential(BaseModel):
    """Write-only input for an upsert. The plaintext key is never returned."""

    provider: ProviderId
    api_key: str = Field(min_length=1)
    model_alias: str | None = Field(default=None, max_length=255)
    enabled: bool = True

    @field_validator("api_key")
    @classmethod
    def _clean_key(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("api_key must not be blank")
        return cleaned

    def __repr__(self) -> str:
        return (
            f"ProviderCredential(provider={self.provider.value!r}, api_key='***', "
            f"model_alias={self.model_alias!r}, enabled={self.enabled!r})"
        )


class MaskedCredential(BaseModel):
    """Safe API view: no secret or ciphertext fields, by construction."""

    provider: ProviderId
    key_hint: str
    model_alias: str | None = None
    enabled: bool = True
    created_at: datetime
    updated_at: datetime


class ProviderStatus(BaseModel):
    """Outcome of a test-connection call. ``error`` is a class name only."""

    provider: ProviderId
    ok: bool
    error: str | None = None
    checked_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ResolvedCredential(BaseModel):
    """Internal resolution result. Never serialise into an API response or log."""

    provider: ProviderId
    api_key: str
    model_alias: str | None = None
    source: CredentialSource
    enabled: bool = True

    def __repr__(self) -> str:
        return (
            f"ResolvedCredential(provider={self.provider.value!r}, api_key='***', "
            f"model_alias={self.model_alias!r}, source={self.source.value!r}, "
            f"enabled={self.enabled!r})"
        )
