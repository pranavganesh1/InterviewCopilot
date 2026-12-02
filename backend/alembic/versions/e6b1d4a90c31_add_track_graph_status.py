"""add track graph_status

Revision ID: e6b1d4a90c31
Revises: d5a9c3e81b20
Create Date: 2026-12-02 12:40:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e6b1d4a90c31"
down_revision: str | Sequence[str] | None = "d5a9c3e81b20"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tracks",
        sa.Column("graph_status", sa.String(16), server_default="none", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("tracks", "graph_status")
