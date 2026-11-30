"""Shared types for the phase runner. No I/O."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict

LadderLevel = Literal[
    "direct",
    "retry",
    "model_fallback",
    "repair",
    "deterministic_fallback",
]


class Phase(StrEnum):
    INTERVIEW_TURN = "INTERVIEW_TURN"
    INTERVIEW_OPENING = "INTERVIEW_OPENING"
    ONBOARDING_TURN = "ONBOARDING_TURN"
    ASSISTANCE = "ASSISTANCE"
    STRUCTURED_PARSE = "STRUCTURED_PARSE"
    BRIEF_AUTHORING = "BRIEF_AUTHORING"
    CONCEPT_GRAPH_AUTHORING = "CONCEPT_GRAPH_AUTHORING"
    FEEDBACK_REPORT = "FEEDBACK_REPORT"
    EMBEDDING = "EMBEDDING"
    VECTOR_UPSERT = "VECTOR_UPSERT"
    NATS_PUBLISH = "NATS_PUBLISH"
    S3_UPLOAD = "S3_UPLOAD"
    DB_WRITE = "DB_WRITE"
    ANALYTICS_ROLLUP = "ANALYTICS_ROLLUP"


class RetryPolicy(BaseModel):
    model_config = ConfigDict(frozen=True)

    max_attempts: int
    base_delay_s: float
    max_delay_s: float
    total_budget_s: float
    jitter: float = 0.2
    retry_on: frozenset[str]
    use_model_fallback: bool
    use_repair_mode: bool


class AttemptCtx(BaseModel):
    model_config = ConfigDict(frozen=True)

    attempt: int
    model_index: int
    repair_mode: bool


class PhaseResult[T](BaseModel):
    value: T
    attempts: int
    ladder_level: LadderLevel
    causes: list[str]
