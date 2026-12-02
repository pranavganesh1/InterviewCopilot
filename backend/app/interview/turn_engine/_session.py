"""Start and continue an explorative session. Legacy sessions never enter here."""

from datetime import UTC, datetime
from types import SimpleNamespace

from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from app.agents.interviewer import AnswerEvaluation, TurnDecision
from app.interview.agenda import build_agenda
from app.interview.concept_graph import ConceptGraph, ConceptNode, load_graph
from app.interview.concept_graph.core import concept_key
from app.interview.confidence import ConceptConfidence
from app.interview.turn_engine._engine import run_explorative_turn
from app.interview.turn_engine._stall import seed_question
from app.models.metrics import UserConceptMastery
from app.models.track import Track
from app.websearch import concept_notes


def _slots(graph: ConceptGraph, agenda, existing: list | None) -> list[dict]:
    by_id = {node.id: node for node in graph.nodes}
    slots = []
    for entry in agenda.entries:
        node = by_id.get(entry.concept_id)
        if node is None:
            continue
        slots.append(
            {
                "topic": node.name,
                "objective": f"Assess {node.name}",
                "difficulty": "intermediate",
            }
        )
    if not slots and graph.nodes:
        slots.append(
            {
                "topic": graph.nodes[0].name,
                "objective": f"Assess {graph.nodes[0].name}",
                "difficulty": "foundational",
            }
        )
    opts = None
    if isinstance(existing, list) and existing and isinstance(existing[0], dict):
        opts = existing[0].get("_session_opts")
    if isinstance(opts, dict) and slots:
        slots[0] = {**slots[0], "_session_opts": opts}
    return slots


def _states(raw: dict | None) -> dict[str, ConceptConfidence]:
    states = {}
    for key, value in (raw or {}).items():
        if key.startswith("_") or not isinstance(value, dict):
            continue
        states[key] = ConceptConfidence.model_validate({**value, "concept_id": key})
    return states


def _with_dynamic(graph: ConceptGraph, raw: dict | None) -> ConceptGraph:
    extra = []
    known = {node.id for node in graph.nodes}
    for item in (raw or {}).get("_dynamic_nodes") or []:
        if not isinstance(item, dict) or item.get("id") in known:
            continue
        extra.append(ConceptNode.model_validate(item))
    if not extra:
        return graph
    return graph.model_copy(update={"nodes": [*graph.nodes, *extra]})


async def _revision_due(db, user_id) -> list[str]:
    now = datetime.now(UTC)
    rows = (
        await db.execute(
            select(UserConceptMastery.concept_key).where(
                UserConceptMastery.user_id == user_id,
                UserConceptMastery.next_review_at.is_not(None),
                UserConceptMastery.next_review_at <= now,
            )
        )
    ).all()
    return [concept_key(row[0]) for row in rows]


async def start_explorative(
    db,
    session,
    brief_content,
    *,
    user,
    mongo_db=None,
    weak_names: list[str] | None = None,
    persona_id: str | None = None,
    defense_mode: bool = False,
) -> TurnDecision:
    graph = await load_graph(db, session.track_id)
    if not graph.nodes:
        graph = ConceptGraph(
            nodes=[
                ConceptNode(
                    id="core",
                    name="Core concepts",
                    area="Core concepts",
                    bar_depth=2,
                    origin="flat",
                )
            ],
            edges=[],
            is_flat=True,
        )
    due = await _revision_due(db, user.id)
    agenda = build_agenda(
        graph,
        duration_minutes=int(session.duration_minutes or 60),
        weak_concept_keys=[concept_key(name) for name in (weak_names or [])],
        project_defense=defense_mode,
        revision_due_keys=due,
        persona_id=persona_id,
        seed=str(session.id),
    )
    session.engine = "explorative"
    node = next(
        (item for item in graph.nodes if item.id == agenda.opening_concept_id), graph.nodes[0]
    )
    track = await db.get(Track, session.track_id)
    notes, urls = await concept_notes(
        track or SimpleNamespace(id=session.track_id, subject=""),
        node,
    )
    session.concept_state = (
        {"_web_notes": {node.id: {"notes": notes, "urls": urls}}} if (notes or urls) else {}
    )
    session.agenda = agenda.model_dump()
    session.question_plan = _slots(graph, agenda, session.question_plan)
    flag_modified(session, "concept_state")
    flag_modified(session, "agenda")
    flag_modified(session, "question_plan")
    question = seed_question(graph, agenda.opening_concept_id, []) or "Walk through one example."
    decision = TurnDecision(
        evaluation=AnswerEvaluation(coverage="none"),
        decision="next_area",
        next_question=question,
        question_area=node.area[:255],
    )
    object.__setattr__(decision, "move", "opening")
    object.__setattr__(decision, "target_concept", node.id)
    return decision


