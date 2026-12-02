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


_GOOD_COVERAGE = {"good", "excellent"}
_DRIFT_MOVES = {"neighbour", "switch", "drift"}


def _share(part: int, whole: int) -> float:
    if whole <= 0:
        return 0.0
    return part / whole


def quality_rows(events: list[dict], traces: list[dict]) -> list[tuple[str, str, float]]:
    """System-quality metrics for one day. Rates are 0–1 except latency, which is milliseconds."""
    rows: list[tuple[str, str, float]] = []
    grouped: dict[str, list[dict]] = {}
    for trace in traces:
        dim = f"{trace.get('alias') or ''}|{trace.get('profile') or ''}"
        grouped.setdefault(dim, []).append(trace)
    for dim, items in grouped.items():
        vague = [
            item
            for item in items
            if item.get("vague")
            or any(
                isinstance(update, dict) and update.get("vague")
                for update in item.get("concept_updates") or []
            )
        ]
        if not vague:
            continue
        accepted = 0
        for item in vague:
            coverages = [
                update.get("coverage")
                for update in item.get("concept_updates") or []
                if isinstance(update, dict) and update.get("vague")
            ]
            if item.get("coverage") in _GOOD_COVERAGE or any(
                coverage in _GOOD_COVERAGE for coverage in coverages
            ):
                accepted += 1
        rows.append(("vague_acceptance_rate", dim, _share(accepted, len(vague))))

    if traces:
        repairs = sum(
            1
            for trace in traces
            if trace.get("policy_changes") or int(trace.get("repair_attempts") or 0) > 0
        )
        rows.append(("repair_rate", "", _share(repairs, len(traces))))
        levels: dict[str, int] = {}
        moves: dict[str, int] = {}
        dynamic = 0
        for trace in traces:
            level = str(trace.get("ladder_level") or "direct")
            levels[level] = levels.get(level, 0) + 1
            move = str(trace.get("move_final") or "")
            if move in _DRIFT_MOVES:
                moves[move] = moves.get(move, 0) + 1
            if trace.get("concept_added"):
                dynamic += 1
        for level, count in levels.items():
            rows.append(("fallback_rate", level, _share(count, len(traces))))
        for move, count in moves.items():
            rows.append(("drift_share", move, _share(count, len(traces))))
        rows.append(("dynamic_concept_rate", "", _share(dynamic, len(traces))))

    started = completed = aborted = 0
    sources: dict[str, int] = {}
    report_latencies: list[float] = []
    incidents: dict[str, int] = {}
    verdicts: dict[str, int] = {}
    coverages: list[float] = []
    dive_started = dive_done = 0
    for event in events:
        name = event.get("name")
        props = event.get("props") or {}
        if name == "session_started":
            started += 1
        elif name == "session_completed":
            completed += 1
            verdict = props.get("verdict")
            if verdict:
                verdicts[str(verdict)] = verdicts.get(str(verdict), 0) + 1
            if props.get("bar_coverage") is not None:
                coverages.append(float(props["bar_coverage"]))
        elif name == "session_aborted":
            aborted += 1
        elif name == "question_served":
            source = str(props.get("source") or "")
            sources[source] = sources.get(source, 0) + 1
        elif name == "report_generated" and props.get("latency_ms") is not None:
            report_latencies.append(float(props["latency_ms"]))
        elif name == "incident_opened":
            module = str(props.get("module") or "")
            incidents[module] = incidents.get(module, 0) + 1
        elif name == "onboarding_deep_dive_item":
            status = str(props.get("status") or "started")
            if status in {"completed", "done"}:
                dive_done += 1
            else:
                dive_started += 1
    if started:
        rows.append(("completion_rate", "", _share(completed, started)))
        rows.append(("abort_rate", "", _share(aborted, started)))
    source_total = sum(sources.values())
    for source, count in sources.items():
        rows.append(("question_source_share", source, _share(count, source_total)))
    if report_latencies:
        rows.append(("report_latency_p50_ms", "", _percentile(report_latencies, 50)))
        rows.append(("report_latency_p95_ms", "", _percentile(report_latencies, 95)))
    incident_total = sum(incidents.values())
    for module, count in incidents.items():
        rows.append(("incident_rate", module, _share(count, incident_total)))
    verdict_total = sum(verdicts.values())
    for verdict, count in verdicts.items():
        rows.append(("verdict_share", verdict, _share(count, verdict_total)))
    if coverages:
        rows.append(("avg_bar_coverage", "", sum(coverages) / len(coverages)))
    if dive_started or dive_done:
        rows.append(("deep_dive_completion_rate", "", _share(dive_done, dive_started + dive_done)))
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
    traces: list[dict] = []
    coll = getattr(mongo_db, "interview_traces", None)
    if coll is not None:
        trace_cursor = coll.find({"created_at": {"$gte": start, "$lt": end}})
        traces = await trace_cursor.to_list(length=10_000)
    rows = _rows_for(events) + quality_rows(events, traces)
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
