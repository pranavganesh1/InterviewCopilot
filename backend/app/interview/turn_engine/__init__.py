"""Explorative turn engine. Other modules import only from this package."""

from app.interview.turn_engine._completion import on_session_completed
from app.interview.turn_engine._engine import run_explorative_turn
from app.interview.turn_engine._payload import build_payload
from app.interview.turn_engine._resolve import resolve_target
from app.interview.turn_engine._session import decide_explorative, start_explorative
from app.interview.turn_engine._stall import seed_question
from app.interview.turn_engine._summary import GuidedSummary, guided_summary, summary_for_session
from app.interview.turn_engine._trace import TRACE_TTL_DAYS, ensure_trace_indexes, write_trace
from app.interview.turn_engine.contracts import EngineResult, ExplorativeDecision

__all__ = [
    "TRACE_TTL_DAYS",
    "EngineResult",
    "decide_explorative",
    "start_explorative",
    "ExplorativeDecision",
    "GuidedSummary",
    "guided_summary",
    "summary_for_session",
    "build_payload",
    "ensure_trace_indexes",
    "on_session_completed",
    "resolve_target",
    "run_explorative_turn",
    "seed_question",
    "write_trace",
]
