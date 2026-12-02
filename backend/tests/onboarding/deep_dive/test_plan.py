"""Plan builder picks recent work and stops after two facets."""

from datetime import UTC, datetime

from app.onboarding.deep_dive import (
    DeepDiveItem,
    DeepDiveRun,
    build_plan,
    next_question_target,
)


def test_build_plan_picks_projects_and_roles_most_recent_first():
    items = [
        {"id": "old", "category": "project", "title": "Old", "details": {"end_date": "2020-01"}},
        {"id": "skill", "category": "skill", "title": "Python", "details": {}},
        {
            "id": "role",
            "category": "internship",
            "title": "Role",
            "details": {"end_date": "2024-06"},
        },
        {"id": "new", "category": "project", "title": "New", "details": {"end_date": "2025-01"}},
    ]
    planned, general = build_plan(items)
    assert general is False
    assert [item.vault_item_id for item in planned] == ["new", "role", "old"]


def test_build_plan_caps_at_6():
    items = [
        {"id": str(i), "category": "project", "title": f"P{i}", "details": {"end_date": f"202{i}"}}
        for i in range(8)
    ]
    planned, general = build_plan(items)
    assert general is False
    assert len(planned) == 6
    assert planned[0].vault_item_id == "7"


def test_build_plan_missing_facets_from_details():
    planned, _general = build_plan(
        [
            {
                "id": "p",
                "category": "project",
                "title": "Robot",
                "details": {"contribution": "I built the planner"},
            }
        ]
    )
    assert "contribution" not in planned[0].missing
    assert "impact" in planned[0].missing


def test_build_plan_general_mode_when_no_items():
    planned, general = build_plan(
        [{"id": "s", "category": "skill", "title": "Python", "details": {}}]
    )
    assert planned == []
    assert general is True


def _run(items: list[DeepDiveItem]) -> DeepDiveRun:
    return DeepDiveRun(
        run_id="r",
        user_id="u",
        conversation_id="c",
        items=items,
        general_mode=False,
        status="active",
        created_at=datetime.now(UTC),
    )


def test_next_target_two_facets_per_item_then_moves_on():
    first = DeepDiveItem(
        vault_item_id="a",
        title="A",
        category="project",
        missing=["contribution", "impact", "challenges", "decisions", "achievements"],
    )
    second = DeepDiveItem(
        vault_item_id="b",
        title="B",
        category="project",
        missing=["contribution"],
    )
    run = _run([first, second])
    item, facet = next_question_target(run)
    assert item is not None
    assert facet == "contribution"
    item.asked.append("contribution")
    item.missing.remove("contribution")
    item, facet = next_question_target(run)
    assert facet == "impact"
    item.asked.append("impact")
    item, facet = next_question_target(run)
    assert item is not None and item.vault_item_id == "b"
    assert facet == "contribution"
    assert first.status == "done"


def test_next_target_none_when_all_done():
    run = _run(
        [
            DeepDiveItem(
                vault_item_id="a",
                title="A",
                category="project",
                missing=[],
                status="done",
            )
        ]
    )
    assert next_question_target(run) == (None, None)
