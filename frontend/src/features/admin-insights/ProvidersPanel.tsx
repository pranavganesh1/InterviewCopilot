import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";

export interface ProviderStat {
  alias: string;
  calls: number;
  error_rate: number;
  p50_ms: number;
  p95_ms: number;
  cost_usd: number;
  fallback_share: number;
}

export function ProvidersPanel() {
  const data = useQuery({
    queryKey: ["admin-providers"],
    queryFn: () => api<ProviderStat[]>("/admin/insights/providers"),
  });

  return (
    <section className="rounded-lg border border-stone-200 bg-surface p-5">
      <h2 className="text-sm font-semibold text-stone-500">Providers (last 7 days)</h2>
      {data.isLoading ? (
        <p className="mt-2 text-sm text-stone-400">Loading provider stats…</p>
      ) : data.error instanceof Error ? (
        <p className="mt-2 text-sm text-red-600">{data.error.message}</p>
      ) : !data.data?.length ? (
        <p className="mt-2 text-sm text-stone-400">No LLM calls recorded yet.</p>
      ) : (
        <table className="mt-3 w-full text-sm" data-testid="providers-table">
          <thead>
            <tr className="text-left text-xs text-stone-400">
              <th className="py-1">Alias</th>
              <th>Calls</th>
              <th>Error rate</th>
              <th>p50 ms</th>
              <th>p95 ms</th>
              <th>Cost</th>
              <th>Fallback</th>
            </tr>
          </thead>
          <tbody>
            {data.data.map((row) => (
              <tr key={row.alias} className="border-t border-stone-100">
                <td className="py-1.5">{row.alias}</td>
                <td>{row.calls}</td>
                <td>{Math.round(row.error_rate * 100)}%</td>
                <td>{Math.round(row.p50_ms)}</td>
                <td>{Math.round(row.p95_ms)}</td>
                <td>${row.cost_usd.toFixed(4)}</td>
                <td>{Math.round(row.fallback_share * 100)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
