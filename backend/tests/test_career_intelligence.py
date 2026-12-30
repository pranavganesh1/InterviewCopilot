"""Phase D Feature 3: Career Readiness Intelligence (offline / mocked)."""

import time
import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from app.services import career_intelligence as ci
from app.services import competency as model
from app.services import weakness as weakness_service


def _concept(name, status, times=2, last="partial", trend=None, gaps=None):
    return {
        "concept": name,
        "status": status,
        "times_asked": times,
        "last_coverage": last,
        "trend": trend or [last],
        "missing_concepts": gaps or [],
        "evidence": [{"session_id": "s1", "turn_index": 1, "coverage": last}],
    }


def test_no_completed_interviews_insufficient_evidence():
    out = ci.compose_career_intelligence(
        concept_summary={"concepts": [], "history": [], "has_data": False},
        assessment_rows=[],
        planned_topics=["SQL", "OS"],
        project_defense_aggregate=None,
        prefs={"target_role": "Backend Intern"},
        domain_profile={"category": "programming", "uses_code": True},
    )
    assert out["career_readiness"]["level"] == "insufficient_evidence"
    assert out["career_readiness"]["evidence_index"] is None
    assert out["not_yet_assessed"]
    assert out["progress"]["available"] is False
    assert any(a["kind"] == "start_interview" for a in out["next_actions"])


def test_one_completed_interview_no_overtime_progress():
    summary = weakness_service.aggregate_turns(
        [
            SimpleNamespace(
                question_area="SQL",
                answer="joins",
                evaluation_coverage="partial",
                evaluation_gaps=["outer joins"],
                session_id="s1",
                turn_index=1,
                evaluation_detail={},
            )
        ],
        session_order=["s1"],
    )
    out = ci.compose_career_intelligence(
        concept_summary=summary,
        assessment_rows=[
            {
                "session_id": "s1",
                "track_subject": "SQL",
                "overall_score": 50,
                "questions_attempted": 1,
                "created_at": "2026-01-01",
            }
        ],
        planned_topics=["SQL", "Indexes"],
        project_defense_aggregate=None,
        prefs={"target_role": "Data Analyst"},
        domain_profile={"category": "programming"},
    )
    assert out["progress"]["available"] is False
    assert (
        "two interviews" in out["progress"]["reason"].lower()
        or "at least two" in out["progress"]["reason"].lower()
    )
    assert out["career_readiness"]["level"] in (
        "early",
        "developing",
        "building",
        "needs_focused_practice",
    )


def test_multiple_interviews_improving_and_persistent():
    summary = {
        "has_data": True,
        "history": [{"session_id": "s1", "areas": {"sql": 50}}],
        "concepts": [
            _concept(
                "sql joins", "improving", times=3, last="good", trend=["none", "partial", "good"]
            ),
            _concept(
                "hashmaps",
                "weak",
                times=3,
                last="none",
                trend=["none", "partial", "none"],
                gaps=["collisions"],
            ),
            _concept(
                "recursion", "mastered", times=2, last="excellent", trend=["good", "excellent"]
            ),
            _concept(
                "graphs", "weak", times=1, last="partial"
            ),  # not persistent (times < 2 for persistent filter uses >=2)
        ],
    }
    out = ci.compose_career_intelligence(
        concept_summary=summary,
        assessment_rows=[
            {
                "session_id": "s1",
                "overall_score": 40,
                "questions_attempted": 4,
                "created_at": "2026-01-01",
            },
            {
                "session_id": "s2",
                "overall_score": 70,
                "questions_attempted": 5,
                "created_at": "2026-02-01",
            },
        ],
        planned_topics=["SQL", "Networking"],
        project_defense_aggregate=None,
        prefs={"target_role": "Backend Intern", "interests": ["technical"]},
        domain_profile={"category": "programming", "uses_code": True},
        focus_track_id="t1",
    )
    assert out["progress"]["available"] is True
    assert "sql joins" in out["progress"]["improving"]
    assert "hashmaps" in out["progress"]["persistent_weaknesses"]
    assert "recursion" in [s["concept"] for s in out["strengths"]]
    assert any(r["topic"] == "hashmaps" for r in out["recommendations"])
    assert out["roadmap"]
    assert out["integrations"]["adaptive_knowledge"] is True


