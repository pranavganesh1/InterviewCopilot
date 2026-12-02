"""Due concepts for the dashboard and the next session agenda."""

from datetime import UTC, datetime

from sqlalchemy import select

from app.interview.revision.contracts import DueConcept
from app.interview.revision.scheduler import choose_track
from app.models.concept import ConceptNodeRow
from app.models.metrics import UserConceptMastery
from app.models.track import Track
from app.notifications import Notification, notify


def for_dashboard(items: list[DueConcept], *, limit: int = 5) -> list[DueConcept]:
    return list(items)[:limit]


async def due_concepts(db, user_id, now: datetime | None = None) -> list[DueConcept]:
    moment = now or datetime.now(UTC)
    rows = (
        (
            await db.execute(
                select(UserConceptMastery).where(
                    UserConceptMastery.user_id == user_id,
                    UserConceptMastery.next_review_at.is_not(None),
                    UserConceptMastery.next_review_at <= moment,
                )
            )
        )
        .scalars()
        .all()
    )
    tracks = (await db.execute(select(Track).where(Track.user_id == user_id))).scalars().all()
    keys: dict = {}
    if tracks:
        ids = [track.id for track in tracks]
        nodes = (
            (await db.execute(select(ConceptNodeRow).where(ConceptNodeRow.track_id.in_(ids))))
            .scalars()
            .all()
        )
        for node in nodes:
            keys.setdefault(node.track_id, set()).add(node.key)
    catalog = [
        {
            "id": track.id,
            "archived": track.archived_at is not None,
            "keys": keys.get(track.id, set()),
        }
        for track in tracks
    ]
    found: list[DueConcept] = []
    for row in rows:
        chosen = choose_track(row.concept_key, row.track_id, catalog)
        if chosen is None or row.next_review_at is None:
            continue
        found.append(
            DueConcept(
                concept=row.concept_key,
                track_id=str(chosen),
                due_at=row.next_review_at,
            )
        )
    found.sort(key=lambda item: item.due_at)
    return found


async def notify_revision_due(user_id, concepts: list[str]) -> None:
    if not concepts:
        return
    await notify(
        Notification(
            user_id=str(user_id),
            kind="revision_due",
            data={"concepts": concepts},
        )
    )
