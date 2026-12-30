import contextlib
import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.question_quality import subject_problem
from app.agents.track_creator import build_track_creator_graph
from app.core.logging import get_logger
from app.llm_access import LlmNotConfigured
from app.models.concept import ConceptNodeRow
from app.models.interview import InterviewSession
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.services.vault_service import vault_summary
from app.websearch import notes_block, search, track_query

log = get_logger(__name__)


async def run_track_creator_turn(**kwargs):
    from app.agents.track_creator import run_track_creator_turn as _run

    return await _run(**kwargs)


async def run_bank_builder_turn(**kwargs):
    from app.agents.track_creator import run_bank_builder_turn as _run

    return await _run(**kwargs)


async def run_bank_judge_turn(**kwargs):
    from app.agents.track_creator import run_bank_judge_turn as _run

    return await _run(**kwargs)


async def run_bank_regeneration_turn(**kwargs):
    from app.agents.track_creator import run_bank_builder_turn as _run

    return await _run(**kwargs)


async def build_track_creator_brief(
    *,
    objective: dict,
    vault_summary: list[dict],
    meta: dict | None = None,
    candidate_intelligence: dict | None = None,
    user_id: uuid.UUID | None = None,
    web_notes: str = "",
) -> dict:
    """Author the brief + validated question bank (no DB). Testable in isolation.

    Optional ``candidate_intelligence`` is a compact prep context (not the full
    snapshot) so authoring can respect goals, selected projects, and prior
    track evidence without inventing vault facts.
    """
    problem = subject_problem(str(objective.get("subject") or ""))
    if problem:
        return {
            "summary": problem,
            "clarification_message": problem,
            "preparation_plan": [],
            "competencies": [],
            "question_areas": [],
            "candidate_angle_notes": "",
            "question_bank": [],
        }
    graph = build_track_creator_graph(
        turn_runner=run_track_creator_turn,
        bank_runner=run_bank_builder_turn,
        judge_runner=run_bank_judge_turn,
        regen_runner=run_bank_regeneration_turn,
    )
    state: dict = {
        "objective": objective,
        "vault_summary": vault_summary,
        "meta": meta or {},
        "candidate_intelligence": candidate_intelligence,
        "user_id": user_id,
    }
    if web_notes:
        state["web_notes"] = web_notes
    result = await graph.ainvoke(state)
    return result["brief"]


async def create_track_with_brief(
    db: AsyncSession,
    user: User,
    *,
    track_type: str,
    subject: str,
    company: str | None = None,
    jd_text: str | None = None,
) -> dict:
    # Async authoring: the track saves instantly with brief_status "authoring";
    # the worker fills the brief via NATS (no browser timeouts, and free-tier
    # TPM windows are respected by the worker's retry pacing).
    track = Track(
        user_id=user.id,
        track_type=track_type,
        subject=subject,
        company=company,
        jd_text=jd_text,
        brief_status="authoring",
    )
    db.add(track)
    await db.commit()
    await db.refresh(track)
    # Dispatch the authoring job so the worker picks it up immediately
    # instead of waiting for the periodic catch-up poll.
    from app.services.events import publish_track_authoring_job

    await publish_track_authoring_job(track.id, user.id)
    return {"track": _track_dict(track), "brief": None}