def test_unanswered_excluded_via_aggregate_turns():
    turns = [
        SimpleNamespace(
            question_area="Trees",
            answer=None,
            evaluation_coverage="none",
            evaluation_gaps=[],
            session_id="s1",
            turn_index=1,
            evaluation_detail={},
        ),
        SimpleNamespace(
            question_area="Trees",
            answer="BST ordered",
            evaluation_coverage="good",
            evaluation_gaps=[],
            session_id="s1",
            turn_index=2,
            evaluation_detail={},
        ),
    ]
    summary = weakness_service.aggregate_turns(turns, session_order=["s1"])
    # Only answered turn counts.
    trees = next(c for c in summary["concepts"] if c["concept"] == "trees")
    assert trees["times_asked"] == 1


def test_not_yet_assessed_not_treated_as_failure():
    out = ci.compose_career_intelligence(
        concept_summary={
            "has_data": True,
            "concepts": [
                _concept("sql", "mastered", last="excellent", trend=["excellent", "excellent"])
            ],
            "history": [],
        },
        assessment_rows=[
            {"session_id": "s1", "overall_score": 90, "questions_attempted": 5, "created_at": "a"},
            {"session_id": "s2", "overall_score": 88, "questions_attempted": 5, "created_at": "b"},
        ],
        planned_topics=["SQL", "Operating Systems", "Networks"],
        project_defense_aggregate=None,
        prefs={"target_role": "SDE Intern"},
        domain_profile={"category": "programming"},
    )
    assert "Operating Systems" in out["not_yet_assessed"] or "operating systems" in [
        x.lower() for x in out["not_yet_assessed"]
    ]
    assert all(s["concept"] != "Operating Systems" for s in out["improvement_areas"])


def test_project_defense_integration_in_recommendations():
    out = ci.compose_career_intelligence(
        concept_summary={"concepts": [], "history": [], "has_data": False},
        assessment_rows=[
            {"session_id": "s1", "overall_score": 60, "questions_attempted": 6, "created_at": "a"},
            {"session_id": "s2", "overall_score": 65, "questions_attempted": 6, "created_at": "b"},
        ],
        planned_topics=[],
        project_defense_aggregate={
            "has_data": True,
            "projects_assessed": ["Campus nav"],
            "demonstrated": ["Campus nav: architecture"],
            "knowledge_gaps": ["missing trade-off reasoning"],
            "ownership_unclear": ["Campus nav"],
        },
        prefs={"target_role": "Full Stack Intern"},
        domain_profile={"category": "programming"},
        has_projects=True,
        focus_track_id="t1",
    )
    assert out["integrations"]["project_defense"] is True
    assert out["project_defense"]["has_data"]
    topics = [r["topic"].lower() for r in out["recommendations"]]
    assert any("trade-off" in t or "ownership" in t for t in topics)
    assert any(a["kind"] == "defend_projects" for a in out["next_actions"])


def test_commerce_discipline_practice_wording():
    out = ci.compose_career_intelligence(
        concept_summary={
            "has_data": True,
            "concepts": [
                _concept("ratio analysis", "weak", times=2, last="none", gaps=["current ratio"])
            ],
            "history": [],
        },
        assessment_rows=[
            {"session_id": "s1", "overall_score": 40, "questions_attempted": 4, "created_at": "a"},
            {"session_id": "s2", "overall_score": 45, "questions_attempted": 4, "created_at": "b"},
        ],
        planned_topics=["Accounting"],
        project_defense_aggregate=None,
        prefs={"interests": ["commerce", "finance"], "target_role": "Finance Analyst"},
        domain_profile={"category": "business", "uses_code": False},
    )
    assert out["career_readiness"]["discipline"] == "business"
    assert any(
        "numeric" in r["practice"].lower() or "case" in r["practice"].lower()
        for r in out["recommendations"]
    )


def test_physics_discipline_and_target_role():
    out = ci.compose_career_intelligence(
        concept_summary={
            "has_data": True,
            "concepts": [_concept("newton laws", "weak", times=2, last="partial")],
            "history": [],
        },
        assessment_rows=[
            {"session_id": "s1", "overall_score": 50, "questions_attempted": 5, "created_at": "a"},
            {"session_id": "s2", "overall_score": 55, "questions_attempted": 5, "created_at": "b"},
        ],
        planned_topics=["Electromagnetism"],
        project_defense_aggregate=None,
        prefs={"interests": ["physics"], "target_role": "Research Intern"},
        domain_profile={"category": "science", "uses_code": False},
    )
    assert out["career_readiness"]["discipline"] == "science"
    assert out["career_readiness"]["target_role"] == "Research Intern"
    assert any(
        "assumptions" in r["practice"].lower() or "paper" in r["practice"].lower()
        for r in out["recommendations"]
    )


