"""The real resolver behind the real gateway (only the HTTP transport is faked)."""

import json
import uuid

import httpx
import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.sqlalchemy import SessionFactory
from app.gateway import llm as gateway_llm
from app.gateway.llm import LLMGatewayError, chat_completion, clear_model_cooldowns
from app.llm_access import SYSTEM, LlmNotConfigured, OrderEntry, save_order
from app.models.user import User
from app.providers import ProviderCredential, upsert_credential

USER_KEY = "AIzaSyUserOwnKey-DoNotLeak-123456"
ADMIN_KEY = "AIzaSyAdminKey-DoNotLeak-654321"
MESSAGES = [{"role": "user", "content": "hi"}]


class RecordingLog:
    """Stands in for a structlog logger and keeps everything it was asked to write."""

    def __init__(self) -> None:
        self.rendered = ""

    def _record(self, event, **kwargs):
        self.rendered += f"{event} {kwargs!r}\n"

    info = warning = error = debug = exception = _record


@pytest.fixture(autouse=True)
def _live(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "live")
    clear_model_cooldowns()
    yield
    clear_model_cooldowns()


async def _user(*, paid: bool = False) -> uuid.UUID:
    async with SessionFactory() as db:
        user = User(
            google_sub=f"sub-{uuid.uuid4()}", email=f"{uuid.uuid4()}@example.com", is_paid=paid
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user.id


async def _save_key(provider: str, key: str, user_id=None) -> None:
    async with SessionFactory() as db:
        await upsert_credential(
            db, credential=ProviderCredential(provider=provider, api_key=key), user_id=user_id
        )


def _ok(request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "choices": [{"message": {"content": "hello"}}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 5},
        },
    )


async def test_unpaid_users_own_key_round_trips_through_the_real_resolver():
    uid = await _user()
    await _save_key("gemini", USER_KEY, uid)
    await save_order(uid, [OrderEntry(provider="gemini", model="gemini-flash-latest")])
    sent: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return _ok(request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        out = await chat_completion(
            client, model="interview-chat", messages=MESSAGES, user_id=uid, max_attempts=1
        )
    assert out == "hello"
    assert sent[0]["model"] == "gemini/gemini-flash-latest"
    assert sent[0]["api_key"] == USER_KEY


async def test_unpaid_user_never_reaches_the_admin_key():
    uid = await _user()
    await _save_key("gemini", ADMIN_KEY)
    await save_order(None, [OrderEntry(provider="gemini", model="gemini-flash-latest")])
    async with httpx.AsyncClient(transport=httpx.MockTransport(_ok)) as client:
        with pytest.raises(LlmNotConfigured):
            await chat_completion(client, model="interview-chat", messages=MESSAGES, user_id=uid)
        system = await chat_completion(
            client, model="interview-chat", messages=MESSAGES, user_id=SYSTEM, max_attempts=1
        )
    assert system == "hello"


@pytest.mark.parametrize("status", [200, 401, 429])
async def test_a_users_key_never_reaches_logs_mongo_or_errors(monkeypatch, status):
    uid = await _user()
    await _save_key("gemini", USER_KEY, uid)
    await save_order(uid, [OrderEntry(provider="gemini", model="gemini-flash-latest")])
    gateway_log, load_log = RecordingLog(), RecordingLog()
    monkeypatch.setattr(gateway_llm, "log", gateway_log)
    monkeypatch.setattr("app.llm_access._load.log", load_log)
    monkeypatch.setattr("app.providers._store.log", load_log)
    mongo_db = AsyncMongoMockClient()["testdb"]

    def handler(request: httpx.Request) -> httpx.Response:
        if status == 200:
            return _ok(request)
        return httpx.Response(status, json={"error": {"message": f"bad key {USER_KEY}"}})

    error_text = ""
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        try:
            await chat_completion(
                client,
                model="interview-chat",
                messages=MESSAGES,
                mongo_db=mongo_db,
                user_id=uid,
                max_attempts=1,
            )
        except LLMGatewayError as exc:
            error_text = f"{exc} {exc.provider_code}"
    logged = await mongo_db.llm_call_logs.find_one({})
    assert (logged is not None) == (status == 200)
    assert USER_KEY not in repr(logged)
    assert USER_KEY not in gateway_log.rendered
    assert USER_KEY not in load_log.rendered
    assert USER_KEY not in error_text
    assert gateway_log.rendered  # the call really logged something
