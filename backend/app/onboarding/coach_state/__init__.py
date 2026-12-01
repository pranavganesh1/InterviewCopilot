"""Conversation-scoped coach context. Other modules import only from this package."""

from app.onboarding.coach_state._reply_guard import guard_coach_reply
from app.onboarding.coach_state._store import (
    delete_for_conversation,
    delete_for_user,
    get,
    merge,
    migrate_legacy,
    set_context,
)

set = set_context

__all__ = [
    "delete_for_conversation",
    "delete_for_user",
    "get",
    "guard_coach_reply",
    "merge",
    "migrate_legacy",
    "set",
    "set_context",
]
