"""Daily cost counter. Degrade to cheap models, then block new work."""

from datetime import UTC, datetime
from typing import Literal

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import get_settings
from app.core.logging import get_logger
from app.llm.providers import enabled_aliases, get_alias

log = get_logger(__name__)

BudgetName = Literal["ok", "degrade", "exhausted"]


class BudgetExhausted(Exception):
    """The user is over the daily cap. New sessions and chats stop; live ones do not."""


def _day() -> str:
    return datetime.now(UTC).date().isoformat()


async def record_usage(
    mongo_db: AsyncIOMotorDatabase | None,
    *,
    user_id: str | None,
    tokens_in: int,
    tokens_out: int,
    cost_usd: float,
) -> None:
    if mongo_db is None or not user_id:
        return
    await mongo_db.usage_daily.update_one(
        {"user_id": str(user_id), "day": _day()},
        {
            "$inc": {
                "tokens_in": int(tokens_in),
                "tokens_out": int(tokens_out),
                "cost_usd": float(cost_usd),
            }
        },
        upsert=True,
    )


async def budget_state(user_id: str, mongo_db: AsyncIOMotorDatabase | None = None) -> BudgetName:
    if mongo_db is None:
        from app.db.mongo import get_mongo_db

        mongo_db = get_mongo_db()
    row = await mongo_db.usage_daily.find_one({"user_id": str(user_id), "day": _day()})
    spent = float((row or {}).get("cost_usd") or 0)
    settings = get_settings()
    cap = float(settings.user_daily_budget_usd)
    if cap <= 0:
        return "ok"
    if spent >= cap:
        return "exhausted"
    if spent >= cap * float(settings.budget_degrade_at):
        return "degrade"
    return "ok"


def apply_budget(chain: list[str], state: BudgetName) -> list[str]:
    if state == "exhausted":
        raise BudgetExhausted("daily_limit_reached")
    if state != "degrade":
        return list(chain)
    enabled = set(enabled_aliases())
    cheap = []
    for alias in chain:
        try:
            spec = get_alias(alias)
        except KeyError:
            continue
        if spec.alias in enabled and spec.capabilities.tier in {"cheap", "local"}:
            cheap.append(alias)
    return cheap or list(chain)


def cheapest_alias(chain: list[str]) -> str | None:
    """Used so an in-progress interview keeps going on the cheapest enabled alias."""
    ranked: list[tuple[int, str]] = []
    order = {"local": 0, "cheap": 1, "standard": 2, "premium": 3}
    for alias in chain:
        try:
            spec = get_alias(alias)
        except KeyError:
            continue
        ranked.append((order.get(spec.capabilities.tier, 9), alias))
    if not ranked:
        return None
    ranked.sort()
    return ranked[0][1]


async def open_budget_incident(user_id: str, state: BudgetName) -> None:
    if state == "ok":
        return
    from app.resilience.incidents import record

    await record(
        "budget",
        "llm.budget",
        state,
        entity={"user_id": str(user_id)},
        error=RuntimeError(f"daily budget {state}"),
        exhausted=False,
    )
