"""Drive the explorative engine in memory. Tests use the mock provider."""

import json
import os
import re
from pathlib import Path
from types import SimpleNamespace

import yaml

from app.evals._scoring import hire_calibration_accuracy, score_turns
from app.evals.contracts import CandidateScript, EvalRun, zero_scores
from app.gateway.llm import CALL_PROFILES
from app.gateway.mock import MockMatch, mock_mode_enabled, register_mock_response
from app.interview.agenda import build_agenda
from app.interview.concept_graph.contracts import ConceptGraph, ConceptNode
from app.interview.turn_engine import run_explorative_turn

_PROFILE_DIR = Path(__file__).resolve().parents[1] / "llm" / "prompts" / "profiles"

_TOKEN = re.compile(r"[a-z0-9]+")
_ROOT = Path(__file__).resolve().parent
_CANDIDATES = _ROOT / "candidates"
_GOLD = _ROOT / "gold" / "hire_calibration.yaml"
_NODES = (
    ("arrays", "Arrays", "How does an array give you O(1) index access?"),
    ("two-pointers", "Two pointers", "When do two pointers beat a nested scan?"),
    ("hash-maps", "Hash maps", "How do you resolve a collision in a hash map?"),
    ("trees", "Trees", "How would you search a balanced tree?"),
    ("graphs", "Graphs", "When would you pick BFS over DFS?"),
    ("system-basics", "System basics", "Where does a request spend its time?"),
)
_MOCK = {
    "evaluation": {"coverage": "partial", "strengths": [], "gaps": ["Needs a concrete case."]},
    "decision": "follow_up",
    "next_question": "How does that choice change the lookup?",
    "question_area": "Arrays",
    "move": "deepen",
    "target_concept": "arrays",
    "concept_updates": [],
    "vague": True,
}


def load_candidate(candidate_id: str) -> CandidateScript:
    path = _CANDIDATES / f"{candidate_id}.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return CandidateScript.model_validate(raw)


def load_candidates(selector: str) -> list[CandidateScript]:
    if selector.strip().lower() == "all":
        paths = sorted(_CANDIDATES.glob("*.yaml"))
    else:
        paths = [_CANDIDATES / f"{selector}.yaml"]
    found = []
    for path in paths:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        found.append(CandidateScript.model_validate(raw))
    return found


def load_gold() -> list[dict]:
    raw = yaml.safe_load(_GOLD.read_text(encoding="utf-8")) or {}
    return list(raw.get("sessions") or [])


def _track_tokens(track: dict) -> set[str]:
    blob = " ".join(str(track.get(key) or "") for key in ("type", "subject", "company", "areas"))
    return set(_TOKEN.findall(blob.lower()))


def _graph() -> ConceptGraph:
    return ConceptGraph(
        nodes=[
            ConceptNode(
                id=node_id,
                name=name,
                area="Backend",
                bar_depth=2,
                seed_questions=[seed],
            )
            for node_id, name, seed in _NODES
        ],
        edges=[],
        is_flat=False,
    )


def _known_alias(alias: str) -> str | None:
    if alias in CALL_PROFILES or alias.startswith("mock"):
        return None
    return f"unknown alias: {alias}"


def _known_profile(profile: str) -> str | None:
    if not (_PROFILE_DIR / f"{profile}.yaml").is_file():
        return f"unknown profile: {profile}"
    return None


def _fast_env() -> dict[str, str | None]:
    keys = {
        "RESILIENCE_INTERVIEW_TURN_MAX_ATTEMPTS": "1",
        "RESILIENCE_INTERVIEW_TURN_BASE_DELAY_S": "0",
    }
    previous = {key: os.environ.get(key) for key in keys}
    os.environ.update(keys)
    return previous


def _restore_env(previous: dict[str, str | None]) -> None:
    for key, value in previous.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


async def run_eval(alias: str, profile: str, candidate: CandidateScript, *, turns: int) -> EvalRun:
    errors = [item for item in (_known_alias(alias), _known_profile(profile)) if item]
    if errors:
        return EvalRun(
            alias=alias,
            profile=profile,
            candidate=candidate.id,
            scores=zero_scores(),
            errors=errors,
        )
    calibration = hire_calibration_accuracy(load_gold())
    graph = _graph()
    original = {node.id for node in graph.nodes}
    agenda = build_agenda(
        graph,
        duration_minutes=30,
        weak_concept_keys=[],
        project_defense=False,
        revision_due_keys=[],
        persona_id=None,
        seed=f"eval-{candidate.id}",
    )
    session = SimpleNamespace(id=f"eval-{candidate.id}", user_id=None)
    states: dict = {}
    history: list[dict] = []
    current = agenda.opening_concept_id
    recorded: list[dict] = []
    if mock_mode_enabled(alias):
        register_mock_response(MockMatch(agent="interviewer"), json.dumps(_MOCK))
    previous_env = _fast_env()
    try:
        beats = list(candidate.answers)[: max(turns, 0)]
        for beat in beats:
            result = await run_explorative_turn(
                session=session,
                graph=graph,
                states=states,
                agenda=agenda,
                turns=history,
                last_answer=beat.text,
                meta={"mode": "strict", "time_left_ratio": 1, "remaining_turns": 5},
                mongo_db=None,
            )
            graph = result.graph
            states = result.states
            added = bool(result.trace.get("concept_added"))
            name = next(
                (node.name for node in graph.nodes if node.id == result.concept_id),
                result.concept_id,
            )
            recorded.append(
                {
                    "intent": beat.intent,
                    "coverage": result.decision.evaluation.coverage,
                    "move": result.move,
                    "same_concept": result.concept_id == current,
                    "question": result.decision.next_question,
                    "mode": "strict",
                    "in_graph": result.concept_id in original and not added,
                    "dynamic": added,
                    "target_name": name,
                }
            )
            history.append(
                {"question": result.decision.next_question, "concept_id": result.concept_id}
            )
            current = result.concept_id
    except Exception as exc:  # noqa: BLE001 — one bad combo must not stop the matrix
        errors.append(str(exc))
        return EvalRun(
            alias=alias,
            profile=profile,
            candidate=candidate.id,
            scores=zero_scores(),
            errors=errors,
        )
    finally:
        _restore_env(previous_env)
    return EvalRun(
        alias=alias,
        profile=profile,
        candidate=candidate.id,
        scores=score_turns(
            recorded,
            track_tokens=_track_tokens(candidate.track),
            calibration=calibration,
        ),
        errors=errors,
        turns_completed=len(recorded),
    )
