"""Session length for new interviews. Uncalibrated heuristics, not an ability scale.

Legacy sessions have no policy and keep interview_max_turns. A v1 policy is stored
on the session at start. Confidence is recorded for later replay and does not
decide the stop.
"""

from __future__ import annotations

LENGTH_POLICY_VERSION = "v1"

# (max duration minutes inclusive, minimum answers, maximum answers)
_BOUNDS = (
    (20, 4, 8),
    (45, 6, 12),
    (75, 6, 16),
    (10_000, 8, 20),
)

_IMPORTANCE = {"core": 0, "important": 1, "nice_to_have": 2}
_FACETS = (
    "Foundations",
    "Methods and tools",
    "Applied problem-solving",
    "Analysis and judgment",
)


def bounds_for(duration_minutes: int, *, hard_ceiling: int) -> tuple[int, int]:
    """Duration table, never above the existing interview_max_turns ceiling."""
    duration = max(1, int(duration_minutes or 60))
    ceiling = max(1, int(hard_ceiling or 1))
    minimum, maximum = _BOUNDS[-1][1], _BOUNDS[-1][2]
    for limit, low, high in _BOUNDS:
        if duration <= limit:
            minimum, maximum = low, high
            break
    maximum = min(maximum, ceiling)
    minimum = min(minimum, maximum)
    return minimum, maximum


def wrap_buffer_minutes(
    duration_minutes: int,
    *,
    ratio: float = 0.10,
    floor_minutes: float = 2,
    ceiling_minutes: float = 8,
) -> float:
    duration = max(1, int(duration_minutes or 60))
    raw = duration * float(ratio)
    return max(float(floor_minutes), min(float(ceiling_minutes), raw))


def schedule(brief: dict | None, n_max: int) -> tuple[list[str], list[str]]:
    """Priority prefix that fits the budget, then the names left unscheduled."""
    brief = brief or {}
    ranked: list[tuple[int, str]] = []
    for item in brief.get("competencies") or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        if not name:
            continue
        ranked.append((_IMPORTANCE.get(str(item.get("importance") or ""), 1), name))
    if ranked:
        ranked.sort(key=lambda pair: pair[0])
        names = [name for _, name in ranked]
    else:
        names = [
            str(area.get("topic") or "").strip()
            for area in (brief.get("question_areas") or [])
            if isinstance(area, dict) and str(area.get("topic") or "").strip()
        ]
    if not names:
        names = list(_FACETS)
    seen: set[str] = set()
    unique: list[str] = []
    for name in names:
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(name)
    k = max(1, min(len(unique), int(n_max)))
    return unique[:k], unique[k:]


def policy_from_plan(plan: list | None) -> dict | None:
    if not isinstance(plan, list) or not plan or not isinstance(plan[0], dict):
        return None
    opts = plan[0].get("_session_opts")
    if not isinstance(opts, dict):
        return None
    policy = opts.get("length_policy")
    if not isinstance(policy, dict) or policy.get("version") != LENGTH_POLICY_VERSION:
        return None
    return policy


def make_policy(
    brief: dict | None,
    duration_minutes: int,
    *,
    hard_ceiling: int,
    wrap_ratio: float = 0.10,
    wrap_floor: float = 2,
    wrap_ceiling: float = 8,
    coach_budget: int = 4,
    confidence_note: float = 0.70,
) -> dict:
    n_min, n_max = bounds_for(duration_minutes, hard_ceiling=hard_ceiling)
    scheduled, deferred = schedule(brief, n_max)
    return {
        "version": LENGTH_POLICY_VERSION,
        "n_min": n_min,
        "n_max": n_max,
        "wrap_buffer_minutes": wrap_buffer_minutes(
            duration_minutes,
            ratio=wrap_ratio,
            floor_minutes=wrap_floor,
            ceiling_minutes=wrap_ceiling,
        ),
        "scheduled": scheduled,
        "not_scheduled": deferred,
        "session_coach_budget": int(coach_budget),
        "confidence_note": float(confidence_note),
        "stop_reason": None,
    }


def _independent(turn) -> bool:
    if getattr(turn, "move", None) == "coach":
        return False
    if bool(getattr(turn, "assisted", False)):
        return False
    return bool(str(getattr(turn, "answer", None) or "").strip())


def _matches(area: str | None, name: str) -> bool:
    left = (area or "").strip().lower()
    right = name.strip().lower()
    if not left or not right:
        return False
    if left == right or right in left:
        return True
    return len(left) >= 6 and left in right


def independent_counts(turns, scheduled: list[str]) -> dict[str, int]:
    counts = {name: 0 for name in scheduled}
    for turn in turns:
        if not _independent(turn):
            continue
        area = getattr(turn, "question_area", None)
        for name in scheduled:
            if _matches(area, name):
                counts[name] += 1
                break
    return counts


def non_coach_answers(turns) -> int:
    return sum(
        1
        for turn in turns
        if getattr(turn, "move", None) != "coach"
        and str(getattr(turn, "answer", None) or "").strip()
    )


def evidence_met(policy: dict, turns) -> bool:
    scheduled = list(policy.get("scheduled") or [])
    if not scheduled:
        return False
    if non_coach_answers(turns) < int(policy.get("n_min") or 1):
        return False
    counts = independent_counts(turns, scheduled)
    return all(counts[name] >= 2 for name in scheduled)


def coverage_status(policy: dict, turns) -> str:
    """COMPLETE is scheduled evidence, not mastery. Stop reason does not downgrade it."""
    scheduled = list(policy.get("scheduled") or [])
    counts = independent_counts(turns, scheduled)
    independent = sum(counts.values())
    if independent == 0:
        return "MINIMAL"
    if scheduled and all(counts[name] >= 2 for name in scheduled):
        return "COMPLETE"
    return "PARTIAL"


def choose_stop(
    *,
    minutes_left: float | None,
    policy: dict,
    turns,
    pool_empty: bool,
) -> str | None:
    """First match. Evidence wins over an empty pool. Confidence is not an input."""
    buffer = float(policy.get("wrap_buffer_minutes") or 0)
    if minutes_left is not None and minutes_left <= buffer:
        return "time"
    if non_coach_answers(turns) >= int(policy.get("n_max") or 1):
        return "max_questions"
    if evidence_met(policy, turns):
        return "evidence"
    if pool_empty:
        return "pool_exhausted"
    return None


def tally(policy: dict, turns) -> dict:
    scheduled = list(policy.get("scheduled") or [])
    counts = independent_counts(turns, scheduled)
    covered = [name for name in scheduled if counts[name] >= 1]
    sufficient = [name for name in scheduled if counts[name] >= 2]
    scheduled_unassessed = [name for name in scheduled if counts[name] == 0]
    return {
        "competencies_scheduled": len(scheduled),
        "competencies_with_coverage": len(covered),
        "competencies_with_sufficient_evidence": len(sufficient),
        "scheduled_unassessed": scheduled_unassessed,
        "not_scheduled": list(policy.get("not_scheduled") or []),
    }
