"""Read-only admin view of feature flags."""

from fastapi import APIRouter, Depends

from app.api.deps import require_admin
from app.flags import all_flags
from app.models.user import User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/flags")
async def list_flags(_admin: User = Depends(require_admin)) -> dict[str, bool]:
    return all_flags()
