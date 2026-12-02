"""Resume deep-dive. Other modules import only from this package."""

from app.onboarding.deep_dive._plan import build_plan, next_question_target
from app.onboarding.deep_dive._store import (
    get_active,
    mark_prompt_dismissed,
    prompt_state,
    save,
    set_latest_resume,
    supersede_active,
)
from app.onboarding.deep_dive.contracts import (
    FACET_ORDER,
    DeepDiveItem,
    DeepDiveRun,
    Facet,
)

__all__ = [
    "FACET_ORDER",
    "DeepDiveItem",
    "DeepDiveRun",
    "Facet",
    "build_plan",
    "get_active",
    "mark_prompt_dismissed",
    "next_question_target",
    "prompt_state",
    "save",
    "set_latest_resume",
    "supersede_active",
]
