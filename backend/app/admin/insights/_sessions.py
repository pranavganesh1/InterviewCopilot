"""Admin session intelligence: path, concept confidence, hire signal, mastery."""

import uuid
from datetime import UTC, datetime, timedelta

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import encode_cursor
from app.interview.concept_graph import ConceptGraph, ConceptNode, load_graph
from app.interview.confidence import ConceptConfidence
from app.models.interview import InterviewSession, SessionTurn
from app.models.metrics import SessionMetrics, UserConceptMastery
from app.models.track import Track
from app.models.user import User


class SessionMetricRow(BaseModel):
    session_id: str
    user_id: str
    track_id: str
    track_subject: str
    mode: str
    engine: str
    verdict: str | None = None
    score: float | None = None
    bar_coverage: float | None = None
    avg_confidence: float | None = None
    created_at: str


class SessionPage(BaseModel):
    items: list[SessionMetricRow]
    next_cursor: str | None = None


class ConceptInsight(BaseModel):
    concept_id: str
    name: str
    origin: str
    bar_depth: int
    confidence: float
    depth: float
    attempts: int
    status: str


class PathTurn(BaseModel):
    index: int
    move: str | None = None
    move_proposed: str | None = None
    override_reason: str | None = None
    concept: str | None = None
    question: str
    coverage: str | None = None
    vague: bool = False
    alias: str | None = None
    profile: str | None = None
    ladder_level: str | None = None
    latency_ms: int | None = None
    paste_count: int = 0
    anomaly: bool = False


class SessionInsight(BaseModel):
    session_id: str
    user_id: str
    user_email: str
    track_id: str
    track_subject: str
    company: str | None
    mode: str
    engine: str
    duration_minutes: int
    status: str
    hire_signal: dict | None
    concepts: list[ConceptInsight]
    path: list[PathTurn]
    metrics: dict | None
    integrity: list[dict]
    web_sources: list[str] = Field(default_factory=list)


class MasteryRow(BaseModel):
    concept_key: str
    depth_estimate: float
    confidence: float
    sessions: int
    next_review_at: str | None = None


async def sessions_overview(
    db: AsyncSession, *, days: int = 30, limit: int = 50, cursor: str | None = None
) -> SessionPage:
    cutoff = datetime.now(UTC) - timedelta(days=max(1, days))
    rows = (
        await db.execute(
            select(SessionMetrics, Track.subject)
            .join(Track, Track.id == SessionMetrics.track_id)
            .where(SessionMetrics.created_at >= cutoff)
            .order_by(SessionMetrics.created_at.desc(), SessionMetrics.session_id.desc())
        )
    ).all()
    items = [_metric_row(metrics, subject) for metrics, subject in rows]
    start = 0
    if cursor:
        for index, item in enumerate(items):
            stamp = encode_cursor(item.created_at, item.session_id)
            if stamp == cursor:
                start = index + 1
                break
    size = max(1, min(int(limit), 200))
    page = items[start : start + size]
    next_cursor = None
    if start + size < len(items) and page:
        last = page[-1]
        next_cursor = encode_cursor(last.created_at, last.session_id)
    return SessionPage(items=page, next_cursor=next_cursor)


async def session_insight(db: AsyncSession, mongo_db, session_id) -> SessionInsight | None:
    del mongo_db
    try:
        sid = uuid.UUID(str(session_id))
    except ValueError:
        return None
    session = await db.get(InterviewSession, sid)
    if session is None:
        return None
    user = await db.get(User, session.user_id)
    track = await db.get(Track, session.track_id)
    metrics = await db.get(SessionMetrics, session.id)
    graph = await _graph(db, session)
    states = _states(session)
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
    names = {node.id: node.name for node in graph.nodes}
    signal = session.hire_signal if isinstance(session.hire_signal, dict) else None
    return SessionInsight(
        session_id=str(session.id),
        user_id=str(session.user_id),
        user_email=user.email if user else "",
        track_id=str(session.track_id),
        track_subject=track.subject if track else "",
        company=track.company if track else None,
        mode=session.mode,
        engine=session.engine,
        duration_minutes=session.duration_minutes,
        status=session.status,
        hire_signal=signal,
        concepts=_concepts(graph, states, signal),
        path=[_path_turn(turn, names) for turn in turns],
        metrics=_metrics_dump(metrics),
        integrity=[turn.integrity for turn in turns if isinstance(turn.integrity, dict)],
        web_sources=_web_sources(session),
    )


