"""Admin read models. Other modules import only from this package."""

from app.admin.insights import ProviderStat, provider_stats

__all__ = ["ProviderStat", "provider_stats"]
