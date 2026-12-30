import asyncio
import time
import uuid
from collections import Counter

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.feedback_agent import FeedbackReportContent, build_feedback_graph
from app.agents.question_quality import practice_label_for
from app.core.config import get_settings
from app.core.logging import get_logger
from app.llm_access import LlmNotConfigured
from app.models.feedback import FeedbackReport, ProgressionState
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.services.feedback_report_builder import (
    build_report_from_saved_evaluations,
    enrich_assessments_with_turns,
    performance_level_from_score,
)
from app.services.progression_policy import apply_progression
from app.services.track_service import session_brief_version

log = get_logger(__name__)

COVERAGE_POINTS = {"none": 0, "partial": 50, "good": 75, "excellent": 100}


async def run_feedback_agent(**kwargs):
    from app.agents.feedback_agent import run_feedback_agent as _run

    return await _run(**kwargs)


async def _session_reference_notes(
    db: AsyncSession, session: InterviewSession, answered: list[SessionTurn]
) -> dict[str, str]:
    """Collect stored web notes keyed by concept name for assessed concepts (no searches)."""
    state = session.concept_state if isinstance(session.concept_state, dict) else {}
    web_notes = state.get("_web_notes")
    if not isinstance(web_notes, dict) or not web_notes:
        return {}
    from app.interview.concept_graph import load_graph

    graph = await load_graph(db, session.track_id, brief_version=session_brief_version(session))
    names = {node.id: node.name for node in graph.nodes}
    for dyn in state.get("_dynamic_nodes") or []:
        if isinstance(dyn, dict) and dyn.get("id") and dyn.get("name"):
            names[str(dyn["id"])] = str(dyn["name"])
    assessed = {turn.concept_id for turn in answered if turn.concept_id}
    out: dict[str, str] = {}
    for cid, entry in web_notes.items():
        if assessed and cid not in assessed:
            continue
        if not isinstance(entry, dict):
            continue
        notes = str(entry.get("notes") or "").strip()
        if not notes:
            continue
        out[names.get(cid, cid)] = notes
    return out


def overall_score_from_content(content: dict | None) -> int | None:
    """Average coverage score across assessed (submitted) questions only."""
    if not content:
        return None
    items = content.get("question_assessments") or []
    if not items:
        return None
    scores = [
        COVERAGE_POINTS[coverage]
        for q in items
        if isinstance(q, dict)
        and q.get("assessed", True) is True
        and not q.get("assisted")
        and not q.get("assistance_level")
        and (coverage := str(q.get("coverage", "")).lower()) in COVERAGE_POINTS
    ]
    return round(sum(scores) / len(scores)) if scores else None


def _apply_length_policy(content: dict, session, answered: list) -> dict:
    """v1 coverage comes from scheduled evidence, not from hitting 15 questions.

    Sessions with no length policy are unchanged.
    """
    from app.interview.length_policy import coverage_status, policy_from_plan, tally

    policy = policy_from_plan(getattr(session, "question_plan", None))
    if not policy:
        return content
    independent = [
        t
        for t in answered
        if (t.evaluation_coverage or "").lower() in COVERAGE_POINTS
        and not t.assisted
        and not t.assistance_level
        and t.move != "coach"
    ]
    status = coverage_status(policy, independent)
    counts = tally(policy, independent)
    unassessed = list(content.get("unassessed_topics") or [])
    for name in counts["not_scheduled"]:
        label = f"{name} (not scheduled)"
        if label not in unassessed:
            unassessed.append(label)
    for name in counts["scheduled_unassessed"]:
        label = f"{name} (not assessed this session)"
        if label not in unassessed:
            unassessed.append(label)
    content = dict(content)
    content["coverage_status"] = status
    content["length_policy_version"] = policy.get("version")
    content["stop_reason"] = policy.get("stop_reason")
    content["question_ceiling"] = int(policy.get("n_max") or 0)
    content["unassessed_topics"] = unassessed
    content["summary_overview"] = (
        f"Evaluated {len(independent)} independent answers from {len(answered)} submissions "
        f"(ceiling {content['question_ceiling']}). "
        f"{counts['competencies_with_sufficient_evidence']} of "
        f"{counts['competencies_scheduled']} scheduled competencies have sufficient evidence. "
        f"Coverage is {status.lower()}."
    )
    return content


# The unique session report doubles as a durable, fenced work receipt. A
# pending receipt can be reclaimed after a crash. No transaction spans inference.
_LEASE_SECONDS = 300


