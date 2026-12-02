"""ORM models.

Importing any ``app.models.*`` module runs this package first, which registers
every table on ``Base.metadata``. Cross-table foreign keys (e.g.
``tracks.user_id`` -> ``users.id``) then resolve in every process — API,
workers, scripts — not only in the ones that happen to import the target model.
"""

from app.models import (  # noqa: F401  (registers tables)
    analytics,
    auth_token,
    concept,
    feedback,
    interview,
    llm_access,
    metrics,
    provider_credential,
    refresh_token,
    track,
    user,
    vault,
)
