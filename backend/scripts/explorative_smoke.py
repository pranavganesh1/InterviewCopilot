"""Mock-mode smoke: company track, explorative turns, admin insight, guided summary.

Run from backend/:
  uv run python scripts/explorative_smoke.py
"""

from __future__ import annotations

import asyncio
import os
import sys
import uuid
from pathlib import Path

os.environ.setdefault("LLM_MODE", "mock")
os.environ["FLAG_EXPLORATIVE_INTERVIEWER"] = "true"
os.environ["RESILIENCE_CONCEPT_GRAPH_AUTHORING_MAX_ATTEMPTS"] = "1"
os.environ["RESILIENCE_CONCEPT_GRAPH_AUTHORING_BASE_DELAY_S"] = "0"

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import httpx  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.db.sqlalchemy import SessionFactory  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models.track import Track  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.progression_policy import guided_unlocked  # noqa: E402
from app.services.track_service import author_brief_for_track  # noqa: E402

EMAIL = f"explorative-smoke-{uuid.uuid4().hex[:8]}@example.com"


async def _user() -> tuple[str, str]:
    async with SessionFactory() as db:
        user = User(google_sub=f"smoke-{uuid.uuid4().hex[:12]}", email=EMAIL, name="Smoke")
        db.add(user)
        await db.flush()
        track = Track(
            user_id=user.id,
            track_type="company_jd",
            subject="Backend engineer",
            company="Northwind",
            jd_text="Backend engineer. Arrays, hashing, APIs.",
            brief_status="authoring",
        )
        db.add(track)
        await db.commit()
        await author_brief_for_track(db, track.id)
        await db.refresh(track)
        if track.brief_status != "ready" or track.graph_status != "ready":
            raise SystemExit(f"brief not ready: {track.brief_status} {track.graph_status}")
        return str(user.id), str(track.id)


async def _turns(client: httpx.AsyncClient, session_id: str, cookies: dict) -> None:
    for _ in range(5):
        response = await client.post(
            f"/api/v1/sessions/{session_id}/turns",
            json={"answer": "pass"},
            cookies=cookies,
        )
        if response.status_code not in {200, 409}:
            raise SystemExit(f"turn failed {response.status_code} {response.text}")
        if response.status_code == 200 and response.json().get("completed"):
            return


async def main() -> None:
    get_settings().admin_emails = EMAIL
    user_id, track_id = await _user()
    token = create_access_token(user_id)
    cookies = {"ic_access": token}
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        started = await client.post(
            f"/api/v1/tracks/{track_id}/sessions",
            json={"mode": "strict", "duration_minutes": 60},
            cookies=cookies,
        )
        if started.status_code not in {200, 201}:
            raise SystemExit(f"start failed {started.status_code} {started.text}")
        session_id = started.json()["session"]["id"]
        await _turns(client, session_id, cookies)
        done = await client.post(f"/api/v1/sessions/{session_id}/complete", cookies=cookies)
        if done.status_code != 200:
            raise SystemExit(f"complete failed {done.status_code} {done.text}")
        insight = await client.get(
            f"/api/v1/admin/insights/sessions/{session_id}", cookies=cookies
        )
        if insight.status_code != 200:
            raise SystemExit(f"insight failed {insight.status_code} {insight.text}")
        body = insight.json()
        if not body.get("path") or not (body.get("hire_signal") or {}).get("verdict"):
            raise SystemExit(f"insight missing path or verdict: {body.keys()}")

        async def _unlocked(*_args, **_kwargs):
            return True

        import app.services.interview_service as svc

        svc.guided_unlocked = _unlocked
        guided = await client.post(
            f"/api/v1/tracks/{track_id}/sessions",
            json={"mode": "guided", "duration_minutes": 60},
            cookies=cookies,
        )
        svc.guided_unlocked = guided_unlocked
        if guided.status_code not in {200, 201}:
            raise SystemExit(f"guided start failed {guided.status_code} {guided.text}")
        guided_id = guided.json()["session"]["id"]
        await _turns(client, guided_id, cookies)
        closed = await client.post(f"/api/v1/sessions/{guided_id}/complete", cookies=cookies)
        if closed.status_code != 200:
            raise SystemExit(f"guided complete failed {closed.status_code} {closed.text}")
        summary = await client.get(f"/api/v1/sessions/{guided_id}/summary", cookies=cookies)
        if summary.status_code != 200:
            raise SystemExit(f"summary failed {summary.status_code} {summary.text}")
        if "concepts" not in summary.json():
            raise SystemExit("summary missing concepts")
    print("explorative smoke ok", session_id, body["hire_signal"]["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
