"""llm access: paid flag, onboarding access, model orders, app settings, local provider

Revision ID: a1c2e3f4b5d6
Revises: c3e8a1b74d90
Create Date: 2026-12-02 15:00:00.000000

"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1c2e3f4b5d6"
down_revision: str | Sequence[str] | None = "c3e8a1b74d90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Initial fallback order and per-provider default model (the catalog's default
# alias without its ``provider/`` prefix). Frozen here: a migration must not
# depend on application code that can change later.
_INITIAL_ORDER = ("gemini", "openrouter", "nim", "groq")
_DEFAULT_MODEL = {
    "gemini": "gemini-flash-latest",
    "openrouter": "meta-llama/llama-3.3-70b-instruct",
    "nim": "nvidia/nemotron-3.5-lightning-30b-a3b",
    "groq": "openai/gpt-oss-120b",
}
_ADMIN_EMBEDDING = {"provider": "gemini", "model": "text-embedding-004"}


def _model_for(provider: str, alias: str | None) -> str:
    if alias:
        prefix = f"{provider}/"
        return alias[len(prefix) :] if alias.startswith(prefix) else alias
    return _DEFAULT_MODEL[provider]


def _copy_credentials_into_orders() -> None:
    """Seed one model order per credential scope (each user, then the global one)."""
    conn = op.get_bind()
    rows = conn.execute(
        sa.text("SELECT user_id, provider, model_alias, enabled FROM provider_credentials")
    ).all()
    scopes: dict[object, dict[str, tuple[str | None, bool]]] = {}
    for user_id, provider, alias, enabled in rows:
        scopes.setdefault(user_id, {})[provider] = (alias, enabled)

    orders = sa.table(
        "llm_model_orders",
        sa.column("id", sa.UUID()),
        sa.column("user_id", sa.UUID()),
        sa.column("entries", postgresql.JSONB()),
        sa.column("embedding", postgresql.JSONB(none_as_null=True)),
    )
    for user_id, creds in scopes.items():
        entries = [
            {"provider": p, "model": _model_for(p, creds[p][0]), "enabled": True}
            for p in _INITIAL_ORDER
            if p in creds and creds[p][1]
        ]
        conn.execute(
            sa.insert(orders).values(
                id=uuid.uuid4(),
                user_id=user_id,
                entries=entries,
                embedding=_ADMIN_EMBEDDING if user_id is None else None,
            )
        )


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("is_paid", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column(
        "users",
        sa.Column(
            "onboarding_access",
            sa.String(length=16),
            server_default=sa.text("'default'"),
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_users_onboarding_access",
        "users",
        "onboarding_access IN ('default', 'allowed', 'blocked')",
    )

    op.add_column("provider_credentials", sa.Column("base_url", sa.Text(), nullable=True))
    op.alter_column("provider_credentials", "encrypted_key", nullable=True)

    op.create_table(
        "llm_model_orders",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=True),
        sa.Column(
            "entries",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("embedding", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uq_llm_model_orders_user_id"),
    )
    op.create_index(
        "uq_llm_model_orders_admin",
        "llm_model_orders",
        [sa.text("(user_id IS NULL)")],
        unique=True,
        postgresql_where=sa.text("user_id IS NULL"),
    )

    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("value", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("key"),
    )

    _copy_credentials_into_orders()


def downgrade() -> None:
    """Drop the new tables/columns; ``local`` rows cannot exist without a base URL."""
    op.drop_table("app_settings")
    op.drop_index("uq_llm_model_orders_admin", table_name="llm_model_orders")
    op.drop_table("llm_model_orders")

    op.execute("DELETE FROM provider_credentials WHERE provider = 'local'")
    op.alter_column("provider_credentials", "encrypted_key", nullable=False)
    op.drop_column("provider_credentials", "base_url")

    op.drop_constraint("ck_users_onboarding_access", "users", type_="check")
    op.drop_column("users", "onboarding_access")
    op.drop_column("users", "is_paid")
