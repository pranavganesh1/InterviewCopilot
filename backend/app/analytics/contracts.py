"""Versioned analytics events. Props must not carry answer or resume text."""

import os
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from app.core.logging import get_logger

log = get_logger(__name__)

_PII_KEYS = frozenset({"answer", "text", "resume", "message", "email"})


class EventName(StrEnum):
    session_started = "session_started"
    session_completed = "session_completed"
    session_aborted = "session_aborted"
    turn_answered = "turn_answered"
    question_served = "question_served"
    concept_drift = "concept_drift"
    assistance_used = "assistance_used"
    onboarding_deep_dive_item = "onboarding_deep_dive_item"
    report_generated = "report_generated"
    incident_opened = "incident_opened"
    incident_resolved = "incident_resolved"
    prompt_profile_used = "prompt_profile_used"
    integrity_signal = "integrity_signal"
    phase_result = "phase_result"


class AnalyticsEvent(BaseModel):
    v: int = 1
    name: str
    ts: datetime
    user_id: str | None = None
    session_id: str | None = None
    track_id: str | None = None
    props: dict = Field(default_factory=dict)


def scrub_props(props: dict) -> dict:
    """Raise in tests. In other environments drop the forbidden keys and warn."""
    bad = sorted(_PII_KEYS.intersection(props))
    if not bad:
        return dict(props)
    if os.environ.get("PYTEST_CURRENT_TEST"):
        raise ValueError(f"pii_props:{','.join(bad)}")
    log.warning("analytics_pii_dropped", module="analytics", keys=bad)
    return {key: value for key, value in props.items() if key not in _PII_KEYS}
