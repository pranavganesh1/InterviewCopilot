"""Candidate-local assessment policy. Only completed, scored turns enter this model."""

import re
from collections import defaultdict
from datetime import UTC, datetime

LEVELS = ("foundational", "intermediate", "advanced")
POINTS = {"none": 0, "partial": 50, "good": 75, "excellent": 100}
ALIASES = {
    "js": "JavaScript",
    "ts": "TypeScript",
    "postgres": "PostgreSQL",
    "structured query language": "SQL",
    "team work": "Teamwork",
    "rest api design": "API design",
    "team collaboration": "Teamwork",
    "k8s": "Kubernetes",
    "golang": "Go",
    "nodejs": "Node.js",
    "node.js": "Node.js",
}
TEMPLATES = {
    "backend": ["SQL", "API design", "Debugging", "System design", "Teamwork"],
    "frontend": ["JavaScript", "Accessibility", "Debugging", "Communication"],
    "data analyst": ["SQL query writing", "Statistics", "Data visualization", "Communication"],
    "software engineer": ["Programming", "Debugging", "System design", "Teamwork"],
}
# Each task names observable criteria and distinct contexts for the same skill.
PRACTICAL = {
    "Programming": (
        "Write pseudocode, explain complexity and test an edge case",
        [
            "find the first unique event in a log",
            "merge sorted streams",
            "detect cycles in dependencies",
        ],
    ),
    "SQL query writing": (
        "Write SQL and explain nulls and duplicate rows",
        [
            "list users(id) without orders(user_id)",
            "rank sales(rep,amount) by total per rep",
            "find duplicate events(id,time) per day",
        ],
    ),
    "API design": (
        "Specify a request, response and safe retry behavior",
        ["create a payment", "schedule a delivery", "cancel a reservation"],
    ),
    "System design": (
        "Describe data flow, capacity limits and failure recovery",
        ["queue email notifications", "serve popular images", "synchronize offline edits"],
    ),
    "Debugging": (
        "Isolate a cause, propose a diagnostic and verify the fix",
        [
            "latency doubles after a release",
            "messages arrive twice",
            "memory grows under steady load",
        ],
    ),
    "Cloud deployment": (
        "Plan a rollout, access controls, monitoring and rollback",
        ["move a worker to the cloud", "rotate database secrets", "upgrade a public service"],
    ),
    "Project architecture": (
        "Use a real project to trace a boundary, justify it and show a limitation",
        ["a user request", "a storage operation", "a failure path"],
    ),
    "Technical decision-making": (
        "Compare alternatives from your project and defend your choice with evidence",
        ["storage", "testing strategy", "an integration"],
    ),
    "Individual contribution": (
        "Distinguish your work from the team's and identify a verifiable outcome",
        ["a feature you built", "a defect you fixed", "a review you led"],
    ),
    "Internship responsibilities": (
        "Describe your assigned scope, personal action and measured outcome",
        ["an internship deliverable", "a blocker during an internship", "a handoff to your mentor"],
    ),
}
PROFESSIONAL = {
    "Communication": (
        "Adapt the message to the audience and check understanding",
        ["explain a delay to a client", "brief a new teammate", "explain a risk to management"],
    ),
    "Teamwork": (
        "Seek input, agree on roles and check the shared result",
        ["two teammates disagree", "a handoff is incomplete", "work is duplicated"],
    ),
    "Career and self-development": (
        "Identify a development need, practice deliberately and evaluate progress",
        ["feedback reveals a skill gap", "your role changes", "a learning plan stalls"],
    ),
    "Leadership": (
        "Set direction, delegate and take responsibility for results",
        ["a milestone slips", "a new team lacks direction", "a teammate needs support"],
    ),
    "Professionalism": (
        "Protect trust, disclose risks and follow through",
        ["you sent incorrect figures", "private information was shared", "a commitment is at risk"],
    ),
    "Critical thinking": (
        "Test assumptions, compare evidence and justify a conclusion",
        ["metrics conflict", "a survey has selection bias", "a forecast seems optimistic"],
    ),
    "Adaptability": (
        "Explain the change, revise your plan and check results",
        ["priorities shift", "a tool becomes unavailable", "feedback invalidates your plan"],
    ),
    "Workplace problem-solving": (
        "Identify the cause, coordinate a response and verify impact",
        ["approvals stall", "customers report delays", "two teams need the same resource"],
    ),
}
TASKS = {"practical": PRACTICAL, "professional": PROFESSIONAL}


