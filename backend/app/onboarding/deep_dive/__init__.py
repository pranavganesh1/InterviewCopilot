"""Resume deep-dive. Other modules import only from this package."""

from app.onboarding.deep_dive._apply import apply_reply
from app.onboarding.deep_dive._lifecycle import (
    DeepDiveStart,
    DeepDiveStatus,
    dismiss,
    on_resume_processed,
    skip,
    start,
    status,
)
from app.onboarding.deep_dive._plan import build_plan, next_question_target
from app.onboarding.deep_dive._retrieve import relevant_experience
from app.onboarding.deep_dive._store import (
    get_active,
    mark_prompt_dismissed,
    prompt_state,
    save,
    set_latest_resume,
    supersede_active,
)
from app.onboarding.deep_dive._turn import (
    FACET_QUESTION_TEMPLATES,
    DeepDiveReply,
    ExtractedFacet,
    NewAchievement,
    handle_message,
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
    "DeepDiveReply",
    "DeepDiveRun",
    "DeepDiveStart",
    "DeepDiveStatus",
    "ExtractedFacet",
    "FACET_QUESTION_TEMPLATES",
    "Facet",
    "NewAchievement",
    "apply_reply",
    "build_plan",
    "dismiss",
    "get_active",
    "handle_message",
    "mark_prompt_dismissed",
    "next_question_target",
    "on_resume_processed",
    "prompt_state",
    "relevant_experience",
    "save",
    "set_latest_resume",
    "skip",
    "start",
    "status",
    "supersede_active",
]
