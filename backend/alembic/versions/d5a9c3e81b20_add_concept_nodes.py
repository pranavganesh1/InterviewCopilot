"""add concept_nodes

Revision ID: d5a9c3e81b20
Revises: c4e8a1b27d90
Create Date: 2026-12-02 12:10:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d5a9c3e81b20"
down_revision: str | Sequence[str] | None = "c4e8a1b27d90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "concept_nodes",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "track_id", sa.Uuid(), sa.ForeignKey("tracks.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "brief_id",
            sa.Uuid(),
            sa.ForeignKey("interview_briefs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("node_id", sa.String(64), nullable=False),
        sa.Column("key", sa.String(160), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("area", sa.String(255), nullable=False),
        sa.Column("bar_depth", sa.SmallInteger(), nullable=False, server_default="2"),
        sa.Column("weight", sa.Float(), nullable=False, server_default="1"),
        sa.Column("origin", sa.String(16), nullable=False, server_default="authored"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("brief_id", "node_id", name="uq_concept_nodes_brief_node"),
    )
    op.create_index("ix_concept_nodes_track_key", "concept_nodes", ["track_id", "key"])


def downgrade() -> None:
    op.drop_index("ix_concept_nodes_track_key", table_name="concept_nodes")
    op.drop_table("concept_nodes")