def key(name):
    # Keep punctuation significant (C, C++, C#, .NET) and preserve non-Latin scripts.
    clean = " ".join(name.casefold().split())
    return ALIASES.get(clean, clean).casefold()


def suggestions(role, description):
    known = [
        *PRACTICAL,
        *PROFESSIONAL,
        *sum(TEMPLATES.values(), []),
        "Python",
        "Java",
        "C++",
        "C#",
        "TypeScript",
        "React",
        "PostgreSQL",
        "Docker",
        "Kubernetes",
        "AWS",
        "Excel",
        "Machine learning",
        "Git",
        "Linux",
    ]
    if not description.strip():
        return next((items for term, items in TEMPLATES.items() if term in role.casefold()), [])
    terms = {**dict.fromkeys(known), **ALIASES}
    found = {}
    for term in sorted(terms, key=len, reverse=True):
        pattern = r"(?<![\w+#])" + re.escape(term) + r"(?![\w+#])"
        description, matches = re.subn(pattern, " ", description, flags=re.I)
        if matches:
            found[key(term)] = terms[term] or term
    return list(found.values())


def requirement_draft(role, description):
    mandatory, preferred = {}, {}
    section_preferred = False
    for line in re.split(r"[\n;]+|(?<=[.!?])\s+", description):
        for clause in re.split(r",|\s+(?:but|whereas)\s+", line, flags=re.I):
            optional = re.search(r"\b(preferred|optional|bonus|nice[- ]to[- ]have)\b", clause, re.I)
            required = re.search(r"\b(required|mandatory|must[- ]have|essential)\b", clause, re.I)
            if ":" in clause or clause.strip().endswith(("requirements", "qualifications")):
                section_preferred = bool(optional) if optional or required else section_preferred
            bucket = preferred if optional or (section_preferred and not required) else mandatory
            if not clause.strip() or re.search(
                r"\b(not required|no experience (?:needed|required))\b", clause, re.I
            ):
                continue
            for name in suggestions("", clause):
                bucket[key(name)] = name
            # Preserve explicit qualifications and experience in the candidate's own words.
            if re.search(
                r"\b(degree|bachelor|master|diploma|years? of|domain knowledge)\b", clause, re.I
            ):
                name = clause.split(":", 1)[-1].strip(" .-")
                if 0 < len(name) <= 120:
                    bucket[key(name)] = name
    if not description.strip():
        mandatory = {key(name): name for name in suggestions(role, "")}
    elif not mandatory and not preferred:
        # Keep the candidate's own lines for review. Do not invent extra skills.
        for line in description.splitlines():
            text = " ".join(line.strip(" -•*\t").split())
            if 3 <= len(text) <= 120 and not text.endswith(":"):
                mandatory.setdefault(key(text), text)
            if len(mandatory) >= 20:
                break
    requirements = list(mandatory.values())
    extras = [name for slug, name in preferred.items() if slug not in mandatory]
    return {
        "requirements": requirements,
        "preferred": extras,
        "categories": {name: requirement_category(name) for name in [*requirements, *extras]},
    }


def requirement_category(name):
    slug = key(name)
    if re.search(r"\b(degree|bachelor|master|diploma)\b", slug):
        return "Education"
    if "domain knowledge" in slug:
        return "Domain knowledge"
    if slug in {key(n) for n in PROFESSIONAL}:
        return "Professional competency"
    if slug in {key(n) for n in PRACTICAL} or "experience" in slug or "years" in slug:
        return "Practical experience"
    if slug in {"docker", "kubernetes", "aws", "git", "linux", "excel", "postgresql", "react"}:
        return "Tools and technologies"
    return "Technical skill"


