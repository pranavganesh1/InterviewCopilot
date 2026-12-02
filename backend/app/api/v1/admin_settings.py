"""Admin-only application settings that steer LLM access."""

from fastapi import APIRouter, Depends

from app.api.deps import require_admin
from app.api.v1.schemas.llm_access import LlmSettingsIO
from app.llm_access import get_free_onboarding, set_free_onboarding

router = APIRouter(
    prefix="/admin/settings", tags=["admin-settings"], dependencies=[Depends(require_admin)]
)


@router.get("/llm", response_model=LlmSettingsIO)
async def get_llm_settings():
    return LlmSettingsIO(free_onboarding_enabled=await get_free_onboarding())


@router.put("/llm", response_model=LlmSettingsIO)
async def put_llm_settings(body: LlmSettingsIO):
    """Turn free onboarding on admin keys on or off (new users can try the product)."""
    return LlmSettingsIO(
        free_onboarding_enabled=await set_free_onboarding(body.free_onboarding_enabled)
    )
