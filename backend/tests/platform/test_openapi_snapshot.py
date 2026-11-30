"""The committed OpenAPI document matches the live app."""

import json
from pathlib import Path

from app.main import create_app

SNAPSHOT = Path(__file__).resolve().parents[3] / "docs" / "api" / "openapi.json"
_HINT = "run `uv run python scripts/export_openapi.py` and `npm run gen:api`"


def test_openapi_snapshot_matches():
    assert SNAPSHOT.is_file(), _HINT
    live = create_app().openapi()
    saved = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert live == saved, _HINT