def test_evidence_index_only_with_enough_data():
    concepts = [
        _concept(f"c{i}", "mastered", times=2, last="excellent", trend=["good", "excellent"])
        for i in range(8)
    ]
    summary = {"has_data": True, "concepts": concepts, "history": []}
    thin = ci.compose_career_intelligence(
        concept_summary={"has_data": True, "concepts": concepts[:2], "history": []},
        assessment_rows=[{"session_id": "s1", "overall_score": 80, "questions_attempted": 2}],
        planned_topics=[],
        project_defense_aggregate=None,
        prefs=None,
        domain_profile=None,
    )
    assert thin["career_readiness"]["evidence_index"] is None

    rich = ci.compose_career_intelligence(
        concept_summary=summary,
        assessment_rows=[
            {"session_id": "s1", "overall_score": 80, "questions_attempted": 8, "created_at": "a"},
            {"session_id": "s2", "overall_score": 85, "questions_attempted": 8, "created_at": "b"},
        ],
        planned_topics=[],
        project_defense_aggregate=None,
        prefs=None,
        domain_profile={"category": "programming"},
    )
    assert rich["career_readiness"]["evidence_index"] is not None
    assert "Average of last coverage" in (rich["career_readiness"]["evidence_method"] or "")


def test_declining_performance_detected():
    summary = {
        "has_data": True,
        "concepts": [
            _concept("caching", "weak", times=3, last="none", trend=["excellent", "good", "none"]),
        ],
        "history": [],
    }
    out = ci.compose_career_intelligence(
        concept_summary=summary,
        assessment_rows=[
            {"session_id": "s1", "overall_score": 90, "questions_attempted": 3, "created_at": "a"},
            {"session_id": "s2", "overall_score": 40, "questions_attempted": 3, "created_at": "b"},
        ],
        planned_topics=[],
        project_defense_aggregate=None,
        prefs=None,
        domain_profile=None,
    )
    assert "caching" in out["progress"]["declining"]


