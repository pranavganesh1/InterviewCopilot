"""Request bodies for model orders and access controls. Responses reuse llm_access views."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.llm_access import (
    MAX_ORDER_ENTRIES,
    AdminOrderView,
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


class ReindexOut(BaseModel):
    """State of the embedding reindex as decided by the backend (``idle`` = never run)."""

    status: str = "idle"  # idle | pending | running | done | failed | skipped
    target: str | None = None
    stored: int = 0
    attempts: int = 0
    error: str | None = None
    updated_at: str | None = None


class AdminOrderOut(AdminOrderView):
    reindex: ReindexOut = ReindexOut()
