import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import { ConceptTable, type ConceptInsight } from "./ConceptTable";
import { ExplorationPath, type PathTurn } from "./ExplorationPath";

interface Insight {
  session_id: string;
  user_email: string;
  track_subject: string;
  company: string | null;
  mode: string;
  engine: string;
  status: string;
  hire_signal: { verdict?: string; score?: number; bar_coverage?: number } | null;
  concepts: ConceptInsight[];
  path: PathTurn[];
  web_sources?: string[];
}

export default function SessionInsightPage() {
  const { sessionId } = useParams();
  const data = useQuery({
    queryKey: ["admin-session", sessionId],
    queryFn: () => api<Insight>(`/admin/insights/sessions/${sessionId}`),
    retry: false,
  });
  if (data.isLoading) return <p className="text-sm text-stone-500">Loading session…</p>;
  if (data.error instanceof Error) return <p className="text-sm text-red-600">{data.error.message}</p>;
  const insight = data.data!;
  const signal = insight.hire_signal;
  return (
    <div className="space-y-6">
      <div>
        <Link to="/admin" className="text-sm text-accent-fg hover:underline">
          ← Overview
        </Link>
        <h1 className="mt-1 text-xl font-semibold">{insight.track_subject}</h1>
        <p className="text-sm text-stone-500">
          {insight.user_email}
          {insight.company ? ` · ${insight.company}` : ""} · {insight.mode} · {insight.engine}
          {` · ${insight.path.filter((turn) => turn.anomaly).length} anomalies`}
        </p>
      </div>
      <section className="rounded-lg border border-stone-200 bg-surface p-5" data-testid="hire-signal">
        <h2 className="text-sm font-semibold text-stone-500">Hire signal</h2>
        <p className="mt-2 text-sm text-stone-800">
          <span className="rounded-md bg-stone-100 px-1.5 py-0.5 text-xs font-semibold">
            {signal?.verdict ?? "—"}
          </span>
          <span className="ml-2 tabular-nums">
            score {signal?.score ?? "—"} · bar {signal?.bar_coverage ?? "—"}
          </span>
        </p>
      </section>
      <section className="rounded-lg border border-stone-200 bg-surface p-5">
        <h2 className="text-sm font-semibold text-stone-500">Exploration path</h2>
        <ExplorationPath path={insight.path} />
      </section>
      <section className="rounded-lg border border-stone-200 bg-surface p-5">
        <h2 className="text-sm font-semibold text-stone-500">Concepts</h2>
        <ConceptTable concepts={insight.concepts} />
      </section>
      <section
        className="rounded-lg border border-stone-200 bg-surface p-5"
        data-testid="web-sources"
      >
        <h2 className="text-sm font-semibold text-stone-500">Sources</h2>
        {(insight.web_sources ?? []).length === 0 ? (
          <p className="mt-2 text-xs text-stone-400">No web sources recorded.</p>
        ) : (
          <ul className="mt-2 space-y-1 text-xs">
            {(insight.web_sources ?? []).map((url) => (
              <li key={url} className="truncate">
                <a
                  href={url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-accent-fg hover:underline"
                >
                  {url}
                </a>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
