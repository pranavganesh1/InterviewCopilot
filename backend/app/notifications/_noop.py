"""Log-only notifier. A later plan can swap this for a real push backend."""

from app.core.logging import get_logger
from app.notifications.contracts import Notification

log = get_logger(__name__)


async def notify(n: Notification) -> None:
    log.debug(
        "notification_noop",
        module="notifications",
        user_id=n.user_id,
        kind=n.kind,
    )
