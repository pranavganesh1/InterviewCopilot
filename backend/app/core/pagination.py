"""Opaque cursor pages. No cursor and no limit leaves the legacy list alone."""

import base64


def encode_cursor(created_at: str, item_id: str) -> str:
    raw = f"{created_at}|{item_id}".encode()
    return base64.urlsafe_b64encode(raw).decode()


def _decode(cursor: str) -> tuple[str, str] | None:
    try:
        text = base64.urlsafe_b64decode(cursor.encode()).decode()
    except Exception:
        return None
    if "|" not in text:
        return None
    created_at, item_id = text.split("|", 1)
    return created_at, item_id


def paginate(
    items: list[dict],
    *,
    limit: int | None,
    cursor: str | None,
    stamps: list[tuple[str, str]] | None = None,
) -> list[dict] | dict:
    """Return the original list unless the caller asked for a page."""
    if limit is None and not cursor:
        return items
    size = 50 if limit is None else max(1, min(int(limit), 200))
    pairs = stamps or [
        (str(item.get("created_at") or ""), str(item.get("id") or "")) for item in items
    ]
    start = 0
    if cursor:
        decoded = _decode(cursor)
        if decoded is not None:
            for index, stamp in enumerate(pairs):
                if stamp == decoded:
                    start = index + 1
                    break
    page = items[start : start + size]
    page_stamps = pairs[start : start + size]
    next_cursor = None
    if start + size < len(items) and page_stamps:
        next_cursor = encode_cursor(*page_stamps[-1])
    return {"items": page, "next_cursor": next_cursor}
