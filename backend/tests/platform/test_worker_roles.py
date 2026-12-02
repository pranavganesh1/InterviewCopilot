"""Worker role dispatch."""

import logging

from app.workers.roles import WorkerRole, resolve_role, tasks_for_role


def test_tasks_for_each_role():
    assert tasks_for_role(WorkerRole.FEEDBACK) == ["feedback_consumer", "feedback_catch_up"]
    assert tasks_for_role(WorkerRole.AUTHORING) == [
        "authoring_consumer",
        "graph_backfill_consumer",
    ]
    assert tasks_for_role(WorkerRole.HEALER) == ["healer"]
    assert tasks_for_role(WorkerRole.ANALYTICS) == ["analytics_consumer", "analytics_rollup"]
    assert tasks_for_role(WorkerRole.ALL) == [
        "feedback_consumer",
        "feedback_catch_up",
        "authoring_consumer",
        "graph_backfill_consumer",
        "healer",
        "analytics_consumer",
        "analytics_rollup",
    ]


def test_invalid_role_defaults_all_with_warning(caplog):
    with caplog.at_level(logging.WARNING, logger="app.workers.roles"):
        role = resolve_role("nope")
    assert role is WorkerRole.ALL
    assert tasks_for_role(role) == tasks_for_role(WorkerRole.ALL)
    assert "nope" in caplog.text
