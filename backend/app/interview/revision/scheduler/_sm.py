"""Spaced-repetition dates. No I/O."""

from datetime import datetime, timedelta

INTERVALS_DAYS = (1, 3, 7, 14)


def next_review(
    confidence: float,
    depth: float,
    step: int,
    now: datetime,
) -> tuple[datetime | None, int]:
    if confidence >= 0.7 and depth >= 2:
        return None, 0
    if confidence < 0.6 or depth < 1.5:
        index = min(max(step, 0), 3)
        return now + timedelta(days=INTERVALS_DAYS[index]), step + 1
    return None, step


def choose_track(concept_key: str, origin_track_id, tracks: list[dict]):
    """Prefer the origin track when it is active and still teaches this concept."""
    origin = str(origin_track_id) if origin_track_id is not None else ""

    def usable(track: dict) -> bool:
        if track.get("archived"):
            return False
        return concept_key in set(track.get("keys") or [])

    for track in tracks:
        if str(track.get("id")) == origin and usable(track):
            return track["id"]
    for track in tracks:
        if usable(track):
            return track["id"]
    return None
