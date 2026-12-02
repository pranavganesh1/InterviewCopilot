"""Admin-only paste and timing flags."""

from app.services.interview_service import annotate_integrity


def test_heavy_paste_is_anomaly():
    answer = "x" * 250
    scored = annotate_integrity(
        answer,
        {"paste_count": 1, "chars_pasted": 240, "ms_to_first_key": 1000, "ms_to_submit": 20000},
    )
    assert scored is not None
    assert scored["anomaly"] is True


def test_fast_long_answer_is_anomaly():
    scored = annotate_integrity(
        "y" * 450,
        {"paste_count": 0, "chars_pasted": 0, "ms_to_first_key": 10, "ms_to_submit": 2000},
    )
    assert scored is not None
    assert scored["anomaly"] is True


def test_normal_answer_is_not_anomaly():
    scored = annotate_integrity(
        "A hashmap hashes each key into a bucket.",
        {"paste_count": 0, "chars_pasted": 0, "ms_to_first_key": 800, "ms_to_submit": 20000},
    )
    assert scored is not None
    assert scored["anomaly"] is False


def test_missing_integrity_is_ignored():
    assert annotate_integrity("hello", None) is None
