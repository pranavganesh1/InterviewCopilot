"""add user answer patterns

Revision ID: a8d4f1c62e10
Revises: f7c2e5b13a42
Create Date: 2026-12-02 14:10:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a8d4f1c62e10"
down_revision: str | Sequence[str] | None = "f7c2e5b13a42"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_answer_patterns",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("pattern", sa.String(length=48), nullable=False),
        sa.Column("occurrences", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("opportunities", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_seen_session", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "pattern"),
    )


def downgrade() -> None:
    op.drop_table("user_answer_patterns")
