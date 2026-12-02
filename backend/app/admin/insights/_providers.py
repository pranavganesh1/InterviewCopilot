"""Roll up llm_call_logs into per-alias stats for the admin panel."""

import math
from datetime import UTC, datetime, timedelta

from pydantic import BaseModel

from app.db.mongo import get_mongo_db


class ProviderStat(BaseModel):
    alias: str
    calls: int
    error_rate: float
    p50_ms: float
    p95_ms: float
    cost_usd: float
    fallback_share: float


def _percentile(values: list[float], percent: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = math.ceil(percent / 100 * len(ordered)) - 1
    return float(ordered[max(0, min(rank, len(ordered) - 1))])


async def provider_stats(days: int = 7) -> list[ProviderStat]:
    since = datetime.now(UTC) - timedelta(days=days)
    buckets: dict[str, dict] = {}
    cursor = get_mongo_db().llm_call_logs.find({"created_at": {"$gte": since}})
    async for doc in cursor:
        alias = str(doc.get("model") or "unknown")
        bucket = buckets.setdefault(
            alias,
            {"calls": 0, "errors": 0, "fallbacks": 0, "cost": 0.0, "latencies": []},
        )
        bucket["calls"] += 1
        if str(doc.get("status") or "ok") != "ok":
            bucket["errors"] += 1
        if doc.get("fallback") or int(doc.get("model_index") or 0) > 0:
            bucket["fallbacks"] += 1
        bucket["cost"] += float(doc.get("estimated_cost_usd") or 0)
        if doc.get("latency_ms") is not None:
            bucket["latencies"].append(float(doc["latency_ms"]))
    rows = [
        ProviderStat(
            alias=alias,
            calls=bucket["calls"],
            error_rate=round(bucket["errors"] / bucket["calls"], 4) if bucket["calls"] else 0.0,
            p50_ms=_percentile(bucket["latencies"], 50),
            p95_ms=_percentile(bucket["latencies"], 95),
            cost_usd=round(bucket["cost"], 6),
            fallback_share=(
                round(bucket["fallbacks"] / bucket["calls"], 4) if bucket["calls"] else 0.0
            ),
        )
        for alias, bucket in buckets.items()
    ]
    rows.sort(key=lambda row: (-row.calls, row.alias))
    return rows
