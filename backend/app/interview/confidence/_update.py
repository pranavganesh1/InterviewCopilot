"""Weighted depth and saturating confidence. No I/O."""

import math
import re

from app.interview.confidence.contracts import (
    ConceptConfidence,
    ConceptEvidence,
    ConceptUpdate,
    ConfidenceParams,
)

_SPACE = re.compile(r"\s+")


def _normalise(text: str) -> str:
    return _SPACE.sub(" ", (text or "").lower()).strip()


def apply_update(
    state: ConceptConfidence,
    upd: ConceptUpdate,
    *,
    turn_index: int,
    answer: str,
    assisted: bool,
    params: ConfidenceParams | None = None,
) -> ConceptConfidence:
    chosen = params or ConfidenceParams()
    quote_ok = bool(upd.evidence_quote) and _normalise(upd.evidence_quote) in _normalise(answer)
    depth = (
        min(upd.demonstrated_depth, chosen.vague_depth_cap) if upd.vague else upd.demonstrated_depth
    )
    weight = chosen.w_vague if upd.vague else chosen.w_evidenced if quote_ok else chosen.w_unquoted
    if assisted:
        weight *= chosen.assisted_factor
    new_ws = state.weight_sum + weight
    depth_estimate = (state.depth_estimate * state.weight_sum + depth * weight) / new_ws
    confidence = min(chosen.max_confidence, 1 - math.exp(-new_ws / chosen.saturation))
    if upd.contradiction or (state.attempts > 0 and depth < state.depth_estimate - 1.5):
        confidence *= chosen.contradiction_penalty
    evidence = [
        *state.evidence,
        ConceptEvidence(
            turn_index=turn_index,
            depth=depth,
            quote=upd.evidence_quote,
            vague=upd.vague,
            weight=weight,
        ),
    ][-6:]
    return state.model_copy(
        update={
            "depth_estimate": depth_estimate,
            "confidence": confidence,
            "weight_sum": new_ws,
            "attempts": state.attempts + 1,
            "vague_count": state.vague_count + int(upd.vague),
            "evidence": evidence,
        }
    )


def apply_updates(
    states: dict[str, ConceptConfidence],
    updates: list[ConceptUpdate],
    **kw,
) -> dict[str, ConceptConfidence]:
    current = dict(states)
    for upd in updates:
        state = current.get(upd.concept_id) or ConceptConfidence(concept_id=upd.concept_id)
        current[upd.concept_id] = apply_update(state, upd, **kw)
    return current
