"""add admin analytics indexes

Revision ID: 1f0c4a9d7b62
Revises: 7c1f2a9b4e6d
Create Date: 2026-11-30 20:15:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "1f0c4a9d7b62"
down_revision: str | Sequence[str] | None = "7c1f2a9b4e6d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SESSION_INDEX = "ix_interview_sessions_status_completed_at"
_REPORT_INDEX = "ix_feedback_reports_created_at"


def upgrade() -> None:
    """Index the status/date scans used by the admin rollups."""
    op.create_index(
        _SESSION_INDEX,
        "interview_sessions",
        ["status", "completed_at"],
        unique=False,
    )
    op.create_index(_REPORT_INDEX, "feedback_reports", ["created_at"], unique=False)


def downgrade() -> None:
    """Drop only these indexes; no data operations."""
    op.drop_index(_REPORT_INDEX, table_name="feedback_reports")
    op.drop_index(_SESSION_INDEX, table_name="interview_sessions")
