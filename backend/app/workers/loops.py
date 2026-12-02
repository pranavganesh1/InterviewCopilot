"""Extra worker loops and the shared shutdown drain."""

import asyncio
from contextlib import suppress
from datetime import date

from nats.js.api import ConsumerConfig, DeliverPolicy, StreamConfig

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger(__name__)

_ANALYTICS_STREAM = "ANALYTICS"
_ANALYTICS_SUBJECT = "analytics.events"


async def run_healer(stop: asyncio.Event) -> None:
    """Retry stuck briefs, reports, and unevaluated answers until shutdown."""
    from app.resilience.healer import heal_once

    interval = max(1, int(get_settings().healer_interval_s))
    log.info("healer_started", module="workers", interval_s=interval)
    while not stop.is_set():
        try:
            await heal_once()
        except Exception as exc:
            log.warning("healer_pass_failed", module="workers", error=exc.__class__.__name__)
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval)
        except TimeoutError:
            continue


async def run_analytics_consumer(nc, stop: asyncio.Event) -> None:
    from app.analytics import consume_batch
    from app.db.mongo import get_mongo_db

    js = nc.jetstream()
    with suppress(Exception):
        await js.add_stream(StreamConfig(name=_ANALYTICS_STREAM, subjects=[_ANALYTICS_SUBJECT]))
    with suppress(Exception):
        await js.add_consumer(
            _ANALYTICS_STREAM,
            config=ConsumerConfig(
                durable_name="analytics-worker",
                deliver_policy=DeliverPolicy.ALL,
                ack_wait=60,
            ),
        )
    sub = await js.pull_subscribe(_ANALYTICS_SUBJECT, durable="analytics-worker")
    log.info("analytics_worker_listening", subject=_ANALYTICS_SUBJECT)
    while not stop.is_set():
        try:
            from app.core.tracing import span

            with span("nats", subject=_ANALYTICS_SUBJECT, operation="consume"):
                msgs = await sub.fetch(batch=20, timeout=5)
        except TimeoutError:
            continue
        except Exception as exc:
            log.warning("analytics_fetch_error", error=exc.__class__.__name__)
            await asyncio.sleep(1)
            continue
        try:
            await consume_batch([msg.data for msg in msgs], get_mongo_db())
            for msg in msgs:
                await msg.ack()
        except Exception as exc:
            log.warning("analytics_consume_failed", error=exc.__class__.__name__)
            for msg in msgs:
                with suppress(Exception):
                    await msg.nak(delay=10)


async def run_analytics_rollup(stop: asyncio.Event) -> None:
    from app.analytics import rollup_day
    from app.db.mongo import get_mongo_db
    from app.db.sqlalchemy import SessionFactory

    while not stop.is_set():
        try:
            async with SessionFactory() as db:
                await rollup_day(date.today(), get_mongo_db(), db)
        except Exception as exc:
            log.warning("analytics_rollup_failed", error=exc.__class__.__name__)
        try:
            await asyncio.wait_for(stop.wait(), timeout=3600)
        except TimeoutError:
            continue


def start_worker_metrics() -> None:
    from prometheus_client import start_http_server

    port = get_settings().worker_metrics_port
    try:
        start_http_server(port)
    except OSError as exc:
        log.warning("worker_metrics_bind_failed", port=port, error=str(exc)[:160])


async def drain_tasks(tasks: list[asyncio.Task], nc, grace_s: float) -> None:
    """Let in-flight work finish, then close NATS."""
    if tasks:
        _done, pending = await asyncio.wait(tasks, timeout=grace_s)
        for task in pending:
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
    if nc is not None:
        with suppress(Exception):
            await nc.drain()
