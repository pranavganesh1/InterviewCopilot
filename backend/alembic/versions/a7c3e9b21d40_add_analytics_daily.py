"""add analytics daily

Revision ID: a7c3e9b21d40
Revises: aa795f6bc0c0
Create Date: 2026-11-30 19:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a7c3e9b21d40"
down_revision: str | Sequence[str] | None = "aa795f6bc0c0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "analytics_daily",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("metric", sa.String(length=64), nullable=False),
        sa.Column("dimension", sa.String(length=128), nullable=False, server_default=""),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "day",
            "metric",
            "dimension",
            name="uq_analytics_daily_day_metric_dimension",
        ),
    )


def downgrade() -> None:
    op.drop_table("analytics_daily")