async def author_brief_for_track(db: AsyncSession, track_id: uuid.UUID) -> dict | None:
    """Worker path: author the brief for an existing track.

    Marks brief_status ready. A failure leaves it authoring and raises so the
    healer can retry. An owner with no usable model is not a failure: the track
    stops at ``needs_key`` (terminal for the healer) and
    ``llm_access.requeue_needs_key`` resumes it when a key is saved. Returns
    {"brief": ...}, {"needs_key": True}, or None if the track vanished.
    """
    track = await db.get(Track, track_id)
    if track is None:
        return None

    # Skip if already authored (idempotent — catch-up may re-queue a track
    # that the NATS consumer already processed).
    if track.brief_status == "ready":
        return None

    objective = {
        "track_type": track.track_type,
        "subject": track.subject,
        "company": track.company,
        "jd_text": track.jd_text,
    }
    prep_context = None
    try:
        from app.services.candidate_intelligence import (
            build_interview_prep_context,
            compact_brief_authoring_context,
            get_candidate_intelligence_for_user,
        )

        snapshot = await get_candidate_intelligence_for_user(db, track.user_id)
        prep_context = compact_brief_authoring_context(
            build_interview_prep_context(
                snapshot,
                track_id=str(track.id),
                track_subject=str(track.subject or ""),
            )
        )
    except Exception:  # noqa: BLE001 — authoring continues with vault only
        prep_context = None
    from app.interview.concept_graph import author_concept_graph, index_graph_vectors, save_graph

    try:
        query = track_query(track)
        web_notes = notes_block(await search(query)) if query else ""
        note_kwargs = {"web_notes": web_notes} if web_notes else {}
        content = await build_track_creator_brief(
            objective=objective,
            vault_summary=await vault_summary(db, track.user_id),
            meta={"user_id": str(track.user_id), "track_id": str(track.id)},
            candidate_intelligence=prep_context,
            user_id=track.user_id,
            **note_kwargs,
        )
        graph = await author_concept_graph(content, track, prep_context, **note_kwargs)
    except LlmNotConfigured:
        await db.rollback()
        track = await db.get(Track, track_id)
        if track is not None:
            track.brief_status = "needs_key"
            await db.commit()
        log.info("brief_authoring_needs_key", track_id=str(track_id))
        return {"needs_key": True}
    except Exception:
        await db.rollback()
        raise

    content = {**content, "concept_graph": graph.model_dump(mode="json", by_alias=True)}
    brief = InterviewBrief(track_id=track.id, version=1, content=content)
    db.add(brief)
    await db.flush()
    await save_graph(db, track.id, brief.id, graph)
    track.brief_status = "ready"
    track.graph_status = "ready"
    await db.commit()
    await db.refresh(brief)
    with contextlib.suppress(Exception):
        await index_graph_vectors(track.id, graph, user_id=track.user_id)
    return {"brief": _brief_dict(brief)}


async def reauthor_brief(db: AsyncSession, user: User, track_id: uuid.UUID) -> dict | None:
    """Reset a failed brief back to 'authoring' and dispatch a new authoring job.

    Returns {"track": ...} or None if the track doesn't exist / isn't owned.
    """
    track = await _owned_track(db, user, track_id)
    if track is None:
        return None
    if track.brief_status != "failed":
        return {"track": _track_dict(track)}
    track.brief_status = "authoring"
    await db.commit()
    await db.refresh(track)
    from app.services.events import publish_track_authoring_job

    await publish_track_authoring_job(track.id, user.id)
    return {"track": _track_dict(track)}


async def list_tracks(
    db: AsyncSession, user: User, *, include_archived: bool = False
) -> list[dict]:
    stmt = select(Track).where(Track.user_id == user.id)
    if not include_archived:
        stmt = stmt.where(Track.archived_at.is_(None))
    result = await db.execute(stmt.order_by(Track.created_at.desc()))
    track_rows = result.scalars().all()
    if not track_rows:
        return []

    track_ids = [t.id for t in track_rows]
    version_rows = await db.execute(
        select(InterviewBrief.track_id, func.max(InterviewBrief.version))
        .where(InterviewBrief.track_id.in_(track_ids))
        .group_by(InterviewBrief.track_id)
    )
    latest_versions = dict(version_rows.all())

    tracks = []
    for t in track_rows:
        d = _track_dict(t)
        d["brief_version"] = int(latest_versions.get(t.id) or 0)
        tracks.append(d)
    return tracks


async def _owned_track(db: AsyncSession, user: User, track_id: uuid.UUID) -> Track | None:
    track = await db.get(Track, track_id)
    if track is None or track.user_id != user.id:
        return None
    return track


