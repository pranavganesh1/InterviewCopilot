"""add heal_attempts

Revision ID: c4e8a1b27d90
Revises: b8d4f0c32e51
Create Date: 2026-12-01 11:05:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c4e8a1b27d90"
down_revision: str | Sequence[str] | None = "b8d4f0c32e51"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tracks",
        sa.Column("heal_attempts", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "interview_sessions",
        sa.Column("heal_attempts", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("interview_sessions", "heal_attempts")
    op.drop_column("tracks", "heal_attempts")
