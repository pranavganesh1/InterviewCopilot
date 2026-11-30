"""Write the live OpenAPI document with sorted keys."""

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.main import create_app  # noqa: E402

ROOT = BACKEND.parent
DEST = ROOT / "docs" / "api" / "openapi.json"


def main() -> None:
    schema = create_app().openapi()
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(DEST)


if __name__ == "__main__":
    main()