def _stamp(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _question_fingerprint(question):
    if not isinstance(question, str):
        return ""
    return " ".join(question.casefold().split()).rstrip("?.! ")


def _sort_rows(rows):
    # Keep dated rows strictly oldest -> newest; undated rows retain order after them.
    return sorted(
        rows,
        key=lambda row: (
            (stamp := _stamp(row.get("date"))) is None,
            stamp or datetime.max.replace(tzinfo=UTC),
        ),
    )


def observations(turns):
    groups = defaultdict(list)
    seen = set()
    for t in turns:
        fingerprint = _question_fingerprint(getattr(t, "question", None))
        if fingerprint and ("question", fingerprint) in seen:
            continue
        answer = getattr(t, "answer", None)
        raw_coverage = getattr(t, "evaluation_coverage", None)
        coverage = raw_coverage.strip().lower() if isinstance(raw_coverage, str) else None
        if not isinstance(answer, str) or not answer.strip() or coverage not in POINTS:
            if fingerprint:
                seen.add(("question", fingerprint))
            continue
        # Record prompt exposure before any further filtering, matching weakness.py.
        if fingerprint:
            seen.add(("question", fingerprint))
        detail = t.evaluation_detail or {}
        if not isinstance(detail, dict):
            continue
        meta = detail.get("question_meta") or {}
        llm = detail.get("llm") or {}
        if not isinstance(meta, dict) or not isinstance(llm, dict):
            continue
        gaps = t.evaluation_gaps if isinstance(t.evaluation_gaps, list) else []
        unscored = llm.get("ladder_level") == "deterministic_fallback"
        if unscored or "Could not score this answer." in gaps:
            continue
        focus = meta.get("assessment") or {}
        if not isinstance(focus, dict) or focus.get("domain") not in (None, "technical", *TASKS):
            continue
        domain = focus.get("domain")
        if not domain and (t.concept_id or "").startswith("focus_"):
            continue
        if not domain:
            if t.question_type == "behavioral" or meta.get("origin") == "resume_probe":
                continue
            domain = "practical" if t.question_type in ("coding", "code_read") else "technical"
        name = focus.get("name") or meta.get("competency") or t.question_area
        if not isinstance(name, str) or not name.strip() or not isinstance(t.question, str):
            continue
        name = name.strip()
        if not t.question.strip() or not t.id or not t.session_id:
            continue
        if not fingerprint or ("turn", t.id) in seen:
            continue
        seen.add(("turn", t.id))
        level = focus.get("difficulty") or meta.get("difficulty") or detail.get("difficulty")
        guided = getattr(t, "session_mode", None) == "guided" or t.move == "coach"
        assisted = (
            True
            if t.assistance_level or t.assistance_events or guided or t.assisted
            else t.assisted
            if t.move or t.assistance_events is not None or meta.get("assessment")
            else None
        )
        stamp = _stamp(getattr(t, "answered_at", None)) or _stamp(getattr(t, "asked_at", None))
        groups[domain, key(name)].append(
            dict(
                name=name,
                session_id=str(t.session_id),
                turn_id=str(t.id),
                question=t.question,
                result=coverage,
                assisted=assisted,
                support="Guided"
                if guided
                else "Assisted"
                if assisted
                else "Independent"
                if assisted is False
                else "Help unknown",
                difficulty=level if level in LEVELS else None,
                date=stamp.isoformat() if stamp else None,
                source=(
                    "Project or internship explanation"
                    if domain == "practical"
                    and key(name)
                    in {
                        "individual contribution",
                        "internship responsibilities",
                        "project architecture",
                        "technical decision-making",
                    }
                    else "Assessed practical response"
                    if domain == "practical"
                    else "Behavioral interview response"
                    if domain == "professional"
                    else "Technical interview response"
                ),
                gaps=gaps,
                strengths=(
                    t.evaluation_strengths if isinstance(t.evaluation_strengths, list) else []
                ),
                previous=focus.get("previous"),
                rubric=focus.get("rubric"),
            )
        )
    return defaultdict(list, {k: _sort_rows(items) for k, items in groups.items()})


def _assess(rows, now, *, compare=False):
    mass = score = 0.0
    sessions = set()
    independent = successes = failures = challenging = 0
    before = None
    for index, row in enumerate(rows):
        if compare and index == len(rows) - 1:
            before = _classification(
                index, mass, score, sessions, independent, successes, failures, challenging
            )
        stamp = _stamp(row.get("date"))
        age = max(0, (now - stamp).days) if stamp else None
        weight = 2 ** (-age / 180) if age is not None else 0.25
        weight *= {True: 0.4, False: 1, None: 0.6}[row["assisted"]]
        if not row["difficulty"]:
            weight *= 0.8
        points = POINTS[row["result"]]
        mass += weight
        score += weight * points
        if age is not None and age <= 180 and row["assisted"] is False:
            sessions.add(row["session_id"])
            independent += 1
            successes += points >= 75
            failures += points <= 50
            challenging += points >= 75 and row["difficulty"] in LEVELS[1:]
    return before, _classification(
        len(rows), mass, score, sessions, independent, successes, failures, challenging
    )


def assess(rows, now):
    return _assess(rows, now)[1]


def _classification(count, mass, score, sessions, independent, successes, failures, challenging):
    sufficient = independent >= 3 and len(sessions) >= 2 and mass >= 1.8
    mixed = bool(successes and failures)
    confidence = (
        "Low"
        if not sufficient
        else "High"
        if mass >= 4 and not mixed and challenging + failures >= 3
        else "Moderate"
    )
    mean = score / mass if mass else None
    if not count:
        state, step = "Not assessed", "Answer a first question independently."
    elif not sufficient:
        state, step = (
            "Insufficient evidence",
            "Collect three recent independent answers across at least two interviews.",
        )
    elif mean < 55 and failures >= 2:
        state, step = (
            "Needs improvement",
            "Review the missed criteria and retry at comparable difficulty.",
        )
    elif mean >= 75 and challenging >= 2 and successes >= 3:
        state, step = "Demonstrated strength", "Confirm transfer in a new advanced scenario."
    else:
        state, step = (
            "Developing",
            "Show three good or better answers, including two intermediate or advanced.",
        )
    reason = (
        (
            f"{independent} independent answers in {len(sessions)} sessions within 180 days. "
            f"{challenging} good or better at intermediate or advanced level. "
            f"{failures} partial or missed. Weight {mass:.2f} (minimum 1.8). "
            + (
                "The average is below 55 with repeated gaps."
                if state == "Needs improvement"
                else "Three or more successes and an average of at least 75."
                if state == "Demonstrated strength"
                else "More consistent independent evidence is needed."
                if not sufficient
                else "The evidence falls between the strength and improvement thresholds."
            )
        )
        if count
        else "No distinct scored answer recorded."
    )
    if mixed:
        reason += " Results conflict, limiting confidence."
    if count and sufficient and challenging < 2 and state != "Demonstrated strength":
        reason += " Repeated foundational answers do not establish advanced mastery."
    return dict(
        state=state,
        strength=round(mean, 1) if mean is not None else None,
        confidence=confidence if count else None,
        sufficient=sufficient,
        reliable=bool(sufficient and not mixed),
        reason=reason,
        next=step,
    )


def assessment_prompt(domain, name, rows):
    rows = _sort_rows(rows)
    previous = rows[-1] if rows else None
    level = next((r["difficulty"] for r in reversed(rows) if r["difficulty"]), "intermediate")
    if (
        level == "foundational"
        and sum(
            r["difficulty"] == level and r["assisted"] is False and POINTS[r["result"]] >= 75
            for r in rows
        )
        >= 2
    ):
        level = "intermediate"
    rubric, contexts = TASKS.get(domain, {}).get(
        name,
        (
            f"Explain {name} with a concrete example and justify the reasoning",
            [
                "show the mechanism step by step",
                "contrast two approaches",
                "diagnose a common misconception",
            ],
        ),
    )
    depth = {
        "foundational": "Explain the basic steps",
        "intermediate": "Justify one trade-off",
        "advanced": "Resolve conflicting constraints and defend a fallback",
    }[level]
    if domain == "professional":
        contexts = [
            f"at work, {c}. Describe your response and how you would check the outcome"
            for c in contexts
        ]
    prior = {_question_fingerprint(r["question"]) for r in rows}
    for variation in (
        "",
        "State what changes under a tight deadline.",
        "Explain how you would verify a disputed result.",
        "Account for a missing dependency.",
    ):
        for context in contexts:
            question = f"{rubric}: {context.rstrip('.?')}. {depth}. {variation}".strip()
            if _question_fingerprint(question) not in prior:
                return dict(
                    name=name,
                    domain=domain,
                    difficulty=level,
                    question=question,
                    previous=previous["turn_id"] if previous else None,
                    rubric=rubric,
                )
    raise ValueError("No unused comparable prompts remain for this competency.")


def _comparisons(name, rows):
    rows = _sort_rows(rows)
    by_id = {}
    for i, row in enumerate(rows):
        if i:
            by_id[rows[i - 1]["turn_id"]] = rows[i - 1]
        if not row["previous"]:
            continue
        previous = by_id.get(row["previous"])
        if not previous or not row["date"]:
            continue
        at = _stamp(row["date"])
        if not at:
            continue
        before, after = _assess(rows[: i + 1], at, compare=True)
        comparable = (
            row["difficulty"]
            and row["difficulty"] == previous["difficulty"]
            and row["assisted"] is False
            and previous["assisted"] is False
        )
        improved = (
            comparable
            and POINTS[row["result"]] > POINTS[previous["result"]]
            and before["strength"] is not None
            and after["strength"] > before["strength"]
        )
        declined = (
            comparable
            and POINTS[row["result"]] < POINTS[previous["result"]]
            and before["strength"] is not None
            and after["strength"] < before["strength"]
        )
        explanation = (
            "Stronger independent answer at the same level."
            if improved
            else "Weaker independent answer at the same level."
            if declined
            else "No stronger comparable result yet."
            if comparable
            else "Difficulty or assistance differs or is unknown."
        )
        yield (
            dict(
                name=name,
                date=row["date"],
                previous=previous["turn_id"],
                turn_id=row["turn_id"],
                before=before["state"],
                after=after["state"],
                explanation=(
                    f"{previous['result']} → {row['result']}. {explanation} {after['next']}"
                ),
            )
        )


def _project_actions(projects, legacy, actions):
    for p in [*projects.get("projects", []), *projects.get("internships", [])]:
        details = p.get("details") or p
        gaps = [
            field
            for field, fields in {
                "scope": ["description", "scope", "architecture", "purpose"],
                "role": ["role", "contribution", "responsibilities"],
                "outcome": ["outcomes", "outcome", "impact"],
            }.items()
            if not any(details.get(f) for f in fields)
        ]
        p["documentation_gaps"] = gaps
        p["documentation_status"] = (
            "Complete" if not gaps else "Partial" if len(gaps) < 3 else "Missing"
        )
        if p["documentation_gaps"]:
            title = p.get("name") or p.get("title") or "Experience"
            actions.append(
                dict(
                    name=title,
                    objective=f"Clarify the documented evidence for {title}",
                    reason="Documentation needs clarification.",
                    evidence="Missing " + ", ".join(gaps),
                    completion="Record the missing details in your profile.",
                    step="Describe " + ", ".join(p["documentation_gaps"]),
                    effect="Updating documentation does not prove practical competency.",
                    domain="project",
                    priority=1,
                )
            )
    for rec in legacy.get("recommendations", []):
        basis = rec.get("evidence_basis")
        kind = basis.get("kind", "") if isinstance(basis, dict) else ""
        if (
            isinstance(basis, dict)
            and (
                kind.startswith("project_defense") or kind in ("vault_claim", "vault_project_claim")
            )
            and not any(a["name"] == rec["topic"] for a in actions)
        ):
            actions.append(
                dict(
                    name=rec["topic"],
                    objective=f"Review the claim for {rec['topic']}",
                    reason=rec["why"],
                    step=rec["practice"],
                    evidence=rec.get("evidence"),
                    completion=rec.get("expected_outcome"),
                    effect="A reviewed claim is not a demonstrated competency.",
                    domain="profile" if kind == "vault_claim" else "project",
                    priority=1,
                )
            )


def dashboard(turns, legacy, target, now=None):
    now = now or datetime.now(UTC)
    groups = observations(turns)
    names = {k: rows[-1]["name"] for k, rows in groups.items()}
    for domain, tasks in TASKS.items():
        for name in tasks:
            names[domain, key(name)] = name
    role = target.get("role") or legacy["career_readiness"].get("target_role") or ""
    required = {}
    preferred = {}
    domain_by_skill = {key(name): domain for domain, tasks in TASKS.items() for name in tasks}
    for bucket, items in (
        (required, target.get("requirements", suggestions(role, ""))),
        (preferred, target.get("preferred", [])),
    ):
        for name in items:
            slug = key(name)
            identity = (domain_by_skill.get(slug, "technical"), slug)
            if identity not in required and identity not in bucket:
                bucket[identity] = name
                names.setdefault(identity, name)
    known = {k[1] for k in names}
    for n in legacy["not_yet_assessed"]:
        if key(n) not in known:
            names["technical", key(n)] = n
    projects = legacy.get("project_intelligence") or {}
    profile = legacy.get("candidate_overview") or {}
    skills = {key(str(x)) for x in (profile.get("user_profile") or {}).get("skills", [])}
    skills.update(
        key(x.get("title") or "") for x in profile.get("skills", []) if isinstance(x, dict)
    )
    cards, history, actions = [], [], []
    card_by_key = {}
    covered = 0
    planned_domains = {k[0] for k in required} | {k[0] for k, items in groups.items() if items}
    for k, name in names.items():
        domain, slug = k
        rows = groups.get(k, [])
        category = requirement_category(name) if k in required or k in preferred else None
        documentary = category == "Education" or bool(
            category == "Practical experience" and re.search(r"\b(years?|months?)\b", slug)
        )
        current = assess([] if documentary else rows, now)
        if documentary:
            current["reason"] = "This qualification requires documentary verification."
            current["next"] = "Review the supporting education or experience in your profile."
        if k in required:
            covered += current["sufficient"]
        card = dict(
            **current,
            name=name,
            domain=domain,
            required=k in required,
            preferred=k in preferred,
            category=category,
            assessable=not documentary,
            verification="Not independently verified",
            evidence=rows,
            criteria=TASKS.get(domain, {}).get(name, (None,))[0],
        )
        cards.append(card)
        card_by_key[k] = card
        if not documentary:
            history.extend(_comparisons(name, rows))
        # Suggest one entry point for a domain with no role-specific target or results.
        starter = domain not in planned_domains and (domain, name) in (
            ("professional", "Communication"),
            ("practical", "Programming"),
        )
        if current["state"] != "Demonstrated strength" and (k in required or rows or starter):
            gap = next((str(r["gaps"][0]) for r in reversed(rows) if r["gaps"]), None)
            reason = current["state"] + (
                f" · {role or 'Role'} requirement" if k in required else ""
            )
            if gap:
                reason += f". Last recorded gap — {gap}"
            if k in required and slug not in skills and not documentary:
                reason += ". No matching profile skill label. Validate your profile if applicable."
            step = (
                current["next"] if rows else TASKS.get(domain, {}).get(name, (current["next"],))[0]
            )
            actions.append(
                dict(
                    name=name,
                    objective=f"Build reliable evidence for {name}",
                    domain="profile" if documentary else domain,
                    reason=reason,
                    step=step,
                    evidence=rows[-1]["turn_id"] if rows else role if k in required else None,
                    completion=TASKS.get(domain, {}).get(name, (current["next"],))[0],
                    effect="Completing this practice does not change competency strength.",
                    priority=0
                    if k in required and current["state"] == "Needs improvement"
                    else 1
                    if k in required
                    else 2
                    if rows
                    else 3,
                )
            )
    _project_actions(projects, legacy, actions)
    counts = {
        state: sum(c["state"] == state for c in cards)
        for state in (
            "Demonstrated strength",
            "Developing",
            "Needs improvement",
            "Insufficient evidence",
            "Not assessed",
        )
    }
    role_cards = [card for card in cards if card["required"]]
    alignment = {
        "demonstrated": [c["name"] for c in role_cards if c["state"] == "Demonstrated strength"],
        "developing": [c["name"] for c in role_cards if c["state"] == "Developing"],
        "gaps": [c["name"] for c in role_cards if c["state"] == "Needs improvement"],
        "unassessed": [c["name"] for c in role_cards if c["state"] == "Not assessed"],
        "insufficient": [c["name"] for c in role_cards if c["state"] == "Insufficient evidence"],
    }
    requirement_statuses = [
        {"name": name, "state": card_by_key[identity]["state"]}
        for identity, name in required.items()
    ]
    return dict(
        role=role,
        requirements=list(required.values()),
        requirement_statuses=requirement_statuses,
        preferred=list(preferred.values()),
        goal_skills=(profile.get("career_goals") or {}).get("technical_areas", []),
        alignment=alignment,
        covered=covered,
        counts=counts,
        coverage=round(100 * covered / len(required)) if required else None,
        competencies=cards,
        history=sorted(
            history,
            key=lambda h: _stamp(h["date"]) or datetime.min.replace(tzinfo=UTC),
            reverse=True,
        ),
        actions=sorted(
            {(a["domain"], key(a["name"]), a["step"]): a for a in actions}.values(),
            key=lambda a: a["priority"],
        ),
        lifecycle=(
            "Initial assessment, gap identification, targeted preparation, "
            "reassessment, evidence comparison, updated roadmap."
        ),
    )
