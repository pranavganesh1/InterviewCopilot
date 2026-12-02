"""Idempotent daily aggregates. Later plans add metrics; these are the first set."""

from datetime import UTC, date, datetime, timedelta

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import AnalyticsDaily


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (pct / 100.0) * (len(ordered) - 1)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    frac = rank - low
    return ordered[low] * (1 - frac) + ordered[high] * frac


def _rows_for(events: list[dict]) -> list[tuple[str, str, float]]:
    counts: dict[tuple[str, str], float] = {}
    latencies: dict[str, list[float]] = {}

    def bump(metric: str, dimension: str = "", amount: float = 1.0) -> None:
        counts[(metric, dimension)] = counts.get((metric, dimension), 0.0) + amount

    for event in events:
        name = event.get("name")
        props = event.get("props") or {}
        if name == "session_started":
            bump("sessions_started")
        elif name == "session_completed":
            bump("sessions_completed")
        elif name == "session_aborted":
            bump("sessions_aborted")
        elif name == "turn_answered":
            bump("turns_answered")
            model = str(props.get("model") or "")
            if props.get("latency_ms") is not None:
                latencies.setdefault(model, []).append(float(props["latency_ms"]))
        elif name == "question_served":
            bump("question_source_count", str(props.get("source") or ""))
        elif name == "incident_opened":
            bump("incidents_opened")
    rows = [(metric, dimension, value) for (metric, dimension), value in counts.items()]
    for model, samples in latencies.items():
        rows.append(("turn_latency_p50_ms", model, _percentile(samples, 50)))
        rows.append(("turn_latency_p95_ms", model, _percentile(samples, 95)))
    return rows


def rows_from_eval_reports(reports: list[dict]) -> list[tuple[str, str, float]]:
    """Eval scores become `eval_<metric>` rows dimensioned by alias|profile."""
    rows: list[tuple[str, str, float]] = []
    for report in reports:
        alias = str(report.get("alias") or "")
        profile = str(report.get("profile") or "")
        dimension = f"{alias}|{profile}"
        for metric, value in (report.get("scores") or {}).items():
            rows.append((f"eval_{metric}", dimension, float(value)))
    return rows


async def rollup_day(day: date, mongo_db, db: AsyncSession) -> int:
    start = datetime.combine(day, datetime.min.time(), tzinfo=UTC)
    end = start + timedelta(days=1)
    cursor = mongo_db.analytics_events.find({"ts": {"$gte": start, "$lt": end}})
    events = await cursor.to_list(length=10_000)
    rows = _rows_for(events)
    if not rows:
        return 0
    for metric, dimension, value in rows:
        stmt = pg_insert(AnalyticsDaily).values(
            day=day,
            metric=metric,
            dimension=dimension,
            value=value,
        )
        stmt = stmt.on_conflict_do_update(
            constraint="uq_analytics_daily_day_metric_dimension",
            set_={"value": stmt.excluded.value},
        )
        await db.execute(stmt)
    await db.commit()
    return len(rows)
