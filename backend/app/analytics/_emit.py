"""Fire-and-forget analytics publish. A down bus never fails the request."""

import asyncio
import json
from contextlib import suppress
from datetime import UTC, datetime

import nats
from nats.js.api import StreamConfig

from app.analytics.contracts import AnalyticsEvent, scrub_props
from app.core.config import get_settings
from app.core.logging import get_logger
from app.flags import Flag, is_enabled

log = get_logger(__name__)

SUBJECT = "analytics.events"
STREAM = "ANALYTICS"


async def _publish(payload: bytes) -> None:
    settings = get_settings()
    nc = await nats.connect(
        servers=[settings.nats_url],
        connect_timeout=2,
        max_reconnect_attempts=0,
    )
    try:
        js = nc.jetstream()
        with suppress(Exception):
            await js.add_stream(StreamConfig(name=STREAM, subjects=[SUBJECT]))
        await js.publish(SUBJECT, payload)
    finally:
        with suppress(Exception):
            await nc.drain()


async def _safe_publish(payload: bytes) -> None:
    try:
        await _publish(payload)
    except Exception as exc:
        log.warning(
            "analytics_publish_failed",
            module="analytics",
            error_class=exc.__class__.__name__,
        )


def emit(
    name: str,
    *,
    user_id: str | None = None,
    session_id: str | None = None,
    track_id: str | None = None,
    **props,
) -> None:
    """Schedule a publish. Never raises, except ValueError for PII props in tests."""
    try:
        if not is_enabled(Flag.ANALYTICS):
            return
        event = AnalyticsEvent(
            name=name,
            ts=datetime.now(UTC),
            user_id=None if user_id is None else str(user_id),
            session_id=None if session_id is None else str(session_id),
            track_id=None if track_id is None else str(track_id),
            props=scrub_props(props),
        )
        payload = json.dumps(event.model_dump(mode="json")).encode()
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        loop.create_task(_safe_publish(payload))
    except ValueError:
        raise
    except Exception as exc:
        log.warning(
            "analytics_emit_failed",
            module="analytics",
            error_class=exc.__class__.__name__,
        )
