import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { api } from "../../lib/api";

type Due = { concept: string; track_id: string; due_at: string };

export function RevisionDueCard() {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const due = useQuery({
    queryKey: ["revision-due"],
    queryFn: () => api<Due[]>("/me/revision-due"),
    retry: false,
  });
  const start = useMutation({
    mutationFn: (trackId: string) =>
      api<{ session: { id: string } }>(`/tracks/${trackId}/sessions`, {
        method: "POST",
        body: JSON.stringify({ mode: "strict", duration_minutes: 30 }),
      }),
    onSuccess: (data, trackId) => {
      void qc.invalidateQueries({ queryKey: ["me-open-sessions"] });
      navigate(`/tracks/${trackId}/interview/${data.session.id}`);
    },
  });
  const rows = (due.data ?? []).slice(0, 5);
  if (due.isError || rows.length === 0) return null;
  return (
    <section className="rounded-lg border border-line bg-surface p-4 shadow-card" data-testid="revision-due">
      <h2 className="text-sm font-semibold text-ink">Due for revision</h2>
      <ul className="mt-3 space-y-2">
        {rows.map((item) => (
          <li key={`${item.track_id}-${item.concept}`} className="flex items-center justify-between gap-3">
            <span className="text-sm text-ink">{item.concept}</span>
            <button
              type="button"
              className="rounded-md bg-accent px-3 py-1.5 text-sm font-semibold text-white"
              onClick={() => start.mutate(item.track_id)}
            >
              Practise
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
