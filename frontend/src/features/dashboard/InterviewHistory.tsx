import { Link } from "react-router-dom";
import type { AssessmentSummary } from "../../lib/api";
import { formatDate } from "./helpers";

interface Props {
  loading: boolean;
  isError: boolean;
  errorMessage: string;
  recent: AssessmentSummary[];
  onRetry: () => void;
}

export default function InterviewHistory({
  loading,
  isError,
  errorMessage,
  recent,
  onRetry,
}: Props) {
  return (
    <div className="rounded-lg border border-line bg-surface p-5" data-testid="dashboard-interview-history">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-ink">Interview history</h2>
        <Link to="/profile#history" className="text-xs font-semibold text-accent-fg hover:underline">
          View All
        </Link>
      </div>
      {loading ? (
        <p className="mt-3 text-sm text-ink-faint">Loading…</p>
      ) : isError ? (
        <div
          role="alert"
          data-testid="dashboard-assessments-error"
          className="mt-3 rounded-md border border-red-200 bg-red-50 px-3 py-3 text-xs text-red-800"
        >
          <p className="font-semibold text-red-900">Couldn’t load assessments</p>
          <p className="mt-1 text-red-800/90">{errorMessage}</p>
          <button
            type="button"
            data-testid="dashboard-assessments-retry"
            onClick={onRetry}
            className="mt-2 inline-flex min-h-8 items-center rounded-md border border-red-200 bg-surface px-2.5 text-xs font-semibold text-red-800 hover:bg-red-100"
          >
            Retry
          </button>
        </div>
      ) : recent.length === 0 ? (
        <p
          className="mt-3 rounded-md bg-page px-3 py-4 text-center text-xs text-ink-faint"
          data-testid="dashboard-assessments-empty"
        >
          No completed assessments yet. Finish an interview to build evidence here.
        </p>
      ) : (
        <ul className="mt-3 space-y-3">
          {recent.map((a) => {
            const topics = [
              ...(a.strengths ?? []).slice(0, 2),
              ...(a.improvement_areas ?? []).slice(0, 1),
            ];
            return (
              <li key={a.report_id} className="flex gap-2.5">
                <span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-emerald-50 text-emerald-600">
                  <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.5">
                    <path strokeLinecap="round" strokeLinejoin="round" d="m5 13 4 4L19 7" />
                  </svg>
                </span>
                <div className="min-w-0 flex-1">
                  <Link
                    to={`/tracks/${a.track_id}/report/${a.session_id}`}
                    className="block truncate text-sm font-medium text-ink hover:text-accent-ink"
                  >
                    {a.track_subject}
                  </Link>
                  <p className="text-xs text-ink-soft">
                    {formatDate(a.created_at)} · {a.session_mode}
                    {a.overall_score != null ? ` · ${a.overall_score}%` : ""}
                    {a.coverage_status ? ` · ${a.coverage_status}` : ""}
                  </p>
                  {topics.length > 0 && (
                    <p className="mt-0.5 truncate text-[11px] text-ink-faint">
                      Topics: {topics.join(", ")}
                    </p>
                  )}
                  {a.summary_overview && (
                    <p className="mt-0.5 line-clamp-2 text-[11px] text-ink-soft">
                      {a.summary_overview}
                    </p>
                  )}
                  <Link
                    to={`/tracks/${a.track_id}/report/${a.session_id}`}
                    className="mt-1 inline-flex text-[11px] font-semibold text-accent-ink hover:underline"
                  >
                    View feedback report
                  </Link>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