async def decide_explorative(db, session, brief_content, *, last_answer, mongo_db) -> TurnDecision:
    graph = _with_dynamic(await load_graph(db, session.track_id), session.concept_state)
    states = _states(session.concept_state if isinstance(session.concept_state, dict) else {})
    from app.interview.agenda.contracts import Agenda

    agenda = Agenda.model_validate(session.agenda)
    from app.models.interview import SessionTurn

    turns = (
        (
            await db.execute(
                select(SessionTurn)
                .where(SessionTurn.session_id == session.id)
                .order_by(SessionTurn.turn_index)
            )
        )
        .scalars()
        .all()
    )
    turn_rows = [
        {
            "question": turn.question,
            "answer": turn.answer,
            "move": turn.move,
            "concept_id": turn.concept_id,
        }
        for turn in turns
    ]
    duration = int(session.duration_minutes or 60)
    from app.services.interview_service import _minutes_remaining

    try:
        remaining = max(0.0, _minutes_remaining(session))
    except Exception:
        remaining = float(duration)
    ratio = remaining / duration if duration else 0
    current = next((turn.concept_id for turn in reversed(turns) if turn.concept_id), None)
    target_id = current or agenda.opening_concept_id
    raw_state = session.concept_state if isinstance(session.concept_state, dict) else {}
    web_notes = dict(raw_state.get("_web_notes") or {})
    if target_id and target_id not in web_notes:
        node = next((item for item in graph.nodes if item.id == target_id), None)
        if node is not None:
            track = await db.get(Track, session.track_id)
            notes, urls = await concept_notes(
                track or SimpleNamespace(id=session.track_id, subject=""),
                node,
            )
            web_notes[target_id] = {"notes": notes, "urls": urls}
    reference_notes = str((web_notes.get(target_id or "") or {}).get("notes") or "")
    consecutive = 0
    for turn in reversed(turns):
        if turn.concept_id and turn.concept_id == current and turn.answer is not None:
            consecutive += 1
        else:
            break
    result = await run_explorative_turn(
        session=session,
        graph=graph,
        states=states,
        agenda=agenda,
        turns=turn_rows,
        last_answer=last_answer or "",
        meta={
            "current_id": current,
            "time_left_ratio": ratio,
            "consecutive_same": consecutive,
            "remaining_turns": 5,
            "mode": session.mode,
            "track_id": str(session.track_id),
            "assisted": bool(turns and turns[-1].assisted),
            "reference_notes": reference_notes,
        },
        mongo_db=mongo_db,
    )
    stored = {key: value.model_dump() for key, value in result.states.items()}
    stored["_dynamic_nodes"] = [
        node.model_dump() for node in result.graph.nodes if node.origin == "dynamic"
    ]
    if web_notes:
        stored["_web_notes"] = web_notes
    session.concept_state = stored
    flag_modified(session, "concept_state")
    decision = result.decision
    object.__setattr__(decision, "move", result.move)
    object.__setattr__(decision, "target_concept", result.concept_id)
    object.__setattr__(
        decision,
        "_explorative_meta",
        {
            "concept_updates": result.trace.get("concept_updates") or [],
            "llm": {
                "ladder_level": result.ladder_level,
                "schema_version": "explorative_turn@1",
            },
            "answer_tags": result.trace.get("answer_tags") or [],
        },
    )
    return decision
