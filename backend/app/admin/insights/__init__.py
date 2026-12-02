"""Provider call stats. Other modules import only from this package."""

from app.admin.insights._providers import ProviderStat, provider_stats

__all__ = ["ProviderStat", "provider_stats"]
