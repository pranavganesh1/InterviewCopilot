"""Tests for admin web search settings endpoints and session insight web_sources."""

from __future__ import annotations

import uuid

import httpx
import pytest
from sqlalchemy import delete

from app.core.config import get_settings
from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.main import create_app
from app.models.interview import InterviewSession
from app.models.llm_access import AppSettingRow
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.security.csrf import CSRF_COOKIE, CSRF_HEADER
from app.security.tokens import mint_access_token

SETTINGS_BASE = "/api/v1/admin/settings/websearch"


@pytest.fixture
def admin_env(monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_emails", "ws-admin@example.com")


@pytest.fixture
async def clean_websearch_settings():
    yield
    async with SessionFactory() as db:
        await db.execute(
            delete(AppSettingRow).where(
                AppSettingRow.key.in_(
                    ["websearch_enabled", "websearch_url", "websearch_max_results"]
                )
            )
        )
        await db.commit()


async def _make_user(email: str) -> tuple[User, str]:
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=email)
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user, create_access_token(str(user.id))


async def _csrf(client: httpx.AsyncClient) -> dict[str, str]:
    resp = await client.get("/api/v1/auth/csrf")
    token = resp.cookies[CSRF_COOKIE]
    return {CSRF_COOKIE: token, CSRF_HEADER: token}


@pytest.mark.asyncio
async def test_websearch_settings_round_trip(
    admin_env, clean_users_table, clean_websearch_settings
):
    _admin, token = await _make_user("ws-admin@example.com")
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        csrf = await _csrf(client)
        r0 = await client.get(SETTINGS_BASE, cookies={"ic_access": token})
        assert r0.status_code == 200, r0.text
        assert r0.json() == {
            "enabled": True,
            "url": "http://searxng:8080",
            "max_results": 5,
        }

        r1 = await client.put(
            SETTINGS_BASE,
            json={"enabled": False, "url": "https://search.internal:8443/", "max_results": 8},
            cookies={"ic_access": token, CSRF_COOKIE: csrf[CSRF_COOKIE]},
            headers={CSRF_HEADER: csrf[CSRF_HEADER]},
        )
        assert r1.status_code == 200, r1.text
        assert r1.json() == {
            "enabled": False,
            "url": "https://search.internal:8443",
            "max_results": 8,
        }

        r2 = await client.get(SETTINGS_BASE, cookies={"ic_access": token})
        assert r2.status_code == 200
        assert r2.json() == r1.json()


@pytest.mark.asyncio
async def test_websearch_settings_validation(
    admin_env, clean_users_table, clean_websearch_settings
):
    _admin, token = await _make_user("ws-admin@example.com")
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        csrf = await _csrf(client)
        cookies = {"ic_access": token, CSRF_COOKIE: csrf[CSRF_COOKIE]}
        headers = {CSRF_HEADER: csrf[CSRF_HEADER]}
        for bad in (
            {"enabled": True, "url": "http://searxng:8080", "max_results": 0},
            {"enabled": True, "url": "http://searxng:8080", "max_results": 11},
            {"enabled": True, "url": "ftp://searxng:8080", "max_results": 5},
            {"enabled": True, "url": "not-a-url", "max_results": 5},
            {"enabled": True, "url": "http://", "max_results": 5},
        ):
            resp = await client.put(SETTINGS_BASE, json=bad, cookies=cookies, headers=headers)
            assert resp.status_code == 422, (bad, resp.text)


