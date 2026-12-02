"""Request bodies for model orders and access controls. Responses reuse llm_access views."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.llm_access import (
    MAX_ORDER_ENTRIES,
    EmbeddingChoice,
    OnboardingAccess,
    OrderEntry,
)
from app.providers import ProviderId


class OrderEntryIn(BaseModel):
    provider: ProviderId
    model: str = Field(min_length=1, max_length=200)
    enabled: bool = True

    @field_validator("model")
    @classmethod
    def _trim(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("model must not be blank")
        return cleaned

    def to_entry(self) -> OrderEntry:
        return OrderEntry(provider=self.provider, model=self.model, enabled=self.enabled)


class OrderIn(BaseModel):
    entries: list[OrderEntryIn] = Field(max_length=MAX_ORDER_ENTRIES)


class AdminOrderIn(OrderIn):
    # Omit to keep the current embedding model.
    embedding: EmbeddingChoice | None = None


class LlmSettingsIO(BaseModel):
    free_onboarding_enabled: bool


class UserAccessIn(BaseModel):
    is_paid: bool | None = None
    onboarding_access: OnboardingAccess | None = None
