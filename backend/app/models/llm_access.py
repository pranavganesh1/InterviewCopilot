import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

# Any JSON scalar or container an admin setting may hold (bools and ints included).
JsonValue = bool | int | float | str | list | dict


class LlmModelOrderRow(Base):
    """Ordered provider/model fallback list for one user, or the admin default.

    ``user_id`` NULL is the admin (paid-route) order; at most one such row exists.
    ``entries`` is ``[{"provider", "model", "enabled"}, ...]`` in priority order;
    ``embedding`` is the optional ``{"provider", "model"}`` embedding choice.
    """

    __tablename__ = "llm_model_orders"
    __table_args__ = (
        # Postgres treats NULLs as distinct, so the admin row needs its own guard.
        Index(
            "uq_llm_model_orders_admin",
            text("(user_id IS NULL)"),
            unique=True,
            postgresql_where=text("user_id IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        unique=True,
    )
    entries: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    embedding: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AppSettingRow(Base):
    """Admin-managed application setting (key -> JSON value)."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[JsonValue] = mapped_column(JSONB, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
