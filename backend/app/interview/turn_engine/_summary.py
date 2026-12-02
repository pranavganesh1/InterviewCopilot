"""Guided end-of-session concept confidence. No bar or hire-signal fields."""

from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import select

from app.interview.turn_engine._completion import _graph, _states
from app.models.interview import SessionTurn


class GuidedConcept(BaseModel):
    name: str
    confidence_band: Literal["low", "medium", "high"]
    confidence_pct: int
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)


class GuidedSummary(BaseModel):
    concepts: list[GuidedConcept]


def _band(confidence: float) -> Literal["low", "medium", "high"]:
    if confidence >= 0.7:
        return "high"
    if confidence >= 0.4:
        return "medium"
    return "low"


def _texts(turn, *names: str) -> list[str]:
    for name in names:
        value = turn.get(name) if isinstance(turn, dict) else getattr(turn, name, None)
        if isinstance(value, list):
            return [str(item) for item in value if str(item).strip()]
    return []


def _concept_id(turn) -> str | None:
    value = turn.get("concept_id") if isinstance(turn, dict) else getattr(turn, "concept_id", None)
    return str(value) if value else None


def _unique(items: list[str], limit: int = 3) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.strip()
        if not key or key.lower() in seen:
            continue
        seen.add(key.lower())
        out.append(key)
        if len(out) >= limit:
            break
    return out


def guided_summary(graph, states, turns) -> GuidedSummary:
    """Lowest confidence first, at most 12 concepts the candidate actually touched."""
    by_id = {node.id: node for node in graph.nodes}
    rows: list[GuidedConcept] = []
    for concept_id, state in states.items():
        node = by_id.get(concept_id)
        if node is None or state.attempts <= 0:
            continue
        strengths: list[str] = []
        gaps: list[str] = []
        for turn in turns:
            if _concept_id(turn) != concept_id:
                continue
            strengths.extend(_texts(turn, "evaluation_strengths", "strengths"))
            gaps.extend(_texts(turn, "evaluation_gaps", "gaps"))
        confidence = max(0.0, min(1.0, float(state.confidence)))
        rows.append(
            GuidedConcept(
                name=node.name,
                confidence_band=_band(confidence),
                confidence_pct=int(round(confidence * 100)),
                strengths=_unique(strengths),
                gaps=_unique(gaps),
            )
        )
    rows.sort(key=lambda row: (row.confidence_pct, row.name))
    return GuidedSummary(concepts=rows[:12])


async def summary_for_session(db, session) -> GuidedSummary:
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
    return guided_summary(graph, states, turns)
