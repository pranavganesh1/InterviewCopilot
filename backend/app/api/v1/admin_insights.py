"""Admin provider stats."""

from fastapi import APIRouter, Depends, Query

from app.admin import ProviderStat, provider_stats
from app.api.deps import require_admin
from app.models.user import User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/insights/providers", response_model=list[ProviderStat])
async def insights_providers(
    days: int = Query(default=7, ge=1, le=90),
    _admin: User = Depends(require_admin),
) -> list[ProviderStat]:
    return await provider_stats(days=days)
