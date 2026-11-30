"""Notifications public API."""

from app.notifications._noop import notify
from app.notifications.contracts import Notification

__all__ = ["Notification", "notify"]
