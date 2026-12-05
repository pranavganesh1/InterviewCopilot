"""What the interviewer sees. Bar numbers stay in code."""

from app.interview.agenda.contracts import Agenda
from app.interview.concept_graph.contracts import ConceptGraph
from app.interview.concept_graph.core import neighbours
from app.interview.confidence.contracts import ConceptConfidence
from app.llm.safety import wrap_untrusted

_DIFFICULTY = {"low": "foundational", "medium": "intermediate", "high": "advanced"}


def _band(confidence: float) -> str:
    if confidence < 0.4:
        return "low"
    if confidence >= 0.7:
        return "high"
    return "medium"


def build_payload(
    *,
    graph: ConceptGraph,
    states: dict[str, ConceptConfidence],
    agenda: Agenda,
    turns: list,
    last_answer: str,
    mode: str,
    persona_id: str | None,
    time_left_ratio: float,
    remaining_turns: int,
    candidate_snapshot: dict | None,
    relevant_experience: list,
    nudges: list[str],
    current_id: str | None = None,
    opening: bool = False,
    prior_questions: list[str] | None = None,
    reference_notes: str = "",
) -> dict:
    by_id = {node.id: node for node in graph.nodes}
    current = by_id.get(current_id or "")
    current_state = states.get(current.id) if current is not None else None
    difficulty_target = _DIFFICULTY[_band(current_state.confidence) if current_state else "low"]
    trimmed_prior = list(prior_questions or [])[-40:]
    if opening:
        opening_concept = (
            None
            if current is None
            else {
                "id": current.id,
                "name": current.name,
                "area": current.area,
                "core_for_this_role": current.bar_depth >= 2,
                "probes": list(current.probes)[:4],
            }
        )
        payload = {
            "mode": mode,
            "persona_id": persona_id,
            "move_hint": "opening",
            "opening_concept": opening_concept,
            "difficulty_target": difficulty_target,
            "candidate_snapshot": candidate_snapshot or {},
            "relevant_experience": relevant_experience,
            "prior_questions": trimmed_prior,
        }
        if reference_notes:
            payload["reference_notes"] = reference_notes
        blob = str(payload)
        if "bar_depth" in blob:
            raise RuntimeError("payload leaked bar_depth")
        return payload
    visited = []
    for node in graph.nodes:
        state = states.get(node.id)
        if state is None or state.attempts == 0:
            continue
        visited.append(
            {
                "id": node.id,
                "name": node.name,
                "band": _band(state.confidence),
                "core_for_this_role": node.bar_depth >= 2,
            }
        )
    seen = {item.get("concept_id") for item in turns if isinstance(item, dict)}
    unvisited = [entry.concept_id for entry in agenda.entries if entry.concept_id not in seen][:6]
    recent = []
    for turn in turns[-6:]:
        if not isinstance(turn, dict):
            continue
        recent.append(
            {
                "question": turn.get("question"),
                "answer": wrap_untrusted("answer", str(turn.get("answer") or "")),
                "move": turn.get("move"),
            }
        )
    neighbour_rows = []
    if current is not None:
        for node, relation in neighbours(graph, current.id):
            state = states.get(node.id)
            neighbour_rows.append(
                {
                    "id": node.id,
                    "name": node.name,
                    "relation": relation,
                    "band": _band(state.confidence) if state else "low",
                    "core_for_this_role": node.bar_depth >= 2,
                }
            )
    payload = {
        "mode": mode,
        "persona_id": persona_id,
        "time_left_ratio": time_left_ratio,
        "remaining_turns": remaining_turns,
        "current_concept": None
        if current is None
        else {
            "id": current.id,
            "name": current.name,
            "core_for_this_role": current.bar_depth >= 2,
            "neighbours": neighbour_rows,
        },
        "unvisited_agenda": unvisited,
        "visited": visited,
        "recent_turns": recent,
        "asked": [str(turn.get("question") or "") for turn in turns if isinstance(turn, dict)],
        "prior_questions": trimmed_prior,
        "difficulty_target": difficulty_target,
        "nudges": nudges,
        "relevant_experience": relevant_experience,
        "candidate_snapshot": candidate_snapshot or {},
        "last_answer": last_answer,
    }
    if reference_notes:
        payload["reference_notes"] = reference_notes
    blob = str(payload)
    if "bar_depth" in blob:
        raise RuntimeError("payload leaked bar_depth")
    return payload
