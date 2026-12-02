"""explorative session state

Revision ID: f7c2e5b13a42
Revises: e6b1d4a90c31
Create Date: 2026-12-02 13:20:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "f7c2e5b13a42"
down_revision: str | Sequence[str] | None = "e6b1d4a90c31"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "interview_sessions", sa.Column("concept_state", postgresql.JSONB(), nullable=True)
    )
    op.add_column("interview_sessions", sa.Column("agenda", postgresql.JSONB(), nullable=True))
    op.add_column("interview_sessions", sa.Column("hire_signal", postgresql.JSONB(), nullable=True))
    op.add_column(
        "interview_sessions",
        sa.Column("engine", sa.String(16), nullable=False, server_default="legacy"),
    )
    op.add_column("session_turns", sa.Column("move", sa.String(16), nullable=True))
    op.add_column("session_turns", sa.Column("concept_id", sa.String(64), nullable=True))
    op.add_column("session_turns", sa.Column("question_assets", postgresql.JSONB(), nullable=True))
    op.add_column("session_turns", sa.Column("answer_assets", postgresql.JSONB(), nullable=True))
    op.add_column("session_turns", sa.Column("integrity", postgresql.JSONB(), nullable=True))
    op.create_table(
        "session_metrics",
        sa.Column("session_id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("track_id", sa.Uuid(), nullable=False),
        sa.Column("engine", sa.String(16), nullable=False),
        sa.Column("mode", sa.String(16), nullable=False),
        sa.Column("verdict", sa.String(32), nullable=True),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("bar_coverage", sa.Float(), nullable=True),
        sa.Column("avg_confidence", sa.Float(), nullable=True),
        sa.Column("turns", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("moves_by_type", postgresql.JSONB(), nullable=True),
        sa.Column("provider_mix", postgresql.JSONB(), nullable=True),
        sa.Column("latency_p50_ms", sa.Integer(), nullable=True),
        sa.Column("latency_p95_ms", sa.Integer(), nullable=True),
        sa.Column("retries", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("fallbacks_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("vague_answers", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("dynamic_concepts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["session_id"], ["interview_sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_session_metrics_user_id", "session_metrics", ["user_id"])
    op.create_index("ix_session_metrics_track_id", "session_metrics", ["track_id"])
    op.create_index("ix_session_metrics_created_at", "session_metrics", ["created_at"])
    op.create_index("ix_session_metrics_verdict", "session_metrics", ["verdict"])
    op.create_table(
        "user_concept_mastery",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("concept_key", sa.String(160), nullable=False),
        sa.Column("track_id", sa.Uuid(), nullable=True),
        sa.Column("depth_estimate", sa.Float(), nullable=False, server_default="0"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("sessions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_session_id", sa.Uuid(), nullable=True),
        sa.Column("next_review_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "concept_key"),
    )
    op.create_index(
        "ix_user_concept_mastery_review",
        "user_concept_mastery",
        ["user_id", "next_review_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_user_concept_mastery_review", table_name="user_concept_mastery")
    op.drop_table("user_concept_mastery")
    op.drop_index("ix_session_metrics_verdict", table_name="session_metrics")
    op.drop_index("ix_session_metrics_created_at", table_name="session_metrics")
    op.drop_index("ix_session_metrics_track_id", table_name="session_metrics")
    op.drop_index("ix_session_metrics_user_id", table_name="session_metrics")
    op.drop_table("session_metrics")
    op.drop_column("session_turns", "integrity")
    op.drop_column("session_turns", "answer_assets")
    op.drop_column("session_turns", "question_assets")
    op.drop_column("session_turns", "concept_id")
    op.drop_column("session_turns", "move")
    op.drop_column("interview_sessions", "engine")
    op.drop_column("interview_sessions", "hire_signal")
    op.drop_column("interview_sessions", "agenda")
    op.drop_column("interview_sessions", "concept_state")
