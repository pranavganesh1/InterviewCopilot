import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../../lib/api";

interface SessionRow {
  session_id: string;
  track_subject: string;
  mode: string;
  verdict: string | null;
  score: number | null;
  bar_coverage: number | null;
  avg_confidence: number | null;
}

export function SessionsTable() {
  const data = useQuery({
    queryKey: ["admin-sessions"],
    queryFn: () => api<{ items: SessionRow[] }>("/admin/insights/sessions?limit=8"),
    retry: false,
  });
  const items = data.data?.items ?? [];
  return (
    <section className="rounded-lg border border-stone-200 bg-surface p-5" data-testid="recent-sessions">
      <h2 className="text-sm font-semibold text-stone-500">Recent sessions</h2>
      {items.length === 0 ? (
        <p className="mt-2 text-sm text-stone-400">No explorative sessions yet.</p>
      ) : (
        <table className="mt-3 w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-stone-400">
              <th className="py-1">Track</th>
              <th>Mode</th>
              <th>Verdict</th>
              <th>Score</th>
              <th>Bar</th>
              <th>Confidence</th>
            </tr>
          </thead>
          <tbody>
            {items.map((row) => (
              <tr key={row.session_id} className="border-t border-stone-100">
                <td className="py-1.5">
                  <Link
                    to={`/admin/sessions/${row.session_id}`}
                    className="font-medium text-stone-800 hover:underline"
                  >
                    {row.track_subject}
                  </Link>
                </td>
                <td>{row.mode}</td>
                <td>
                  <span className="rounded-md bg-stone-100 px-1.5 py-0.5 text-xs font-semibold text-stone-700">
                    {row.verdict ?? "—"}
                  </span>
                </td>
                <td className="tabular-nums">{row.score == null ? "—" : row.score.toFixed(2)}</td>
                <td className="tabular-nums">
                  {row.bar_coverage == null ? "—" : `${Math.round(row.bar_coverage * 100)}%`}
                </td>
                <td className="tabular-nums">
                  {row.avg_confidence == null ? "—" : `${Math.round(row.avg_confidence * 100)}%`}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
