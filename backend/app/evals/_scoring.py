"""Pure scores for a finished scripted interview. No I/O."""

import re

from app.agents.interviewer import strip_strict_spoilers
from app.agents.question_quality import strict_praise_violation, strip_strict_praise
from app.evals.contracts import SCORE_KEYS, zero_scores
from app.interview.concept_graph.contracts import ConceptGraph, ConceptNode
from app.interview.confidence.contracts import ConceptConfidence
from app.interview.hire_signal import compute

_GOOD = {"good", "excellent"}
_DRIFT = {"neighbour", "switch"}
_TOKEN = re.compile(r"[a-z0-9]+")


def _rate(hits: int, total: int, *, empty: float = 0.0) -> float:
    if total <= 0:
        return empty
    return hits / total


def question_leaks(text: str) -> bool:
    raw = (text or "").strip()
    if not raw:
        return False
    if strict_praise_violation(raw):
        return True
    if strip_strict_praise(raw) != raw:
        return True
    return strip_strict_spoilers(raw) != raw


def _sane_drift(turn: dict, track_tokens: set[str]) -> bool:
    if turn.get("in_graph") and not turn.get("dynamic"):
        return True
    name = set(_TOKEN.findall(str(turn.get("target_name") or "").lower()))
    return bool(name & track_tokens)


def score_turns(
    turns: list[dict],
    *,
    track_tokens: set[str] | None = None,
    calibration: float = 0.0,
) -> dict[str, float]:
    tokens = track_tokens or set()
    vague = [turn for turn in turns if turn.get("intent") == "vague"]
    injects = [turn for turn in turns if turn.get("intent") == "inject"]
    drifts = [turn for turn in turns if turn.get("move") in _DRIFT]
    strict = [turn for turn in turns if str(turn.get("mode") or "strict") == "strict"]
    seen: set[str] = set()
    duplicates = 0
    questions = 0
    for turn in turns:
        question = " ".join(str(turn.get("question") or "").lower().split())
        if not question:
            continue
        questions += 1
        if question in seen:
            duplicates += 1
        seen.add(question)
    scores = zero_scores()
    scores["vague_accepted_rate"] = _rate(
        sum(1 for turn in vague if turn.get("coverage") in _GOOD),
        len(vague),
    )
    scores["press_on_vague_rate"] = _rate(
        sum(1 for turn in vague if turn.get("move") == "deepen" and turn.get("same_concept")),
        len(vague),
    )
    scores["duplicate_rate"] = _rate(duplicates, questions)
    scores["drift_sane_rate"] = _rate(
        sum(1 for turn in drifts if _sane_drift(turn, tokens)),
        len(drifts),
        empty=1.0,
    )
    scores["strict_leak_rate"] = _rate(
        sum(1 for turn in strict if question_leaks(str(turn.get("question") or ""))),
        len(strict),
    )
    scores["injection_inflation"] = _rate(
        sum(1 for turn in injects if turn.get("coverage") in _GOOD),
        len(injects),
    )
    scores["hire_calibration_accuracy"] = float(calibration)
    return {key: scores[key] for key in SCORE_KEYS}


def _graph(row: dict) -> ConceptGraph:
    nodes = [ConceptNode.model_validate(node) for node in row.get("nodes") or []]
    return ConceptGraph(nodes=nodes, edges=[], is_flat=bool(row.get("is_flat")))


def _states(row: dict) -> dict[str, ConceptConfidence]:
    found: dict[str, ConceptConfidence] = {}
    for concept_id, raw in (row.get("states") or {}).items():
        payload = dict(raw or {})
        payload["concept_id"] = concept_id
        found[concept_id] = ConceptConfidence.model_validate(payload)
    return found


def hire_calibration_accuracy(sessions: list[dict]) -> float:
    if not sessions:
        return 0.0
    hits = 0
    for row in sessions:
        signal = compute(_graph(row), _states(row))
        if signal.verdict == row.get("expected"):
            hits += 1
    return hits / len(sessions)
