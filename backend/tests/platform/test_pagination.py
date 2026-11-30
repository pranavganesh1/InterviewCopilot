"""List endpoints stay arrays until a page is requested."""

import uuid

import httpx

from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.main import create_app
from app.models.track import Track
from app.models.user import User


async def _two_tracks() -> str:
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"pg-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        db.add(Track(user_id=user.id, track_type="topic", subject="One"))
        db.add(Track(user_id=user.id, track_type="topic", subject="Two"))
        await db.commit()
        return str(user.id)


async def test_tracks_list_legacy_shape_without_params(clean_users_table):
    user_id = await _two_tracks()
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        client.cookies.set("ic_access", create_access_token(user_id))
        resp = await client.get("/api/v1/tracks")
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body, list)
    assert len(body) == 2


async def test_tracks_list_paginated_with_limit(clean_users_table):
    user_id = await _two_tracks()
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        client.cookies.set("ic_access", create_access_token(user_id))
        resp = await client.get("/api/v1/tracks", params={"limit": 1})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["items"]) == 1
    assert body["next_cursor"]
