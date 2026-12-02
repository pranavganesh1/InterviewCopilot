"""Guided progressive assistance (conceptual + coding tracks)."""

from uuid import UUID

from pydantic import BaseModel, Field

from app.gateway.structured import structured_completion

# deprecated: use app.interview.coding
from app.interview.coding import (
    CODING_LABELS,
    CONCEPTUAL_LABELS,
    MAX_CODING_LEVEL,
    MAX_CONCEPTUAL_LEVEL,
    is_coding_question,
    label_for_level,
    max_level_for_question,
    next_assistance_level,
)
from app.llm.prompts import section_text

# Backward-compatible aliases used by interview_service / tests.
MAX_ASSISTANCE_LEVEL = MAX_CONCEPTUAL_LEVEL
LEVEL_LABELS = CONCEPTUAL_LABELS

__all__ = [
    "CODING_LABELS",
    "CONCEPTUAL_LABELS",
    "MAX_ASSISTANCE_LEVEL",
    "MAX_CODING_LEVEL",
    "MAX_CONCEPTUAL_LEVEL",
    "LEVEL_LABELS",
    "is_coding_question",
    "label_for_level",
    "max_level_for_question",
    "next_assistance_level",
    "generate_assistance",
    "AssistanceContent",
]


class AssistanceContent(BaseModel):
    level: int = Field(ge=1, le=5)
    assistance_type: str
    content: str = Field(min_length=1, max_length=8000)


CONCEPTUAL_PROMPT = section_text("assistance", "default")
CODING_PROMPT = section_text("assistance", "coding")


async def generate_assistance(*, payload: dict, user_id: UUID | None = None) -> AssistanceContent:
    from app.resilience import Phase, run_phase
    from app.resilience.fallbacks import assistance_fallback

    coding = bool(payload.get("coding"))
    system = CODING_PROMPT if coding else CONCEPTUAL_PROMPT
    level = int(payload.get("level") or 1)
    max_tokens = 350 if level <= 2 else 700 if level <= 4 else 1200
    kind = "coding" if coding else "conceptual"

    async def _attempt(ctx):
        return await structured_completion(
            system=system,
            user_payload=payload,
            schema=AssistanceContent,
            meta={"agent": "assistance"},
            max_tokens=max_tokens,
            max_attempts=1,
            repair_attempts=1,
            timeout_s=20.0,
            ctx=ctx,
            user_id=user_id,
        )

    async def _fallback():
        return AssistanceContent(
            level=max(1, min(level, 5)),
            assistance_type="hint",
            content=assistance_fallback(kind, level),
        )

    outcome = await run_phase(
        Phase.ASSISTANCE,
        _attempt,
        fallback=_fallback,
        entity={"module": "assistance"},
    )
    return outcome.value
