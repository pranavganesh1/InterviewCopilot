"""Optional Idempotency-Key stored in Mongo for 24 hours."""

import hashlib
import json
from contextlib import suppress
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException
from fastapi.responses import JSONResponse

_TTL_SECONDS = 24 * 60 * 60


def _jsonable(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    return json.loads(json.dumps(value, default=str))


async def _collection(mongo_db):
    names = await mongo_db.list_collection_names()
    if "idempotency_keys" not in names:
        await mongo_db.create_collection("idempotency_keys")
        with suppress(Exception):
            await mongo_db.idempotency_keys.create_index(
                "created_at", expireAfterSeconds=_TTL_SECONDS
            )
    return mongo_db.idempotency_keys


async def run_idempotent(request, user, status_code: int, producer):
    """Run producer once per key. No key, or no Mongo, runs producer every time."""
    key = (request.headers.get("idempotency-key") or "").strip()
    mongo = getattr(request.app.state, "mongo_db", None)
    if not key or mongo is None:
        return await producer()
    body = await request.body()
    digest = hashlib.sha256(body).hexdigest()
    route = request.url.path
    user_id = str(user.id)
    coll = await _collection(mongo)
    existing = await coll.find_one({"key": key, "user_id": user_id, "route": route})
    if existing:
        if existing.get("body_hash") != digest:
            raise HTTPException(status_code=409, detail="idempotency_key_reused")
        if existing.get("status_code") is None:
            raise HTTPException(status_code=409, detail="idempotency_in_progress")
        response = JSONResponse(existing.get("response"), status_code=int(existing["status_code"]))
        response.headers["Idempotent-Replay"] = "true"
        return response
    await coll.insert_one(
        {
            "key": key,
            "user_id": user_id,
            "route": route,
            "body_hash": digest,
            "status_code": None,
            "response": None,
            "created_at": datetime.now(UTC),
        }
    )
    try:
        result = await producer()
    except Exception:
        await coll.delete_one({"key": key, "user_id": user_id, "route": route, "status_code": None})
        raise
    await coll.update_one(
        {"key": key, "user_id": user_id, "route": route},
        {"$set": {"status_code": status_code, "response": _jsonable(result)}},
    )
    return result
