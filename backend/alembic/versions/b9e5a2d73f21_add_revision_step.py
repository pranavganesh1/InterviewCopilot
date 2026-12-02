"""add revision step

Revision ID: b9e5a2d73f21
Revises: a8d4f1c62e10
Create Date: 2026-12-02 15:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b9e5a2d73f21"
down_revision: str | Sequence[str] | None = "a8d4f1c62e10"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "user_concept_mastery",
        sa.Column("revision_step", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("user_concept_mastery", "revision_step")