def test_compose_consumes_shared_snapshot_without_breaking_contract():
    from app.services.candidate_intelligence import compose_candidate_intelligence

    snap = compose_candidate_intelligence(
        user_profile={"skills": ["Go"], "education": "B.Tech"},
        vault_items=[
            {
                "id": "sk1",
                "category": "skill",
                "title": "Python",
                "details": {},
                "source": "resume",
                "missing_details": [],
            },
            {
                "id": "sk2",
                "category": "skill",
                "title": "Redis",
                "details": {},
                "source": "resume",
                "missing_details": [],
            },
            {
                "id": "p1",
                "category": "project",
                "title": "Campus Cart",
                "details": {"purpose": "Shop", "technologies": "FastAPI"},
                "source": "resume",
                "missing_details": ["architecture", "contribution", "outcome", "features"],
            },
        ],
        preferences={
            "interests": ["technical", "project"],
            "target_role": "Backend Developer",
            "focus_projects": ["Campus Cart"],
            "confirmed": True,
        },
        profile_review=None,
        coach_context=None,
        tracks=[
            {
                "track_id": "t1",
                "subject": "Backend",
                "archived": False,
                "planned_topics": ["Python", "Redis", "Caching"],
            }
        ],
        turn_rows=[
            {
                "session_id": "s1",
                "track_id": "t1",
                "turn_index": 1,
                "question_area": "Python",
                "answer": "good",
                "evaluation_coverage": "excellent",
                "evaluation_gaps": [],
                "evaluation_detail": {},
                "created_at": "2026-01-01T00:00:00+00:00",
            },
            {
                "session_id": "s1",
                "track_id": "t1",
                "turn_index": 2,
                "question_area": "Python",
                "answer": "good2",
                "evaluation_coverage": "good",
                "evaluation_gaps": [],
                "evaluation_detail": {},
                "created_at": "2026-01-01T00:01:00+00:00",
            },
            {
                "session_id": "s1",
                "track_id": "t1",
                "turn_index": 3,
                "question_area": "SQL joins",
                "answer": "weak",
                "evaluation_coverage": "none",
                "evaluation_gaps": ["outer joins"],
                "evaluation_detail": {},
                "created_at": "2026-01-01T00:02:00+00:00",
            },
        ],
        report_rows=[],
    )
    # Turn aggregate for core fields (same path as production).
    summary = weakness_service.aggregate_turns(
        [
            SimpleNamespace(
                question_area="Python",
                answer="good",
                evaluation_coverage="excellent",
                evaluation_gaps=[],
                session_id="s1",
                turn_index=1,
                evaluation_detail={},
            ),
            SimpleNamespace(
                question_area="Python",
                answer="good2",
                evaluation_coverage="good",
                evaluation_gaps=[],
                session_id="s1",
                turn_index=2,
                evaluation_detail={},
            ),
            SimpleNamespace(
                question_area="SQL joins",
                answer="weak",
                evaluation_coverage="none",
                evaluation_gaps=["outer joins"],
                session_id="s1",
                turn_index=3,
                evaluation_detail={},
            ),
            SimpleNamespace(
                question_area="SQL joins",
                answer="still weak",
                evaluation_coverage="none",
                evaluation_gaps=["outer joins"],
                session_id="s2",
                turn_index=1,
                evaluation_detail={},
            ),
        ],
        session_order=["s1", "s2"],
    )
    out = ci.compose_career_intelligence(
        concept_summary=summary,
        assessment_rows=[
            {
                "session_id": "s1",
                "track_subject": "Backend",
                "overall_score": 55,
                "questions_attempted": 3,
                "created_at": "2026-01-01",
            },
            {
                "session_id": "s2",
                "track_subject": "Backend",
                "overall_score": 50,
                "questions_attempted": 2,
                "created_at": "2026-02-01",
            },
        ],
        planned_topics=["Python", "Caching"],
        project_defense_aggregate=None,
        prefs=None,  # goals should come from snapshot
        domain_profile={"category": "programming", "uses_code": True},
        focus_track_id="t1",
        candidate_intelligence=snap,
    )
    # Existing contract preserved.
    assert out["disclaimer"]
    assert out["career_readiness"]["target_role"] == "Backend Developer"
    assert out["strengths"] or out["improvement_areas"] or out["developing"]
    assert out["integrations"]["candidate_intelligence"] is True
    # Snapshot overview / projects / gaps.
    assert out["candidate_overview"]["career_goals"]["target_role"] == "Backend Developer"
    assert out["project_intelligence"]["projects"][0]["name"] == "Campus Cart"
    assert out["project_intelligence"]["projects"][0]["evidence_kind"] == "claim"
    assert "architecture" in out["project_intelligence"]["projects"][0]["needs_clarification"]
    gaps = out["knowledge_gaps"]
    assert gaps["policy"]["unknown_is_not_weak"] is True
    assert (
        "Redis" in gaps["claimed_skills_without_interview"] or "Redis" in gaps["unverified_claims"]
    )
    # Redis claim must not appear as a demonstrated weakness.
    assert not any("redis" in str(r.get("concept") or "").lower() for r in out["improvement_areas"])
    # Demonstrated Python strength should not be re-recommended.
    assert not any(r["topic"].lower() == "python" for r in out["recommendations"])
    # SQL weakness / project clarification should be recommended with evidence.
    assert any(
        "sql" in r["topic"].lower()
        or "join" in r["topic"].lower()
        or "clarify" in r["topic"].lower()
        for r in out["recommendations"]
    )
    assert any(r.get("evidence_basis") for r in out["recommendations"])
    # Track-scoped competency evidence.
    assert out["competency_evidence"]
    assert all(c["evidence_kind"] == "demonstrated" for c in out["competency_evidence"])
    assert out["progress"]["available"] is True
    assert "comparable" in (out["progress"].get("comparison_note") or "").lower()


def test_insufficient_evidence_readiness_with_snapshot_claims_only():
    from app.services.candidate_intelligence import compose_candidate_intelligence

    snap = compose_candidate_intelligence(
        user_profile=None,
        vault_items=[
            {
                "id": "1",
                "category": "skill",
                "title": "Kubernetes",
                "details": {},
                "source": "resume",
                "missing_details": [],
            }
        ],
        preferences={"interests": ["technical"], "target_role": "DevOps", "confirmed": True},
        profile_review=None,
        coach_context=None,
        tracks=[],
        turn_rows=[],
        report_rows=[],
    )
    out = ci.compose_career_intelligence(
        concept_summary={"concepts": [], "history": [], "has_data": False},
        assessment_rows=[],
        planned_topics=[],
        project_defense_aggregate=None,
        prefs=None,
        domain_profile=None,
        candidate_intelligence=snap,
    )
    assert out["career_readiness"]["level"] == "insufficient_evidence"
    assert out["progress"]["available"] is False
    assert out["knowledge_gaps"]["demonstrated_weaknesses"] == []
    assert (
        "Kubernetes" in out["not_yet_assessed"]
        or "Kubernetes" in out["knowledge_gaps"]["claimed_skills_without_interview"]
    )
    assert out["integrations"]["candidate_intelligence"] is True


