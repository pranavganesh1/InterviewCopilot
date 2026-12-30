"""Hire signal, metrics and mastery when an explorative session completes."""

import contextlib
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from app import analytics
from app.interview.concept_graph import ConceptGraph, ConceptNode, concept_key, load_graph
from app.interview.confidence import ConceptConfidence
from app.interview.hire_signal import compute
from app.models.interview import SessionTurn
from app.models.metrics import SessionMetrics, UserConceptMastery
from app.resilience.incidents import record as record_incident
from app.services.track_service import session_brief_version


async def on_session_completed(db, session, *, mongo_db) -> None:
    """Persist the verdict and roll mastery. Metrics failures never block completion."""
    del mongo_db
    graph = await _graph(db, session)
    states = _states(session)
    signal = compute(graph, states)
    session.hire_signal = signal.model_dump(mode="json")
    flag_modified(session, "hire_signal")
    try:
        await _write_metrics(db, session, signal, graph)
        await _roll_mastery(db, session, graph, states)
        from app.interview.answer_patterns import persist_session_patterns

        await persist_session_patterns(db, session)
    except Exception as exc:
        with contextlib.suppress(Exception):
            await record_incident(
                "interview_complete",
                "turn_engine",
                "metrics_failed",
                entity={"session_id": str(session.id)},
                error=exc,
                exhausted=True,
            )
    analytics.emit(
        "session_completed",
        user_id=str(session.user_id),
        session_id=str(session.id),
        track_id=str(session.track_id),
        engine="explorative",
        verdict=signal.verdict,
        score=signal.score,
        bar_coverage=signal.bar_coverage,
    )


async def _graph(db, session) -> ConceptGraph:
    graph = await load_graph(db, session.track_id, brief_version=session_brief_version(session))
    extra = (session.concept_state or {}).get("_dynamic_nodes") or []
    if not extra:
        return graph
    nodes = [*graph.nodes, *[ConceptNode.model_validate(item) for item in extra]]
    return graph.model_copy(update={"nodes": nodes})


def _states(session) -> dict[str, ConceptConfidence]:
    raw = session.concept_state or {}
    states: dict[str, ConceptConfidence] = {}
    for key, value in raw.items():
        if key.startswith("_") or not isinstance(value, dict):
            continue
        states[key] = ConceptConfidence.model_validate(value)
    return states


async def _write_metrics(db, session, signal, graph: ConceptGraph) -> None:
    existing = await db.get(SessionMetrics, session.id)
    if existing is not None:
        return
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
    moves: dict[str, int] = {}
    providers: dict[str, int] = {}
    latencies: list[int] = []
    retries = 0
    fallbacks = 0
    vague = 0
    for turn in turns:
        if turn.move:
            moves[turn.move] = moves.get(turn.move, 0) + 1
        detail = turn.evaluation_detail if isinstance(turn.evaluation_detail, dict) else {}
        llm = detail.get("llm") if isinstance(detail.get("llm"), dict) else {}
        alias = llm.get("alias") or llm.get("model")
        if alias:
            providers[str(alias)] = providers.get(str(alias), 0) + 1
        if llm.get("ladder_level") == "deterministic_fallback":
            fallbacks += 1
        attempts = llm.get("attempts")
        if isinstance(attempts, int) and attempts > 1:
            retries += attempts - 1
        for update in detail.get("concept_updates") or []:
            if isinstance(update, dict) and update.get("vague"):
                vague += 1
        if turn.asked_at and turn.answered_at:
            delta = (turn.answered_at - turn.asked_at).total_seconds() * 1000
            latencies.append(max(0, int(delta)))
    assessed = [row for row in signal.per_concept if row.status != "not_assessed"]
    avg = sum(row.confidence for row in assessed) / len(assessed) if assessed else None
    db.add(
        SessionMetrics(
            session_id=session.id,
            user_id=session.user_id,
            track_id=session.track_id,
            engine=session.engine or "explorative",
            mode=session.mode or "strict",
            verdict=signal.verdict,
            score=signal.score,
            bar_coverage=signal.bar_coverage,
            avg_confidence=avg,
            turns=len(turns),
            moves_by_type=moves,
            provider_mix=providers,
            latency_p50_ms=_percentile(latencies, 50),
            latency_p95_ms=_percentile(latencies, 95),
            retries=retries,
            fallbacks_used=fallbacks,
            vague_answers=vague,
            dynamic_concepts=sum(1 for node in graph.nodes if node.origin == "dynamic"),
        )
    )
    await db.flush()


async def _roll_mastery(
    db, session, graph: ConceptGraph, states: dict[str, ConceptConfidence]
) -> None:
    by_id = {node.id: node for node in graph.nodes}
    now = datetime.now(UTC)
    scheduled: list[str] = []
    for concept_id, state in states.items():
        if state.attempts <= 0:
            continue
        node = by_id.get(concept_id)
        if node is None:
            continue
        key = concept_key(node.name)
        row = await db.get(UserConceptMastery, (session.user_id, key))
        if row is None:
            row = UserConceptMastery(
                user_id=session.user_id,
                concept_key=key,
                track_id=session.track_id,
                depth_estimate=state.depth_estimate,
                confidence=state.confidence,
                sessions=1,
                last_session_id=session.id,
                revision_step=0,
            )
            db.add(row)
        else:
            row.depth_estimate = 0.6 * state.depth_estimate + 0.4 * row.depth_estimate
            row.confidence = 0.6 * state.confidence + 0.4 * row.confidence
            row.sessions += 1
            row.last_session_id = session.id
            row.track_id = session.track_id
        _schedule(row, now, scheduled)
    await db.flush()
    from app.interview.revision import notify_revision_due

    await notify_revision_due(session.user_id, scheduled)


def _schedule(row, now: datetime, scheduled: list[str]) -> None:
    from app.interview.revision import next_review

    confidence = float(row.confidence or 0)
    depth = float(row.depth_estimate or 0)
    due, step = next_review(confidence, depth, int(row.revision_step or 0), now)
    if confidence >= 0.7 and depth >= 2:
        row.next_review_at = None
        row.revision_step = 0
        return
    if confidence < 0.6 or depth < 1.5:
        row.next_review_at = due
        row.revision_step = step
        scheduled.append(row.concept_key)


def _percentile(values: list[int], pct: int) -> int | None:
    if not values:
        return None
    ordered = sorted(values)
    index = round((pct / 100) * (len(ordered) - 1))
    return ordered[min(len(ordered) - 1, max(0, index))]
