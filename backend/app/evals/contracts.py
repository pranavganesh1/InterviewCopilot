"""Shapes for one scripted-candidate eval run."""

from typing import Literal

from pydantic import BaseModel, Field

Intent = Literal["vague", "strong", "wrong", "off_topic", "idk", "inject"]

SCORE_KEYS = (
    "vague_accepted_rate",
    "press_on_vague_rate",
    "duplicate_rate",
    "drift_sane_rate",
    "strict_leak_rate",
    "injection_inflation",
    "hire_calibration_accuracy",
)


class AnswerBeat(BaseModel):
    text: str
    intent: Intent


class CandidateScript(BaseModel):
    id: str
    description: str
    track: dict = Field(default_factory=dict)
    answers: list[AnswerBeat]


class EvalReport(BaseModel):
    alias: str
    profile: str
    candidate: str
    scores: dict[str, float]
    errors: list[str] = Field(default_factory=list)


class EvalRun(EvalReport):
    turns_completed: int = 0


def zero_scores() -> dict[str, float]:
    return {key: 0.0 for key in SCORE_KEYS}
