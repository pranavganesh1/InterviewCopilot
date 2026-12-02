"""Deep-dive plan and run shapes."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Facet = Literal["contribution", "impact", "challenges", "decisions", "achievements"]
FACET_ORDER: tuple[Facet, ...] = (
    "contribution",
    "impact",
    "challenges",
    "decisions",
    "achievements",
)
MAJOR_CATEGORIES = ("project", "internship", "experience", "work")
COLLECTION = "deep_dive_runs"
PROMPT_COLLECTION = "deep_dive_prompts"


class DeepDiveItem(BaseModel):
    vault_item_id: str
    title: str
    category: str
    missing: list[Facet]
    asked: list[Facet] = Field(default_factory=list)
    status: Literal["pending", "active", "done", "skipped"] = "pending"


class DeepDiveRun(BaseModel):
    run_id: str
    user_id: str
    conversation_id: str
    resume_id: str | None = None
    items: list[DeepDiveItem]
    general_mode: bool
    status: Literal["active", "completed", "skipped", "superseded"]
    created_at: datetime
    completed_at: datetime | None = None
