"""Scripted-candidate quality checks. Other modules import only from this package."""

from app.evals._runner import load_candidate, load_candidates, load_gold, run_eval
from app.evals._scoring import hire_calibration_accuracy, question_leaks, score_turns
from app.evals.contracts import (
    SCORE_KEYS,
    AnswerBeat,
    CandidateScript,
    EvalReport,
    EvalRun,
    zero_scores,
)

__all__ = [
    "SCORE_KEYS",
    "AnswerBeat",
    "CandidateScript",
    "EvalReport",
    "EvalRun",
    "hire_calibration_accuracy",
    "load_candidate",
    "load_candidates",
    "load_gold",
    "question_leaks",
    "run_eval",
    "score_turns",
    "zero_scores",
]
