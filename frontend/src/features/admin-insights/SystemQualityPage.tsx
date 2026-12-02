import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { IncidentBanner } from "../admin-incidents";
import { api } from "../../lib/api";

interface QualityPoint {
  day: string;
  metric: string;
  dimension: string;
  value: number;
}

interface QualityReport {
  points: QualityPoint[];
  evals: QualityPoint[];
}

function Spark({ values }: { values: number[] }) {
  const width = 180;
  const height = 48;
  const max = Math.max(...values, 0.001);
  const points = values
    .map((value, index) => {
      const x = values.length === 1 ? width / 2 : (index / (values.length - 1)) * width;
      const y = height - 4 - (value / max) * (height - 8);
      return `${x},${y}`;
    })
    .join(" ");
  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="mt-2 h-12 w-full" role="img">
      <polyline fill="none" stroke="currentColor" strokeWidth="2" points={points} />
    </svg>
  );
}

export default function SystemQualityPage() {
  const report = useQuery({
    queryKey: ["admin-quality"],
    queryFn: () => api<QualityReport>("/admin/insights/quality?days=30"),
  });

  const points = report.data?.points ?? [];
  const metrics = [...new Set(points.map((point) => point.metric))];
  const comparisons = points.filter((point) => point.dimension.includes("|"));

  return (
    <div className="space-y-6">
      <IncidentBanner />
      <div>
        <Link to="/admin" className="text-sm text-accent-fg hover:underline">
          ← Overview
        </Link>
        <h1 className="mt-1 text-xl font-semibold">System quality</h1>
      </div>
      {report.isLoading && <p className="text-stone-500">Loading quality…</p>}
      {report.error instanceof Error && <p className="text-red-600">{report.error.message}</p>}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3" data-testid="quality-charts">
        {metrics.map((metric) => {
          const series = points
            .filter((point) => point.metric === metric)
            .sort((a, b) => a.day.localeCompare(b.day));
          const latest = series[series.length - 1];
          return (
            <section key={metric} className="rounded-lg border border-stone-200 bg-surface p-4">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-stone-500">
                {metric}
              </h2>
              <Spark values={series.map((point) => point.value)} />
              <p className="text-sm tabular-nums text-stone-800">{latest?.value ?? "—"}</p>
            </section>
          );
        })}
      </div>
      <section className="rounded-lg border border-stone-200 bg-surface p-5">
        <h2 className="text-sm font-semibold text-stone-500">Provider and profile</h2>
        <table className="mt-3 w-full text-sm" data-testid="quality-comparison">
          <thead>
            <tr className="text-left text-xs text-stone-400">
              <th className="py-1">Metric</th>
              <th>Alias | profile</th>
              <th>Value</th>
            </tr>
          </thead>
          <tbody>
            {comparisons.map((point) => (
              <tr key={`${point.metric}-${point.dimension}-${point.day}`} className="border-t">
                <td className="py-1.5">{point.metric}</td>
                <td>{point.dimension}</td>
                <td className="tabular-nums">{point.value}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section className="rounded-lg border border-stone-200 bg-surface p-5">
        <h2 className="text-sm font-semibold text-stone-500">Latest evals</h2>
        <table className="mt-3 w-full text-sm" data-testid="quality-evals">
          <thead>
            <tr className="text-left text-xs text-stone-400">
              <th className="py-1">Score</th>
              <th>Alias | profile</th>
              <th>Value</th>
            </tr>
          </thead>
          <tbody>
            {(report.data?.evals ?? []).map((point) => (
              <tr key={`${point.metric}-${point.dimension}`} className="border-t">
                <td className="py-1.5">{point.metric}</td>
                <td>{point.dimension}</td>
                <td className="tabular-nums">{point.value}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
