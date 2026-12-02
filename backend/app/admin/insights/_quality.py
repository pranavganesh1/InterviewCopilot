"""Time series of system-quality metrics from analytics_daily."""

from datetime import UTC, datetime, timedelta

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import AnalyticsDaily


class QualityPoint(BaseModel):
    day: str
    metric: str
    dimension: str
    value: float


class QualityReport(BaseModel):
    points: list[QualityPoint]
    evals: list[QualityPoint]


async def quality_series(db: AsyncSession, *, days: int = 30) -> QualityReport:
    since = datetime.now(UTC).date() - timedelta(days=days)
    rows = (
        (
            await db.execute(
                select(AnalyticsDaily)
                .where(AnalyticsDaily.day >= since)
                .order_by(AnalyticsDaily.day, AnalyticsDaily.metric)
            )
        )
        .scalars()
        .all()
    )
    points: list[QualityPoint] = []
    evals: list[QualityPoint] = []
    for row in rows:
        point = QualityPoint(
            day=row.day.isoformat(),
            metric=row.metric,
            dimension=row.dimension,
            value=float(row.value),
        )
        if row.metric.startswith("eval_"):
            evals.append(point)
        else:
            points.append(point)
    if evals:
        latest = max(point.day for point in evals)
        evals = [point for point in evals if point.day == latest]
    return QualityReport(points=points, evals=evals)
