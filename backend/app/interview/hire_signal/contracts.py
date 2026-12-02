"""Admin-only hire signal. Candidates never receive these models."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class BarResult(BaseModel):
    concept_id: str
    name: str
    bar_depth: int
    depth_estimate: float
    confidence: float
    status: Literal["met", "partial", "not_met", "not_assessed"]
    weight: float


class HireThresholds(BaseModel):
    min_confidence: float = 0.5
    met_slack: float = 0.25
    partial_slack: float = 1.0
    min_bar_coverage: float = 0.5
    strong_hire: float = 0.85
    hire: float = 0.7
    lean_no: float = 0.5
    critical_weight: float = 2.0


class HireSignal(BaseModel):
    verdict: Literal["strong_hire", "hire", "lean_no", "no_hire", "insufficient_evidence"]
    score: float
    bar_coverage: float
    per_concept: list[BarResult]
    beyond_bar: list[BarResult]
    graph_is_flat: bool
    thresholds: dict
    computed_at: datetime
    version: str = "hire_signal@1"
