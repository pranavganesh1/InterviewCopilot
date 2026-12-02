"""Shared provider-credential contracts.

Pure module: no database, HTTP client or gateway imports. The plaintext key only
ever travels through ``ProviderCredential`` (write) and ``ResolvedCredential``
(internal resolution); both redact it in ``repr`` so it cannot reach a log line.
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator, model_validator


class ProviderId(StrEnum):
    GROQ = "groq"
    GEMINI = "gemini"
    OPENROUTER = "openrouter"
    NIM = "nim"
    LOCAL = "local"


class CredentialSource(StrEnum):
    """Where a resolved credential came from (resolution precedence)."""

    USER = "user"
    GLOBAL = "global"
    ENV = "env"


class ProviderCredential(BaseModel):
    """Write-only input for an upsert. The plaintext key is never returned.

    Hosted providers need ``api_key``. The ``local`` provider (Ollama, LM Studio,
    vLLM, any OpenAI-compatible server) needs ``base_url`` instead and may carry
    an optional key for servers that require a bearer token.
    """

    provider: ProviderId
    api_key: str | None = None
    base_url: str | None = Field(default=None, max_length=1024)
    model_alias: str | None = Field(default=None, max_length=255)
    enabled: bool = True

    @field_validator("api_key", "base_url")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def _check_provider_requirements(self) -> "ProviderCredential":
        if self.provider is ProviderId.LOCAL:
            if self.base_url is None:
                raise ValueError("base_url is required for the local provider")
            if not self.base_url.lower().startswith(("http://", "https://")):
                raise ValueError("base_url must start with http:// or https://")
        else:
            if self.api_key is None:
                raise ValueError("api_key is required")
            if self.base_url is not None:
                raise ValueError("base_url is only supported for the local provider")
        return self

    def __repr__(self) -> str:
        return (
            f"ProviderCredential(provider={self.provider.value!r}, "
            f"api_key={'***' if self.api_key else None!r}, base_url={self.base_url!r}, "
            f"model_alias={self.model_alias!r}, enabled={self.enabled!r})"
        )


class MaskedCredential(BaseModel):
    """Safe API view: no secret or ciphertext fields, by construction."""

    provider: ProviderId
    key_hint: str
    base_url: str | None = None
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

    def __repr__(self) -> str:
        return (
            f"ResolvedCredential(provider={self.provider.value!r}, api_key='***', "
            f"model_alias={self.model_alias!r}, source={self.source.value!r})"
        )


class CredentialMaterial(BaseModel):
    """One decrypted credential for internal resolution. Never serialise or log."""

    user_id: uuid.UUID | None
    provider: ProviderId
    api_key: str | None = None
    base_url: str | None = None
    enabled: bool = True

    def __repr__(self) -> str:
        return (
            f"CredentialMaterial(user_id={self.user_id!r}, provider={self.provider.value!r}, "
            f"api_key={'***' if self.api_key else None!r}, base_url={self.base_url!r}, "
            f"enabled={self.enabled!r})"
        )
