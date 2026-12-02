"""add refresh tokens

Revision ID: b8d4f0c32e51
Revises: a7c3e9b21d40
Create Date: 2026-11-30 20:10:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b8d4f0c32e51"
down_revision: str | Sequence[str] | None = "a7c3e9b21d40"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _columns(table: str) -> set[str] | None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table(table):
        return None
    return {col["name"] for col in insp.get_columns(table)}


def upgrade() -> None:
    """Mobile bearer families live in bearer_refresh_tokens.

    Databases that already applied the original form of this revision have the
    UUID family table under the name refresh_tokens. Cookie sessions own that
    name, so rename the old table when it is still the bearer schema.
    """
    if _columns("bearer_refresh_tokens") is not None:
        return
    existing = _columns("refresh_tokens")
    if existing is not None and "family_id" in existing:
        op.rename_table("refresh_tokens", "bearer_refresh_tokens")
        return
    op.create_table(
        "bearer_refresh_tokens",
        sa.Column("jti", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("family_id", sa.UUID(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replaced_by", sa.UUID(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )


def downgrade() -> None:
    bind = op.get_bind()
    if sa.inspect(bind).has_table("bearer_refresh_tokens"):
        op.drop_table("bearer_refresh_tokens")
