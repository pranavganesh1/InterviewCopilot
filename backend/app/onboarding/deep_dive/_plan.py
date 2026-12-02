"""Pure plan: which items to enrich, and which facet to ask next."""

from app.onboarding.deep_dive.contracts import (
    FACET_ORDER,
    MAJOR_CATEGORIES,
    DeepDiveItem,
    DeepDiveRun,
    Facet,
)


def _recency(item: dict) -> str:
    details = item.get("details") or {}
    raw = details.get("end_date") or item.get("updated_at") or ""
    text = str(raw).strip().lower()
    if text in {"present", "current", "now"}:
        return "9999"
    return text


def _missing(details: dict) -> list[Facet]:
    missing: list[Facet] = []
    for facet in FACET_ORDER:
        value = details.get(facet)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(facet)
    return missing


def build_plan(vault_items: list[dict], *, max_items: int = 6) -> tuple[list[DeepDiveItem], bool]:
    major = [
        item for item in vault_items if str(item.get("category") or "").lower() in MAJOR_CATEGORIES
    ]
    major.sort(key=lambda item: (1 if _recency(item) else 0, _recency(item)), reverse=True)
    chosen = major[:max_items]
    if not chosen:
        return [], True
    planned = [
        DeepDiveItem(
            vault_item_id=str(item.get("id") or item.get("vault_item_id") or ""),
            title=str(item.get("title") or ""),
            category=str(item.get("category") or ""),
            missing=_missing(item.get("details") or {}),
        )
        for item in chosen
    ]
    return planned, False


def _filled(item: DeepDiveItem) -> int:
    return sum(1 for facet in FACET_ORDER if facet not in item.missing)


def next_question_target(run: DeepDiveRun) -> tuple[DeepDiveItem | None, Facet | None]:
    for item in run.items:
        if item.status in {"done", "skipped"}:
            continue
        if _filled(item) >= 1 and (len(item.asked) >= 2 or not item.missing):
            item.status = "done"
            continue
        if len(item.asked) >= 2:
            item.status = "done"
            continue
        item.status = "active"
        for facet in FACET_ORDER:
            if facet in item.missing and facet not in item.asked:
                return item, facet
        if _filled(item) >= 1:
            item.status = "done"
    return None, None
