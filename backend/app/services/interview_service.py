import asyncio
import time
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from app.agents import question_plan
from app.agents.assistance import (
    generate_assistance,
    is_coding_question,
    label_for_level,
    max_level_for_question,
    next_assistance_level,
)
from app.agents.interviewer import TurnDecision
from app.agents.question_dedupe import is_duplicate_question
from app.agents.question_plan import opening_areas_to_avoid
from app.agents.question_quality import (
    active_profile,
    practice_label_for,
    public_question_meta,
    score_mcq,
    score_numeric,
)
from app.agents.session_pool import needs_pool_topup
from app.agents.track_creator import extend_question_pool
from app.agents.user_identity import coerce_user_id
from app.cache import session_lock
from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.sqlalchemy import SessionFactory
from app.gateway.llm import llm_model_used
from app.interview.history import track_history
from app.llm_access import LlmNotConfigured, resolve_chain
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.resilience import Phase, run_phase
from app.services import probe as probe_service
from app.services import weakness as weakness_service
from app.services.events import publish_feedback_job
from app.services.progression_policy import VALID_MODES, guided_unlocked
from app.services.track_service import get_track_with_brief, session_brief_version
from app.services.vault_service import list_items

log = get_logger(__name__)


def _emit_session(name: str, session: InterviewSession, **props) -> None:
    """Product event. Never fails the interview path."""
    from app.analytics import emit

    emit(
        name,
        user_id=str(session.user_id),
        session_id=str(session.id),
        track_id=str(session.track_id),
        **props,
    )


def _unseen_bank_count(bank: list, history: list[str]) -> int:
    count = 0
    for entry in bank:
        text = entry.get("question") if isinstance(entry, dict) else ""
        if text and not is_duplicate_question(text, history):
            count += 1
    return count


_HISTORY_CAP = 80


async def _track_history(db, user_id, track_id, exclude_session_id=None) -> list[dict]:
    """Delegate to interview.history.track_history."""
    return await track_history(db, user_id, track_id, exclude_session_id=exclude_session_id)


_background_tasks: set[asyncio.Task] = set()


def _maybe_topup(
    brief: dict, history: list[dict], track_id, *, brief_version: int | None = None
) -> None:
    if not isinstance(brief, dict) or not brief.get("pool"):
        return
    unseen = _unseen_bank_count(
        brief.get("question_bank") or [], [row["question"] for row in history]
    )
    if not needs_pool_topup(unseen, get_settings().interview_max_turns):
        return
    try:
        task = asyncio.get_running_loop().create_task(
            _run_pool_topup(track_id, brief_version=brief_version)
        )
        _background_tasks.add(task)
        task.add_done_callback(_background_tasks.discard)
    except RuntimeError:
        return


