"""feedback report status (ready | pending | needs_key)

Revision ID: c4f6a8b0d2e4
Revises: a1c2e3f4b5d6
Create Date: 2026-12-02 19:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c4f6a8b0d2e4"
down_revision: str | Sequence[str] | None = "a1c2e3f4b5d6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Existing reports are complete, so they start as ``ready``."""
    op.add_column(
        "feedback_reports",
        sa.Column("status", sa.String(length=16), server_default="ready", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("feedback_reports", "status")
