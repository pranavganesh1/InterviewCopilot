"""Admin analytics (M11): global + per-user rollups.

Reads Mongo llm_call_logs (tokens/cost) and Postgres (users, tracks,
sessions, reports). Aggregations are date-filtered, document-capped and
optionally paged; summary responses use a short in-process TTL cache.
"""

import time
import uuid
from datetime import UTC, datetime, timedelta

from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm_access import get_access
from app.models.feedback import FeedbackReport
from app.models.interview import InterviewSession
from app.models.track import Track
from app.models.user import User
from app.services.admin_query import (
    MAX_PAGE_SIZE,
    Page,
    encode_user_cursor,
    ensure_indexes,
    fetch_users,
    get_cached,
    make_page,
)

WINDOW_DAYS = 30
# Hard cap on log documents scanned per aggregation; analytics is not correctness-critical.
_MAX_LOG_SCAN = 10_000


def _cache_bucket() -> int:
    return int(time.monotonic() // 30)


def _cache_key(name: str, *, days: int | None = None, page: Page | None = None) -> tuple:
    """Key only on filter window + pagination + TTL bucket — never on credentials."""
    key: list = [name, _cache_bucket()]
    if days is not None:
        key.append(days)
    if page is not None:
        key.extend((page.limit, page.cursor))
    return tuple(key)


async def _rollup_page(
    db: AsyncSession, mongo_db: AsyncIOMotorDatabase, users: list[User]
) -> list[dict]:
    """Compute stats for one bounded slice of users."""
    if not users:
        return []
    ids = [u.id for u in users]
    id_strings = [str(i) for i in ids]
    track_counts = dict(
        (
            await db.execute(
                select(Track.user_id, func.count())
                .where(Track.user_id.in_(ids))
                .group_by(Track.user_id)
            )
        ).all()
    )
    sess_rows = (
        await db.execute(
            select(
                InterviewSession.user_id,
                func.count(),
                func.coalesce(func.sum(InterviewSession.duration_minutes), 0),
            )
            .where(InterviewSession.user_id.in_(ids), InterviewSession.status == "completed")
            .group_by(InterviewSession.user_id)
        )
    ).all()
    session_stats = {r[0]: (r[1], r[2]) for r in sess_rows}
    since = datetime.now(UTC) - timedelta(days=WINDOW_DAYS)
    cost_rows = await mongo_db.llm_call_logs.aggregate(
        [
            {
                "$match": {
                    "created_at": {"$gte": since},
                    "$or": [
                        {"user_id": {"$in": id_strings}},
                        {"meta.user_id": {"$in": id_strings}},
                    ],
                }
            },
            {"$sort": {"created_at": 1}},
            {
                "$group": {
                    "_id": {"$ifNull": ["$user_id", "$meta.user_id"]},
                    "tokens": {
                        "$sum": {
                            "$add": [
                                {"$ifNull": ["$prompt_tokens", 0]},
                                {"$ifNull": ["$completion_tokens", 0]},
                            ]
                        }
                    },
                    "estimated_cost_usd": {"$sum": {"$ifNull": ["$estimated_cost_usd", 0]}},
                }
            },
            {"$limit": len(ids)},
        ]
    ).to_list(len(ids))
    cost_by_user = {r["_id"]: r for r in cost_rows if r.get("_id")}
    reports = (
        await db.execute(
            select(FeedbackReport.user_id, FeedbackReport.content)
            .where(FeedbackReport.user_id.in_(ids))
            .order_by(FeedbackReport.created_at)
        )
    ).all()
    coverage_by_user: dict[str, list[int]] = {}
    coverage_score = {"excellent": 100, "good": 80, "partial": 50, "none": 10}
    for uid, content in reports:
        qa = content.get("question_assessments") or []
        scores = [coverage_score.get(q.get("coverage"), 0) for q in qa]
        if scores:
            coverage_by_user.setdefault(str(uid), []).append(round(sum(scores) / len(scores)))
    out = []
    for u in users:
        uid = str(u.id)
        c = cost_by_user.get(uid, {})
        scores = coverage_by_user.get(uid, [])
        out.append(
            {
                "id": uid,
                "email": u.email,
                "name": u.name,
                "is_paid": u.is_paid,
                "onboarding_access": u.onboarding_access,
                "tracks": track_counts.get(u.id, 0),
                "interviews_completed": session_stats.get(u.id, (0, 0))[0],
                "interview_minutes": session_stats.get(u.id, (0, 0))[1],
                "tokens": c.get("tokens") or 0,
                "estimated_cost_usd": round(float(c.get("estimated_cost_usd") or 0), 4),
                "avg_performance": round(sum(scores) / len(scores)) if scores else None,
                "created_at": u.created_at.isoformat() if u.created_at else "",
            }
        )
    return out


async def users_rollup(
    db: AsyncSession,
    mongo_db: AsyncIOMotorDatabase,
    *,
    limit: int | None = None,
    cursor: str | None = None,
) -> list[dict] | dict:
    """Per-user rollup. Without params returns the legacy list shape."""
    await ensure_indexes(mongo_db)
    page = make_page(limit, cursor)
    if page is None:
        rows: list[dict] = []
        token: str | None = None
        while True:
            users = await fetch_users(db, token, MAX_PAGE_SIZE)
            chunk = users[:MAX_PAGE_SIZE]
            rows.extend(await _rollup_page(db, mongo_db, chunk))
            if len(users) <= MAX_PAGE_SIZE:
                break
            token = encode_user_cursor(chunk[-1])
        return rows
    users = await fetch_users(db, page.cursor, page.limit)
    has_more = len(users) > page.limit
    page_users = users[: page.limit]
    return {
        "items": await _rollup_page(db, mongo_db, page_users),
        "limit": page.limit,
        "cursor": page.cursor,
        "next_cursor": encode_user_cursor(page_users[-1]) if has_more and page_users else None,
        "has_more": has_more,
    }


async def _compute_overview(
    db: AsyncSession, mongo_db: AsyncIOMotorDatabase, *, days: int, page: Page | None
) -> dict:
    await ensure_indexes(mongo_db)
    users = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    tracks = (await db.execute(select(func.count()).select_from(Track))).scalar_one()
    sessions = (await db.execute(select(func.count()).select_from(InterviewSession))).scalar_one()
    completed = (
        await db.execute(
            select(func.count())
            .select_from(InterviewSession)
            .where(InterviewSession.status == "completed")
        )
    ).scalar_one()
    minutes = (
        await db.execute(
            select(func.coalesce(func.sum(InterviewSession.duration_minutes), 0)).where(
                InterviewSession.status == "completed"
            )
        )
    ).scalar_one()
    since = datetime.now(UTC) - timedelta(days=days)
    match_all = {"estimated_cost_usd": {"$exists": True}, "created_at": {"$gte": since}}
    totals_rows = await mongo_db.llm_call_logs.aggregate(
        [
            {"$match": match_all},
            {
                "$group": {
                    "_id": None,
                    "calls": {"$sum": 1},
                    "tokens_in": {"$sum": {"$ifNull": ["$prompt_tokens", 0]}},
                    "tokens_out": {"$sum": {"$ifNull": ["$completion_tokens", 0]}},
                    "estimated_cost_usd": {"$sum": {"$ifNull": ["$estimated_cost_usd", 0]}},
                }
            },
            {"$limit": 1},
        ]
    ).to_list(1)
    totals = totals_rows[0] if totals_rows else {"calls": 0, "tokens_in": 0, "tokens_out": 0}

    day_filter: dict = {"$gte": since}
    if page is not None and page.cursor:
        try:
            day_filter["$gt"] = datetime.fromisoformat(page.cursor)
        except ValueError as exc:
            raise ValueError("invalid cursor") from exc
    day_max = page.limit + 1 if page is not None else 500
    day_rows = await mongo_db.llm_call_logs.aggregate(
        [
            {"$match": {"created_at": day_filter}},
            {
                "$group": {
                    "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                    "calls": {"$sum": 1},
                    "tokens": {
                        "$sum": {
                            "$add": [
                                {"$ifNull": ["$prompt_tokens", 0]},
                                {"$ifNull": ["$completion_tokens", 0]},
                            ]
                        }
                    },
                    "estimated_cost_usd": {"$sum": {"$ifNull": ["$estimated_cost_usd", 0]}},
                }
            },
            {"$sort": {"_id": 1}},
            {"$limit": day_max},
        ]
    ).to_list(day_max)
    model_rows = await mongo_db.llm_call_logs.aggregate(
        [
            {"$match": {"created_at": {"$gte": since}}},
            {
                "$group": {
                    "_id": "$model",
                    "calls": {"$sum": 1},
                    "tokens": {
                        "$sum": {
                            "$add": [
                                {"$ifNull": ["$prompt_tokens", 0]},
                                {"$ifNull": ["$completion_tokens", 0]},
                            ]
                        }
                    },
                    "estimated_cost_usd": {"$sum": {"$ifNull": ["$estimated_cost_usd", 0]}},
                }
            },
            {"$sort": {"estimated_cost_usd": -1}},
            {"$limit": 50},
        ]
    ).to_list(50)

    next_cursor = None
    has_more = False
    if page is not None:
        has_more = len(day_rows) > page.limit
        day_rows = day_rows[: page.limit]
        if has_more and day_rows:
            last_day = datetime.strptime(day_rows[-1]["_id"], "%Y-%m-%d").replace(tzinfo=UTC)
            next_cursor = (last_day + timedelta(days=1)).isoformat()
    result = {
        "users": users,
        "tracks": tracks,
        "interviews_total": sessions,
        "interviews_completed": completed,
        "interview_minutes": minutes,
        "llm_calls": totals.get("calls", 0),
        "tokens_in": totals.get("tokens_in") or 0,
        "tokens_out": totals.get("tokens_out") or 0,
        "estimated_cost_usd": round(float(totals.get("estimated_cost_usd") or 0), 4),
        "by_day": [
            {
                "day": r["_id"],
                "calls": r["calls"],
                "tokens": r.get("tokens") or 0,
                "estimated_cost_usd": round(float(r.get("estimated_cost_usd") or 0), 4),
            }
            for r in day_rows
        ],
        "by_model": [
            {
                "model": r["_id"],
                "calls": r["calls"],
                "tokens": r.get("tokens") or 0,
                "estimated_cost_usd": round(float(r.get("estimated_cost_usd") or 0), 4),
            }
            for r in model_rows
        ],
    }
    if page is not None:
        result["pagination"] = {
            "limit": page.limit,
            "cursor": page.cursor,
            "next_cursor": next_cursor,
            "has_more": has_more,
        }
    return result


async def overview(
    db: AsyncSession,
    mongo_db: AsyncIOMotorDatabase,
    *,
    days: int = WINDOW_DAYS,
    limit: int | None = None,
    cursor: str | None = None,
) -> dict:
    """Cached summary; pagination applies to the by_day series."""
    page = make_page(limit, cursor)
    return await get_cached(
        _cache_key("overview", days=days, page=page),
        lambda: _compute_overview(db, mongo_db, days=days, page=page),
    )


async def users_rollup(
    db: AsyncSession,
    mongo_db: AsyncIOMotorDatabase,
    *,
    limit: int | None = None,
    cursor: str | None = None,
) -> list[dict] | dict:
    """Per-user rollup. Without params returns the legacy list shape."""
    await ensure_indexes(mongo_db)
    page = make_page(limit, cursor)
    if page is None:
        rows: list[dict] = []
        token: str | None = None
        while True:
            users = await fetch_users(db, token, MAX_PAGE_SIZE)
            chunk = users[:MAX_PAGE_SIZE]
            rows.extend(await _rollup_page(db, mongo_db, chunk))
            if len(users) <= MAX_PAGE_SIZE:
                break
            token = encode_user_cursor(chunk[-1])
        return rows
    users = await fetch_users(db, page.cursor, page.limit)
    has_more = len(users) > page.limit
    page_users = users[: page.limit]
    return {
        "items": await _rollup_page(db, mongo_db, page_users),
        "limit": page.limit,
        "cursor": page.cursor,
        "next_cursor": encode_user_cursor(page_users[-1]) if has_more and page_users else None,
        "has_more": has_more,
    }


async def _compute_overview(
    db: AsyncSession, mongo_db: AsyncIOMotorDatabase, *, days: int, page: Page | None
) -> dict:
    await ensure_indexes(mongo_db)
    users = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    tracks = (await db.execute(select(func.count()).select_from(Track))).scalar_one()
    sessions = (await db.execute(select(func.count()).select_from(InterviewSession))).scalar_one()
    completed = (
        await db.execute(
            select(func.count())
            .select_from(InterviewSession)
            .where(InterviewSession.status == "completed")
        )
    ).scalar_one()
    minutes = (
        await db.execute(
            select(func.coalesce(func.sum(InterviewSession.duration_minutes), 0)).where(
                InterviewSession.status == "completed"
            )
        )
    ).scalar_one()
    since = datetime.now(UTC) - timedelta(days=days)
    match_all = {"estimated_cost_usd": {"$exists": True}, "created_at": {"$gte": since}}
    totals_rows = await mongo_db.llm_call_logs.aggregate(
        [
            {"$match": match_all},
            {"$limit": _MAX_LOG_SCAN},
            {
                "$group": {
                    "_id": None,
                    "calls": {"$sum": 1},
                    "tokens_in": {"$sum": "$prompt_tokens"},
                    "tokens_out": {"$sum": "$completion_tokens"},
                    "estimated_cost_usd": {"$sum": "$estimated_cost_usd"},
                }
            },
        ]
    ).to_list(1)
    totals = totals_rows[0] if totals_rows else {"calls": 0, "tokens_in": 0, "tokens_out": 0}

    day_filter: dict = {"$gte": since}
    if page is not None and page.cursor:
        try:
            day_filter["$gt"] = datetime.fromisoformat(page.cursor)
        except ValueError as exc:
            raise ValueError("invalid cursor") from exc
    day_max = page.limit + 1 if page is not None else 500
    day_rows = await mongo_db.llm_call_logs.aggregate(
        [
            {"$match": {"created_at": day_filter}},
            {"$limit": _MAX_LOG_SCAN},
            {
                "$group": {
                    "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                    "calls": {"$sum": 1},
                    "tokens": {"$sum": {"$add": ["$prompt_tokens", "$completion_tokens"]}},
                    "estimated_cost_usd": {"$sum": "$estimated_cost_usd"},
                }
            },
            {"$sort": {"_id": 1}},
            {"$limit": day_max},
        ]
    ).to_list(day_max)
    model_rows = await mongo_db.llm_call_logs.aggregate(
        [
            {"$match": {"created_at": {"$gte": since}}},
            {"$limit": _MAX_LOG_SCAN},
            {
                "$group": {
                    "_id": "$model",
                    "calls": {"$sum": 1},
                    "tokens": {"$sum": {"$add": ["$prompt_tokens", "$completion_tokens"]}},
                    "estimated_cost_usd": {"$sum": "$estimated_cost_usd"},
                }
            },
            {"$sort": {"estimated_cost_usd": -1}},
            {"$limit": 50},
        ]
    ).to_list(50)

    next_cursor = None
    has_more = False
    if page is not None:
        has_more = len(day_rows) > page.limit
        day_rows = day_rows[: page.limit]
        if has_more and day_rows:
            last_day = datetime.strptime(day_rows[-1]["_id"], "%Y-%m-%d").replace(tzinfo=UTC)
            next_cursor = (last_day + timedelta(days=1)).isoformat()
    result = {
        "users": users,
        "tracks": tracks,
        "interviews_total": sessions,
        "interviews_completed": completed,
        "interview_minutes": minutes,
        "llm_calls": totals.get("calls", 0),
        "tokens_in": totals.get("tokens_in") or 0,
        "tokens_out": totals.get("tokens_out") or 0,
        "estimated_cost_usd": round(float(totals.get("estimated_cost_usd") or 0), 4),
        "by_day": [
            {
                "day": r["_id"],
                "calls": r["calls"],
                "tokens": r.get("tokens") or 0,
                "estimated_cost_usd": round(float(r.get("estimated_cost_usd") or 0), 4),
            }
            for r in day_rows
        ],
        "by_model": [
            {
                "model": r["_id"],
                "calls": r["calls"],
                "tokens": r.get("tokens") or 0,
                "estimated_cost_usd": round(float(r.get("estimated_cost_usd") or 0), 4),
            }
            for r in model_rows
        ],
    }
    if page is not None:
        result["pagination"] = {
            "limit": page.limit,
            "cursor": page.cursor,
            "next_cursor": next_cursor,
            "has_more": has_more,
        }
    return result


async def overview(
    db: AsyncSession,
    mongo_db: AsyncIOMotorDatabase,
    *,
    days: int = WINDOW_DAYS,
    limit: int | None = None,
    cursor: str | None = None,
) -> dict:
    """Cached summary; pagination applies to the by_day series."""
    page = make_page(limit, cursor)
    return await get_cached(
        _cache_key("overview", days=days, page=page),
        lambda: _compute_overview(db, mongo_db, days=days, page=page),
    )


async def user_detail(
    db: AsyncSession, mongo_db: AsyncIOMotorDatabase, user_id: uuid.UUID
) -> dict | None:
    user = await db.get(User, user_id)
    if user is None:
        return None
    access = await get_access(user_id)
    tracks = (await db.execute(select(Track).where(Track.user_id == user_id))).scalars().all()
    sessions = (
        (
            await db.execute(
                select(InterviewSession)
                .where(InterviewSession.user_id == user_id)
                .order_by(InterviewSession.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    reports = (
        (await db.execute(select(FeedbackReport).where(FeedbackReport.user_id == user_id)))
        .scalars()
        .all()
    )
    cost_rows = await mongo_db.llm_call_logs.aggregate(
        [
            {"$match": {"meta.user_id": str(user_id)}},
            {"$limit": _MAX_LOG_SCAN},
            {
                "$group": {
                    "_id": None,
                    "calls": {"$sum": 1},
                    "tokens": {"$sum": {"$add": ["$prompt_tokens", "$completion_tokens"]}},
                    "estimated_cost_usd": {"$sum": "$estimated_cost_usd"},
                }
            },
        ]
    ).to_list(1)
    c = cost_rows[0] if cost_rows else {"calls": 0, "tokens": 0, "estimated_cost_usd": 0}
    report_by_session = {str(r.session_id): r.content for r in reports}
    return {
        "user": {
            "id": str(user.id),
            "email": user.email,
            "name": user.name,
            "is_admin": access.is_admin,
            "is_paid": user.is_paid,
            "onboarding_access": user.onboarding_access,
            "may_use_admin_keys": access.may_use_admin_keys,
            "onboarding_uses_admin_keys": access.onboarding_uses_admin_keys,
        },
        "llm": {
            "calls": c.get("calls") or 0,
            "tokens": c.get("tokens") or 0,
            "estimated_cost_usd": round(float(c.get("estimated_cost_usd") or 0), 4),
        },
        "tracks": [
            {
                "id": str(t.id),
                "subject": t.subject,
                "track_type": t.track_type,
                "archived": t.archived_at is not None,
            }
            for t in tracks
        ],
        "sessions": [
            {
                "id": str(s.id),
                "mode": s.mode,
                "status": s.status,
                "minutes": s.duration_minutes if s.status == "completed" else 0,
                "started": s.created_at.isoformat(),
                "coverage_status": report_by_session.get(str(s.id), {}).get("coverage_status"),
            }
            for s in sessions
        ],
        "reports": [
            {
                "session_id": str(r.session_id),
                "coverage_status": r.content.get("coverage_status"),
                "summary_overview": r.content.get("summary_overview", "")[:200],
            }
            for r in reports
        ],
    }