async def _run_pool_topup(track_id, brief_version: int | None = None) -> None:
    try:
        async with SessionFactory() as db:
            track = await db.get(Track, track_id)
            if track is None:
                return
            stmt = select(InterviewBrief).where(InterviewBrief.track_id == track_id)
            if brief_version is not None:
                stmt = stmt.where(InterviewBrief.version == brief_version)
            else:
                stmt = stmt.order_by(InterviewBrief.version.desc())
            result = await db.execute(stmt.limit(1))
            brief = result.scalar_one_or_none()
            if brief is None:
                return
            content = dict(brief.content) if isinstance(brief.content, dict) else None
            if content is None or not content.get("pool"):
                return
            target_version = brief_version if brief_version is not None else brief.version
            objective = {"subject": track.subject, "track_type": track.track_type}
            user_id = coerce_user_id(getattr(track, "user_id", None))
            await db.commit()
            rows = await extend_question_pool(
                brief=content,
                objective=objective,
                user_id=user_id,
            )
            if not rows:
                return
            locked = await db.execute(
                select(InterviewBrief)
                .where(
                    InterviewBrief.track_id == track_id,
                    InterviewBrief.version == target_version,
                )
                .limit(1)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
            brief = locked.scalar_one_or_none()
            if (
                brief is None
                or not isinstance(brief.content, dict)
                or not brief.content.get("pool")
            ):
                return
            updated = dict(brief.content)
            updated["question_bank"] = list(brief.content.get("question_bank") or []) + rows
            brief.content = updated
            flag_modified(brief, "content")
            await db.commit()
    except LlmNotConfigured:
        # Fire-and-forget top-up: nobody to tell, and the next turn reports the real error.
        log.info("pool_topup_skipped", reason="llm_not_configured")
    except Exception as exc:
        log.warning("pool_topup_failed", error=str(exc))


async def run_assistance_turn(**kwargs):
    return await generate_assistance(**kwargs)


def build_covered_so_far(
    turns: list,
    *,
    plan: list | None,
    questions_asked: int,
) -> dict:
    """Compact session memory for the interviewer (no new tables).

    Includes an adaptive knowledge snapshot derived only from persisted turn
    evaluations — never invents abilities or resume gaps.
    """
    covered_objectives: list[str] = []
    seen: set[str] = set()
    if isinstance(plan, list):
        for i, slot in enumerate(plan):
            if i >= questions_asked or not isinstance(slot, dict):
                break
            obj = (slot.get("objective") or slot.get("topic") or "").strip()
            if obj and obj.lower() not in seen:
                seen.add(obj.lower())
                covered_objectives.append(obj)
    for t in turns:
        area = (getattr(t, "question_area", None) or "").strip()
        if area and area.lower() not in seen:
            seen.add(area.lower())
            covered_objectives.append(area)

    next_planned = None
    if isinstance(plan, list) and 0 <= questions_asked < len(plan):
        slot = plan[questions_asked]
        if isinstance(slot, dict):
            next_planned = {
                "topic": slot.get("topic") or "",
                "objective": slot.get("objective") or "",
                "difficulty": slot.get("difficulty") or "intermediate",
                "format": slot.get("format") or "conceptual",
            }

    weak_areas: list[dict] = []
    strengths: list[str] = []
    recent_coverage: list[str] = []
    for t in turns:
        cov = (getattr(t, "evaluation_coverage", None) or "").lower()
        if not getattr(t, "answer", None):
            continue
        if cov:
            recent_coverage.append(cov)
        area = (getattr(t, "question_area", None) or "").strip()
        if cov in ("none", "partial"):
            weak_areas.append(
                {
                    "area": area,
                    "coverage": cov,
                    "question": (t.question or "")[:160],
                    "gaps": list(getattr(t, "evaluation_gaps", None) or [])[:4],
                }
            )
        elif cov in ("good", "excellent") and area:
            strengths.append(area)

    # Dedupe strengths while preserving order.
    seen_strength: set[str] = set()
    strength_areas: list[str] = []
    for area in strengths:
        key = area.lower()
        if key in seen_strength:
            continue
        seen_strength.add(key)
        strength_areas.append(area)

    knowledge_state = {
        "demonstrated_strengths": strength_areas[:8],
        "knowledge_gaps": [
            {
                "area": row.get("area") or "",
                "coverage": row.get("coverage") or "",
                "gaps": row.get("gaps") or [],
            }
            for row in weak_areas[:8]
        ],
        "recent_coverage": recent_coverage[-6:],
        "questions_assessed": len(recent_coverage),
    }

    return {
        "covered_objectives": covered_objectives,
        "next_planned_objective": next_planned,
        "weak_areas": weak_areas[:8],
        "knowledge_state": knowledge_state,
    }


async def _track_practice_history(
    db: AsyncSession, user_id, track_id, *, through=None
) -> tuple[list, list]:
    """Scored turns, prompts seen and session ids, oldest first."""
    rows = (
        await db.execute(
            select(SessionTurn, InterviewSession.id, InterviewSession.status)
            .join(InterviewSession, SessionTurn.session_id == InterviewSession.id)
            .where(
                InterviewSession.track_id == track_id,
                InterviewSession.user_id == user_id,
            )
            .where(InterviewSession.created_at <= through if through is not None else True)
            .order_by(SessionTurn.asked_at.asc(), SessionTurn.turn_index.asc())
        )
    ).all()
    turns = []
    session_ids: list = []
    seen: set = set()
    from types import SimpleNamespace

    for turn, sid, status in rows:
        if status != "completed" or not (turn.answer or "").strip():
            turns.append(SimpleNamespace(question=turn.question, answer=None))
            continue
        turns.append(turn)
        key = str(sid)
        if key not in seen:
            seen.add(key)
            session_ids.append(sid)
    return turns, session_ids


def _track_start_lock_key(user_id, track_id) -> int:
    """Stable positive int64 for pg_advisory_xact_lock (user+track)."""
    return int(uuid.UUID(str(user_id)).int ^ uuid.UUID(str(track_id)).int) & ((1 << 63) - 1)


def _session_options_match(
    session: InterviewSession,
    *,
    mode: str,
    duration_minutes: int,
    use_resume: bool,
    focus_weak: bool,
    persona_id: str | None,
    include_vault_topics: bool = False,
    defense_mode: bool = False,
) -> bool:
    if session.mode != mode:
        return False
    if int(getattr(session, "duration_minutes", None) or 60) != int(duration_minutes):
        return False
    opts = probe_service.session_opts_from_plan(getattr(session, "question_plan", None))
    want_vault = bool(use_resume or include_vault_topics or defense_mode)
    have_vault = probe_service.personalize_from_vault(opts)
    return (
        have_vault == want_vault
        and bool(opts.get("focus_weak")) == bool(focus_weak)
        and bool(opts.get("defense_mode")) == bool(defense_mode)
        and (opts.get("persona_id") or "balanced") == (persona_id or "balanced")
    )


async def _answered_turn_count(db: AsyncSession, session_id) -> int:
    result = await db.execute(
        select(func.count())
        .select_from(SessionTurn)
        .where(SessionTurn.session_id == session_id, SessionTurn.answer.is_not(None))
    )
    return int(result.scalar_one())


async def _lock_track_starts(db: AsyncSession, user_id, track_id) -> None:
    await db.execute(
        text("SELECT pg_advisory_xact_lock(:k)"),
        {"k": _track_start_lock_key(user_id, track_id)},
    )


async def _list_open_sessions_for_track(
    db: AsyncSession, user_id, track_id, *, for_update: bool = False
) -> list[InterviewSession]:
    stmt = (
        select(InterviewSession)
        .where(
            InterviewSession.track_id == track_id,
            InterviewSession.user_id == user_id,
            InterviewSession.status == "in_progress",
        )
        .order_by(InterviewSession.created_at.desc())
    )
    if for_update:
        stmt = stmt.with_for_update()
    return list((await db.execute(stmt)).scalars().all())


async def _require_usable_model(user_id) -> None:
    """Refuse to start when no model can answer: a 409 now, not a failure on the first turn."""
    from app.gateway.mock import mock_mode_enabled

    if not mock_mode_enabled("interview-chat"):
        await resolve_chain(user_id)


async def start_session(
    db: AsyncSession,
    user: User,
    track_id,
    mode: str = "strict",
    duration_minutes: int = 60,
    use_resume: bool = False,
    include_vault_topics: bool = False,
    focus_weak: bool = False,
    defense_mode: bool = False,
    persona_id: str | None = None,
    claim_seeds: list | None = None,
    mongo_db: object = None,
    request_id: str | None = None,
    assessment: dict | None = None,
) -> dict:
    from app.agents.persona import bias_plan_for_persona, normalize_persona_id

    started = time.monotonic()
    rid = (request_id or "")[:64] or None
    track_brief = await get_track_with_brief(db, user, track_id)
    if track_brief is None:
        raise LookupError("track_not_found")
    if track_brief["track"].get("archived"):
        raise PermissionError("track_archived")
    if track_brief["brief"] is None:
        raise LookupError("brief_not_found")

    mode = (mode or "strict").lower()
    duration_minutes = max(15, min(int(duration_minutes), 240))
    if mode not in VALID_MODES:
        raise ValueError("invalid_mode")
    admin_emails = get_settings().admin_email_set
    is_admin = (getattr(user, "email", None) or "").strip().lower() in admin_emails
    if mode == "guided" and not is_admin and not await guided_unlocked(db, track_id):
        raise PermissionError("guided_locked")
    persona_id = normalize_persona_id(persona_id)
    await _require_usable_model(user.id)

    brief_content = track_brief["brief"]["content"]
    practice = practice_label_for(brief_content)

    # Serialize starts per user+track so double-clicks cannot create twins.
    await _lock_track_starts(db, user.id, track_id)
    open_rows = await _list_open_sessions_for_track(db, user.id, track_id, for_update=True)
    empty_opens: list[InterviewSession] = []
    answered_opens: list[InterviewSession] = []
    expired_for_feedback: list[InterviewSession] = []
    closed_expired = False
    now = datetime.now(UTC)
    for row in open_rows:
        # Never reuse / block on a session whose timer already expired.
        # Keep the advisory xact lock: mutate in-place; commit with this start.
        if _session_timed_out(row):
            answered = await _answered_turn_count(db, row.id)
            if answered == 0:
                row.status = "aborted"
                row.completed_at = now
                closed_expired = True
                log.info(
                    "interview_expired_empty_aborted",
                    session_id=str(row.id),
                    track_id=str(track_id),
                )
            else:
                row.status = "completed"
                row.completed_at = now
                closed_expired = True
                expired_for_feedback.append(row)
                log.info(
                    "interview_expired_answered_finished",
                    session_id=str(row.id),
                    track_id=str(track_id),
                )
            continue
        if await _answered_turn_count(db, row.id) == 0:
            empty_opens.append(row)
        else:
            answered_opens.append(row)

    if answered_opens:
        # Persist any expired closures before refusing a second active session.
        if closed_expired:
            await db.commit()
            for done in expired_for_feedback:
                await _dispatch_feedback(done)
        # Resume/finish must be explicit; do not open a second in-progress session.
        raise PermissionError("open_session_in_progress")

    focus = None
    if assessment:
        from app.services import competency
        from app.services.career_intelligence import _user_practice_history

        domain, name = assessment["domain"], assessment["name"].strip()
        if mode != "strict" or not name or defense_mode or focus_weak:
            raise ValueError("invalid assessment")
        past, _ = await _user_practice_history(db, user.id)
        rows = competency.observations(past).get((domain, competency.key(name)), [])
        if domain != "technical" and name not in competency.TASKS[domain] and not rows:
            raise ValueError("unknown assessment")
        focus = competency.assessment_prompt(domain, name, rows)

    if empty_opens:
        matching = [
            row
            for row in empty_opens
            if ((row.question_plan or [{}])[0].get("_assessment") == focus)
            and session_brief_version(row) == track_brief["brief"]["version"]
            and _session_options_match(
                row,
                mode=mode,
                duration_minutes=duration_minutes,
                use_resume=use_resume,
                include_vault_topics=include_vault_topics,
                focus_weak=focus_weak,
                defense_mode=defense_mode,
                persona_id=persona_id,
            )
        ]
        if matching:
            # Active empty with same options — safe dedupe / refresh (keep timer).
            chosen = matching[0]
            turn = await _latest_turn(db, chosen.id)
            if turn is None:
                # Rare orphan (in_progress, no turns): mint Q1 instead of creating a twin.
                try:
                    from app.interview.turn_engine import start_explorative

                    decision = await start_explorative(
                        db,
                        chosen,
                        brief_content,
                        user=user,
                        mongo_db=mongo_db,
                        persona_id=persona_id,
                        defense_mode=defense_mode,
                    )
                except Exception:
                    chosen.status = "aborted"
                    chosen.completed_at = datetime.now(UTC)
                    await db.commit()
                    raise
                turn = await _append_turn(db, chosen, decision)
            await db.commit()
            for done in expired_for_feedback:
                await _dispatch_feedback(done)
            return {
                "session": _session_dict(chosen, practice_label=practice),
                "turn": _turn_dict(turn),
            }
        # Different mode/duration/persona: close stale empties, then create fresh.
        for row in empty_opens:
            row.status = "aborted"
            row.completed_at = now
        # Fall through — new session commit also persists these aborts.

    history = await _track_history(db, user.id, track_id)
    session_id = uuid.uuid4()
    brief_areas = [
        qa.get("topic")
        for qa in (brief_content.get("question_areas") or [])
        if isinstance(qa, dict) and qa.get("topic")
    ]

    # Shared Candidate Intelligence Snapshot (graceful fallback).
    from app.services.candidate_intelligence import (
        build_interview_prep_context,
        filter_vault_items_for_selected_projects,
        get_candidate_intelligence_for_user,
    )

    snapshot = None
    prep_context: dict | None = None
    try:
        snapshot = await get_candidate_intelligence_for_user(
            db, user.id, mongo_db=mongo_db, user=user
        )
        prep_context = build_interview_prep_context(
            snapshot,
            track_id=str(track_id),
            track_subject=str(track_brief["track"].get("subject") or ""),
            claim_seeds=claim_seeds,
            mode=mode,
            duration_minutes=duration_minutes,
        )
    except Exception:  # noqa: BLE001 — start must still work without intelligence
        snapshot = None
        prep_context = None

    selected_projects = list((prep_context or {}).get("selected_projects") or [])
    plan_brief = {
        **brief_content,
        "plan_seed": str(session_id),
        "prior_areas": list(dict.fromkeys(row["area"] for row in history if row.get("area"))),
        "prior_questions": [row["question"][:160] for row in history][-40:],
        "avoid_areas": opening_areas_to_avoid(
            brief_areas, [row["area"] for row in history if row.get("turn_index") == 1]
        ),
    }
    # Enrich plan_brief with prep context for authoring-aware planning metadata
    # (deterministic planner ignores unknown keys; session opts persist the context).
    if prep_context:
        plan_brief["candidate_prep_context"] = {
            "selected_projects": selected_projects,
            "demonstrated_strengths": list(prep_context.get("demonstrated_strengths") or [])[:8],
            "demonstrated_weaknesses": list(prep_context.get("demonstrated_weaknesses") or [])[:8],
            "covered_concepts": list(prep_context.get("covered_concepts") or [])[:12],
            "not_assessed": list(prep_context.get("not_assessed") or [])[:8],
            "evidence_scope": prep_context.get("evidence_scope"),
            "career_goals": prep_context.get("career_goals"),
            "policy": prep_context.get("policy"),
        }
        # Prefer opening areas that are not already demonstrated strengths on this track.
        covered = {
            str(c).strip().lower() for c in (prep_context.get("covered_concepts") or []) if c
        }
        if covered:
            avoid = list(plan_brief.get("avoid_areas") or [])
            for name in prep_context.get("demonstrated_strengths") or []:
                label = str(name).strip()
                if label and label.lower() in covered and label not in avoid:
                    avoid.append(label)
            plan_brief["avoid_areas"] = avoid[:12]

    # Vault personalization: fold real vault topics into the plan when the
    # candidate opts in (use_resume / include_vault_topics / defense_mode).
    # Never invent domains. Never auto-pick an arbitrary primary project —
    # projects enter the plan only when explicitly selected.
    defense_mode = bool(defense_mode)
    if defense_mode:
        use_resume = True
        include_vault_topics = True
    personalize_vault = bool(use_resume or include_vault_topics or defense_mode)
    project_titles: list[str] = []
    if personalize_vault:
        vault_items_raw = await list_items(db, user.id)
        # Projects: only explicitly selected. Skills/internships still allowed.
        vault_items_raw = filter_vault_items_for_selected_projects(
            vault_items_raw,
            selected_projects,
            include_non_projects=True,
        )
        if defense_mode:
            if selected_projects:
                vault_for_plan = probe_service.vault_plan_areas(
                    vault_items_raw,
                    limit=8,
                    categories=("project",),
                )
                # Keep only selected project topics.
                selected_l = {t.lower() for t in selected_projects}
                vault_for_plan = [
                    a
                    for a in vault_for_plan
                    if (a.get("topic") or "").strip().lower() in selected_l
                    or any(
                        (a.get("topic") or "").strip().lower() in s
                        or s in (a.get("topic") or "").strip().lower()
                        for s in selected_l
                    )
                ]
                project_titles = [
                    str(a.get("topic") or "").strip() for a in vault_for_plan if a.get("topic")
                ]
                if vault_for_plan:
                    existing = [
                        qa
                        for qa in (plan_brief.get("question_areas") or [])
                        if isinstance(qa, dict) and qa.get("topic")
                    ]
                    plan_brief["question_areas"] = probe_service.merge_defense_question_areas(
                        existing, vault_for_plan, cap=12, track_keep=4
                    )
                else:
                    defense_mode = False
            else:
                # Defense requested but no explicit project — keep a normal interview.
                defense_mode = False
        else:
            vault_for_plan = probe_service.vault_plan_areas(vault_items_raw, limit=8)
            if vault_for_plan:
                existing = [
                    qa
                    for qa in (plan_brief.get("question_areas") or [])
                    if isinstance(qa, dict) and qa.get("topic")
                ]
                seen = {(qa.get("topic") or "").strip().lower() for qa in existing}
                merged = list(existing)
                for area in vault_for_plan:
                    key = (area.get("topic") or "").strip().lower()
                    if key and key not in seen:
                        seen.add(key)
                        merged.append(area)
                plan_brief["question_areas"] = merged[:12]
    t_plan = time.monotonic()
    # Deterministic plan only at start — avoids a full LLM plan call before Q1.
    from app.interview.length_policy import make_policy

    settings = get_settings()
    length_policy = make_policy(
        plan_brief,
        duration_minutes,
        hard_ceiling=settings.interview_max_turns,
        wrap_ratio=settings.interview_wrap_ratio,
        wrap_floor=settings.interview_wrap_floor_minutes,
        wrap_ceiling=settings.interview_wrap_ceiling_minutes,
        coach_budget=settings.interview_session_coach_budget,
        confidence_note=settings.interview_length_confidence_note,
    )
    plan = await question_plan.build_question_plan(
        plan_brief,
        int(length_policy["n_max"]),
        allow_llm=False,
        duration_minutes=duration_minutes,
        user_id=coerce_user_id(getattr(user, "id", None)),
    )
    log.info(
        "interview_start_timing",
        stage="question_plan",
        request_id=rid,
        elapsed_ms=int((time.monotonic() - t_plan) * 1000),
        allow_llm=False,
        slots=len(plan),
    )
    answered_turns, session_ids = await _track_practice_history(db, user.id, track_id)
    weak_summary = weakness_service.aggregate_turns(answered_turns, session_order=session_ids)
    weak_names = weakness_service.weak_concept_names(weak_summary, focus=focus_weak)
    # Prefer track-scoped snapshot weaknesses when present (still track-local).
    if prep_context and prep_context.get("evidence_scope") == "track":
        snap_weak = [str(w) for w in (prep_context.get("demonstrated_weaknesses") or []) if w]
        if snap_weak:
            # Dedupe while preferring snapshot order, then turn aggregate.
            merged_weak: list[str] = []
            seen_w: set[str] = set()
            for name in [*snap_weak, *weak_names]:
                key = name.lower()
                if key in seen_w:
                    continue
                seen_w.add(key)
                merged_weak.append(name)
            weak_names = merged_weak
    if focus_weak and weak_names:
        # Replace ~30% of slots with weak-concept objectives (new questions later).
        for i, slot in enumerate(plan):
            if not isinstance(slot, dict):
                continue
            if i % 3 == 0:
                concept = weak_names[(i // 3) % len(weak_names)]
                slot = dict(slot)
                slot["topic"] = concept
                slot["objective"] = f"Retest understanding of {concept}"
                plan[i] = slot
    elif weak_names:
        plan = probe_service.bias_plan_for_weaknesses(plan, weak_names)
    if defense_mode and project_titles:
        plan = probe_service.bias_plan_for_defense(plan, project_titles)
    plan = bias_plan_for_persona(plan, persona_id)
    seeds = claim_seeds if (personalize_vault or defense_mode) else None
    start_profile = active_profile(brief_content)
    plan = probe_service.attach_session_opts(
        plan,
        use_resume=use_resume or defense_mode,
        include_vault_topics=personalize_vault or defense_mode,
        focus_weak=focus_weak,
        defense_mode=defense_mode,
        persona_id=persona_id,
        claim_seeds=seeds,
        domain_profile=start_profile,
        candidate_context=prep_context,
        selected_projects=selected_projects,
        length_policy=length_policy,
    )
    meta_slot = {"_brief_version": track_brief["brief"]["version"]}
    if focus:
        meta_slot["_assessment"] = focus
    plan = [{**plan[0], **meta_slot}, *plan[1:]] if plan else [meta_slot]
    session = InterviewSession(
        id=session_id,
        track_id=track_id,
        user_id=user.id,
        mode=mode,
        duration_minutes=duration_minutes,
        question_plan=plan,
        engine="explorative",
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    log.info(
        "interview_start_timing",
        stage="session_persisted",
        request_id=rid,
        elapsed_ms=int((time.monotonic() - started) * 1000),
        session_id=str(session.id),
    )
    _emit_session("session_started", session)

    # M11 fix: if the first question fails, don't leave a stuck orphan
    # session (in_progress with zero turns). Mark aborted, then re-raise —
    # the user retries cleanly and nothing is stuck on "Preparing…".
    try:
        t_q1 = time.monotonic()
        from app.interview.turn_engine import start_explorative

        q1_path = "explorative"
        decision = await start_explorative(
            db,
            session,
            brief_content,
            user=user,
            mongo_db=mongo_db,
            weak_names=weak_names,
            persona_id=persona_id,
            defense_mode=defense_mode,
        )
        turn = await _append_turn(db, session, decision)
        log.info(
            "interview_start_timing",
            stage="first_question",
            request_id=rid,
            path=q1_path,
            elapsed_ms=int((time.monotonic() - t_q1) * 1000),
            total_ms=int((time.monotonic() - started) * 1000),
        )
    except Exception as exc:
        session.status = "aborted"
        await db.commit()
        _emit_session("session_aborted", session)
        log.warning(
            "interview_start_failed",
            request_id=rid,
            cause=type(exc).__name__,
            elapsed_ms=int((time.monotonic() - started) * 1000),
        )
        raise
    for done in expired_for_feedback:
        await _dispatch_feedback(done)
    _maybe_topup(
        brief_content,
        history,
        track_id,
        brief_version=track_brief["brief"]["version"],
    )
    log.info(
        "interview_start_timing",
        stage="total",
        request_id=rid,
        elapsed_ms=int((time.monotonic() - started) * 1000),
        path=q1_path,
    )
    return {
        "session": _session_dict(
            session,
            practice_label=practice,
            domain_profile=start_profile,
        ),
        "turn": _turn_dict(turn),
    }


class InterviewRetryableError(Exception):
    """The turn was not stored. The client may resend the same answer."""

    def __init__(self, cause: str, retry_after: int = 1):
        super().__init__(cause)
        self.cause = cause
        try:
            self.retry_after = max(1, int(retry_after))
        except (TypeError, ValueError):
            self.retry_after = 1


def _cause_name(exc: BaseException) -> str:
    cause = getattr(exc, "cause", None)
    if cause is None:
        return type(exc).__name__
    return str(getattr(cause, "value", cause))


def _retry_after_of(exc: BaseException) -> int:
    raw = getattr(exc, "retry_after_seconds", None)
    if raw is None:
        raw = getattr(exc, "retry_after", None)
    try:
        if raw is None:
            return 1
        return max(1, int(float(raw)))
    except (TypeError, ValueError):
        return 1


def _evaluation_from_turn(turn: SessionTurn) -> dict:
    detail = turn.evaluation_detail if isinstance(turn.evaluation_detail, dict) else {}
    return {
        "coverage": turn.evaluation_coverage,
        "strengths": turn.evaluation_strengths or [],
        "gaps": turn.evaluation_gaps or [],
        "expected_answer_explanation": detail.get("expected_answer_explanation", ""),
        "corrected_code": detail.get("corrected_code", ""),
        "time_complexity": detail.get("time_complexity", ""),
        "space_complexity": detail.get("space_complexity", ""),
    }


async def _turn_at(db: AsyncSession, session_id: uuid.UUID, index: int) -> SessionTurn | None:
    result = await db.execute(
        select(SessionTurn).where(
            SessionTurn.session_id == session_id,
            SessionTurn.turn_index == index,
        )
    )
    return result.scalar_one_or_none()


async def _replay_answered_turn(
    db: AsyncSession, session: InterviewSession, answered: SessionTurn
) -> dict:
    """Rebuild the original response even when the session has since advanced."""
    evaluation = _evaluation_from_turn(answered)
    follow = await _turn_at(db, session.id, answered.turn_index + 1)
    if follow is not None:
        return {"completed": False, "evaluation": evaluation, "turn": _turn_dict(follow)}
    if session.status != "completed":
        raise LookupError("no_open_question")
    detail = answered.evaluation_detail or {}
    return {
        "completed": True,
        "evaluation": evaluation,
        "closing_message": detail.get("closing_message", ""),
        "adaptive_outcome": detail.get("adaptive_outcome") or "answered",
        "stop_reason": detail.get("stop_reason"),
    }


def annotate_integrity(answer: str, raw: dict | None) -> dict | None:
    """Admin-only paste and timing flags. Never returned to the candidate."""
    if not isinstance(raw, dict):
        return None
    length = len(answer or "")
    chars = int(raw.get("chars_pasted") or 0)
    ms_submit = int(raw.get("ms_to_submit") or 0)
    pasted = length > 200 and chars / length > 0.8
    rushed = ms_submit < 5000 and length > 400
    return {
        "paste_count": int(raw.get("paste_count") or 0),
        "chars_pasted": chars,
        "ms_to_first_key": int(raw.get("ms_to_first_key") or 0),
        "ms_to_submit": ms_submit,
        "anomaly": pasted or rushed,
    }


async def submit_answer(
    db: AsyncSession,
    user: User,
    session_id,
    answer: str,
    nc=None,
    mongo_db: object = None,
    integrity: dict | None = None,
    expected_turn_index: int | None = None,
) -> dict:
    turn_started = time.monotonic()
    session = await _owned_session(db, user, session_id)
    await session_lock(db, session.id)
    await db.refresh(session)
    if session.status not in ("in_progress", "completed"):
        raise LookupError("session_not_active")
    last_turn = await _latest_turn(db, session.id)
    if last_turn is None:
        raise LookupError("no_open_question")

    # Scope retries to the question the candidate saw. Never apply a stale
    # browser's submission to a different question, even after a lost response.
    if expected_turn_index is not None and expected_turn_index != last_turn.turn_index:
        prior = await _turn_at(db, session.id, expected_turn_index)
        if prior and prior.answer == answer and prior.evaluation_coverage is not None:
            return await _replay_answered_turn(db, session, prior)
        raise LookupError("turn_conflict")
    if last_turn.answer is not None and last_turn.evaluation_coverage is not None:
        if last_turn.answer == answer:
            return await _replay_answered_turn(db, session, last_turn)
        raise LookupError(
            "turn_conflict" if expected_turn_index is not None else "no_open_question"
        )
    if session.status != "in_progress":
        raise LookupError("session_not_active")
    if expected_turn_index is None and last_turn.answer is None and last_turn.turn_index > 1:
        # Compatibility for callers predating expected_turn_index. Modern
        # callers may intentionally give identical answers to adjacent turns.
        prior = await _turn_at(db, session.id, last_turn.turn_index - 1)
        if prior and prior.evaluation_coverage is not None and prior.answer == answer:
            return await _replay_answered_turn(db, session, prior)
    if _session_timed_out(session):
        await _finish(db, session, nc=nc)
        raise LookupError("deadline_passed")

    # Only the answer AND its evaluation form a completed turn. Recover
    # either incomplete legacy shape by grading the candidate's resubmission.
    last_turn.answer = answer
    last_turn.answered_at = datetime.now(UTC)
    last_turn.assisted = bool(
        last_turn.assisted
        or last_turn.move == "coach"
        or (last_turn.assistance_level and last_turn.assistance_level > 0)
    )
    scored = annotate_integrity(answer, integrity)
    if scored is not None:
        last_turn.integrity = scored
        _emit_session(
            "integrity_signal",
            session,
            anomaly=scored["anomaly"],
            paste_count=scored["paste_count"],
            chars_pasted=scored["chars_pasted"],
        )

    track_brief = await get_track_with_brief(
        db, user, session.track_id, version=session_brief_version(session)
    )
    if not track_brief or not isinstance(track_brief.get("brief"), dict):
        await db.rollback()
        raise LookupError("brief_not_found")
    brief_content = track_brief["brief"].get("content")
    if not isinstance(brief_content, dict):
        brief_content = {}

    async def _attempt(_ctx):
        return await _decide(db, session, brief_content, last_answer=answer, mongo_db=mongo_db)

    try:
        decision = (
            await run_phase(Phase.INTERVIEW_TURN, _attempt, entity={"module": "interview"})
        ).value
    except LlmNotConfigured:
        await db.rollback()
        raise
    except Exception as exc:
        await db.rollback()
        raise InterviewRetryableError(_cause_name(exc), retry_after=_retry_after_of(exc)) from exc
    if (last_turn.question_type or "") == "mcq":
        stored = (
            last_turn.evaluation_detail if isinstance(last_turn.evaluation_detail, dict) else {}
        )
        question_meta = stored.get("question_meta") if isinstance(stored, dict) else {}
        correct = question_meta.get("correct_index") if isinstance(question_meta, dict) else None
        coverage, strengths, gaps = score_mcq(answer, correct)
        decision = decision.model_copy(
            update={
                "evaluation": decision.evaluation.model_copy(
                    update={
                        "coverage": coverage,
                        "strengths": strengths,
                        "gaps": gaps,
                        "expected_answer_explanation": "",
                    }
                )
            }
        )
    elif (last_turn.question_type or "") == "numeric":
        stored = (
            last_turn.evaluation_detail if isinstance(last_turn.evaluation_detail, dict) else {}
        )
        question_meta = stored.get("question_meta") if isinstance(stored, dict) else {}
        question_meta = question_meta if isinstance(question_meta, dict) else {}
        coverage, strengths, gaps = score_numeric(
            answer,
            question_meta.get("expected_value"),
            question_meta.get("tolerance"),
            str(question_meta.get("unit") or ""),
        )
        decision = decision.model_copy(
            update={
                "evaluation": decision.evaluation.model_copy(
                    update={
                        "coverage": coverage,
                        "strengths": strengths,
                        "gaps": gaps,
                        "expected_answer_explanation": "",
                    }
                )
            }
        )

    # M9.2: time is the primary governor — hard-complete at the deadline.
    time_up = _session_timed_out(session)

    # Persist the evaluation on the answered turn so feedback survives refreshes.
    last_turn.evaluation_coverage = decision.evaluation.coverage
    last_turn.evaluation_strengths = decision.evaluation.strengths
    last_turn.evaluation_gaps = decision.evaluation.gaps
    from app.agents.interviewer import CLOSING_MESSAGE, classify_answer_outcome

    eval_checks = list(getattr(decision, "evaluator_checks", None) or [])
    adaptive_outcome = classify_answer_outcome(
        decision.evaluation.coverage,
        answer_text=last_turn.answer,
        checks=eval_checks,
    )
    detail = {
        "expected_answer_explanation": decision.evaluation.expected_answer_explanation,
        "corrected_code": decision.evaluation.corrected_code,
        "time_complexity": decision.evaluation.time_complexity,
        "space_complexity": decision.evaluation.space_complexity,
        "rubric_version": getattr(decision, "rubric_version", None) or "v1",
        "evaluator_checks": eval_checks,
        "adaptive_action": decision.decision,
        "adaptive_outcome": adaptive_outcome,
    }
    # Coding answers are reviewed statically — never executed in this product yet.
    prior = last_turn.evaluation_detail if isinstance(last_turn.evaluation_detail, dict) else {}
    if isinstance(prior, dict) and prior.get("question_meta"):
        detail["question_meta"] = prior["question_meta"]
    if (last_turn.question_type or "").lower() == "coding":
        detail["executed"] = False
    used_model = getattr(decision, "model", None) or llm_model_used.get()
    if used_model:
        detail["model"] = used_model
    from app.llm.prompts import attach_llm_metadata

    attach_llm_metadata(
        detail,
        alias=str(used_model or "interview-chat"),
        mode=str(getattr(session, "mode", None) or "strict"),
        schema_version=TurnDecision.SCHEMA_VERSION,
    )
    # Snapshot knowledge state from answered turns including this evaluation.
    answered_snapshot = list(await _turns(db, session.id))
    for t in answered_snapshot:
        if t.id == last_turn.id:
            t.evaluation_coverage = last_turn.evaluation_coverage
            t.evaluation_gaps = last_turn.evaluation_gaps
            t.evaluation_strengths = last_turn.evaluation_strengths
            break
    knowledge = build_covered_so_far(
        answered_snapshot,
        plan=getattr(session, "question_plan", None)
        if isinstance(getattr(session, "question_plan", None), list)
        else None,
        questions_asked=len([t for t in answered_snapshot if t.answer]),
    ).get("knowledge_state")
    explorative = getattr(decision, "_explorative_meta", None)
    if isinstance(explorative, dict):
        detail["concept_updates"] = explorative.get("concept_updates") or []
        detail["llm"] = explorative.get("llm") or {}
        detail["answer_tags"] = list(explorative.get("answer_tags") or [])
    if knowledge:
        detail["knowledge_state"] = knowledge
    opts_now = probe_service.session_opts_from_plan(getattr(session, "question_plan", None))
    if opts_now.get("defense_mode"):
        detail["project_defense"] = probe_service.project_defense_findings(answered_snapshot)
    last_turn.evaluation_detail = detail
    last_turn.interviewer_notes = decision.notes_for_report

    # Adaptive difficulty nudge on the next plan slot from demonstrated coverage.
    raw_plan = getattr(session, "question_plan", None)
    if isinstance(raw_plan, list) and weakness_service.apply_plan_difficulty_nudge(
        raw_plan,
        questions_asked=len([t for t in answered_snapshot if t.answer]),
        coverage=decision.evaluation.coverage,
    ):
        session.question_plan = raw_plan
        flag_modified(session, "question_plan")

    def _emit_turn() -> None:
        _emit_session(
            "turn_answered",
            session,
            latency_ms=int((time.monotonic() - turn_started) * 1000),
            model=used_model or "",
            turn_index=last_turn.turn_index,
        )

    turns_so_far = await _count_turns_for_cap(db, session.id)
    from app.interview.length_policy import choose_stop, policy_from_plan, tally

    length_policy = policy_from_plan(getattr(session, "question_plan", None))
    stop_reason = None
    if length_policy:
        pool_empty = decision.decision == "complete" and "?" not in (decision.next_question or "")
        stop_reason = choose_stop(
            minutes_left=_minutes_remaining(session),
            policy=length_policy,
            turns=answered_snapshot,
            pool_empty=pool_empty,
        )
    elif (
        decision.decision == "complete"
        or time_up
        or turns_so_far >= get_settings().interview_max_turns
    ):
        stop_reason = "legacy"
    if stop_reason:
        if length_policy and stop_reason != "legacy":
            _remember_length_stop(session, stop_reason, tally(length_policy, answered_snapshot))
        closing = (decision.next_question or "").strip() if decision.decision == "complete" else ""
        if "?" in closing:
            closing = CLOSING_MESSAGE
        last_turn.evaluation_detail = {
            **detail,
            "closing_message": closing,
            "stop_reason": None if stop_reason == "legacy" else stop_reason,
        }
        await _finish(db, session, nc=nc)
        _emit_turn()
        return {
            "completed": True,
            "evaluation": decision.evaluation.model_dump(),
            "closing_message": closing or CLOSING_MESSAGE,
            "adaptive_outcome": adaptive_outcome,
            "stop_reason": None if stop_reason == "legacy" else stop_reason,
        }

    # Avoid creating a second open question if one somehow already exists.
    latest = await _latest_turn(db, session.id)
    if latest is not None and latest.answer is None:
        await db.commit()
        _emit_turn()
        return {
            "completed": False,
            "evaluation": decision.evaluation.model_dump(),
            "turn": _turn_dict(latest),
        }

    turn = await _append_turn(db, session, decision)
    _emit_turn()
    return {
        "completed": False,
        "evaluation": decision.evaluation.model_dump(),
        "turn": _turn_dict(turn),
    }


def _open_session_progress(turns: list[SessionTurn]) -> tuple[int, int]:
    answered = sum(1 for turn in turns if turn.answer is not None)
    question_index = turns[-1].turn_index if turns and turns[-1].answer is None else answered + 1
    return answered, question_index


def _open_session_payload(session: InterviewSession, turns: list[SessionTurn]) -> dict:
    answered, question_index = _open_session_progress(turns)
    created = getattr(session, "created_at", None)
    remaining = round(max(0.0, _minutes_remaining(session)), 1)
    return {
        "id": str(session.id),
        "mode": session.mode,
        "status": session.status,
        "question_index": question_index,
        "max_turns": _question_ceiling(session),
        "answered_count": answered,
        "created_at": _as_utc(created).isoformat() if created is not None else None,
        "duration_minutes": int(getattr(session, "duration_minutes", None) or 60),
        "minutes_remaining": remaining,
        **_length_fields(session),
    }


async def get_open_session(
    db: AsyncSession, user: User, track_id, *, limit: int = 20
) -> dict | None:
    track_brief = await get_track_with_brief(db, user, track_id)
    if track_brief is None:
        return None
    limit = max(1, min(int(limit or 20), 50))
    rows = await _list_open_sessions_for_track(db, user.id, track_id)
    sessions: list[dict] = []
    for session in rows:
        if _session_timed_out(session):
            continue
        turns = await _turns(db, session.id)
        sessions.append(_open_session_payload(session, turns))
        if len(sessions) >= limit:
            break
    return {"session": sessions[0] if sessions else None, "sessions": sessions}


async def list_open_sessions_for_user(
    db: AsyncSession, user: User, *, limit: int | None = None
) -> list[dict]:
    """Unfinished interviews across the owner's non-archived tracks (newest first)."""
    stmt = (
        select(InterviewSession, Track)
        .join(Track, Track.id == InterviewSession.track_id)
        .where(
            InterviewSession.user_id == user.id,
            InterviewSession.status == "in_progress",
            Track.archived_at.is_(None),
        )
        .order_by(InterviewSession.created_at.desc())
    )
    if limit is not None:
        stmt = stmt.limit(max(1, min(int(limit), 100)))
    rows = (await db.execute(stmt)).all()
    items: list[dict] = []
    for session, track in rows:
        if _session_timed_out(session):
            continue
        turns = await _turns(db, session.id)
        answered, question_index = _open_session_progress(turns)
        created = getattr(session, "created_at", None)
        items.append(
            {
                "session_id": str(session.id),
                "track_id": str(track.id),
                "track_subject": track.subject,
                "mode": session.mode,
                "status": session.status,
                "question_index": question_index,
                "max_turns": _question_ceiling(session),
                "answered_count": answered,
                "created_at": _as_utc(created).isoformat() if created is not None else None,
                "duration_minutes": int(getattr(session, "duration_minutes", None) or 60),
                "minutes_remaining": round(max(0.0, _minutes_remaining(session)), 1),
                **_length_fields(session),
            }
        )
    return items


async def abort_session(db: AsyncSession, user: User, session_id) -> dict | None:
    """Close one owned in-progress session without deleting rows or scoring."""
    try:
        session = await _owned_session(db, user, session_id)
    except LookupError:
        return None
    await db.refresh(session, with_for_update=True)
    if session.status != "in_progress":
        return {"session": _session_dict(session)}
    session.status = "aborted"
    session.completed_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(session)
    _emit_session("session_aborted", session)
    return {"session": _session_dict(session)}


async def close_empty_sessions_for_track(db: AsyncSession, user: User, track_id) -> dict:
    """Abort open sessions on this track with 0 answered turns (no feedback job)."""
    track_brief = await get_track_with_brief(db, user, track_id)
    if track_brief is None:
        raise LookupError("track_not_found")
    closed: list[str] = []
    for session in await _list_open_sessions_for_track(db, user.id, track_id, for_update=True):
        if await _answered_turn_count(db, session.id) != 0:
            continue
        session.status = "aborted"
        session.completed_at = datetime.now(UTC)
        closed.append(str(session.id))
    if closed:
        await db.commit()
    return {"closed_count": len(closed), "session_ids": closed}


async def find_empty_sessions_for_cleanup(
    db: AsyncSession, *, older_than_minutes: int = 10
) -> list[InterviewSession]:
    """Open sessions with 0 answers, no feedback report, older than the cutoff."""
    from app.models.feedback import FeedbackReport

    cutoff = datetime.now(UTC) - timedelta(minutes=max(1, int(older_than_minutes)))
    rows = (
        (
            await db.execute(
                select(InterviewSession)
                .outerjoin(FeedbackReport, FeedbackReport.session_id == InterviewSession.id)
                .where(
                    InterviewSession.status == "in_progress",
                    InterviewSession.created_at < cutoff,
                    FeedbackReport.id.is_(None),
                )
                .order_by(InterviewSession.created_at.asc())
            )
        )
        .scalars()
        .all()
    )
    eligible: list[InterviewSession] = []
    for session in rows:
        if await _answered_turn_count(db, session.id) == 0:
            eligible.append(session)
    return eligible


async def abort_sessions_by_ids(db: AsyncSession, session_ids: list) -> int:
    """Mark the given sessions aborted (existing close path; never deletes)."""
    if not session_ids:
        return 0
    now = datetime.now(UTC)
    result = await db.execute(
        update(InterviewSession)
        .where(
            InterviewSession.id.in_(session_ids),
            InterviewSession.status == "in_progress",
        )
        .values(status="aborted", completed_at=now)
    )
    await db.commit()
    return int(result.rowcount or 0)


async def get_session(db: AsyncSession, user: User, session_id) -> dict | None:
    try:
        session = await _owned_session(db, user, session_id)
    except LookupError:
        return None
    turns = await _turns(db, session.id)
    track_brief = await get_track_with_brief(
        db, user, session.track_id, version=session_brief_version(session)
    )
    brief_content = ((track_brief or {}).get("brief") or {}).get("content") or {}
    return {
        "session": _session_dict(
            session,
            practice_label=practice_label_for(brief_content),
            domain_profile=active_profile(brief_content),
        ),
        "turns": [
            _turn_dict_full(t, reveal=session.mode == "guided" and t.answer is not None)
            for t in turns
        ],
    }


async def request_assistance(db: AsyncSession, user: User, session_id) -> dict:
    """Grant the next progressive assistance level for the open Guided question.

    The client cannot choose the level — progression is server-owned.
    """
    session = await _owned_session(db, user, session_id)
    if session.status != "in_progress":
        raise LookupError("session_not_active")
    if session.mode != "guided":
        raise PermissionError("assistance_not_allowed")

    turn = await _latest_turn(db, session.id)
    if turn is None or turn.answer is not None:
        raise LookupError("no_open_question")

    coding = is_coding_question(turn.question, turn.question_area)
    ceiling = max_level_for_question(turn.question, turn.question_area)
    level = next_assistance_level(turn.assistance_level or 0, max_level=ceiling)
    if level is None:
        raise LookupError("assistance_exhausted")

    assist_type = label_for_level(level, coding=coding)
    content = await run_assistance_turn(
        user_id=coerce_user_id(getattr(session, "user_id", None)),
        payload={
            "level": level,
            "assistance_type": assist_type,
            "coding": coding,
            "question": turn.question,
            "question_area": turn.question_area,
            "prior_events": turn.assistance_events or [],
        },
    )
    # Enforce backend level/type even if the model drifts.
    event = {
        "assistance_event_id": str(uuid.uuid4()),
        "level": level,
        "assistance_type": assist_type,
        "content": content.content,
        "created_at": datetime.now(UTC).isoformat(),
    }
    events = list(turn.assistance_events or [])
    events.append(event)
    turn.assistance_level = level
    turn.assistance_events = events
    await db.commit()
    await db.refresh(turn)
    return {
        "session_id": str(session.id),
        "turn_index": turn.turn_index,
        "assistance": {
            "assistance_event_id": event["assistance_event_id"],
            "level": level,
            "assistance_type": assist_type,
            "content": event["content"],
        },
        "assistance_level": level,
        "max_level": ceiling,
        "coding": coding,
    }


async def complete_session(db: AsyncSession, user: User, session_id, nc=None) -> dict | None:
    """Manually finish a session and dispatch feedback (idempotent).

    Already-completed sessions return the current state without publishing
    another feedback job. Ownership is enforced via _owned_session.
    """
    try:
        session = await _owned_session(db, user, session_id)
    except LookupError:
        return None
    await _finish(db, session, nc=nc)
    return {"session": _session_dict(session)}


async def _decide(
    db: AsyncSession,
    session,
    brief_content: dict,
    *,
    last_answer: str | None,
    mongo_db: object = None,
) -> "TurnDecision":
    from app.interview.turn_engine import decide_explorative

    return await decide_explorative(
        db, session, brief_content, last_answer=last_answer, mongo_db=mongo_db
    )


async def _append_turn(db: AsyncSession, session, decision: TurnDecision) -> SessionTurn:
    index = (await _count_turns(db, session.id)) + 1
    meta: dict = {}
    if difficulty := getattr(decision, "difficulty_target", None):
        meta["difficulty"] = difficulty
    if competency_name := getattr(decision, "competency_name", None):
        meta["competency"] = competency_name
    if index == 1 and (getattr(session, "question_plan", None) or [{}])[0].get("_assessment"):
        meta["assessment"] = session.question_plan[0]["_assessment"]
    if decision.objective:
        meta["objective"] = decision.objective
    if decision.question_type == "mcq" and decision.options:
        meta["options"] = list(decision.options)
        meta["correct_index"] = decision.correct_index
        meta["explanation"] = decision.option_explanation
    if decision.question_type == "code_read" and decision.code_snippet:
        meta["code_snippet"] = decision.code_snippet
    if decision.question_type == "case_study" and decision.scenario:
        meta["scenario"] = decision.scenario
    if decision.key_points:
        meta["key_points"] = list(decision.key_points)
    if decision.question_type == "numeric":
        meta["expected_value"] = decision.expected_value
        meta["unit"] = decision.unit
        meta["tolerance"] = decision.tolerance
        if decision.option_explanation:
            meta["explanation"] = decision.option_explanation
    # Probe origin is carried on notes_for_report from pick_probe; also accept objective.
    origin = (decision.notes_for_report or "").strip()
    if origin in probe_service.PROBE_ORIGINS:
        meta["origin"] = origin
        meta["probe_context"] = (decision.objective or "")[:160]
        if origin == "answer_probe":
            meta["probe_label"] = "Follow-up on your answer"
        elif origin == "resume_probe":
            title = (decision.objective or decision.question_area or "your project")[:80]
            meta["project_name"] = title
            meta["probe_label"] = f"From your project: {title}"
        elif origin == "weakness_retest":
            meta["probe_label"] = "Weak area re-test"
    move_val = getattr(decision, "move", None)
    turn = SessionTurn(
        session_id=session.id,
        turn_index=index,
        question_area=decision.question_area,
        question=decision.next_question,
        question_type=decision.question_type,
        evaluation_detail={"question_meta": meta} if meta else None,
        move=move_val,
        concept_id=(getattr(decision, "target_concept", None) or None),
        assisted=(move_val == "coach"),
    )
    db.add(turn)
    await db.commit()
    await db.refresh(turn)
    return turn


async def _owned_session(db: AsyncSession, user: User, session_id) -> InterviewSession:
    s = await db.get(InterviewSession, session_id)
    if s is None or s.user_id != user.id:
        raise LookupError("session_not_found")
    return s


async def _turns(db: AsyncSession, session_id) -> list[SessionTurn]:
    result = await db.execute(
        select(SessionTurn)
        .where(SessionTurn.session_id == session_id)
        .order_by(SessionTurn.turn_index)
    )
    return list(result.scalars().all())


async def _count_turns(db: AsyncSession, session_id) -> int:
    result = await db.execute(
        select(func.count()).select_from(SessionTurn).where(SessionTurn.session_id == session_id)
    )
    return int(result.scalar_one())


async def _count_turns_for_cap(db: AsyncSession, session_id) -> int:
    """Count turns toward interview_max_turns, excluding guided coach turns."""
    result = await db.execute(
        select(func.count())
        .select_from(SessionTurn)
        .where(
            SessionTurn.session_id == session_id,
            or_(SessionTurn.move.is_(None), SessionTurn.move != "coach"),
        )
    )
    return int(result.scalar_one())


async def _latest_turn(db: AsyncSession, session_id) -> SessionTurn | None:
    result = await db.execute(
        select(SessionTurn)
        .where(SessionTurn.session_id == session_id)
        .order_by(SessionTurn.turn_index.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def _finish(db: AsyncSession, session: InterviewSession, nc=None) -> bool:
    """Complete the session and publish one feedback job.

    Shared by manual finish and time expiry. A second caller sees the row
    already completed and does not publish again.
    """
    if await _complete_if_needed(db, session):
        if getattr(session, "engine", None) != "explorative" or session.concept_state is None:
            _emit_session("session_completed", session)
        await _dispatch_feedback(session, nc=nc)
        return True
    return False


async def _complete_if_needed(db: AsyncSession, session: InterviewSession) -> bool:
    """Mark the session completed. Returns True only on the first transition.

    The UPDATE is conditional so two overlapping finish calls (expiry and
    the Finish button) cannot both win. Explorative verdict and metrics
    flush in this same transaction.
    """
    # Claim the transition before updating mastery. A request may have read
    # an in-progress session before another transaction finished or aborted it.
    result = await db.execute(
        update(InterviewSession)
        .where(
            InterviewSession.id == session.id,
            InterviewSession.status == "in_progress",
        )
        .values(status="completed", completed_at=datetime.now(UTC))
    )
    won = result.rowcount == 1
    # The UPDATE may have waited for a concurrent answer. Read its final
    # concept state under the row lock before rolling up this session.
    await db.refresh(session)
    if won and session.engine == "explorative" and session.concept_state is not None:
        from app.interview.turn_engine import on_session_completed

        await on_session_completed(db, session, mongo_db=None)
    await db.commit()
    return won


def _as_utc(value: datetime) -> datetime:
    """Normalize DB timestamps so naive/aware values compare safely as UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _minutes_remaining(session: InterviewSession) -> float:
    duration = int(getattr(session, "duration_minutes", None) or 60)
    created = getattr(session, "created_at", None)
    if created is None:
        return float(duration)
    elapsed = (datetime.now(UTC) - _as_utc(created)).total_seconds() / 60
    return duration - elapsed


def _session_timed_out(session: InterviewSession) -> bool:
    return _minutes_remaining(session) <= 0


def _remember_length_stop(session: InterviewSession, reason: str, counts: dict) -> None:
    """Store the v1 stop on the existing plan JSON. No migration."""
    plan = getattr(session, "question_plan", None)
    if not isinstance(plan, list) or not plan or not isinstance(plan[0], dict):
        return
    first = dict(plan[0])
    opts = dict(first.get("_session_opts") or {})
    policy = dict(opts.get("length_policy") or {})
    policy["stop_reason"] = reason
    policy["tally"] = {
        "competencies_scheduled": counts.get("competencies_scheduled"),
        "competencies_with_coverage": counts.get("competencies_with_coverage"),
        "competencies_with_sufficient_evidence": counts.get(
            "competencies_with_sufficient_evidence"
        ),
        "scheduled_unassessed": counts.get("scheduled_unassessed") or [],
        "not_scheduled": counts.get("not_scheduled") or [],
    }
    opts["length_policy"] = policy
    first["_session_opts"] = opts
    session.question_plan = [first, *plan[1:]]
    flag_modified(session, "question_plan")


def _length_fields(session: InterviewSession) -> dict:
    from app.interview.length_policy import policy_from_plan

    policy = policy_from_plan(getattr(session, "question_plan", None))
    if not policy:
        return {}
    tally = policy.get("tally") if isinstance(policy.get("tally"), dict) else {}
    return {
        "length_policy_version": policy.get("version"),
        "question_ceiling": int(policy.get("n_max") or 0),
        "stop_reason": policy.get("stop_reason"),
        "competencies_scheduled": tally.get("competencies_scheduled"),
        "competencies_with_coverage": tally.get("competencies_with_coverage"),
        "competencies_with_sufficient_evidence": tally.get("competencies_with_sufficient_evidence"),
    }


def _question_ceiling(session: InterviewSession) -> int:
    from app.interview.length_policy import policy_from_plan

    policy = policy_from_plan(getattr(session, "question_plan", None))
    if policy:
        return int(policy.get("n_max") or get_settings().interview_max_turns)
    return get_settings().interview_max_turns


async def _dispatch_feedback(session: InterviewSession, nc=None) -> None:
    """Publish a feedback job for a session that is already committed completed.

    Awaits publish so the job hits JetStream before the HTTP response returns.
    publish_feedback_job never raises; NATS failures are logged and catch-up heals gaps.
    """
    # Snapshot IDs so we never publish a detached/expired ORM identity by mistake.
    session_id = session.id
    track_id = session.track_id
    user_id = session.user_id
    await publish_feedback_job(session_id, track_id, user_id, nc=nc)


def _session_dict(
    s: InterviewSession,
    *,
    practice_label: str = "",
    domain_profile: dict | None = None,
) -> dict:
    opts = probe_service.session_opts_from_plan(getattr(s, "question_plan", None))
    from app.agents.persona import get_persona

    persona = get_persona(opts.get("persona_id"))
    body = {
        "id": str(s.id),
        "track_id": str(s.track_id),
        "brief_version": session_brief_version(s),
        "mode": s.mode,
        "status": s.status,
        "max_turns": _question_ceiling(s),
        "duration_minutes": s.duration_minutes,
        "created_at": _as_utc(s.created_at).isoformat() if s.created_at else None,
        "persona_id": persona.id,
        "persona_name": persona.name,
        "defense_mode": bool(opts.get("defense_mode")),
        "use_resume": bool(opts.get("use_resume") or opts.get("include_vault_topics")),
        **_length_fields(s),
    }
    if practice_label:
        body["practice_label"] = practice_label
    profile = opts.get("domain_profile") if isinstance(opts.get("domain_profile"), dict) else None
    if not profile and isinstance(domain_profile, dict):
        profile = {
            "category": domain_profile.get("category"),
            "uses_code": bool(domain_profile.get("uses_code")),
            "uses_math": bool(domain_profile.get("uses_math")),
            "allowed_types": list(domain_profile.get("allowed_types") or [])[:12],
        }
    if profile:
        body["domain_profile"] = {
            "category": profile.get("category"),
            "uses_code": bool(profile.get("uses_code")),
            "uses_math": bool(profile.get("uses_math")),
            "allowed_types": list(profile.get("allowed_types") or [])[:12],
        }
    return body


def _turn_dict(t: SessionTurn, *, reveal: bool = False) -> dict:
    body = {
        "turn_index": t.turn_index,
        "question_area": t.question_area,
        "question": t.question,
        "question_type": t.question_type,
    }
    body.update(public_question_meta(t.evaluation_detail, reveal=reveal))
    return body


def _turn_dict_full(t: SessionTurn, *, reveal: bool = False) -> dict:
    d = _turn_dict(t, reveal=reveal)
    d["answer"] = t.answer
    d["assisted"] = bool(t.assisted)
    d["assistance_level"] = t.assistance_level or 0
    if t.assistance_events:
        d["assistance_events"] = t.assistance_events
    if t.answer is not None and t.evaluation_coverage is not None:
        detail = t.evaluation_detail or {}
        d["evaluation"] = {
            "coverage": t.evaluation_coverage,
            "strengths": t.evaluation_strengths or [],
            "gaps": t.evaluation_gaps or [],
            "expected_answer_explanation": detail.get("expected_answer_explanation", ""),
            "corrected_code": detail.get("corrected_code", ""),
            "time_complexity": detail.get("time_complexity", ""),
            "space_complexity": detail.get("space_complexity", ""),
        }
    return d
