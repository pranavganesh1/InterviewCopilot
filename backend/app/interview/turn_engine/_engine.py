"""One explorative turn: evaluate, update confidence, choose a move, trace it."""

import contextlib

from app.agents.interviewer import (
    AnswerEvaluation,
    TurnDecision,
    _guarded_brief_evaluation,
    _guarded_none_evaluation,
    apply_local_policy,
)
from app.analytics import emit
from app.core.config import get_settings
from app.gateway.structured import structured_completion
from app.interview.agenda import guard_move, nudges
from app.interview.confidence import ConceptUpdate, apply_updates
from app.interview.turn_engine._payload import build_payload
from app.interview.turn_engine._resolve import resolve_target
from app.interview.turn_engine._stall import seed_question
from app.interview.turn_engine._trace import write_trace
from app.interview.turn_engine.contracts import EngineResult, ExplorativeDecision
from app.llm.prompts import render_prompt
from app.llm.safety import cap_unsupported_coverage
from app.llm_access import LlmNotConfigured
from app.resilience import Phase, run_phase
from app.resilience.incidents import record

_DEPTH = {"none": 0, "partial": 1, "good": 2, "excellent": 3}


def _legacy(move: str) -> str:
    return {
        "wrap": "complete",
        "deepen": "follow_up",
        "revisit": "follow_up",
        "neighbour": "next_area",
        "switch": "next_area",
        "opening": "next_area",
    }.get(move, "follow_up")


def _short(answer: str):
    text = (answer or "").strip()
    if not text:
        return _guarded_none_evaluation(check="empty_answer")
    from app.agents.interviewer import _IDK_RE

    if _IDK_RE.match(text):
        return _guarded_none_evaluation(check="idk_answer")
    if len(text) < int(get_settings().eval_min_answer_chars):
        return _guarded_brief_evaluation()
    return None


def _current_id(turns, agenda, meta) -> str | None:
    if meta.get("current_id"):
        return meta["current_id"]
    for turn in reversed(turns or []):
        if isinstance(turn, dict) and turn.get("concept_id"):
            return turn["concept_id"]
    return agenda.opening_concept_id


