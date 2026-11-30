"""Notification payloads. Delivery is a stub until a push provider exists."""

from typing import Literal

from pydantic import BaseModel, Field


class Notification(BaseModel):
    user_id: str
    kind: Literal["report_ready", "brief_ready", "deep_dive_reminder", "revision_due"]
    data: dict = Field(default_factory=dict)