async def archive_track(db: AsyncSession, user: User, track_id: uuid.UUID) -> dict | None:
    """Hide a track from the owner's lists. Rows are left in place."""
    track = await db.scalar(
        select(Track).where(Track.id == track_id, Track.user_id == user.id).with_for_update()
    )
    if track is None:
        return None
    if track.archived_at is None:
        # Close any unfinished interview: the user owns the call — deleting the
        # track is an explicit decision, not something to gate behind a dialog.
        await db.execute(
            update(InterviewSession)
            .where(
                InterviewSession.track_id == track.id,
                InterviewSession.user_id == user.id,
                InterviewSession.status == "in_progress",
            )
            .values(status="aborted", completed_at=datetime.now(UTC))
        )
        track.archived_at = datetime.now(UTC)
        await db.commit()
        await db.refresh(track)
    return {"track": _track_dict(track)}


async def restore_track(db: AsyncSession, user: User, track_id: uuid.UUID) -> dict | None:
    track = await _owned_track(db, user, track_id)
    if track is None:
        return None
    if track.archived_at is not None:
        track.archived_at = None
        await db.commit()
        await db.refresh(track)
    return {"track": _track_dict(track)}


async def revise_brief(
    db: AsyncSession, user: User, track_id: uuid.UUID, version: int, summary: str, focus: str
):
    track = await db.scalar(
        select(Track).where(Track.id == track_id, Track.user_id == user.id).with_for_update()
    )
    if track is None:
        return None
    current = await _latest_brief(db, track.id)
    if not current or current.version != version or track.archived_at:
        raise ValueError("Review the current active brief before saving.")
    content = {**current.content, "summary": summary, "candidate_angle_notes": focus}
    if content == current.content:
        return _brief_dict(current)
    row = InterviewBrief(track_id=track.id, version=current.version + 1, content=content)
    db.add(row)
    track.updated_at = datetime.now(UTC)
    await db.flush()
    prev_nodes = (
        (await db.execute(select(ConceptNodeRow).where(ConceptNodeRow.brief_id == current.id)))
        .scalars()
        .all()
    )
    for node in prev_nodes:
        db.add(
            ConceptNodeRow(
                track_id=track.id,
                brief_id=row.id,
                node_id=node.node_id,
                key=node.key,
                name=node.name,
                area=node.area,
                bar_depth=node.bar_depth,
                weight=node.weight,
                origin=node.origin,
            )
        )
    result = _brief_dict(row)
    await db.commit()
    return result


def session_brief_version(session: InterviewSession) -> int:
    plan = getattr(session, "question_plan", None)
    if isinstance(plan, list) and plan and isinstance(plan[0], dict):
        version = plan[0].get("_brief_version")
        if isinstance(version, int) and not isinstance(version, bool) and version >= 1:
            return version
    # Before revisions were introduced every track was authored as version one.
    return 1


async def get_track_with_brief(
    db: AsyncSession, user: User, track_id: uuid.UUID, *, version: int | None = None
) -> dict | None:
    track = await db.get(Track, track_id)
    if track is None or track.user_id != user.id:
        return None
    latest = await _latest_brief(db, track.id, version)
    return {"track": _track_dict(track), "brief": _brief_dict(latest) if latest else None}


async def _latest_brief(db: AsyncSession, track_id, version=None) -> InterviewBrief | None:
    result = await db.execute(
        select(InterviewBrief)
        .where(InterviewBrief.track_id == track_id)
        .where(InterviewBrief.version == version if version is not None else True)
        .order_by(InterviewBrief.version.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


def _recovery(t: Track) -> str | None:
    if t.brief_status == "needs_key" or t.graph_status == "needs_key":
        return "add_key"
    return "retry" if t.brief_status == "failed" else None


def _track_dict(t: Track) -> dict:
    return {
        "id": str(t.id),
        "track_type": t.track_type,
        "subject": t.subject,
        "company": t.company,
        "status": t.status,
        "brief_status": t.brief_status,
        "graph_status": t.graph_status,
        # Decided here so clients only render it: what the user can do about a stalled track.
        "recovery": _recovery(t),
        "archived": t.archived_at is not None,
        "archived_at": t.archived_at.isoformat() if t.archived_at else None,
        "created_at": t.created_at.isoformat(),
    }


def _brief_dict(b: InterviewBrief) -> dict:
    return {
        "version": b.version,
        "content": b.content,
        "created_at": b.created_at.isoformat(),
    }
