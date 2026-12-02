"""guided unlock by completed strict count

Revision ID: b2d3e4f5a6c7
Revises: c4f6a8b0d2e4
Create Date: 2026-12-02 20:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b2d3e4f5a6c7"
down_revision: str | Sequence[str] | None = "c4f6a8b0d2e4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Unlock Guided mode on tracks that already have >= 3 completed strict sessions."""
    op.execute(
        "UPDATE progression_states SET guided_state = 'UNLOCKED' WHERE strict_completed >= 3"
    )


def downgrade() -> None:
    # Unlock state is non-reversible once granted under the count-based rule.
    pass
