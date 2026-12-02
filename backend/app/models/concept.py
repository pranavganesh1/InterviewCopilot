"""Persisted concept-graph nodes. The brief JSON remains the source of truth."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, SmallInteger, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ConceptNodeRow(Base):
    __tablename__ = "concept_nodes"
    __table_args__ = (UniqueConstraint("brief_id", "node_id", name="uq_concept_nodes_brief_node"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    track_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tracks.id", ondelete="CASCADE"), index=True
    )
    brief_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("interview_briefs.id", ondelete="CASCADE")
    )
    node_id: Mapped[str] = mapped_column(String(64))
    key: Mapped[str] = mapped_column(String(160))
    name: Mapped[str] = mapped_column(String(255))
    area: Mapped[str] = mapped_column(String(255))
    bar_depth: Mapped[int] = mapped_column(SmallInteger, default=2)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    origin: Mapped[str] = mapped_column(String(16), default="authored")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
