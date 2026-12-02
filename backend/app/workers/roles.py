"""Which loops a worker process runs. An unknown role runs every loop."""

import logging
from enum import StrEnum

from app.core.logging import get_logger

log = get_logger(__name__)
_stdlib = logging.getLogger("app.workers.roles")


class WorkerRole(StrEnum):
    FEEDBACK = "feedback"
    AUTHORING = "authoring"
    HEALER = "healer"
    ANALYTICS = "analytics"
    ALL = "all"


_TASKS: dict[WorkerRole, list[str]] = {
    WorkerRole.FEEDBACK: ["feedback_consumer", "feedback_catch_up"],
    WorkerRole.AUTHORING: ["authoring_consumer", "graph_backfill_consumer"],
    WorkerRole.HEALER: ["healer"],
    WorkerRole.ANALYTICS: ["analytics_consumer", "analytics_rollup"],
}


def resolve_role(raw: str | None) -> WorkerRole:
    """Blank means every task. An unknown value warns and does the same."""
    if raw is None or not str(raw).strip():
        return WorkerRole.ALL
    try:
        return WorkerRole(str(raw).strip().lower())
    except ValueError:
        _stdlib.warning("invalid worker role %s; using all", raw)
        log.warning("worker_role_invalid", module="workers", role=raw)
        return WorkerRole.ALL


def tasks_for_role(role: WorkerRole) -> list[str]:
    if role is WorkerRole.ALL:
        names: list[str] = []
        for member in (
            WorkerRole.FEEDBACK,
            WorkerRole.AUTHORING,
            WorkerRole.HEALER,
            WorkerRole.ANALYTICS,
        ):
            names.extend(_TASKS[member])
        return names
    return list(_TASKS[role])
