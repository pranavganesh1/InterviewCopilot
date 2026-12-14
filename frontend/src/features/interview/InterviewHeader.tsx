interface Props {
  mode: string | undefined;
  personaName: string | undefined;
  practiceLabel: string | undefined;
  showCodingWorkspace: boolean;
  isGuided: boolean;
  progressNum: number;
  maxTurns: number;
  answeredCount: number;
  lengthPolicyVersion?: string | null;
  statusLabel: string;
  minutesLeft: number | null;
  interviewDone: boolean;
  exitPending: boolean;
  onExit: () => void;
}

export default function InterviewHeader({
  mode,
  personaName,
  practiceLabel,
  showCodingWorkspace,
  isGuided,
  progressNum,
  maxTurns,
  answeredCount,
  lengthPolicyVersion,
  statusLabel,
  minutesLeft,
  interviewDone,
  exitPending,
  onExit,
}: Props) {
  return (
    <>
      <div className="flex shrink-0 flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <p className="text-xs text-ink-faint">
              {mode} interview
            </p>
            {personaName && (
              <span
                className="rounded-md border border-accent/30 bg-accent-soft px-2 py-0.5 text-[11px] font-medium text-accent-ink"
                data-testid="persona-badge"
              >
                Interviewer: {personaName}
              </span>
            )}
          </div>
          <h1 className="text-lg font-semibold tracking-tight sm:text-xl">
            Interview session
          </h1>
          {practiceLabel && (
            <p className="mt-1 max-w-full text-xs font-medium text-amber-800" data-testid="practice-label">
              {practiceLabel}
            </p>
          )}
          <p className="mt-0.5 hidden text-sm text-stone-500 sm:block">
            {showCodingWorkspace
              ? "Write your own solution, then submit for evaluation."
              : isGuided
                ? "Answer one question at a time — live feedback is on."
                : "Answer one question at a time. Your full evaluation arrives in the final report."}
          </p>
        </div>
        <div className="flex flex-wrap items-center justify-end gap-2">
          <div
            className="rounded-md border border-line bg-page px-3 py-1.5 text-right sm:min-w-[9rem] sm:py-2"
            aria-label={`Question progress ${progressNum} of ${maxTurns}`}
          >
            <p className="text-[10px] font-medium uppercase tracking-wide text-ink-soft">
              {lengthPolicyVersion === "v1" ? "Answered" : "Progress"}
            </p>
            <p className="text-base font-semibold tabular-nums text-ink sm:text-lg">
              {lengthPolicyVersion === "v1" ? answeredCount : progressNum}
              <span className="text-sm font-medium text-ink-faint">
                {lengthPolicyVersion === "v1" ? ` up to ${maxTurns}` : `/${maxTurns}`}
              </span>
            </p>
            <p className="text-[11px] font-medium text-ink-soft">{statusLabel}</p>
            {minutesLeft != null && (
              <p className={`text-[11px] font-medium tabular-nums ${
                minutesLeft <= 5 ? "text-red-600" : "text-ink-faint"
              }`}>
                {minutesLeft <= 0 ? "Time is up" : `${minutesLeft} min left`}
              </p>
            )}
          </div>
          {!interviewDone && (
            <button
              type="button"
              data-testid="finish-assessment-exit"
              onClick={onExit}
              disabled={exitPending}
              className="rounded-md border border-rose-200 bg-surface px-3 py-2 text-sm font-semibold text-rose-700 hover:bg-rose-50 disabled:opacity-40"
            >
              <span className="sm:hidden">Finish & Exit</span>
              <span className="hidden sm:inline">Finish Assessment & Exit</span>
            </button>
          )}
        </div>
      </div>

      {!interviewDone && minutesLeft != null && minutesLeft <= 0 && (
        <div
          className="mt-3 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800"
          data-testid="interview-deadline-passed"
          role="status"
        >
          The interview deadline has passed. Finish &amp; Exit to save your progress —
          new answers cannot be submitted.
        </div>
      )}

      <div
        className="h-1 shrink-0 overflow-hidden rounded-full bg-line"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={maxTurns}
        aria-valuenow={answeredCount}
        aria-label="Answered questions"
      >
        <div
          className="h-full rounded-full bg-accent transition-all"
          style={{
            width: `${Math.round((answeredCount / Math.max(1, maxTurns)) * 100)}%`,
          }}
        />
      </div>
    </>
  );
}