def test_empty_helper():
    empty = ci.empty_career_intelligence()
    assert empty["career_readiness"]["level"] == "insufficient_evidence"


NOW = datetime(2026, 12, 21, tzinfo=UTC)


def _turn(i, level="advanced", result="excellent", assisted=False, age=0, name="SQL", focus=None):
    return SimpleNamespace(
        id=str(i),
        session_id=f"s{i}",
        question=f"Question {i}?",
        answer="Response",
        question_type="conceptual",
        question_area=name,
        concept_id=None,
        move="opening",
        assisted=assisted,
        assistance_level=0,
        assistance_events=[],
        asked_at=NOW,
        answered_at=NOW - timedelta(days=age),
        evaluation_detail={"question_meta": {"difficulty": level, "assessment": focus}},
        evaluation_coverage=result,
        evaluation_gaps=[],
        evaluation_strengths=[],
    )


def _dashboard(turns, requirements=("SQL",)):
    return model.dashboard(
        turns,
        ci.empty_career_intelligence(),
        {"role": "Analyst", "requirements": requirements},
        NOW,
    )


def test_assessment_thresholds_and_deduplication():
    assert _dashboard([])["coverage"] == 0
    assert _dashboard([], [])["coverage"] is None

    def sql(turns):
        return next(c for c in _dashboard(turns)["competencies"] if c["name"] == "SQL")

    assert sql([])["strength"] is None
    assert sql([_turn(1)] * 5)["state"] == "Insufficient evidence"
    for options in ({"age": 360}, {"assisted": True}, {"assisted": None}):
        assert not sql([_turn(i, **options) for i in range(5)])["sufficient"]
    for level in ("foundational", None):
        assert sql([_turn(i, level) for i in range(5)])["state"] == "Developing"
    strong = [_turn(i) for i in range(4)]
    assert sql(strong)["state"] == "Demonstrated strength"
    assert sql(strong + [_turn(5, result="none")])["confidence"] == "Moderate"
    assert sql(strong + [_turn(5, result="none")])["state"] == "Demonstrated strength"
    assert sql([_turn(i, result="partial") for i in range(4)])["state"] == "Needs improvement"
    assert _dashboard(strong, ["SQL", "sql", "Python"])["coverage"] == 50
    assert _dashboard(strong, ["Python"])["coverage"] == 0
    assert model.key("C#") != model.key("C++")
    assert set(model.suggestions("", "JS, SQL and PostgreSQL")) == {
        "JavaScript",
        "SQL",
        "PostgreSQL",
    }
    assert model.suggestions("", "Docker") == ["Docker"]
    assert model.suggestions("", "SQL query writing") == ["SQL query writing"]
    assert model.suggestions("Backend Engineer", "") == model.TEMPLATES["backend"]
    unknown = _turn(9, level=None)
    unknown.move = unknown.assistance_events = None
    assert sql([unknown])["evidence"][0]["assisted"] is None
    single = [_turn(i) for i in range(5)]
    for t in single:
        t.session_id = "one"
    assert not sql(single)["sufficient"]
    mixed = sql([_turn(1), _turn(2, result="none", assisted=True)])
    assert mixed["strength"] == 71.4


def test_reviewed_requirements_and_comparable_decline():
    draft = model.requirement_draft("Backend", "Required: SQL; Preferred: Docker, AWS")
    assert draft["requirements"] == ["SQL"]
    assert draft["preferred"] == ["Docker", "AWS"]
    assert draft["categories"]["SQL"] == "Technical skill"
    assert draft["categories"]["Docker"] == "Tools and technologies"
    report = model.dashboard([], ci.empty_career_intelligence(), draft, NOW)
    assert report["requirements"] == ["SQL"]
    assert report["covered"] == 0
    docker = next(c for c in report["competencies"] if c["name"] == "Docker")
    assert docker["preferred"] and not docker["required"]
    assert docker["category"] == "Tools and technologies"
    turns = [_turn(1), _turn(2, result="none", focus={"domain": "technical", "previous": "1"})]
    assert "Weaker independent" in _dashboard(turns)["history"][0]["explanation"]
    turns[1].evaluation_detail = {"question_meta": ["malformed"]}
    assert len(model.observations(turns)["technical", "sql"]) == 1


