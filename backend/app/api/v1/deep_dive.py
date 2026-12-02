"""Deep-dive lifecycle routes. Public path is /api/v1/onboarding/deep-dive."""

from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_request_mongo
from app.db.sqlalchemy import get_db
from app.models.user import User
from app.onboarding.deep_dive._lifecycle import (
    DeepDiveStart,
    DeepDiveStatus,
    dismiss,
    skip,
    start,
    status,
)

router = APIRouter(prefix="/onboarding/deep-dive", tags=["onboarding"])


@router.get("/status", response_model=DeepDiveStatus)
async def deep_dive_status(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    mongo: AsyncIOMotorDatabase = Depends(get_request_mongo),
) -> DeepDiveStatus:
    return await status(db, mongo, user)


@router.post("/start", response_model=DeepDiveStart)
async def deep_dive_start(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    mongo: AsyncIOMotorDatabase = Depends(get_request_mongo),
) -> DeepDiveStart:
    return await start(db, mongo, user)


@router.post("/skip", response_model=DeepDiveStatus)
async def deep_dive_skip(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    mongo: AsyncIOMotorDatabase = Depends(get_request_mongo),
) -> DeepDiveStatus:
    return await skip(db, mongo, user)


@router.post("/dismiss-prompt", response_model=DeepDiveStatus)
async def deep_dive_dismiss(
    user: User = Depends(get_current_user),
    mongo: AsyncIOMotorDatabase = Depends(get_request_mongo),
) -> DeepDiveStatus:
    return await dismiss(mongo, user)
