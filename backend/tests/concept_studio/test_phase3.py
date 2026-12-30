import pytest

from app.concept_studio.simulations.schedule import (
    active_process,
    deadlock,
    mutex,
    schedule,
    thread_share,
)
from app.concept_studio.simulations.trust import isolation

pytestmark = pytest.mark.pure

JOBS = [
    {"id": "A", "arrival": 0, "burst": 4},
    {"id": "B", "arrival": 0, "burst": 2},
    {"id": "C", "arrival": 1, "burst": 1},
]


def test_fcfs_runs_arrival_order_to_completion():
    result = schedule("fcfs", JOBS, 2)
    assert result["order"] == ["A", "B", "C"]
    by_id = {job["id"]: job for job in result["jobs"]}
    assert by_id["A"]["waiting"] == 0
    assert by_id["B"]["waiting"] == 4
    assert by_id["C"]["waiting"] == 5
    assert by_id["B"]["turnaround"] == 6
    assert result["avg_waiting"] == 3


def test_sjf_picks_the_shortest_arrived_job():
    result = schedule("sjf", JOBS, 2)
    assert result["order"] == ["B", "C", "A"]
    by_id = {job["id"]: job for job in result["jobs"]}
    assert by_id["B"]["waiting"] == 0
    assert by_id["C"]["waiting"] == 1
    assert by_id["A"]["waiting"] == 3


def test_round_robin_returns_unfinished_work_to_the_tail():
    result = schedule("rr", JOBS, 2)
    assert result["order"] == ["A", "B", "C", "A"]
    by_id = {job["id"]: job for job in result["jobs"]}
    assert by_id["A"]["waiting"] == 3
    assert by_id["B"]["waiting"] == 2
    assert by_id["C"]["waiting"] == 3
    assert result["quantum"] == 2


def test_round_robin_quantum_one():
    result = schedule("rr", JOBS, 1)
    assert result["order"] == ["A", "B", "C", "A", "B", "A", "A"]
    by_id = {job["id"]: job for job in result["jobs"]}
    assert by_id["C"]["waiting"] == 1
    assert by_id["B"]["waiting"] == 3


def test_deadlock_is_circular_wait_and_same_order_finishes():
    stuck = deadlock("crossed", 2)
    assert stuck["deadlocked"] is True
    assert {item["resource"] for item in stuck["holds"]} == {"tool", "file"}
    done = deadlock("same", 4)
    assert done["deadlocked"] is False
    assert done["finished"] is True


def test_mutex_counter_and_the_lost_update():
    assert mutex(True, 4)["counter"] == 2
    assert mutex(True, 4)["race"] is False
    race = mutex(False, 4)
    assert race["counter"] == 1
    assert race["race"] is True


def test_process_and_thread_pictures_follow_the_rule():
    assert active_process("B") == {"running": "B", "ready": "A"}
    assert thread_share(True)["shared"] == "set"


def test_isolation_blocks_a_reach_and_allows_a_pipe():
    blocked = isolation("reach")
    assert blocked["allowed"] is False
    assert blocked["memory_read"] is False
    piped = isolation("pipe")
    assert piped["delivered"] == "hello"
    assert piped["memory_read"] is False
