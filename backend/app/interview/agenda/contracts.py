"""Soft agenda for an explorative session. It guides; it does not script."""

from typing import Literal

from pydantic import BaseModel


class AgendaEntry(BaseModel):
    concept_id: str
    reason: Literal["bar", "weak_area", "project_defense", "revision_due", "persona"]
    priority: float


class Agenda(BaseModel):
    entries: list[AgendaEntry]
    time_budget_min: int
    opening_concept_id: str
    created_from: Literal["graph", "flat"]
