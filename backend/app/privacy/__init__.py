"""Cross-store deletion. Other modules import only from this package."""

from app.privacy._cascade import (
    delete_user_everywhere,
    delete_vault_item_everywhere,
    erase_resume_objects,
    heal_pending_deletions,
)
from app.privacy.contracts import DeletionReport

__all__ = [
    "DeletionReport",
    "delete_user_everywhere",
    "erase_resume_objects",
    "delete_vault_item_everywhere",
    "heal_pending_deletions",
]
