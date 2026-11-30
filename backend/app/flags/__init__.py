"""Feature flags. Other modules import only from this package."""

from app.flags._registry import all_flags, is_enabled, override_for_tests
from app.flags.contracts import Flag

__all__ = ["Flag", "all_flags", "is_enabled", "override_for_tests"]
