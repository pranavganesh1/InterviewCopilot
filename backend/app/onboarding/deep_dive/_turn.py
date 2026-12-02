"""One deep-dive turn. Code picks the facet; the model only extracts."""

import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, Field

from app.agents.onboarding import is_ack_only, is_negative_or_skip, wants_stop_session
from app.llm.prompts import render_prompt
from app.llm.safety import wrap_untrusted
from app.onboarding.coach_state import guard_coach_reply
from app.onboarding.deep_dive._plan import next_question_target
from app.onboarding.deep_dive._store import save
from app.onboarding.deep_dive.contracts import FACET_ORDER, DeepDiveRun, Facet

STOP_REPLY = "No problem — you can continue anytime from your dashboard."
GENERAL_QUESTIONS = (
    "What's the piece of work you're proudest of, and what was your part in it?",
    "Any achievement, award or result you're proud of that isn't on your resume?",
)
FACET_QUESTION_TEMPLATES: dict[Facet, str] = {
    "contribution": "On {title}, which parts did you personally build or decide — not the team?",
    "impact": "On {title}, what changed because of your work?",
    "challenges": "On {title}, what was hard and how did you handle it?",
    "decisions": "On {title}, what did you decide, and what did you turn down?",
    "achievements": "On {title}, what result are you proud of that a resume line would miss?",
}


class ExtractedFacet(BaseModel):
    vault_item_id: str
    facet: Facet
    value: str = Field(max_length=600)


class NewAchievement(BaseModel):
    title: str
    details: dict = Field(default_factory=dict)


class DeepDiveReply(BaseModel):
    reply: str
    extracted: list[ExtractedFacet] = Field(default_factory=list)
    new_achievements: list[NewAchievement] = Field(default_factory=list)
    done: bool = False


def _progress(run: DeepDiveRun) -> dict:
    if run.general_mode and not any(item.category != "general" for item in run.items):
        done = len(run.items)
        return {"done": done, "total": len(GENERAL_QUESTIONS)}
    done = sum(1 for item in run.items if item.status in {"done", "skipped"})
    return {"done": done, "total": len(run.items)}


def _title(run: DeepDiveRun) -> str | None:
    for item in run.items:
        if item.status == "active":
            return item.title
    for item in run.items:
        if item.status == "pending":
            return item.title
    return run.items[0].title if run.items else None


def _shape(reply: str, run: DeepDiveRun) -> dict:
    guarded, _reason = guard_coach_reply(
        reply,
        action={"action": "ask"},
        coach_ctx={},
        last_assistant="",
    )
    return {
        "reply": guarded,
        "items_created": [],
        "items_updated": [],
        "onboarding_complete": False,
        "phase": "profile",
        "show_goal_menu": False,
        "preparation_preferences": {},
        "conversation_mode": "deep_dive",
        "show_starters": False,
        "candidate_background": {},
        "coach_context": {},
        "offer_start_interview": None,
        "deep_dive": {
            "run_id": run.run_id,
            "progress": _progress(run),
            "current_item_title": _title(run),
        },
    }


def _template(facet: Facet, title: str) -> str:
    return FACET_QUESTION_TEMPLATES[facet].format(title=title)


async def _ask_model(run: DeepDiveRun, message: str, item, facet: Facet) -> DeepDiveReply:
    from app.gateway.structured import structured_completion
    from app.resilience import Phase, run_phase

    rendered = render_prompt(
        "deep_dive",
        "interview-chat",
        item_title=item.title,
        item_category=item.category,
        target_facet=facet,
    )
    payload = {
        "template": "deep_dive",
        "target_facet": facet,
        "item_title": item.title,
        "answer": wrap_untrusted("answer", (message or "")[:2000]),
        "recent_messages": [],
    }

    async def _attempt(_ctx):
        return await structured_completion(
            system=rendered.system,
            user_payload=payload,
            schema=DeepDiveReply,
            meta={"agent": "onboarding"},
            user_id=uuid.UUID(run.user_id) if run.user_id else None,
            max_attempts=1,
            purpose="onboarding",
        )

    async def _fallback() -> DeepDiveReply:
        return DeepDiveReply(reply=_template(facet, item.title))

    outcome = await run_phase(
        Phase.ONBOARDING_TURN,
        _attempt,
        fallback=_fallback,
        entity={"module": "onboarding"},
    )
    reply = outcome.value
    return reply if isinstance(reply, DeepDiveReply) else DeepDiveReply.model_validate(reply)


async def handle_message(
    *,
    db,
    mongo_db,
    user,
    message: str,
    run: DeepDiveRun,
    request_id: str | None,
) -> dict:
    del db, user, request_id
    if wants_stop_session(message):
        run.status = "skipped"
        run.completed_at = datetime.now(UTC)
        await save(mongo_db, run)
        return _shape(STOP_REPLY, run)

    if run.general_mode and not any(item.category != "general" for item in run.items):
        return await _general_turn(mongo_db, run, message)

    item, facet = next_question_target(run)
    if item is None or facet is None:
        run.status = "completed"
        run.completed_at = datetime.now(UTC)
        await save(mongo_db, run)
        return _shape("That's plenty for now. Your interviews can use what you shared.", run)

    if is_negative_or_skip(message):
        item.status = "skipped"
        nxt, nxt_facet = next_question_target(run)
        reply = (
            _template(nxt_facet, nxt.title)
            if nxt is not None and nxt_facet is not None
            else "That's plenty for now. Your interviews can use what you shared."
        )
        if nxt is None:
            run.status = "completed"
            run.completed_at = datetime.now(UTC)
        await save(mongo_db, run)
        return _shape(reply, run)

    if is_ack_only(message):
        await save(mongo_db, run)
        return _shape(_template(facet, item.title), run)

    parsed = await _ask_model(run, message, item, facet)
    if facet not in item.asked:
        item.asked.append(facet)
    for extracted in parsed.extracted:
        if (
            extracted.facet == facet
            and extracted.vault_item_id == item.vault_item_id
            and facet in item.missing
        ):
            item.missing.remove(facet)
    if _filled_enough(item):
        item.status = "done"
    elif item.status == "pending":
        item.status = "active"
    if next_question_target(run) == (None, None):
        run.status = "completed"
        run.completed_at = datetime.now(UTC)
    await save(mongo_db, run)
    reply = parsed.reply or _template(facet, item.title)
    return _shape(reply, run)


def _filled_enough(item) -> bool:
    filled = sum(1 for facet in FACET_ORDER if facet not in item.missing)
    return filled >= 1 and (len(item.asked) >= 2 or not item.missing)


async def _general_turn(mongo_db, run: DeepDiveRun, message: str) -> dict:
    step = len(run.items)
    if step == 0:
        reply = GENERAL_QUESTIONS[1]
    else:
        reply = "Thanks — that's enough to personalise your interviews."
        run.status = "completed"
        run.completed_at = datetime.now(UTC)
    from app.onboarding.deep_dive.contracts import DeepDiveItem

    run.items.append(
        DeepDiveItem(
            vault_item_id=f"general-{step + 1}",
            title=(message or "Achievement")[:120],
            category="general",
            missing=[],
            status="done",
        )
    )
    await save(mongo_db, run)
    return _shape(reply, run)
