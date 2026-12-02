"""Roll per-turn habits into per-user rates."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.interview.answer_patterns.contracts import HABIT_PATTERNS, Habit
from app.interview.answer_patterns.detectors import detect_patterns
from app.interview.coding import classify_question_kind
from app.models.interview import SessionTurn
from app.models.metrics import UserAnswerPattern

_LLM_ONLY = {"no_tradeoff", "jargon_without_explanation"}


def accumulate(turns: list[dict]) -> dict[str, dict[str, int]]:
    totals = {name: {"occurrences": 0, "opportunities": 0} for name in HABIT_PATTERNS}
    for turn in turns:
        answer = str(turn.get("answer") or "")
        if not answer.strip():
            continue
        tags = {str(tag) for tag in (turn.get("tags") or [])}
        fired, opportunities = detect_patterns(
            answer,
            coding=bool(turn.get("coding")),
            coverage=str(turn.get("coverage") or "partial"),
        )
        for name in HABIT_PATTERNS:
            applicable = name in opportunities or name in _LLM_ONLY or name in tags
            hit = name in fired or name in tags
            if name in tags:
                applicable = True
                hit = True
            if applicable:
                totals[name]["opportunities"] += 1
            if hit and applicable:
                totals[name]["occurrences"] += 1
    return totals


def habits_to_show(totals: dict[str, dict[str, int]], *, minimum: int = 3) -> list[Habit]:
    rows: list[Habit] = []
    for name, counts in totals.items():
        opportunities = int(counts.get("opportunities") or 0)
        if opportunities < minimum:
            continue
        occurrences = int(counts.get("occurrences") or 0)
        rows.append(
            Habit(
                pattern=name,
                occurrences=occurrences,
                opportunities=opportunities,
                rate=occurrences / opportunities,
            )
        )
    rows.sort(key=lambda row: (-row.rate, row.pattern))
    return rows[:3]


def with_habits(payload: dict, habits: list[Habit]) -> dict:
    payload["habits"] = [habit.model_dump() for habit in habits]
    return payload


def _coding(turn: SessionTurn) -> bool:
    kind = classify_question_kind(turn.question or "", turn.question_type, None)
    return kind in {"coding", "code_read"}


async def persist_session_patterns(db, session) -> None:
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
    recorded = []
    for turn in turns:
        if not (turn.answer or "").strip():
            continue
        detail = turn.evaluation_detail if isinstance(turn.evaluation_detail, dict) else {}
        recorded.append(
            {
                "answer": turn.answer,
                "coding": _coding(turn),
                "coverage": turn.evaluation_coverage or "partial",
                "tags": detail.get("answer_tags") or [],
            }
        )
    totals = accumulate(recorded)
    for pattern, counts in totals.items():
        if counts["opportunities"] <= 0:
            continue
        stmt = pg_insert(UserAnswerPattern).values(
            user_id=session.user_id,
            pattern=pattern,
            occurrences=counts["occurrences"],
            opportunities=counts["opportunities"],
            last_seen_session=session.id,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["user_id", "pattern"],
            set_={
                "occurrences": UserAnswerPattern.occurrences + counts["occurrences"],
                "opportunities": UserAnswerPattern.opportunities + counts["opportunities"],
                "last_seen_session": session.id,
            },
        )
        await db.execute(stmt)


async def habits_for_user(db, user_id) -> list[dict]:
    rows = (
        (await db.execute(select(UserAnswerPattern).where(UserAnswerPattern.user_id == user_id)))
        .scalars()
        .all()
    )
    totals = {
        row.pattern: {"occurrences": row.occurrences, "opportunities": row.opportunities}
        for row in rows
    }
    return [habit.model_dump() for habit in habits_to_show(totals)]