async def _locked_report(db, sid):
    return await db.scalar(
        select(FeedbackReport)
        .where(FeedbackReport.session_id == sid)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def process_session_feedback(db: AsyncSession, session_id) -> dict:
    """Claim one completed session, then atomically publish report and progress."""
    sid = uuid.UUID(str(session_id))
    token = uuid.uuid4().hex
    for delay in (0, 0.1, 0.25, 0.5, 1):
        if delay:
            await asyncio.sleep(delay)
        session = await db.get(InterviewSession, sid, with_for_update=True, populate_existing=True)
        if session is None:
            raise LookupError("session_not_found")
        if session.status != "completed":
            await db.commit()
            return {"skipped": "session_not_completed"}
        report = await _locked_report(db, sid)
        if report is None:
            report = FeedbackReport(
                session_id=sid,
                track_id=session.track_id,
                user_id=session.user_id,
                content={},
                status="pending",
            )
            db.add(report)
        elif report.status == "ready":
            # Also repair projections left behind by a pre-upgrade partial commit.
            progression = await apply_progression(db, session.track_id)
            await db.commit()
            return {"report": _report_dict(report), "progression": progression, "replayed": True}
        elif report.content.get("_lease_until", 0) > time.time():
            await db.commit()
            continue
        report.status = "pending"
        report.content = {
            **report.content,
            "_lease": token,
            "_lease_until": time.time() + _LEASE_SECONDS,
        }
        await db.commit()
        break
    else:
        return {"skipped": "already_processing"}

    try:
        return await _generate_report(db, session, token)
    except Exception:
        await db.rollback()
        report = await _locked_report(db, sid)
        if report and report.content.get("_lease") == token:
            report.content = _public_content(report.content)
        await db.commit()
        raise


def _public_content(content: dict) -> dict:
    return {k: v for k, v in content.items() if k not in {"_lease", "_lease_until"}}


async def _generate_report(db, session, token):
    turns = (
        (
            await db.execute(
                select(SessionTurn)
                .where(SessionTurn.session_id == session.id)
                .order_by(SessionTurn.turn_index)
            )
        )
        .scalars()
        .all()
    )
    answered = [t for t in turns if t.answer is not None and str(t.answer).strip()]

    track = await db.get(Track, session.track_id)
    brief = (
        await db.execute(
            select(InterviewBrief)
            .where(InterviewBrief.track_id == session.track_id)
            .where(InterviewBrief.version == session_brief_version(session))
            .limit(1)
        )
    ).scalar_one_or_none()
    brief_content = brief.content if brief else {}
    max_turns = get_settings().interview_max_turns

    # Reliable base: consolidate evaluations already saved on each turn.
    base = build_report_from_saved_evaluations(
        session=session,
        answered_turns=answered,
        brief_content=brief_content,
        max_turns=max_turns,
    )
    content = base.model_dump()
    reference_notes = await _session_reference_notes(db, session, answered)

    payload = {
        "saved_report": content,
        "session_mode": session.mode,
        "track_subject": track.subject if track else "",
        "brief": brief_content,
        "answered_count": len(answered),
        "total_turns_created": len(turns),
        "max_turns": max_turns,
        "evaluate_only_submitted_answers": True,
        "saved_evaluations": [
            {
                "turn_index": t.turn_index,
                "question_area": t.question_area,
                "coverage": t.evaluation_coverage,
                "strengths": t.evaluation_strengths or [],
                "gaps": t.evaluation_gaps or [],
                "detail": t.evaluation_detail or {},
            }
            for t in answered
        ],
        "transcript": [
            {
                "turn_index": t.turn_index,
                "question_area": t.question_area,
                "question": t.question,
                "answer": t.answer or "",
                "assisted": bool(t.assisted),
                "assistance_level": t.assistance_level or 0,
            }
            for t in answered
        ],
    }
    if reference_notes:
        payload["reference_notes"] = reference_notes

    await db.commit()  # release the read transaction before contacting the provider

    from app.resilience import Phase, run_phase

    saved = dict(content)

    async def _attempt(ctx):
        graph = build_feedback_graph(turn_runner=run_feedback_agent)
        result = await graph.ainvoke(
            {
                "payload": payload,
                "meta": {
                    "user_id": str(session.user_id),
                    "track_id": str(session.track_id),
                    "session_id": str(session.id),
                },
                "user_id": session.user_id,
            }
        )
        enriched = FeedbackReportContent.model_validate(result["report"]).model_dump()
        if not enriched.get("question_assessments") and saved.get("question_assessments"):
            enriched["question_assessments"] = saved["question_assessments"]
        return enriched

    async def _fallback():
        report = dict(saved)
        report["source"] = "turn_evaluations_fallback"
        log.warning(
            "feedback_agent_fallback_to_saved_evaluations",
            session_id=str(session.id),
        )
        return report

    status = "ready"
    try:
        content = (
            await run_phase(
                Phase.FEEDBACK_REPORT,
                _attempt,
                fallback=_fallback,
                entity={"module": "feedback"},
            )
        ).value
    except LlmNotConfigured:
        # The owner has no usable model: keep the report grounded in the saved
        # evaluations and mark it so it is enriched when a key is saved.
        status = "needs_key"
        content = dict(saved)
        content["source"] = "turn_evaluations_needs_key"
        log.info("feedback_needs_key", session_id=str(session.id))

    content = enrich_assessments_with_turns(content, answered)
    content = _apply_length_policy(content, session, answered)
    label = practice_label_for(brief_content if isinstance(brief_content, dict) else {})
    if label:
        content["practice_label"] = label
    try:
        from app.agents.persona import get_persona
        from app.services import probe as probe_service

        persona = get_persona(
            probe_service.session_opts_from_plan(session.question_plan).get("persona_id")
        )
        content["persona_id"] = persona.id
        content["persona_name"] = persona.name
    except Exception as exc:
        log.warning(
            "persona_report_enrich_failed",
            session_id=str(session.id),
            error=str(exc)[:200],
        )
    # Drop anything the agent invented for a question the candidate never answered.
    answered_indexes = {t.turn_index for t in answered}
    content["question_assessments"] = [
        row
        for row in (content.get("question_assessments") or [])
        if int(row.get("turn_index") or 0) in answered_indexes
    ]
    try:
        from app.services import weakness as weakness_service
        from app.services.interview_service import _track_practice_history

        prior_turns, session_ids = await _track_practice_history(
            db, session.user_id, session.track_id, through=session.created_at
        )
        # Include this session's answered turns (already in prior after commit path).
        summary = weakness_service.aggregate_turns(prior_turns, session_order=session_ids)
        content["diagnostics"] = weakness_service.build_diagnostics(summary)
        from app.services import probe as probe_service

        opts = probe_service.session_opts_from_plan(session.question_plan)
        if opts.get("defense_mode"):
            defense = probe_service.project_defense_findings(answered)
            if defense.get("has_data"):
                content["diagnostics"] = {
                    **(content.get("diagnostics") or {}),
                    "project_defense": defense,
                }
    except Exception as exc:
        log.warning(
            "diagnostics_build_failed",
            session_id=str(session.id),
            error=str(exc)[:200],
        )

    report = await _locked_report(db, session.id)
    if not report or report.content.get("_lease") != token:
        await db.commit()
        return {"skipped": "claim_lost"}
    report.content = content
    report.status = status
    if status == "needs_key":
        await db.commit()
        return {"report": _report_dict(report), "progression": None, "needs_key": True}

    progression = await apply_progression(db, session.track_id)
    await db.commit()
    log.info(
        "feedback_report_persisted",
        session_id=str(session.id),
        report_id=str(report.id),
        user_id=str(session.user_id),
        answered=len(answered),
    )
    return {"report": _report_dict(report), "progression": progression}


async def get_report_for_session(db: AsyncSession, user_id, session_id) -> dict | None:
    session = await db.get(InterviewSession, session_id)
    if session is None or session.user_id != user_id:
        return None
    report = (
        await db.execute(select(FeedbackReport).where(FeedbackReport.session_id == session.id))
    ).scalar_one_or_none()
    if report is None:
        return None
    # Revalidate historical reports written before citation verification.
    turns = (
        await db.scalars(select(SessionTurn).where(SessionTurn.session_id == session.id))
    ).all()
    verified = enrich_assessments_with_turns(report.content, turns)
    payload = _report_dict(report, content=verified)
    payload["brief_version"] = session_brief_version(session)
    from app.interview.answer_patterns import habits_for_user

    payload["habits"] = await habits_for_user(db, user_id)
    return payload


async def get_progression_for_track(
    db: AsyncSession, user_id, track_id, *, is_admin: bool = False
) -> dict | None:
    track = await db.get(Track, track_id)
    if track is None or track.user_id != user_id:
        return None
    prog = (
        await db.execute(select(ProgressionState).where(ProgressionState.track_id == track_id))
    ).scalar_one_or_none()
    strict_completed = prog.strict_completed if prog else 0
    guided_state = prog.guided_state if prog else "LOCKED"
    return {
        "track_id": str(track_id),
        "strict_completed": strict_completed,
        "guided_state": guided_state,
        "guided_available": guided_state == "UNLOCKED" or is_admin,
    }


async def get_weaknesses_for_track(db: AsyncSession, user_id, track_id) -> dict | None:
    track = await db.get(Track, track_id)
    if track is None or track.user_id != user_id:
        return None
    from app.services import weakness as weakness_service
    from app.services.interview_service import _track_practice_history

    turns, session_ids = await _track_practice_history(db, user_id, track_id)
    summary = weakness_service.aggregate_turns(turns, session_order=session_ids)
    top = (summary.get("weak") or [])[:3]
    return {
        "track_id": str(track_id),
        "has_data": bool(summary.get("has_data")),
        "weak": summary.get("weak") or [],
        "improving": summary.get("improving") or [],
        "mastered": summary.get("mastered") or [],
        "top_weak": [
            {
                "concept": c["concept"],
                "status": c["status"],
                "last_coverage": c.get("last_coverage"),
            }
            for c in top
        ],
        "recommended_practice": weakness_service.recommended_practice(
            (summary.get("weak") or []) + (summary.get("improving") or [])
        ),
    }


async def list_assessments_for_user(db: AsyncSession, user_id) -> dict:
    """Completed assessments for the profile dashboard (reports only — no unfinished)."""
    rows = (
        await db.execute(
            select(FeedbackReport, Track, InterviewSession)
            .join(Track, Track.id == FeedbackReport.track_id)
            .join(InterviewSession, InterviewSession.id == FeedbackReport.session_id)
            .where(FeedbackReport.user_id == user_id, FeedbackReport.status != "pending")
            .order_by(FeedbackReport.created_at.desc())
        )
    ).all()

    assessments = []
    strength_counter: Counter[str] = Counter()
    improve_counter: Counter[str] = Counter()
    recommend_counter: Counter[str] = Counter()
    scores: list[int] = []
    questions_attempted = 0

    for report, track, session in rows:
        content = report.content if isinstance(report.content, dict) else {}
        archived = track.archived_at is not None
        attempted = len(content.get("question_assessments") or [])
        score = overall_score_from_content(content)
        if not archived:
            questions_attempted += attempted
            if score is not None:
                scores.append(score)

        if not archived:
            for s in content.get("strengths") or []:
                if s:
                    strength_counter[str(s)] += 1
            for s in content.get("improvement_areas") or []:
                if s:
                    improve_counter[str(s)] += 1
            for s in content.get("recommendations") or []:
                if s:
                    recommend_counter[str(s)] += 1
        if not archived:
            for comp in content.get("competency_assessments") or []:
                name = comp.get("competency_name")
                level = comp.get("level")
                if not name:
                    continue
                if level in ("strong", "solid"):
                    strength_counter[str(name)] += 2
                elif level in ("weak", "developing"):
                    improve_counter[str(name)] += 2

        assessments.append(
            {
                "report_id": str(report.id),
                "session_id": str(report.session_id),
                "track_id": str(report.track_id),
                "track_subject": track.subject,
                "created_at": report.created_at.isoformat(),
                "session_mode": content.get("session_mode") or session.mode,
                "coverage_status": content.get("coverage_status") or "PARTIAL",
                "overall_score": score,
                "questions_attempted": attempted,
                "max_turns": content.get("question_ceiling") or get_settings().interview_max_turns,
                "length_policy_version": content.get("length_policy_version"),
                "status": "completed",
                "track_archived": archived,
                "summary_overview": content.get("summary_overview") or "",
                "strengths": content.get("strengths") or [],
                "improvement_areas": content.get("improvement_areas") or [],
            }
        )

    return {
        "dashboard": {
            "completed_interviews": sum(1 for item in assessments if not item["track_archived"]),
            "average_score": int(round(sum(scores) / len(scores))) if scores else None,
            "total_questions_attempted": questions_attempted,
            "strongest_skills": [k for k, _ in strength_counter.most_common(5)],
            "skills_needing_improvement": [k for k, _ in improve_counter.most_common(5)],
            "recommended_topics": [k for k, _ in recommend_counter.most_common(5)],
        },
        "assessments": assessments,
    }


_ADMIN_ONLY_KEYS = frozenset(
    {
        "hire_signal",
        "verdict",
        "bar_depth",
        "bar_coverage",
        "per_concept",
        "beyond_bar",
        "met",
        "integrity",
        "anomaly",
    }
)


def _candidate_view(value):
    """Drop admin-only keys. Rename bare `score` so it cannot collide with the hire score."""
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if key in _ADMIN_ONLY_KEYS:
                continue
            name = "coverage_pct" if key == "score" else key
            out[name] = _candidate_view(item)
        return out
    if isinstance(value, list):
        return [_candidate_view(item) for item in value]
    return value


def _report_dict(report: FeedbackReport, *, content: dict | None = None) -> dict:
    content = _public_content(report.content if content is None else content)
    score = overall_score_from_content(content)
    return {
        "id": str(report.id),
        "session_id": str(report.session_id),
        "content": _candidate_view(content),
        "overall_score": score,
        "performance_level": performance_level_from_score(score),
        "questions_attempted": len(content.get("question_assessments") or []),
        "max_turns": content.get("question_ceiling") or get_settings().interview_max_turns,
        "length_policy_version": content.get("length_policy_version"),
        # Decided here so clients only render it: ready | pending | needs_key.
        "status": report.status,
        "created_at": report.created_at.isoformat(),
    }
