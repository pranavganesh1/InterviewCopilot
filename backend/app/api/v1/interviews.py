import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.v1.schemas.interviews import (
    CloseEmptyResult,
    OpenSessionPage,
    OpenSessionResult,
    OpenSessionRow,
    SessionWithTurn,
    SessionWithTurns,
    TurnResult,
)
from app.core.idempotency import run_idempotent
from app.core.pagination import paginate
from app.db.sqlalchemy import get_db
from app.gateway.llm import LLMGatewayError, gateway_error_detail, gateway_http_status
from app.limits import PolicyName, rate_limit
from app.llm.budget import BudgetExhausted, budget_state, open_budget_incident
from app.models.user import User
from app.services import interview_service

router = APIRouter(tags=["interviews"])


@router.get("/config/public")
async def public_config() -> dict:
    from app.flags import Flag, is_enabled

    return {"streaming": is_enabled(Flag.STREAMING)}


class IntegrityIn(BaseModel):
    paste_count: int = 0
    chars_pasted: int = 0
    ms_to_first_key: int = 0
    ms_to_submit: int = 0


class SubmitAnswer(BaseModel):
    answer: str = Field(min_length=1, max_length=20000)
    expected_turn_index: int | None = Field(default=None, ge=1, le=2_147_483_647)
    integrity: IntegrityIn | None = None

    @field_validator("answer")
    @classmethod
    def nonempty_answer(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("An answer is required")
        return value  # Preserve indentation and exact evidence offsets.


class AssessmentFocus(BaseModel):
    domain: Literal["technical", "practical", "professional"]
    name: str = Field(min_length=1, max_length=255, pattern=r"^[^\r\n]+$")


class CreateSession(BaseModel):
    assessment: AssessmentFocus | None = None
    mode: Literal["strict", "guided"] = "strict"
    duration_minutes: int = Field(default=60, ge=15, le=240)
    use_resume: bool = False
    include_vault_topics: bool = False
    focus_weak: bool = False
    defense_mode: bool = False
    persona_id: str = "balanced"
    claim_seeds: list[dict] = Field(default_factory=list, max_length=24)


@router.get(
    "/me/open-sessions",
    response_model=list[OpenSessionRow] | OpenSessionPage,
)
async def list_my_open_sessions(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int | None = Query(default=None, ge=1, le=200),
    cursor: str | None = Query(default=None),
):
    """Dashboard: unfinished interviews across the current user's tracks.

    `limit` alone keeps the legacy array (it already capped the list). A cursor
    returns `{items, next_cursor}`.
    """
    rows = await interview_service.list_open_sessions_for_user(
        db, user, limit=None if cursor else limit
    )
    if cursor:
        return paginate(rows, limit=limit, cursor=cursor)
    return rows


@router.get("/tracks/{track_id}/open-session", response_model=OpenSessionResult)
async def open_session(
    track_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=50),
):
    """Open sessions on this track (newest first). `session` is the newest.

    Nothing else can discover them: the track payload does not include sessions.
    """
    result = await interview_service.get_open_session(db, user, track_id, limit=limit)
    if result is None:
        raise HTTPException(status_code=404, detail="Track not found")
    return result


