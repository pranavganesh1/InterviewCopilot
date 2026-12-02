import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";

interface MasteryRow {
  concept_key: string;
  depth_estimate: number;
  confidence: number;
  sessions: number;
}

export function MasteryPanel({ userId }: { userId: string }) {
  const data = useQuery({
    queryKey: ["admin-mastery", userId],
    queryFn: () => api<MasteryRow[]>(`/admin/insights/users/${userId}/mastery`),
    retry: false,
  });
  const rows = data.data ?? [];
  return (
    <section className="rounded-lg border border-stone-200 bg-surface p-5" data-testid="mastery-panel">
      <h2 className="text-sm font-semibold text-stone-500">Concept mastery</h2>
      {rows.length === 0 ? (
        <p className="mt-2 text-sm text-stone-400">No mastery recorded.</p>
      ) : (
        <ul className="mt-2 space-y-1 text-sm text-stone-700">
          {rows.map((row) => (
            <li key={row.concept_key}>
              {row.concept_key} · depth {row.depth_estimate.toFixed(1)} ·{" "}
              {Math.round(row.confidence * 100)}% · {row.sessions} sessions
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
