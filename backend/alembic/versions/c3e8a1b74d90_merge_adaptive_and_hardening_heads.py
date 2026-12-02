"""merge adaptive-interviewer and hardening heads

Revision ID: c3e8a1b74d90
Revises: b9e5a2d73f21, 1f0c4a9d7b62
Create Date: 2026-12-02 13:30:00
"""

from collections.abc import Sequence

revision: str = "c3e8a1b74d90"
down_revision: str | Sequence[str] | None = ("b9e5a2d73f21", "1f0c4a9d7b62")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