@pytest.mark.asyncio
async def test_websearch_settings_require_admin_and_csrf(admin_env, clean_users_table):
    _nonadmin, nonadmin_token = await _make_user(f"user-{uuid.uuid4()}@example.com")
    admin, _admin_token = await _make_user("ws-admin@example.com")
    versioned_admin_token = mint_access_token(str(admin.id), admin.token_version)
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (await client.get(SETTINGS_BASE)).status_code == 401
        assert (
            await client.get(SETTINGS_BASE, cookies={"ic_access": nonadmin_token})
        ).status_code == 403
        assert (
            await client.post(
                f"{SETTINGS_BASE}/test",
                headers={"Authorization": f"Bearer {nonadmin_token}"},
            )
        ).status_code == 403
        # Cookie mutation without CSRF header -> 403
        no_csrf = await client.put(
            SETTINGS_BASE,
            json={"enabled": True, "url": "http://searxng:8080", "max_results": 5},
            cookies={"ic_access": versioned_admin_token},
        )
        assert no_csrf.status_code == 403


@pytest.mark.asyncio
async def test_websearch_test_endpoint_ok_and_unreachable(
    admin_env, clean_users_table, clean_websearch_settings, monkeypatch
):
    _admin, token = await _make_user("ws-admin@example.com")
    mode = {"fail": False}

    def handler(request: httpx.Request) -> httpx.Response:
        if mode["fail"]:
            raise httpx.ConnectError("connection refused", request=request)
        return httpx.Response(
            200,
            json={
                "results": [
                    {"title": "One", "url": "https://example.com/1", "content": "a"},
                    {"title": "Two", "url": "https://example.com/2", "content": "b"},
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient

    def factory(*args, **kwargs):
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        monkeypatch.setattr("app.api.v1.admin_settings.httpx.AsyncClient", factory)
        csrf = await _csrf(client)
        cookies = {"ic_access": token, CSRF_COOKIE: csrf[CSRF_COOKIE]}
        headers = {CSRF_HEADER: csrf[CSRF_HEADER]}

        ok_resp = await client.post(f"{SETTINGS_BASE}/test", cookies=cookies, headers=headers)
        assert ok_resp.status_code == 200, ok_resp.text
        assert ok_resp.json() == {"ok": True, "hits": 2, "error": None}

        mode["fail"] = True
        fail_resp = await client.post(f"{SETTINGS_BASE}/test", cookies=cookies, headers=headers)
        assert fail_resp.status_code == 200, fail_resp.text
        body = fail_resp.json()
        assert body["ok"] is False
        assert body["hits"] == 0
        assert body["error"] == "ConnectError"


@pytest.mark.asyncio
async def test_session_insight_includes_web_sources(admin_env, clean_users_table):
    user, _ = await _make_user(f"cand-{uuid.uuid4()}@example.com")
    _admin, admin_token = await _make_user("ws-admin@example.com")

    nodes = [
        ConceptNode(id=f"c{i}", name=f"Topic {i}", area=f"Topic {i}", bar_depth=2).model_dump()
        for i in range(6)
    ]
    async with SessionFactory() as db:
        track = Track(
            user_id=user.id,
            track_type="topic",
            subject="Python",
            brief_status="ready",
        )
        db.add(track)
        await db.flush()
        db.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={
                    "summary": "Python",
                    "question_areas": [{"topic": "Topic 0"}],
                    "concept_graph": ConceptGraph.model_validate(
                        {"nodes": nodes, "edges": []}
                    ).model_dump(),
                },
            )
        )
        sess = InterviewSession(
            user_id=user.id,
            track_id=track.id,
            mode="strict",
            status="completed",
            engine="explorative",
            concept_state={
                "_web_notes": {
                    "c0": {
                        "notes": "n0",
                        "urls": ["https://example.com/a", "https://example.com/b"],
                    },
                    "c1": {
                        "notes": "n1",
                        "urls": ["https://example.com/b", "https://example.com/c"],
                    },
                }
            },
        )
        db.add(sess)
        await db.commit()
        sid = str(sess.id)

    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get(
            f"/api/v1/admin/insights/sessions/{sid}",
            cookies={"ic_access": admin_token},
        )
    assert resp.status_code == 200, resp.text
    assert resp.json()["web_sources"] == [
        "https://example.com/a",
        "https://example.com/b",
        "https://example.com/c",
    ]
