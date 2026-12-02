import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_request_mongo, require_admin
from app.api.v1.schemas.llm_access import UserAccessIn
from app.db.sqlalchemy import get_db
from app.llm_access import update_user_access
from app.models.user import User
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["admin"])

# Keyset pagination is opt-in; without these params the legacy JSON shape is returned.
_LIMIT = Query(default=None, ge=1, le=admin_service.MAX_PAGE_SIZE)
_CURSOR = Query(default=None, max_length=256)


@router.get("/overview")
async def overview(
    limit: int | None = _LIMIT,
    cursor: str | None = _CURSOR,
    days: int = Query(default=admin_service.WINDOW_DAYS, ge=1, le=365),
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    mongo: AsyncIOMotorDatabase = Depends(get_request_mongo),
):
    # Positional two-arg call keeps existing monkeypatch-based tests valid.
    if limit is None and cursor is None and days == admin_service.WINDOW_DAYS:
        return await admin_service.overview(db, mongo)
    try:
        return await admin_service.overview(db, mongo, limit=limit, cursor=cursor, days=days)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid cursor") from exc


@router.get("/users")
async def users(
    limit: int | None = _LIMIT,
    cursor: str | None = _CURSOR,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    mongo: AsyncIOMotorDatabase = Depends(get_request_mongo),
):
    if limit is None and cursor is None:
        return await admin_service.users_rollup(db, mongo)
    try:
        return await admin_service.users_rollup(db, mongo, limit=limit, cursor=cursor)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid cursor") from exc


@router.patch("/users/{user_id}")
async def update_user_access_route(
    user_id: uuid.UUID,
    body: UserAccessIn,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    mongo: AsyncIOMotorDatabase = Depends(get_request_mongo),
):
    """Mark a user paid and/or set their onboarding access. Admin accounts are 422."""
    access = await update_user_access(
        user_id, is_paid=body.is_paid, onboarding_access=body.onboarding_access
    )
    if access is None:
        raise HTTPException(status_code=404, detail="User not found")
    db.expire_all()
    result = await admin_service.user_detail(db, mongo, user_id)
    if result is None:
        raise HTTPException(status_code=404, detail="User not found")
    return result


@router.get("/users/{user_id}")
async def user_detail(
    user_id: uuid.UUID,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    mongo: AsyncIOMotorDatabase = Depends(get_request_mongo),
):
    result = await admin_service.user_detail(db, mongo, user_id)
    if result is None:
        raise HTTPException(status_code=404, detail="User not found")
    return result