async def user_mastery(db: AsyncSession, user_id) -> list[MasteryRow]:
    try:
        uid = uuid.UUID(str(user_id))
    except ValueError:
        return []
    rows = (
        (
            await db.execute(
                select(UserConceptMastery)
                .where(UserConceptMastery.user_id == uid)
                .order_by(UserConceptMastery.confidence.asc())
            )
        )
        .scalars()
        .all()
    )
    return [
        MasteryRow(
            concept_key=row.concept_key,
            depth_estimate=row.depth_estimate,
            confidence=row.confidence,
            sessions=row.sessions,
            next_review_at=row.next_review_at.isoformat() if row.next_review_at else None,
        )
        for row in rows
    ]


def _metric_row(metrics: SessionMetrics, subject: str) -> SessionMetricRow:
    created = metrics.created_at.isoformat() if metrics.created_at else ""
    return SessionMetricRow(
        session_id=str(metrics.session_id),
        user_id=str(metrics.user_id),
        track_id=str(metrics.track_id),
        track_subject=subject or "",
        mode=metrics.mode,
        engine=metrics.engine,
        verdict=metrics.verdict,
        score=metrics.score,
        bar_coverage=metrics.bar_coverage,
        avg_confidence=metrics.avg_confidence,
        created_at=created,
    )


async def _graph(db, session) -> ConceptGraph:
    graph = await load_graph(db, session.track_id)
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


def _concepts(graph: ConceptGraph, states, signal: dict | None) -> list[ConceptInsight]:
    status_by_id = {}
    for row in (signal or {}).get("per_concept") or []:
        if isinstance(row, dict) and row.get("concept_id"):
            status_by_id[row["concept_id"]] = row.get("status") or "not_assessed"
    for row in (signal or {}).get("beyond_bar") or []:
        if isinstance(row, dict) and row.get("concept_id"):
            status_by_id[row["concept_id"]] = row.get("status") or "not_assessed"
    concepts = []
    for node in graph.nodes:
        state = states.get(node.id)
        concepts.append(
            ConceptInsight(
                concept_id=node.id,
                name=node.name,
                origin=node.origin,
                bar_depth=node.bar_depth,
                confidence=0.0 if state is None else state.confidence,
                depth=0.0 if state is None else state.depth_estimate,
                attempts=0 if state is None else state.attempts,
                status=status_by_id.get(node.id, "not_assessed"),
            )
        )
    return concepts


def _path_turn(turn: SessionTurn, names: dict[str, str]) -> PathTurn:
    detail = turn.evaluation_detail if isinstance(turn.evaluation_detail, dict) else {}
    llm = detail.get("llm") if isinstance(detail.get("llm"), dict) else {}
    vague = any(
        isinstance(item, dict) and item.get("vague") for item in detail.get("concept_updates") or []
    )
    latency = None
    if turn.asked_at and turn.answered_at:
        latency = max(0, int((turn.answered_at - turn.asked_at).total_seconds() * 1000))
    return PathTurn(
        index=turn.turn_index,
        move=turn.move,
        move_proposed=detail.get("move_proposed") or turn.move,
        override_reason=detail.get("override_reason"),
        concept=names.get(turn.concept_id or "", turn.concept_id),
        question=turn.question,
        coverage=turn.evaluation_coverage,
        vague=vague,
        alias=llm.get("alias"),
        profile=llm.get("profile"),
        ladder_level=llm.get("ladder_level"),
        latency_ms=latency,
        paste_count=int((turn.integrity or {}).get("paste_count") or 0)
        if isinstance(turn.integrity, dict)
        else 0,
        anomaly=bool((turn.integrity or {}).get("anomaly"))
        if isinstance(turn.integrity, dict)
        else False,
    )


def _web_sources(session: InterviewSession) -> list[str]:
    state = session.concept_state if isinstance(session.concept_state, dict) else {}
    web_notes = state.get("_web_notes")
    if not isinstance(web_notes, dict):
        return []
    seen: dict[str, None] = {}
    for entry in web_notes.values():
        if not isinstance(entry, dict):
            continue
        for url in entry.get("urls") or []:
            if isinstance(url, str) and url.strip():
                seen.setdefault(url.strip(), None)
    return list(seen)


def _metrics_dump(metrics: SessionMetrics | None) -> dict | None:
    if metrics is None:
        return None
    return {
        "verdict": metrics.verdict,
        "score": metrics.score,
        "bar_coverage": metrics.bar_coverage,
        "avg_confidence": metrics.avg_confidence,
        "turns": metrics.turns,
        "moves_by_type": metrics.moves_by_type or {},
    }
