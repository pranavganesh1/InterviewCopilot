"""Shared contracts for LLM access resolution. Pure: no I/O imports."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.core.errors import AppError
from app.providers import ProviderId

Purpose = Literal["default", "onboarding", "background"]
Source = Literal["user", "admin"]

OnboardingAccess = Literal["default", "allowed", "blocked"]

# A JSON value an admin setting may hold (bools and ints included).
AppSettingValue = bool | int | float | str | list | dict

_USER_MESSAGE = "No AI model is configured for your account. Add a key in Profile → AI providers."
_ADMIN_MESSAGE = "No AI model is configured. An admin must add providers in Admin → Providers."


class OrderEntry(BaseModel):
    """One row of a model order: a provider, a model id and an on/off switch."""

    provider: ProviderId
    model: str
    enabled: bool = True


class EmbeddingChoice(BaseModel):
    """The embedding model chosen on the admin order row."""

    provider: ProviderId
    model: str


class KeyMaterial(BaseModel):
    """Stored credential for one (scope, provider). Never log or serialise."""

    model_config = ConfigDict(frozen=True)

    api_key: str | None = None
    base_url: str | None = None

    def __repr__(self) -> str:
        return (
            f"KeyMaterial(api_key={'***' if self.api_key else None!r}, base_url={self.base_url!r})"
        )


class ResolvedEntry(BaseModel):
    """One usable model route. ``api_key`` is plaintext: internal use only."""

    provider: str
    litellm_model: str
    api_key: str | None = None
    api_base: str | None = None
    source: Source

    def __repr__(self) -> str:
        return (
            f"ResolvedEntry(provider={self.provider!r}, litellm_model={self.litellm_model!r}, "
            f"api_key={'***' if self.api_key else None!r}, api_base={self.api_base!r}, "
            f"source={self.source!r})"
        )


class AccessProfile(BaseModel):
    """Who is asking. ``user_id=None`` is a system call (admin keys and order)."""

    user_id: UUID | None
    is_admin: bool = False
    is_paid: bool = False
    onboarding_access: OnboardingAccess = "default"


class AccessDecision(BaseModel):
    """Decided access values. The backend owns these rules; clients only display them.

    ``may_use_admin_keys``: admin keys back every purpose (admins and paid users).
    ``onboarding_uses_admin_keys``: onboarding may fall back to admin keys when the
    user has no key of their own (admins; or not blocked and free onboarding is on
    or the user is explicitly allowed). Blocked users can still onboard on their
    own key.
    """

    is_admin: bool
    is_paid: bool
    onboarding_access: OnboardingAccess
    may_use_admin_keys: bool
    onboarding_uses_admin_keys: bool


class LlmNotConfigured(AppError):
    """No usable model for this caller (typed so the API returns a 409)."""

    def __init__(self, *, admin_side: bool = False) -> None:
        super().__init__(
            code="llm_not_configured",
            message=_ADMIN_MESSAGE if admin_side else _USER_MESSAGE,
            status_code=409,
        )