async def run_explorative_turn(
    *,
    session,
    graph,
    states,
    agenda,
    turns,
    last_answer,
    meta,
    mongo_db,
) -> EngineResult:
    meta = meta or {}
    current = _current_id(turns, agenda, meta)
    asked = [str(turn.get("question") or "") for turn in turns or [] if isinstance(turn, dict)]
    short = _short(str(last_answer or ""))
    proposed = None
    level = "direct"
    if short is not None:
        evaluation, _checks = short
        proposed = ExplorativeDecision(
            evaluation=evaluation,
            decision="follow_up",
            next_question=seed_question(graph, current or "", asked) or "Tell me a bit more.",
            question_area=current or "General",
            move="deepen",
            target_concept=current or "",
            concept_updates=[
                ConceptUpdate(concept_id=current or "", demonstrated_depth=0, vague=False)
            ]
            if current
            else [],
        )
    else:
        payload = build_payload(
            graph=graph,
            states=states,
            agenda=agenda,
            turns=turns or [],
            last_answer=str(last_answer or ""),
            mode=meta.get("mode") or "strict",
            persona_id=meta.get("persona_id"),
            time_left_ratio=float(meta.get("time_left_ratio") or 1),
            remaining_turns=int(meta.get("remaining_turns") or 5),
            candidate_snapshot=meta.get("candidate_snapshot"),
            relevant_experience=meta.get("relevant_experience") or [],
            nudges=nudges(graph, states, float(meta.get("time_left_ratio") or 1)),
            current_id=current,
            reference_notes=str(meta.get("reference_notes") or ""),
        )
        rendered = render_prompt("interviewer_explorative", "interview-chat")

        async def _attempt(ctx):
            return await structured_completion(
                system=rendered.system,
                user_payload=payload,
                schema=ExplorativeDecision,
                meta={"agent": "interviewer"},
                user_id=getattr(session, "user_id", None),
                max_tokens=800,
                timeout_s=30,
                max_attempts=1,
                repair_attempts=1,
                ctx=ctx,
            )

        try:
            phase = await run_phase(
                Phase.INTERVIEW_TURN,
                _attempt,
                entity={"module": "turn_engine", "session_id": str(getattr(session, "id", ""))},
            )
            proposed = phase.value
            level = phase.ladder_level
        except LlmNotConfigured:
            raise
        except Exception as exc:  # noqa: BLE001 — stall seed keeps the interview moving
            level = "deterministic_fallback"
            with contextlib.suppress(Exception):
                await record(
                    Phase.INTERVIEW_TURN.value,
                    "turn_engine",
                    "llm_down",
                    entity={"session_id": str(getattr(session, "id", ""))},
                    error=exc,
                    exhausted=True,
                )
            evaluation = AnswerEvaluation(coverage="partial", gaps=["Could not score this answer."])
            proposed = ExplorativeDecision(
                evaluation=evaluation,
                decision="follow_up",
                next_question=seed_question(graph, current or "", asked)
                or "Walk through one example.",
                question_area=current or "General",
                move="deepen",
                target_concept=current or "",
            )
    evaluation = cap_unsupported_coverage(proposed.evaluation, str(last_answer or ""))
    updates = list(proposed.concept_updates)
    if not updates and current:
        updates = [
            ConceptUpdate(
                concept_id=current,
                demonstrated_depth=_DEPTH.get(evaluation.coverage, 0),
                vague=proposed.vague,
                evidence_quote=proposed.concept_updates[0].evidence_quote
                if proposed.concept_updates
                else "",
            )
        ]
    new_states = apply_updates(
        states,
        updates,
        turn_index=len(turns or []),
        answer=str(last_answer or ""),
        assisted=bool(meta.get("assisted")),
    )
    move, target, override = guard_move(
        proposed.move,
        proposed.target_concept or current,
        graph=graph,
        states=new_states,
        time_left_ratio=float(meta.get("time_left_ratio") or 1),
        consecutive_same=int(meta.get("consecutive_same") or 0),
        current_id=current,
    )
    graph, node, added = await resolve_target(
        graph,
        target or proposed.target_concept or current or "",
        str(meta.get("track_id") or ""),
        user_id=getattr(session, "user_id", None),
    )
    question = proposed.next_question
    if override and node.name.lower() not in question.lower():
        question = seed_question(graph, node.id, asked) or question
    decision = TurnDecision(
        evaluation=evaluation,
        decision=_legacy(move),  # type: ignore[arg-type]
        next_question=question or "Walk through one example.",
        question_area=node.area or node.name,
    )
    policy_payload = {
        "mode": meta.get("mode") or "strict",
        "last_answer": last_answer,
        "turns_in_current_area": int(meta.get("turns_in_area") or 0),
        "questions_remaining": int(meta.get("remaining_turns") or 5),
        "current_area": node.area,
    }
    before = decision.next_question
    decision = apply_local_policy(decision, policy_payload)
    policy_changes = [] if before == decision.next_question else ["question_rewritten"]
    if current and node.id != current:
        emit(
            "concept_drift",
            user_id=str(getattr(session, "user_id", "") or "") or None,
            session_id=str(getattr(session, "id", "") or "") or None,
            **{"from": current, "to": node.id, "relation": "switch", "in_graph": not added},
        )
    source = "fallback" if level == "deterministic_fallback" else "seed" if override else "llm"
    emit(
        "question_served",
        user_id=str(getattr(session, "user_id", "") or "") or None,
        session_id=str(getattr(session, "id", "") or "") or None,
        source=source,
    )
    trace = {
        "session_id": str(getattr(session, "id", "")),
        "turn_index": len(turns or []),
        "ladder_level": level,
        "move_proposed": proposed.move,
        "move_final": move,
        "override_reason": override,
        "target_raw": proposed.target_concept,
        "concept_id": node.id,
        "concept_added": added,
        "concept_updates": [item.model_dump() for item in updates],
        "confidence_after": new_states.get(node.id).confidence if node.id in new_states else 0,
        "policy_changes": policy_changes,
        "schema_version": "explorative_turn@1",
        "answer_tags": list(getattr(proposed, "answer_tags", None) or []),
    }
    try:
        await write_trace(mongo_db, trace)
    except Exception:  # noqa: BLE001 — the turn is already decided
        trace["trace_error"] = True
    return EngineResult(
        decision=decision,
        move=move,
        concept_id=node.id,
        states=new_states,
        graph=graph,
        override_reason=override,
        ladder_level=level,
        trace=trace,
    )
