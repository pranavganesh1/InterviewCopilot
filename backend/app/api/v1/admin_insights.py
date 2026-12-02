"""Admin provider stats and per-session interview intelligence."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin import (
    MasteryRow,
    ProviderStat,
    QualityReport,
    SessionInsight,
    SessionPage,
    provider_stats,
    quality_series,
    session_insight,
    sessions_overview,
    user_mastery,
)
from app.api.deps import require_admin
from app.db.sqlalchemy import get_db
from app.models.user import User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/insights/quality", response_model=QualityReport)
async def insights_quality(
    days: int = Query(default=30, ge=1, le=365),
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> QualityReport:
    return await quality_series(db, days=days)


@router.get("/insights/providers", response_model=list[ProviderStat])
async def insights_providers(
    days: int = Query(default=7, ge=1, le=90),
    _admin: User = Depends(require_admin),
) -> list[ProviderStat]:
    return await provider_stats(days=days)


@router.get("/insights/sessions", response_model=SessionPage)
async def insights_sessions(
    days: int = Query(default=30, ge=1, le=365),
    limit: int = Query(default=50, ge=1, le=200),
    cursor: str | None = None,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> SessionPage:
    return await sessions_overview(db, days=days, limit=limit, cursor=cursor)


@router.get("/insights/sessions/{session_id}", response_model=SessionInsight)
async def insights_session(
    session_id: uuid.UUID,
    request: Request,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> SessionInsight:
    insight = await session_insight(db, getattr(request.app.state, "mongo_db", None), session_id)
    if insight is None:
        raise HTTPException(status_code=404, detail="session_not_found")
    return insight


@router.get("/insights/users/{user_id}/mastery", response_model=list[MasteryRow])
async def insights_mastery(
    user_id: uuid.UUID,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> list[MasteryRow]:
    return await user_mastery(db, user_id)