@router.post(
    "/tracks/{track_id}/close-empty-sessions",
    response_model=CloseEmptyResult,
)
async def close_empty_sessions(
    track_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Abort open interviews on this track that have 0 answered turns."""
    try:
        return await interview_service.close_empty_sessions_for_track(db, user, track_id)
    except LookupError as exc:
        if str(exc) == "track_not_found":
            raise HTTPException(status_code=404, detail="Track not found") from None
        raise


@router.post("/tracks/{track_id}/sessions", status_code=201, response_model=SessionWithTurn)
async def start_session(
    track_id: uuid.UUID,
    request: Request,
    body: CreateSession | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        state = await budget_state(str(user.id), getattr(request.app.state, "mongo_db", None))
        if state != "ok":
            await open_budget_incident(str(user.id), state)
        if state == "exhausted":
            raise BudgetExhausted("daily_limit_reached")
        return await run_idempotent(
            request,
            user,
            201,
            lambda: interview_service.start_session(
                db,
                user,
                track_id,
                mode=(body.mode if body else "strict"),
                duration_minutes=(body.duration_minutes if body else 60),
                use_resume=bool(body.use_resume) if body else False,
                include_vault_topics=bool(body.include_vault_topics) if body else False,
                focus_weak=bool(body.focus_weak) if body else False,
                defense_mode=bool(body.defense_mode) if body else False,
                persona_id=(body.persona_id if body else "balanced"),
                claim_seeds=(body.claim_seeds if body else None),
                assessment=body.assessment.model_dump() if body and body.assessment else None,
                mongo_db=getattr(request.app.state, "mongo_db", None),
                request_id=request.headers.get("x-request-id"),
            ),
        )
    except BudgetExhausted:
        raise HTTPException(status_code=429, detail="daily_limit_reached") from None
    except LLMGatewayError as exc:
        raise HTTPException(
            status_code=gateway_http_status(exc),
            detail=gateway_error_detail(exc),
        ) from exc
    except LookupError as exc:
        detail = {
            "track_not_found": ("Track not found", 404),
            "brief_not_found": ("Track has no Interview Brief yet", 409),
        }.get(str(exc), ("Not found", 404))
        raise HTTPException(status_code=detail[1], detail=detail[0]) from None
    except ValueError as exc:
        if body and body.assessment:
            raise HTTPException(
                422, "Select an available competency and a strict interview with an unused prompt."
            ) from None
        if str(exc) == "invalid_mode":
            raise HTTPException(
                status_code=422, detail="mode must be 'strict' or 'guided'"
            ) from None
        if str(exc) == "invalid_persona":
            raise HTTPException(
                status_code=422,
                detail="persona_id must be one of: balanced, architect, hiring_manager, academic",
            ) from None
        raise
    except PermissionError as exc:
        if str(exc) == "guided_locked":
            raise HTTPException(
                status_code=403,
                detail="Guided mode is locked until progression policy unlocks it",
            ) from None
        if str(exc) == "track_archived":
            raise HTTPException(
                status_code=409,
                detail="This track is archived. Restore it before starting an interview.",
            ) from None
        if str(exc) == "open_session_in_progress":
            raise HTTPException(
                status_code=409,
                detail="An unfinished interview already has answers. Resume or finish it first.",
            ) from None
        raise


@router.post("/sessions/{session_id}/abort")
async def abort_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Close an unfinished session without scoring (rows kept)."""
    result = await interview_service.abort_session(db, user, session_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return result


@router.get("/sessions/{session_id}/summary")
async def session_summary(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Concept confidence for a completed guided explorative session."""
    from app.interview.turn_engine import summary_for_session
    from app.models.interview import InterviewSession

    session = await db.get(InterviewSession, session_id)
    available = (
        session is not None
        and session.user_id == user.id
        and session.status == "completed"
        and session.mode == "guided"
        and session.engine == "explorative"
    )
    if not available:
        raise HTTPException(status_code=404, detail="summary_unavailable")
    summary = await summary_for_session(db, session)
    return summary.model_dump(mode="json")


@router.get("/sessions/{session_id}", response_model=SessionWithTurns)
async def get_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await interview_service.get_session(db, user, session_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return result


@router.post(
    "/sessions/{session_id}/turns",
    response_model=TurnResult,
    dependencies=[Depends(rate_limit(PolicyName.TURN_SUBMIT))],
)
async def submit_turn(
    session_id: uuid.UUID,
    body: SubmitAnswer,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await run_idempotent(
            request,
            user,
            200,
            lambda: interview_service.submit_answer(
                db,
                user,
                session_id,
                body.answer,
                expected_turn_index=body.expected_turn_index,
                nc=getattr(request.app.state, "nats", None),
                mongo_db=getattr(request.app.state, "mongo_db", None),
                integrity=None if body.integrity is None else body.integrity.model_dump(),
            ),
        )
    except interview_service.InterviewRetryableError as exc:
        return JSONResponse(
            status_code=503,
            content={"detail": "turn_retryable", "retry_after": exc.retry_after},
        )
    except LLMGatewayError as exc:
        raise HTTPException(
            status_code=gateway_http_status(exc),
            detail=gateway_error_detail(exc),
        ) from exc
    except LookupError as exc:
        if str(exc) == "turn_conflict":
            raise HTTPException(status_code=409, detail="turn_conflict") from None
        if str(exc) == "deadline_passed":
            raise HTTPException(
                status_code=409,
                detail="The interview deadline has passed",
            ) from None
        if str(exc) == "no_open_question":
            raise HTTPException(
                status_code=409, detail="No open question — session not active"
            ) from None
        if str(exc) == "session_not_active":
            raise HTTPException(status_code=409, detail="Session is not active") from None
        raise HTTPException(status_code=404, detail="Session not found") from None


@router.post("/sessions/{session_id}/turns/stream")
async def submit_turn_stream(
    session_id: uuid.UUID,
    body: SubmitAnswer,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Commit the turn, then type the next question. Disconnects do not roll it back."""
    from app.streaming import error_event, question_text, turn_events

    try:
        payload = await run_idempotent(
            request,
            user,
            200,
            lambda: interview_service.submit_answer(
                db,
                user,
                session_id,
                body.answer,
                expected_turn_index=body.expected_turn_index,
                nc=getattr(request.app.state, "nats", None),
                mongo_db=getattr(request.app.state, "mongo_db", None),
                integrity=None if body.integrity is None else body.integrity.model_dump(),
            ),
        )
    except interview_service.InterviewRetryableError as exc:
        retry_after = exc.retry_after

        async def errors():
            yield error_event("turn_retryable", retry_after)

        return StreamingResponse(errors(), media_type="text/event-stream")
    except LookupError as exc:
        if str(exc) in {
            "turn_conflict",
            "no_open_question",
            "session_not_active",
            "deadline_passed",
        }:
            raise HTTPException(status_code=409, detail=str(exc)) from None
        raise HTTPException(status_code=404, detail="Session not found") from None
    except LLMGatewayError as exc:
        raise HTTPException(
            status_code=gateway_http_status(exc), detail=gateway_error_detail(exc)
        ) from exc

    async def events():
        async for part in turn_events(payload, question=question_text(payload)):
            yield part

    return StreamingResponse(events(), media_type="text/event-stream")


@router.post("/sessions/{session_id}/assistance")
async def request_assistance(
    session_id: uuid.UUID,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await run_idempotent(
            request,
            user,
            200,
            lambda: interview_service.request_assistance(db, user, session_id),
        )
    except LLMGatewayError as exc:
        raise HTTPException(
            status_code=gateway_http_status(exc),
            detail=gateway_error_detail(exc),
        ) from exc
    except LookupError as exc:
        detail = {
            "session_not_found": ("Session not found", 404),
            "session_not_active": ("Session is not active", 409),
            "no_open_question": ("No open question — assistance unavailable", 409),
            "assistance_exhausted": ("Maximum assistance level already granted", 409),
        }.get(str(exc), ("Not found", 404))
        raise HTTPException(status_code=detail[1], detail=detail[0]) from None
    except PermissionError as exc:
        if str(exc) == "assistance_not_allowed":
            raise HTTPException(
                status_code=403,
                detail="Assistance is only available in Guided mode",
            ) from None
        raise


@router.post("/sessions/{session_id}/complete")
async def complete_session(
    session_id: uuid.UUID,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    async def _produce():
        result = await interview_service.complete_session(
            db, user, session_id, nc=getattr(request.app.state, "nats", None)
        )
        if result is None:
            raise HTTPException(status_code=404, detail="Session not found")
        return result

    return await run_idempotent(request, user, 200, _produce)


class SessionState(BaseModel):
    session: dict
    current_turn: dict | None = None
    answered_turns: list[dict]
    progress: dict
    mode: str
    persona: str | None = None


@router.get("/sessions/{session_id}/state", response_model=SessionState)
async def session_state(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await interview_service.get_session(db, user, session_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Session not found")
    session = result["session"]
    turns = result["turns"]
    answered = [turn for turn in turns if turn.get("answer") is not None]
    current = next((turn for turn in reversed(turns) if turn.get("answer") is None), None)
    max_turns = int(session.get("max_turns") or 0)
    return {
        "session": session,
        "current_turn": current,
        "answered_turns": answered,
        "progress": {
            "question_index": (current or {}).get("turn_index") or (len(answered) + 1),
            "remaining_turns": max(0, max_turns - len(answered)),
            "minutes_remaining": None,
        },
        "mode": session.get("mode") or "",
        "persona": session.get("persona_id"),
    }
