"""Analytics public API."""

from app.analytics._consumer import consume_batch, ensure_analytics_collection
from app.analytics._emit import emit
from app.analytics._rollup import quality_rows, rollup_day, rows_from_eval_reports
from app.analytics.contracts import AnalyticsEvent, EventName

__all__ = [
    "AnalyticsEvent",
    "EventName",
    "consume_batch",
    "emit",
    "ensure_analytics_collection",
    "quality_rows",
    "rollup_day",
    "rows_from_eval_reports",
]
