import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.sqlalchemy import get_db
from app.models.user import User
from app.services import career_intelligence as career_intel
from app.services import feedback_service

router = APIRouter(tags=["feedback"])


@router.get("/sessions/{session_id}/report")
async def get_report(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    report = await feedback_service.get_report_for_session(db, user.id, session_id)
    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Report not ready — it is generated asynchronously after the interview",
        )
    return report


@router.get("/tracks/{track_id}/progression")
async def get_progression(
    track_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    is_admin = (user.email or "").strip().lower() in get_settings().admin_email_set
    result = await feedback_service.get_progression_for_track(
        db, user.id, track_id, is_admin=is_admin
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Track not found")
    return result


@router.get("/me/revision-due")
async def revision_due(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.interview.revision import due_concepts

    items = await due_concepts(db, user.id)
    return [item.model_dump(mode="json") for item in items]


@router.get("/me/assessments")
async def list_my_assessments(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Profile dashboard: completed interview reports owned by the current user."""
    return await feedback_service.list_assessments_for_user(db, user.id)


class CareerTarget(BaseModel):
    role: str = Field(max_length=120)
    requirements: list[str] = Field(default_factory=list, max_length=50)
    preferred: list[str] = Field(default_factory=list, max_length=50)
    description: str = Field(default="", max_length=20000)


@router.post("/me/career-intelligence/suggest")
async def suggest_requirements(body: CareerTarget, user: User = Depends(get_current_user)):
    from app.services.competency import requirement_draft

    return requirement_draft(body.role, body.description)


@router.put("/me/career-intelligence/target")
async def save_target(body: CareerTarget, request: Request, user: User = Depends(get_current_user)):
    from app.services import conversation_store
    from app.services.competency import key

    mongo_db = getattr(request.app.state, "mongo_db", None)
    if mongo_db is None:
        raise HTTPException(503, "Preferences store is unavailable.")
    role = " ".join(body.role.split())
    if not role:
        raise HTTPException(422, "Enter a target role.")
    items = {}
    preferred = {}
    for raw in [*body.preferred, *body.requirements]:
        name = " ".join(raw.split())
        if len(name) > 120:
            raise HTTPException(422, "Limit each requirement to 120 characters.")
        if name:
            bucket = items if raw in body.requirements else preferred
            bucket[key(name)] = name
    target = {"role": role, "requirements": list(items.values())}
    if preferred:
        target["preferred"] = [v for k, v in preferred.items() if k not in items]
    # Role edits replace the active alignment only. Interview evidence stays on the turns.
    await mongo_db[conversation_store.CONVERSATIONS].update_one(
        {"user_id": str(user.id)},
        {"$set": {"career_target": target}, "$setOnInsert": {"messages": []}},
        upsert=True,
    )
    return target


@router.get("/me/career-intelligence")
async def get_career_intelligence(
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Deterministic career readiness from stored evaluations (no LLM on load)."""
    mongo_db = getattr(request.app.state, "mongo_db", None)
    claim_seeds: list = []
    try:
        # Prefer cached vault readiness seeds when available (no forced LLM refresh).
        from app.services import readiness as readiness_service
        from app.services.vault_service import list_items

        items = await list_items(db, user.id)
        content_hash = readiness_service.vault_content_hash(items)
        cached = await readiness_service._cache_get(mongo_db, str(user.id), content_hash)
        if isinstance(cached, dict):
            claim_seeds = list(cached.get("claim_seeds") or [])[:12]
    except Exception:
        claim_seeds = []
    return await career_intel.get_career_intelligence_for_user(
        db, user.id, mongo_db=mongo_db, claim_seeds=claim_seeds
    )


@router.get("/tracks/{track_id}/weaknesses")
async def get_track_weaknesses(
    track_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Derived concept weaknesses for the track owner (empty when not enough data)."""
    result = await feedback_service.get_weaknesses_for_track(db, user.id, track_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Track not found")
    return result
