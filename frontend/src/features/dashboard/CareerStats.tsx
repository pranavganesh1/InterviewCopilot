import ProgressRing from "../../components/ui/ProgressRing";

interface Props {
  isError: boolean;
  errorMessage: string;
  onRetry: () => void;
  isLoading: boolean;
  readinessScore: number | null;
  readinessLevelLabel: string;
  progressLabel: string | null;
  progressUnavailableNote: string | null;
  interviewsTaken: number;
  assessmentsLoading: boolean;
  assessmentsError: boolean;
  interviewsThisWeek: number;
  avgScore: number | null;
  targetRole: string | null;
  readinessSummary: string | undefined;
}

export default function CareerStats({
  isError,
  errorMessage,
  onRetry,
  isLoading,
  readinessScore,
  readinessLevelLabel,
  progressLabel,
  progressUnavailableNote,
  interviewsTaken,
  assessmentsLoading,
  assessmentsError,
  interviewsThisWeek,
  avgScore,
  targetRole,
  readinessSummary,
}: Props) {
  return (
    <>
      {isError && (
        <div
          role="alert"
          data-testid="career-intelligence-error"
          className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
        >
          <p className="font-semibold">Couldn’t load career readiness</p>
          <p className="mt-1">{errorMessage}</p>
          <button
            type="button"
            onClick={onRetry}
            className="mt-2 text-sm font-semibold underline-offset-2 hover:underline"
          >
            Retry
          </button>
        </div>
      )}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <article className="rounded-2xl border border-line bg-surface p-4 shadow-card">
        <p className="text-xs font-semibold uppercase tracking-wide text-ink-soft">
          Career Readiness
        </p>
        <div className="mt-3 flex items-center gap-3">
          <ProgressRing value={isLoading ? null : readinessScore} size="md" />
          <div className="min-w-0">
            <p className="text-sm font-semibold text-ink" data-testid="career-readiness-summary">
              {isLoading
                ? "Loading…"
                : readinessLevelLabel
                  ? readinessLevelLabel
                  : "No evidence yet"}
            </p>
            {progressLabel && progressLabel.startsWith("+") && (
              <p className="mt-1 text-xs font-medium text-emerald-600">
                ↑ {progressLabel} trend
              </p>
            )}
          </div>
        </div>
      </article>

      <article className="rounded-2xl border border-line bg-surface p-4 shadow-card">
        <p className="text-xs font-semibold uppercase tracking-wide text-ink-soft">
          Interviews Completed
        </p>
        <p className="mt-3 text-3xl font-bold tabular-nums text-ink">
          {assessmentsLoading ? "…" : assessmentsError ? "—" : interviewsTaken}
        </p>
        <p className="mt-1 text-xs text-ink-soft">
          {assessmentsLoading || assessmentsError
            ? "—"
            : interviewsThisWeek > 0
              ? `+${interviewsThisWeek} this week`
              : "No new interviews this week"}
        </p>
      </article>

      <article className="rounded-2xl border border-line bg-surface p-4 shadow-card">
        <p className="text-xs font-semibold uppercase tracking-wide text-ink-soft">
          Overall Performance
        </p>
        <p className="mt-3 text-3xl font-bold tabular-nums text-ink">
          {assessmentsLoading
            ? "…"
            : assessmentsError
              ? "—"
              : avgScore != null
                ? `${avgScore}%`
                : "—"}
        </p>
        <p
          className={`mt-1 text-xs font-medium ${
            progressLabel?.startsWith("+")
              ? "text-emerald-600"
              : progressLabel?.startsWith("-")
                ? "text-rose-600"
                : "text-ink-soft"
          }`}
        >
          {assessmentsLoading || assessmentsError
            ? "—"
            : progressLabel
              ? `${progressLabel} vs earlier interviews`
              : progressUnavailableNote ||
                "Need more comparable interviews for a trend"}
        </p>
      </article>

      <article className="rounded-2xl border border-line bg-surface p-4 shadow-card">
        <p className="text-xs font-semibold uppercase tracking-wide text-ink-soft">
          Target Role Readiness
        </p>
        <div className="mt-3 flex gap-3">
          <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-accent-soft text-accent-fg">
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="currentColor" aria-hidden="true">
              <path d="M12 2a9 9 0 1 0 9 9 9 9 0 0 0-9-9Zm0 16a7 7 0 1 1 7-7 7 7 0 0 1-7 7Zm0-10a3 3 0 1 0 3 3 3 3 0 0 0-3-3Z" />
            </svg>
          </span>
          <p className="text-sm leading-snug text-ink">
            {targetRole
              ? readinessSummary ||
                `Preparation signals for ${targetRole} from your completed interviews.`
              : readinessSummary ||
                "Set a target role in onboarding to personalize readiness."}
          </p>
        </div>
      </article>
      </div>
    </>
  );
}
