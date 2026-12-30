"""Process-floor rules. The picture does not decide the times or the lock state."""

from __future__ import annotations


def _clamp(job: dict) -> dict:
    return {
        "id": job["id"],
        "arrival": max(0, min(2, int(job["arrival"]))),
        "burst": max(1, min(4, int(job["burst"]))),
    }


def _by_arrival(job: dict) -> tuple:
    return (job["arrival"], job["id"])


def _summarize(kind: str, quantum: int, jobs: list[dict], slices: list[dict]) -> dict:
    results = []
    for job in jobs:
        mine = [item for item in slices if item["id"] == job["id"]]
        finish = mine[-1]["end"] if mine else job["arrival"]
        turnaround = finish - job["arrival"]
        results.append(
            {
                "id": job["id"],
                "finish": finish,
                "waiting": turnaround - job["burst"],
                "turnaround": turnaround,
            }
        )
    n = max(1, len(results))
    avg_wait = round(sum(item["waiting"] for item in results) / n, 1)
    avg_turn = round(sum(item["turnaround"] for item in results) / n, 1)
    return {
        "kind": kind,
        "quantum": quantum,
        "slices": slices,
        "jobs": results,
        "order": [item["id"] for item in slices],
        "avg_waiting": avg_wait,
        "avg_turnaround": avg_turn,
    }


def schedule(kind: str, jobs: list[dict], quantum: int) -> dict:
    work = [_clamp(job) for job in jobs] or [
        {"id": "A", "arrival": 0, "burst": 4},
        {"id": "B", "arrival": 0, "burst": 2},
        {"id": "C", "arrival": 1, "burst": 1},
    ]
    q = quantum if quantum in (1, 3) else 2
    if kind == "sjf":
        return _shortest(work)
    if kind == "rr":
        return _round_robin(work, q)
    return _first_come(work)


def _first_come(jobs: list[dict]) -> dict:
    ordered = sorted(jobs, key=_by_arrival)
    slices: list[dict] = []
    time = 0
    for job in ordered:
        time = max(time, job["arrival"])
        start = time
        time += job["burst"]
        slices.append({"id": job["id"], "start": start, "end": time})
    return _summarize("fcfs", 0, jobs, slices)


def _shortest(jobs: list[dict]) -> dict:
    left = [{**job, "done": False} for job in jobs]
    slices: list[dict] = []
    time = 0
    while any(not job["done"] for job in left):
        ready = [job for job in left if not job["done"] and job["arrival"] <= time]
        if not ready:
            time = min(job["arrival"] for job in left if not job["done"])
            continue
        ready.sort(key=lambda job: (job["burst"], job["arrival"], job["id"]))
        job = ready[0]
        start = time
        time += job["burst"]
        job["done"] = True
        slices.append({"id": job["id"], "start": start, "end": time})
    return _summarize("sjf", 0, jobs, slices)


def _round_robin(jobs: list[dict], quantum: int) -> dict:
    state = [{**job, "remaining": job["burst"]} for job in jobs]
    queue: list[str] = []
    seen: set[str] = set()
    slices: list[dict] = []
    time = 0

    def enqueue(upto: int) -> None:
        arriving = sorted(
            [
                job
                for job in state
                if job["id"] not in seen and job["arrival"] <= upto and job["remaining"] > 0
            ],
            key=_by_arrival,
        )
        for job in arriving:
            seen.add(job["id"])
            queue.append(job["id"])

    enqueue(0)
    while any(job["remaining"] > 0 for job in state):
        if not queue:
            time = max(time, min(job["arrival"] for job in state if job["remaining"] > 0))
            enqueue(time)
            continue
        job_id = queue.pop(0)
        job = next(item for item in state if item["id"] == job_id)
        run = min(quantum, job["remaining"])
        start = time
        time += run
        job["remaining"] -= run
        enqueue(time)
        if job["remaining"] > 0:
            queue.append(job_id)
        slices.append({"id": job_id, "start": start, "end": time})
    return _summarize("rr", quantum, jobs, slices)


def active_process(which: str) -> dict:
    running = "B" if which == "B" else "A"
    return {"running": running, "ready": "A" if running == "B" else "B"}


def thread_share(flag: bool) -> dict:
    return {"shared": "set" if flag else "clear", "stacks": ["T1", "T2"]}


def deadlock(order: str, step: int) -> dict:
    crossed = order == "crossed"
    at = max(0, min(4, int(step)))
    if at <= 0:
        return {"deadlocked": False, "finished": False, "holds": [], "waiting": []}
    if crossed:
        holds = [{"worker": "A", "resource": "tool"}, {"worker": "B", "resource": "file"}]
        if at == 1:
            return {"deadlocked": False, "finished": False, "holds": holds, "waiting": []}
        return {
            "deadlocked": True,
            "finished": False,
            "holds": holds,
            "waiting": [
                {"worker": "A", "resource": "file"},
                {"worker": "B", "resource": "tool"},
            ],
        }
    if at == 1:
        return {
            "deadlocked": False,
            "finished": False,
            "holds": [{"worker": "A", "resource": "tool"}],
            "waiting": [{"worker": "B", "resource": "tool"}],
        }
    if at == 2:
        return {
            "deadlocked": False,
            "finished": False,
            "holds": [
                {"worker": "A", "resource": "tool"},
                {"worker": "A", "resource": "file"},
            ],
            "waiting": [{"worker": "B", "resource": "tool"}],
        }
    if at == 3:
        return {
            "deadlocked": False,
            "finished": False,
            "holds": [{"worker": "B", "resource": "tool"}],
            "waiting": [],
        }
    return {
        "deadlocked": False,
        "finished": True,
        "holds": [
            {"worker": "B", "resource": "tool"},
            {"worker": "B", "resource": "file"},
        ],
        "waiting": [],
    }


def mutex(locked: bool, step: int) -> dict:
    at = max(0, min(4, int(step)))
    if locked:
        counters = [0, 0, 1, 1, 2]
        owners = [None, "A", "A", None, "B"]
        return {"counter": counters[at], "owner": owners[at], "race": False}
    counters = [0, 0, 1, 1, 1]
    return {"counter": counters[at], "owner": None, "race": at >= 1}
