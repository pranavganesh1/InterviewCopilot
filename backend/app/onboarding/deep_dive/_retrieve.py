"""Find vault experience relevant to a question. Qdrant first, keywords otherwise."""

import uuid

from app.retrieval import search


def _keywords(text: str) -> set[str]:
    return {
        word for word in "".join(ch.lower() if ch.isalnum() else " " for ch in text).split() if word
    }


async def relevant_experience(user_id: str, query: str, limit: int = 4) -> list[dict]:
    try:
        owner = uuid.UUID(str(user_id))
    except ValueError:
        return []
    hits = await search(
        "vault_items", query, filters={"user_id": str(owner)}, limit=limit, user_id=owner
    )
    if hits:
        return [
            {
                "id": hit.id,
                "score": hit.score,
                "title": (hit.payload or {}).get("title"),
                "text": (hit.payload or {}).get("text"),
            }
            for hit in hits
        ]
    from app.db.sqlalchemy import SessionFactory
    from app.services.vault_service import list_items

    async with SessionFactory() as db:
        rows = await list_items(db, owner)
    wanted = _keywords(query)
    scored: list[tuple[int, dict]] = []
    for row in rows:
        details = row.details or {}
        text = " ".join([row.title, row.category, *[str(value) for value in details.values()]])
        overlap = len(wanted & _keywords(text))
        if overlap:
            scored.append((overlap, {"id": str(row.id), "title": row.title, "text": text[:400]}))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _score, item in scored[:limit]]
