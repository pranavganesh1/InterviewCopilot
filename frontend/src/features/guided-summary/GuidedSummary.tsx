import { useQuery } from "@tanstack/react-query";
import { fetchGuidedSummary, type GuidedConcept } from "./api";

const BAR = {
  low: "bg-amber-500",
  medium: "bg-slate-500",
  high: "bg-emerald-500",
} as const;

function ConceptRow({ concept }: { concept: GuidedConcept }) {
  return (
    <li className="rounded-md border border-stone-200 bg-surface p-3" data-testid="concept-confidence-row">
      <div className="flex items-baseline justify-between gap-3">
        <p className="text-sm font-semibold text-stone-900">{concept.name}</p>
        <p className="text-xs tabular-nums text-stone-500">{concept.confidence_pct}%</p>
      </div>
      <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-stone-100" aria-hidden>
        <div
          className={`h-full rounded-full ${BAR[concept.confidence_band]}`}
          style={{ width: `${concept.confidence_pct}%` }}
        />
      </div>
      {concept.strengths.length > 0 && (
        <ul className="mt-2 list-disc pl-4 text-xs text-stone-700">
          {concept.strengths.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      )}
      {concept.gaps.length > 0 && (
        <ul className="mt-1 list-disc pl-4 text-xs text-stone-500">
          {concept.gaps.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      )}
    </li>
  );
}

export function GuidedSummaryPanel({ sessionId }: { sessionId: string }) {
  const summary = useQuery({
    queryKey: ["guided-summary", sessionId],
    queryFn: () => fetchGuidedSummary(sessionId),
    retry: false,
  });
  const concepts = summary.data?.concepts ?? [];
  if (concepts.length === 0) return null;
  return (
    <section className="rounded-lg border border-stone-200 bg-stone-50/70 p-4" data-testid="concept-confidence">
      <h2 className="text-sm font-semibold text-stone-900">Concept confidence</h2>
      <p className="mt-1 text-xs text-stone-600">
        Based on how clearly and specifically you explained each concept in this session.
      </p>
      <ul className="mt-3 space-y-2">
        {concepts.map((concept) => (
          <ConceptRow key={concept.name} concept={concept} />
        ))}
      </ul>
    </section>
  );
}
