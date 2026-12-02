"""Admin settings endpoints (LLM access and web search configuration/probe)."""

from __future__ import annotations

from urllib.parse import urlparse

import httpx
import structlog
from fastapi import APIRouter, Body, Depends
from pydantic import BaseModel, Field, field_validator

from app.api.deps import require_admin
from app.api.v1.schemas.llm_access import LlmSettingsIO
from app.llm_access import (
    get_app_settings,
    get_free_onboarding,
    set_app_setting,
    set_free_onboarding,
)
from app.websearch import (
    DEFAULT_WEBSEARCH_ENABLED,
    DEFAULT_WEBSEARCH_MAX_RESULTS,
    DEFAULT_WEBSEARCH_URL,
    WEBSEARCH_ENABLED_KEY,
    WEBSEARCH_MAX_RESULTS_KEY,
    WEBSEARCH_URL_KEY,
)

log = structlog.get_logger(module="admin_settings")

router = APIRouter(
    prefix="/admin/settings",
    tags=["admin-settings"],
    dependencies=[Depends(require_admin)],
)

_TEST_TIMEOUT_S = 3.0


def _validate_http_url(value: str) -> str:
    cleaned = (value or "").strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("URL must use http:// or https:// with a valid host")
    return cleaned.rstrip("/")


class WebSearchSettingsIn(BaseModel):
    enabled: bool
    url: str
    max_results: int = Field(ge=1, le=10)

    @field_validator("url")
    @classmethod
    def _check_url(cls, v: str) -> str:
        return _validate_http_url(v)


class WebSearchSettingsOut(BaseModel):
    enabled: bool
    url: str
    max_results: int


class WebSearchTestIn(BaseModel):
    url: str | None = None

    @field_validator("url")
    @classmethod
    def _check_url(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _validate_http_url(v)


class WebSearchTestOut(BaseModel):
    ok: bool
    hits: int
    error: str | None = None


async def _load_websearch_settings() -> WebSearchSettingsOut:
    settings = await get_app_settings(
        (WEBSEARCH_ENABLED_KEY, WEBSEARCH_URL_KEY, WEBSEARCH_MAX_RESULTS_KEY)
    )
    raw_enabled = settings.get(WEBSEARCH_ENABLED_KEY, DEFAULT_WEBSEARCH_ENABLED)
    raw_url = settings.get(WEBSEARCH_URL_KEY, DEFAULT_WEBSEARCH_URL)
    raw_max = settings.get(WEBSEARCH_MAX_RESULTS_KEY, DEFAULT_WEBSEARCH_MAX_RESULTS)

    enabled = raw_enabled if isinstance(raw_enabled, bool) else DEFAULT_WEBSEARCH_ENABLED
    url = (
        raw_url.strip().rstrip("/")
        if isinstance(raw_url, str) and raw_url.strip().startswith(("http://", "https://"))
        else DEFAULT_WEBSEARCH_URL
    )
    max_results = (
        raw_max
        if isinstance(raw_max, int) and not isinstance(raw_max, bool) and 1 <= raw_max <= 10
        else DEFAULT_WEBSEARCH_MAX_RESULTS
    )
    return WebSearchSettingsOut(enabled=enabled, url=url, max_results=max_results)


@router.get("/llm", response_model=LlmSettingsIO)
async def get_llm_settings():
    return LlmSettingsIO(free_onboarding_enabled=await get_free_onboarding())


@router.put("/llm", response_model=LlmSettingsIO)
async def put_llm_settings(body: LlmSettingsIO):
    """Turn free onboarding on admin keys on or off (new users can try the product)."""
    return LlmSettingsIO(
        free_onboarding_enabled=await set_free_onboarding(body.free_onboarding_enabled)
    )


@router.get("/websearch", response_model=WebSearchSettingsOut)
async def get_websearch_settings() -> WebSearchSettingsOut:
    return await _load_websearch_settings()


@router.put("/websearch", response_model=WebSearchSettingsOut)
async def update_websearch_settings(body: WebSearchSettingsIn) -> WebSearchSettingsOut:
    await set_app_setting(WEBSEARCH_ENABLED_KEY, body.enabled)
    await set_app_setting(WEBSEARCH_URL_KEY, body.url)
    await set_app_setting(WEBSEARCH_MAX_RESULTS_KEY, body.max_results)
    return WebSearchSettingsOut(
        enabled=body.enabled,
        url=body.url,
        max_results=body.max_results,
    )


_TEST_BODY = Body(default=None)


@router.post("/websearch/test", response_model=WebSearchTestOut)
async def test_websearch_settings(
    body: WebSearchTestIn | None = _TEST_BODY,
) -> WebSearchTestOut:
    current = await _load_websearch_settings()
    target_url = body.url if body is not None and body.url else current.url
    try:
        async with httpx.AsyncClient(timeout=_TEST_TIMEOUT_S) as client:
            resp = await client.get(
                f"{target_url}/search",
                params={"q": "python", "format": "json"},
            )
            resp.raise_for_status()
            data = resp.json()
        raw_results = data.get("results") if isinstance(data, dict) else None
        hits = len(raw_results) if isinstance(raw_results, list) else 0
        return WebSearchTestOut(ok=True, hits=hits, error=None)
    except Exception as exc:  # noqa: BLE001 — return class-name-only probe failure
        log.warning("websearch_probe_failed", error_class=exc.__class__.__name__)
        return WebSearchTestOut(ok=False, hits=0, error=exc.__class__.__name__)
