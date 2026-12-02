"""add users.token_version and the refresh_tokens family store

Revision ID: 7c1f2a9b4e6d
Revises: b4d7e91f2c30
Create Date: 2026-11-30 20:05:00.000000

Reversible: downgrade drops only the new table/indexes and the new column.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "7c1f2a9b4e6d"
down_revision: str | Sequence[str] | None = "b4d7e91f2c30"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    user_cols = {col["name"] for col in insp.get_columns("users")}
    if "token_version" not in user_cols:
        op.add_column(
            "users",
            sa.Column("token_version", sa.Integer(), nullable=False, server_default=sa.text("0")),
        )
    # The adaptive-interviewer branch created a UUID refresh_tokens table.
    # Cookie sessions need the string family table, so move the bearer rows aside.
    if insp.has_table("refresh_tokens") and not insp.has_table("bearer_refresh_tokens"):
        names = {col["name"] for col in insp.get_columns("refresh_tokens")}
        if "family_id" in names and "family" not in names:
            op.rename_table("refresh_tokens", "bearer_refresh_tokens")
            insp = sa.inspect(bind)
    if insp.has_table("refresh_tokens"):
        return
    op.create_table(
        "refresh_tokens",
        sa.Column("jti", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("family", sa.String(length=64), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("replaced_by", sa.String(length=64), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("jti"),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"], unique=False)
    op.create_index("ix_refresh_tokens_family", "refresh_tokens", ["family"], unique=False)
    op.create_index(
        "ix_refresh_tokens_family_revoked", "refresh_tokens", ["family", "revoked"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_refresh_tokens_family_revoked", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_family", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_user_id", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")
    op.drop_column("users", "token_version")
