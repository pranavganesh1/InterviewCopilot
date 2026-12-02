"""Habit rates and the report section."""

from app.interview.answer_patterns import accumulate, habits_to_show, with_habits


def test_aggregate_rates_and_threshold():
    turns = [
        {
            "answer": "I think maybe probably this is thin",
            "coding": False,
            "coverage": "partial",
            "tags": [],
        }
    ] * 4
    totals = accumulate(turns)
    assert totals["hedging"] == {"occurrences": 4, "opportunities": 4}
    shown = habits_to_show(totals)
    assert shown[0].pattern == "hedging"
    assert shown[0].rate == 1.0
    hidden = habits_to_show(
        {
            "hedging": {"occurrences": 2, "opportunities": 2},
            "rambling": {"occurrences": 1, "opportunities": 4},
        }
    )
    assert [row.pattern for row in hidden] == ["rambling"]


def test_report_includes_habits():
    totals = accumulate(
        [
            {
                "answer": "I think maybe probably this is thin",
                "coding": False,
                "coverage": "partial",
                "tags": ["no_tradeoff"],
            }
        ]
        * 3
    )
    payload = with_habits({"content": {"summary_overview": "ok"}}, habits_to_show(totals))
    names = [row["pattern"] for row in payload["habits"]]
    assert "hedging" in names
    assert "no_tradeoff" in names
    assert payload["content"]["summary_overview"] == "ok"