def test_historical_limits_and_documentary_requirements():
    old = _turn(0, age=300000)
    unknown = _turn(1, level=None)
    unknown.asked_at = unknown.answered_at = None
    absent = model.observations([old, unknown])["technical", "sql"]
    assert model.assess(absent[:1], NOW)["strength"] is None
    assert model.assess(absent, NOW)["state"] == "Insufficient evidence"
    recent = [_turn(i, age=180) for i in range(4)]
    assert model.assess(model.observations(recent)["technical", "sql"], NOW)["sufficient"]
    for turn in recent:
        turn.answered_at -= timedelta(days=1)
    assert not model.assess(model.observations(recent)["technical", "sql"], NOW)["sufficient"]
    name = "Bachelor degree"
    report = _dashboard([_turn(i, name=name) for i in range(4)], [name])
    card = next(item for item in report["competencies"] if item["name"] == name)
    assert not card["assessable"] and card["strength"] is None and report["covered"] == 0
    assert next(a for a in report["actions"] if a["name"] == name)["domain"] == "profile"


def test_documentation_and_role_changes_do_not_create_evidence():
    legacy = ci.empty_career_intelligence()
    legacy["project_intelligence"] = {
        "projects": [
            {"name": "Store", "architecture": "SQL", "contribution": "APIs", "outcomes": "Live"}
        ],
        "internships": [{"title": "Placement", "details": {"role": "QA"}}],
    }
    target = {"role": "Backend", "requirements": ["API design", "SQL"]}
    first = model.dashboard([], legacy, target, NOW)
    assert first["coverage"] == 0
    assert legacy["project_intelligence"]["projects"][0]["documentation_status"] == "Complete"
    assert legacy["project_intelligence"]["internships"][0]["documentation_gaps"] == [
        "scope",
        "outcome",
    ]
    assert all(c["strength"] is None for c in first["competencies"])
    assert any(a["name"] == "Placement" for a in first["actions"])
    turns = [_turn(i) for i in range(4)]
    before = model.dashboard(turns, legacy, target, NOW)
    after = model.dashboard(turns, legacy, {"role": "Other", "requirements": ["Java"]}, NOW)
    assert before["coverage"] == 50 and after["coverage"] == 0
    assert before["competencies"][0]["evidence"] == after["competencies"][0]["evidence"]


def test_explicit_domains_reassessment_and_fallback():
    turns = []
    for domain, name in (("professional", "Teamwork"), ("practical", "API design")):
        for i in range(3):
            prior = model.observations(turns)[domain, model.key(name)]
            focus = model.assessment_prompt(domain, name, prior)
            turn = _turn(
                len(turns), result="partial" if i < 2 else "excellent", name=name, focus=focus
            )
            turn.question = focus["question"]
            turns.append(turn)
    assert len({t.question for t in turns}) == 6
    result = _dashboard(turns, ["Teamwork", "API design"])
    assert result["coverage"] == 100
    assert len(result["history"]) == 4
    assert "Stronger" in result["history"][-1]["explanation"]
    assert "No stronger" in result["history"][0]["explanation"]
    code = _turn(12, name="Leadership")
    code.question_type = "coding"
    assert ("professional", "leadership") not in model.observations([code])
    code.evaluation_gaps = ["Could not score this answer."]
    assert not model.observations([code])


@pytest.mark.asyncio
async def test_role_and_turn_reads_are_scoped_to_the_signed_in_candidate():
    from app.api.v1.feedback import CareerTarget, save_target
    from app.services.conversation_store import CONVERSATIONS

    store = AsyncMock()
    request = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(mongo_db={CONVERSATIONS: store}))
    )
    user = SimpleNamespace(id=uuid.uuid4())
    body = CareerTarget(
        role="Engineer", requirements=["JS", "JavaScript", " C# "], description="Private draft"
    )
    await save_target(body, request, user)
    query, change = store.update_one.await_args.args
    assert query == {"user_id": str(user.id)}
    assert change["$set"] == {
        "career_target": {"role": "Engineer", "requirements": ["JavaScript", "C#"]}
    }
    db = AsyncMock()
    db.execute.return_value = Mock()
    db.execute.return_value.all.return_value = [
        (_turn(1), "s1", "completed", "guided"),
        (_turn(2), "s2", "in_progress", "strict"),
    ]
    turns, ids = await ci._user_practice_history(db, user.id)
    statement = db.execute.await_args.args[0]
    assert "interview_sessions.user_id =" in str(statement)
    assert user.id in statement.compile().params.values()
    assert model.observations(turns)["technical", "sql"][0]["support"] == "Guided"
    assert ids == ["s1"]
    assert len(model.observations(turns)["technical", "sql"]) == 1


