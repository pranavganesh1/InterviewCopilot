import time
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.services.admin_query import _TTLCache, decode_user_cursor, encode_user_cursor


def test_ttl_cache_update_refreshes_lru_order():
    cache = _TTLCache(ttl=60.0, max_entries=2)
    cache.set(("a",), {"v": 1})
    cache.set(("b",), {"v": 2})
    # Updating "a" should make "b" the least-recently-used key.
    cache.set(("a",), {"v": 10})
    cache.set(("c",), {"v": 3})

    assert cache.get(("a",)) == {"v": 10}
    assert cache.get(("b",)) is None
    assert cache.get(("c",)) == {"v": 3}


def test_ttl_cache_expires_entries(monkeypatch):
    now = 100.0
    monkeypatch.setattr(time, "monotonic", lambda: now)

    cache = _TTLCache(ttl=10.0, max_entries=4)
    cache.set(("k",), {"ok": True})
    assert cache.get(("k",)) == {"ok": True}

    now = 110.0
    assert cache.get(("k",)) is None


def test_user_cursor_round_trip_and_invalid():
    uid = uuid.uuid4()
    stamp = datetime(2026, 12, 1, 10, 30, tzinfo=UTC)
    cursor = encode_user_cursor(SimpleNamespace(created_at=stamp, id=uid))

    decoded_stamp, decoded_uid = decode_user_cursor(cursor)
    assert decoded_stamp == stamp
    assert decoded_uid == uid

    with pytest.raises(ValueError, match="invalid cursor"):
        decode_user_cursor("not-a-valid-cursor")
