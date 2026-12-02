import { Link } from "react-router-dom";
import ProgressRing from "../../components/ui/ProgressRing";
import type { OpenSessionRow } from "../../lib/api";

interface Props {
  avgScore: number | null;
  assessments: number;
  inProgress: number | "…" | "—";
  activeTrackCount: number;
  weakAreas: number | "…";
  weakConcepts: { concept: string; status: string }[];
  focusTrackId: string | undefined;
  loading: boolean;
  isError: boolean;
  errorMessage: string;
  finishError: string | null;
  finishPending: boolean;
  finishingSessionId: string | undefined;
  sessions: OpenSessionRow[];
  onRetry: () => void;
  onPracticeWeak: () => void;
  onDefend: () => void;
  onFinish: (row: OpenSessionRow) => void;
}

export default function OpenSessionsPanel({
  avgScore,
  assessments,
  inProgress,
  activeTrackCount,
  weakAreas,
  weakConcepts,
  focusTrackId,
  loading,
  isError,
  errorMessage,
  finishError,
  finishPending,
  finishingSessionId,
  sessions,
  onRetry,
  onPracticeWeak,
  onDefend,
  onFinish,
}: Props) {
  return (
    <div className="rounded-xl border border-line bg-surface p-3 shadow-sm">
      <h2 className="text-[13px] font-semibold tracking-tight text-ink">
        Interview Progress
      </h2>
      <div className="mt-2.5 flex items-center gap-3">
        <ProgressRing value={avgScore} size="xs" />
        <div className="grid min-w-0 flex-1 grid-cols-2 gap-x-2 gap-y-1">
          {[
            { label: "Assessments", value: assessments },
            { label: "In Progress", value: inProgress },
            { label: activeTrackCount === 1 ? "Track" : "Tracks", value: activeTrackCount },
            { label: "Weak Areas", value: weakAreas },
          ].map((stat) => (
            <div key={stat.label} className="min-w-0 rounded-md bg-page/80 px-2 py-1">
              <p className="text-[11px] font-semibold tabular-nums leading-none text-ink">
                {stat.value}
              </p>
              <p className="mt-0.5 truncate text-[10px] leading-none text-ink-soft">
                {stat.label}
              </p>
            </div>
          ))}
        </div>
      </div>
      {weakConcepts.length > 0 && (
        <div className="mt-2 space-y-2 border-t border-line/70 pt-2">
          <ul className="space-y-0.5">
            {weakConcepts.slice(0, 3).map((row) => (
              <li
                key={row.concept}
                className="flex min-w-0 items-center justify-between gap-2 text-[10px] text-ink-soft"
              >
                <span className="truncate" title={row.concept}>
                  {row.concept}
                </span>
                <span className="shrink-0 font-medium uppercase tracking-wide text-ink-faint">
                  {row.status}
                </span>
              </li>
            ))}
          </ul>
          {focusTrackId && (
            <button
              type="button"
              data-testid="practice-weak-areas"
              onClick={onPracticeWeak}
              className="w-full rounded-md border border-line bg-surface px-2 py-1.5 text-[11px] font-medium text-ink hover:bg-page"
            >
              Practice weak areas
            </button>
          )}
        </div>
      )}
      {focusTrackId && (
        <button
          type="button"
          data-testid="defend-projects-cta"
          onClick={onDefend}
          className="mt-2 w-full rounded-md border border-line bg-surface px-2 py-1.5 text-[11px] font-medium text-ink hover:bg-page"
        >
          Defend my projects
        </button>
      )}
      {finishError && (
        <p role="alert" className="mt-2 rounded-md bg-red-50 px-2 py-1 text-[11px] text-red-700">
          {finishError}
        </p>
      )}
      {loading ? (
        <p className="mt-2 text-[11px] text-ink-faint">Loading open interviews…</p>
      ) : isError ? (
        <div
          role="alert"
          data-testid="dashboard-open-sessions-error"
          className="mt-2 rounded-md border border-red-200 bg-red-50 px-2.5 py-2 text-[11px] text-red-800"
        >
          <p className="font-semibold text-red-900">Couldn’t load open interviews</p>
          <p className="mt-0.5 text-red-800/90">{errorMessage}</p>
          <button
            type="button"
            data-testid="dashboard-open-sessions-retry"
            onClick={onRetry}
            className="mt-1.5 inline-flex h-6 items-center rounded-md border border-red-200 bg-surface px-2 text-[11px] font-semibold text-red-800 hover:bg-red-100"
          >
            Retry
          </button>
        </div>
      ) : sessions.length === 0 ? (
        <p
          className="mt-2 text-[11px] text-ink-faint"
          data-testid="dashboard-open-sessions-empty"
        >
          No unfinished interviews right now.
        </p>
      ) : (
        <ul className="mt-2 max-h-52 space-y-1.5 overflow-y-auto">
          {sessions.map((row) => {
            const finishing = finishPending && finishingSessionId === row.session_id;
            const modeLabel =
              row.mode?.toLowerCase() === "guided" ? "Guided Mode" : "Strict Mode";
            return (
              <li
                key={row.session_id}
                className="min-w-0 rounded-lg border border-line bg-surface px-2.5 py-2"
              >
                <p className="truncate text-[13px] font-medium leading-tight text-ink">
                  {row.track_subject}
                </p>
                <p className="mt-0.5 text-[10px] leading-tight text-ink-soft">
                  Q{row.question_index}/{row.max_turns}
                  {" · "}
                  {row.answered_count} answered
                  {" · "}
                  {modeLabel}
                </p>
                <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                  <Link
                    to={`/tracks/${row.track_id}/interview/${row.session_id}`}
                    className="inline-flex h-6 items-center rounded-md bg-accent px-2.5 text-[11px] font-semibold text-white hover:bg-accent-strong"
                  >
                    Resume
                  </Link>
                  <button
                    type="button"
                    disabled={finishPending}
                    title="Finish and get feedback"
                    onClick={() => onFinish(row)}
                    className="inline-flex h-6 max-w-full items-center gap-1 rounded-md border border-line bg-surface px-2 text-[11px] font-medium text-ink-soft hover:bg-page hover:text-ink disabled:opacity-60"
                  >
                    {finishing && (
                      <svg
                        viewBox="0 0 24 24"
                        className="h-3 w-3 shrink-0 animate-spin"
                        fill="none"
                        aria-hidden="true"
                      >
                        <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="3" opacity="0.25" />
                        <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
                      </svg>
                    )}
                    <span className="truncate">Finish and get feedback</span>
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