@pytest.mark.asyncio
async def test_focused_opening_and_assessment_rubric(monkeypatch):
    from app.agents.interviewer import AnswerEvaluation
    from app.interview.concept_graph import ConceptGraph, ConceptNode
    from app.interview.turn_engine import ExplorativeDecision, decide_explorative, start_explorative
    from app.models.interview import InterviewSession
    from app.services import interview_service

    user = SimpleNamespace(id=uuid.uuid4())
    focus = model.assessment_prompt("professional", "Teamwork", [])
    session = InterviewSession(
        id=uuid.uuid4(),
        user_id=user.id,
        track_id=uuid.uuid4(),
        mode="strict",
        duration_minutes=15,
        created_at=datetime.now(UTC),
        question_plan=[{"_assessment": focus}],
    )
    graph = ConceptGraph(nodes=[ConceptNode(id="sql", name="SQL", area="SQL", origin="flat")])
    for attr, value in (("load_graph", graph), ("_revision_due", []), ("track_history", [])):
        monkeypatch.setattr(
            "app.interview.turn_engine._session." + attr, AsyncMock(return_value=value)
        )
    db = Mock(commit=AsyncMock(), refresh=AsyncMock(), execute=AsyncMock(return_value=Mock()))
    db.execute.return_value.scalar_one.return_value = 0
    decision = await start_explorative(db, session, {}, user=user)
    turn = await interview_service._append_turn(db, session, decision)
    assert turn.question_type == "behavioral"
    assert turn.evaluation_detail["question_meta"]["assessment"] == focus
    turn.answer = (
        "I asked both owners for examples and agreed on a handoff, then checked with them."
    )
    db.execute.return_value.scalars.return_value.all.return_value = [turn]
    completion = AsyncMock(
        return_value=ExplorativeDecision(
            evaluation=AnswerEvaluation(
                coverage="good", strengths=["I asked both owners for examples"]
            ),
            decision="next_area",
            next_question="Explain a SQL join.",
            question_area="SQL",
            target_concept="sql",
            move="switch",
        )
    )
    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", completion)
    result = await decide_explorative(db, session, {}, last_answer=turn.answer, mongo_db=None)
    assert completion.await_args.kwargs["user_payload"]["assessment"]["criteria"] == focus["rubric"]
    assert result.evaluation.coverage == "good"


def test_evidence_validation_reliability_and_role_buckets():
    def sql(turns):
        return next(c for c in _dashboard(turns)["competencies"] if c["name"] == "SQL")

    guided = _turn(1)
    guided.session_mode = "guided"
    assert sql([guided])["evidence"][0]["support"] == "Guided"
    assert sql([guided])["sufficient"] is False

    broken = _turn(2)
    broken.answered_at = "not-a-date"
    broken.asked_at = "also-bad"
    assert sql([broken])["evidence"][0]["date"] is None
    assert sql([broken])["strength"] == 100

    twin = _turn(3)
    twin.question = "A different SQL question?"
    twin.answer = "Response"
    first = _turn(4)
    first.session_id = twin.session_id
    first.answer = "Response"
    # Distinct questions in the same session remain separate evidence even with identical answers.
    assert len(sql([first, twin])["evidence"]) == 2
    repeat = _turn(5)
    repeat.session_id = twin.session_id
    repeat.question = "  a different sql question  "
    repeat.answer = "Another response"
    assert len(sql([first, twin, repeat])["evidence"]) == 2

    foundational = sql([_turn(i, "foundational") for i in range(5)])
    assert foundational["state"] == "Developing"
    assert "advanced mastery" in foundational["reason"]
    assert foundational["reliable"] is True

    mixed = sql([_turn(i) for i in range(4)] + [_turn(9, result="none")])
    assert mixed["reliable"] is False
    assert mixed["confidence"] == "Moderate"

    empty = _dashboard([])
    assert empty["alignment"]["unassessed"] == ["SQL"]
    assert empty["alignment"]["gaps"] == []
    assert empty["actions"][0]["effect"].startswith("Completing this practice")

    draft = model.requirement_draft(
        "Analyst",
        "- Own the weekly revenue narrative\n- Brief finance partners",
    )
    assert draft["requirements"] == [
        "Own the weekly revenue narrative",
        "Brief finance partners",
    ]

    started = time.perf_counter()
    for _ in range(20):
        model.dashboard(
            [_turn(i) for i in range(40)],
            ci.empty_career_intelligence(),
            {"role": "Analyst", "requirements": ["SQL"]},
            NOW,
        )
    assert time.perf_counter() - started < 2


