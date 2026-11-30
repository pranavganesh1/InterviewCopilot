"""Move legacy coach_context fields onto per-conversation documents. Idempotent."""

import asyncio
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.db.mongo import get_mongo_db  # noqa: E402
from app.onboarding.coach_state import migrate_legacy  # noqa: E402


async def main() -> None:
    moved = await migrate_legacy(get_mongo_db())
    print(f"coach_context_v2 moved={moved}")


if __name__ == "__main__":
    asyncio.run(main())
