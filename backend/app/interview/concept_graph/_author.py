"""One structured call that authors a concept graph after the brief."""

from types import SimpleNamespace

from app.core.logging import get_logger
from app.gateway.structured import structured_completion
from app.interview.concept_graph.contracts import ConceptGraph
from app.interview.concept_graph.core import flat_graph_from_brief
from app.llm.prompts import render_prompt
from app.llm_access import LlmNotConfigured
from app.resilience import Phase, run_phase
from app.resilience.incidents import record

log = get_logger(__name__)


def _as_dict(value) -> dict:
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        return value.model_dump()
    return {}


def _field(track, name: str, default=""):
    if isinstance(track, dict):
        return track.get(name, default)
    return getattr(track, name, default)


def graph_payload(brief, track, candidate_snapshot, *, web_notes: str = "") -> dict:
    content = _as_dict(brief)
    jd = str(_field(track, "jd_text", "") or "")
    payload = {
        "question_areas": content.get("question_areas") or [],
        "company": _field(track, "company", "") or "",
        "jd_excerpt": jd[:1500],
        "seniority": _field(track, "seniority", None) or "unspecified",
        "track_type": _field(track, "track_type", "topic"),
        "subject": _field(track, "subject", ""),
        "difficulty": content.get("difficulty") or "foundational",
        "candidate_snapshot": candidate_snapshot or {},
    }
    if web_notes:
        payload["web_notes"] = web_notes
    return payload


async def author_concept_graph(
    brief, track, candidate_snapshot, *, web_notes: str = ""
) -> ConceptGraph:
    content = _as_dict(brief)
    payload = graph_payload(brief, track, candidate_snapshot, web_notes=web_notes)
    rendered = render_prompt("track_creator", "structured-json", section="graph")
    meta = {"agent": "track_creator", "track_id": str(_field(track, "id", "") or "")}

    async def _attempt(ctx):
        return await structured_completion(
            system=rendered.system,
            user_payload=payload,
            schema=ConceptGraph,
            meta=meta,
            user_id=_field(track, "user_id", None),
            max_tokens=1800,
            timeout_s=45.0,
            max_attempts=1,
            repair_attempts=1,
            ctx=ctx,
        )

    try:
        result = await run_phase(
            Phase.CONCEPT_GRAPH_AUTHORING,
            _attempt,
            entity={"module": "concept_graph", "track_id": meta["track_id"]},
        )
        graph = result.value
        if not isinstance(graph, ConceptGraph):
            graph = ConceptGraph.model_validate(graph)
        return graph
    except LlmNotConfigured:
        raise
    except Exception as exc:  # noqa: BLE001 — a flat graph keeps the brief usable
        log.warning("concept_graph_authoring_failed", module="concept_graph", error=str(exc))
        try:
            await record(
                Phase.CONCEPT_GRAPH_AUTHORING.value,
                "concept_graph",
                "authoring_exhausted",
                entity={"track_id": meta["track_id"]},
                error=exc,
                exhausted=True,
            )
        except Exception:  # noqa: BLE001 — the fallback graph still returns
            log.warning("concept_graph_incident_failed", module="concept_graph")
        return flat_graph_from_brief(content)


def track_view(**fields) -> SimpleNamespace:
    return SimpleNamespace(**fields)
