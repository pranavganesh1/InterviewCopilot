"""Start, skip, and resume-upload lifecycle for a deep-dive run."""

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics import emit
from app.flags import Flag, is_enabled
from app.notifications import Notification, notify
from app.onboarding.deep_dive._plan import build_plan, next_question_target
from app.onboarding.deep_dive._store import (
    get_active,
    mark_prompt_dismissed,
    prompt_state,
    save,
    set_latest_resume,
    supersede_active,
)
from app.onboarding.deep_dive._turn import FACET_QUESTION_TEMPLATES, GENERAL_QUESTIONS
from app.onboarding.deep_dive.contracts import DeepDiveRun
from app.services.conversation_store import activate_conversation, start_new_conversation
from app.services.vault_service import list_items


class ActiveRunView(BaseModel):
    run_id: str
    progress: dict
    current_item_title: str | None


class DeepDiveStatus(BaseModel):
    prompt: str
    active_run: ActiveRunView | None


class DeepDiveStart(BaseModel):
    run_id: str
    conversation_id: str
    first_message: str


def require_deep_dive() -> None:
    if not is_enabled(Flag.DEEP_DIVE):
        raise HTTPException(status_code=404, detail="Not found")


def _progress(run: DeepDiveRun) -> dict:
    if run.general_mode:
        return {"done": 0, "total": len(GENERAL_QUESTIONS)}
    done = sum(1 for item in run.items if item.status in {"done", "skipped"})
    return {"done": done, "total": len(run.items)}


def _first_question(run: DeepDiveRun) -> str:
    if run.general_mode:
        return GENERAL_QUESTIONS[0]
    item, facet = next_question_target(run)
    if item is None or facet is None:
        return GENERAL_QUESTIONS[0]
    return FACET_QUESTION_TEMPLATES[facet].format(title=item.title)


def _view(run: DeepDiveRun) -> ActiveRunView:
    title = next((item.title for item in run.items if item.status in {"active", "pending"}), None)
    return ActiveRunView(run_id=run.run_id, progress=_progress(run), current_item_title=title)


async def status(db: AsyncSession, mongo_db, user) -> DeepDiveStatus:
    require_deep_dive()
    uid = str(user.id)
    run = await get_active(mongo_db, uid)
    return DeepDiveStatus(
        prompt=await prompt_state(mongo_db, uid), active_run=_view(run) if run else None
    )


async def start(db: AsyncSession, mongo_db, user) -> DeepDiveStart:
    require_deep_dive()
    uid = str(user.id)
    active = await get_active(mongo_db, uid)
    if active and await activate_conversation(mongo_db, uid, active.conversation_id):
        return DeepDiveStart(
            run_id=active.run_id,
            conversation_id=active.conversation_id,
            first_message=_first_question(active),
        )
    await supersede_active(mongo_db, uid)
    rows = await list_items(db, user.id)
    planned, general = build_plan(
        [
            {
                "id": str(row.id),
                "category": row.category,
                "title": row.title,
                "details": row.details or {},
                "updated_at": row.updated_at.isoformat() if row.updated_at else "",
            }
            for row in rows
        ]
    )
    run = DeepDiveRun(
        run_id=str(uuid.uuid4()),
        user_id=uid,
        conversation_id="",
        items=planned,
        general_mode=general,
        status="active",
        created_at=datetime.now(UTC),
    )
    first = _first_question(run)
    opened = await start_new_conversation(
        mongo_db,
        uid,
        title="Deep dive",
        reason="deep_dive",
        welcome=first,
    )
    run.conversation_id = opened["conversation_id"]
    await save(mongo_db, run)
    return DeepDiveStart(
        run_id=run.run_id,
        conversation_id=run.conversation_id,
        first_message=first,
    )


async def skip(db: AsyncSession, mongo_db, user) -> DeepDiveStatus:
    del db
    require_deep_dive()
    uid = str(user.id)
    run = await get_active(mongo_db, uid)
    if run is not None:
        run.status = "skipped"
        run.completed_at = datetime.now(UTC)
        await save(mongo_db, run)
    await mark_prompt_dismissed(mongo_db, uid)
    return DeepDiveStatus(prompt="hidden", active_run=None)


async def dismiss(mongo_db, user) -> DeepDiveStatus:
    require_deep_dive()
    uid = str(user.id)
    await mark_prompt_dismissed(mongo_db, uid)
    run = await get_active(mongo_db, uid)
    return DeepDiveStatus(prompt="hidden", active_run=_view(run) if run else None)


async def on_resume_processed(mongo_db, user_id: str, resume_id: str) -> None:
    if not is_enabled(Flag.DEEP_DIVE):
        return
    await supersede_active(mongo_db, str(user_id))
    await set_latest_resume(mongo_db, str(user_id), resume_id)
    emit("onboarding_deep_dive_item", user_id=str(user_id), facet="resume", category="resume")
    await notify(
        Notification(
            user_id=str(user_id),
            kind="deep_dive_reminder",
            data={"resume_id": resume_id},
        )
    )
