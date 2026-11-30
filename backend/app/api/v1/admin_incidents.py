"""Admin read API for resilience incidents."""

from typing import Literal

from fastapi import APIRouter, Depends

from app.api.deps import require_admin
from app.models.user import User
from app.resilience.incidents import Incident, list_incidents, summary

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/incidents/summary")
async def incident_summary(_admin: User = Depends(require_admin)) -> dict:
    return await summary()


@router.get("/incidents")
async def incident_list(
    status: Literal["open", "exhausted", "auto_resolved"] | None = None,
    module: str | None = None,
    limit: int = 50,
    _admin: User = Depends(require_admin),
) -> list[Incident]:
    return await list_incidents(status=status, module=module, limit=limit)