def test_prompt_only_exposures_and_normalized_fingerprints():
    exposure = SimpleNamespace(question="  What is an INDEX?  ", answer=None)
    answered = _turn(1, name="SQL")
    answered.question = "what is an index"
    assert not model.observations([exposure, answered])

    # Ensure assessment_prompt skips prompts that match only after fingerprint normalization.
    first_prompt = model.assessment_prompt("technical", "SQL", [])
    normalized_variant = first_prompt["question"].upper().rstrip(".") + "?! "
    next_prompt = model.assessment_prompt(
        "technical", "SQL", [{"question": normalized_variant, "turn_id": "t1", "difficulty": None}]
    )
    assert next_prompt["question"] != first_prompt["question"]


def test_duplicate_short_answers_distinct_questions_kept():
    q1 = _turn(1, result="none")
    q1.session_id = "same-session"
    q1.question = "Explain B-trees?"
    q1.answer = "I don't know"
    q2 = _turn(2, result="none")
    q2.session_id = "same-session"
    q2.question = "Explain MVCC?"
    q2.answer = "  i don't know  "
    q2_dup = _turn(3, result="excellent")
    q2_dup.session_id = "same-session"
    q2_dup.question = "explain mvcc"
    q2_dup.answer = "Now I know"
    rows = model.observations([q1, q2, q2_dup])["technical", "sql"]
    assert [r["turn_id"] for r in rows] == ["1", "2"]


def test_requirement_statuses_match_aliases_and_casing():
    js_turns = [_turn(i, name="JavaScript") for i in range(4)]
    api_turns = [
        _turn(
            10 + i,
            name="API design",
            focus={"domain": "practical", "name": "API design", "difficulty": "advanced"},
        )
        for i in range(4)
    ]
    report = model.dashboard(
        [*js_turns, *api_turns],
        ci.empty_career_intelligence(),
        {"role": "Engineer", "requirements": ["JS", "rest api design", "Python"]},
        NOW,
    )
    assert report["requirements"] == ["JS", "rest api design", "Python"]
    assert report["requirement_statuses"] == [
        {"name": "JS", "state": "Demonstrated strength"},
        {"name": "rest api design", "state": "Demonstrated strength"},
        {"name": "Python", "state": "Not assessed"},
    ]
    assert "JavaScript" in report["alignment"]["demonstrated"]
    assert "API design" in report["alignment"]["demonstrated"]
    assert report["alignment"]["unassessed"] == ["Python"]


def test_chronological_ordering_before_comparisons_and_latest_selection():
    older = _turn(1, result="partial", age=20, name="sql")
    newer = _turn(
        2,
        result="excellent",
        age=5,
        name="SQL",
        focus={"domain": "technical", "name": "SQL", "difficulty": "advanced", "previous": "1"},
    )
    report = _dashboard([newer, older])
    sql_card = next(c for c in report["competencies"] if c["name"] == "SQL")
    assert [row["turn_id"] for row in sql_card["evidence"]] == ["1", "2"]
    assert len(report["history"]) == 1
    assert "Stronger independent" in report["history"][0]["explanation"]
    assert report["history"][0]["previous"] == "1"
    assert report["history"][0]["turn_id"] == "2"

    focus = model.assessment_prompt("technical", "SQL", list(reversed(sql_card["evidence"])))
    assert focus["previous"] == "2"


def test_coverage_case_normalization_and_vault_project_claim_action():
    turn = _turn(1, result="EXCELLENT")
    rows = model.observations([turn])["technical", "sql"]
    assert len(rows) == 1
    assert rows[0]["result"] == "excellent"

    legacy = ci.empty_career_intelligence()
    legacy["recommendations"] = [
        {
            "topic": "Clarify: Billing Service",
            "why": "Missing architecture details.",
            "practice": "Add architecture and outcomes.",
            "evidence": "candidate_intelligence.projects.needs_clarification",
            "expected_outcome": "Ready for defense.",
            "evidence_basis": {"kind": "vault_project_claim", "project": "Billing Service"},
        },
        {
            "topic": "Latency claim",
            "why": "Resume claim needs preparation.",
            "practice": "Explain measurement.",
            "evidence": "Cut latency by 40%",
            "expected_outcome": "Clear explanation.",
            "evidence_basis": {"kind": "vault_claim", "source": "readiness_claim_seeds"},
        },
    ]
    report = model.dashboard([], legacy, {"role": "Backend", "requirements": []}, NOW)
    by_name = {a["name"]: a for a in report["actions"]}
    assert by_name["Clarify: Billing Service"]["domain"] == "project"
    assert by_name["Latency claim"]["domain"] == "profile"
