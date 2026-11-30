import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_request_mongo, require_admin
from app.core.pagination import paginate
from app.db.sqlalchemy import get_db
from app.models.user import User
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview")
async def overview(
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    mongo: AsyncIOMotorDatabase = Depends(get_request_mongo),
):
    return await admin_service.overview(db, mongo)


@router.get("/users")
async def users(
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    mongo: AsyncIOMotorDatabase = Depends(get_request_mongo),
    limit: int | None = Query(default=None, ge=1, le=200),
    cursor: str | None = Query(default=None),
):
    rows = await admin_service.users_rollup(db, mongo)
    return paginate(rows, limit=limit, cursor=cursor)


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
