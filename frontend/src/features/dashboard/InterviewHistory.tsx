import { Link } from "react-router-dom";
import type { AssessmentSummary } from "../../lib/api";
import { formatDate } from "./helpers";

interface Props {
  loading: boolean;
  isError: boolean;
  errorMessage: string;
  recent: AssessmentSummary[];
  onRetry: () => void;
  viewAllHref?: string;
}

export default function InterviewHistory({
  loading,
  isError,
  errorMessage,
  recent,
  onRetry,
  viewAllHref = "/progress",
}: Props) {
  return (
    <div className="rounded-lg border border-line bg-surface p-4" data-testid="dashboard-interview-history">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-ink">Recent activity</h2>
        <Link to={viewAllHref} className="text-xs font-semibold text-accent-fg hover:underline">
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
          No completed assessments yet.
        </p>
      ) : (
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[36rem] text-left text-sm">
            <thead className="text-xs text-ink-faint">
              <tr className="border-b border-line">
                <th className="py-2 pr-3 font-medium">Topic</th>
                <th className="py-2 pr-3 font-medium">Date</th>
                <th className="py-2 pr-3 font-medium">Mode</th>
                <th className="py-2 pr-3 font-medium">Score</th>
                <th className="py-2 pr-3 font-medium">Questions</th>
                <th className="py-2 pr-3 font-medium">Coverage</th>
                <th className="py-2 font-medium">Report</th>
              </tr>
            </thead>
            <tbody>
              {recent.map((a) => (
                <tr key={a.report_id} className="border-b border-line last:border-0">
                  <td className="py-2 pr-3 font-medium text-ink">{a.track_subject}</td>
                  <td className="py-2 pr-3 text-ink-soft">{formatDate(a.created_at)}</td>
                  <td className="py-2 pr-3 text-ink-soft">{a.session_mode}</td>
                  <td className="py-2 pr-3">
                    {a.overall_score == null ? (
                      <span className="text-ink-faint">—</span>
                    ) : (
                      <span className="rounded-full bg-highlight px-2 py-0.5 text-xs font-semibold text-ink">
                        {Math.round(a.overall_score)}%
                      </span>
                    )}
                  </td>
                  <td className="py-2 pr-3 text-ink-soft">
                    {a.length_policy_version === "v1"
                      ? `${a.questions_attempted} answered`
                      : `${a.questions_attempted}/${a.max_turns}`}
                  </td>
                  <td className="py-2 pr-3 text-ink-soft">{a.coverage_status || "—"}</td>
                  <td className="py-2">
                    <Link
                      to={`/tracks/${a.track_id}/report/${a.session_id}`}
                      className="text-xs font-semibold text-accent-fg hover:underline"
                    >
                      View feedback report
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
