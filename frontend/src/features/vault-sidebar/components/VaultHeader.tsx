import { CompletenessRing } from "./CompletenessRing";

export function VaultHeader({
  percentComplete,
  nextHint,
  finished,
  canStartPreparing,
  finishPending,
  finishError,
  onGoToTracks,
  onFinish,
}: {
  percentComplete: number;
  nextHint: string;
  finished: boolean;
  canStartPreparing: boolean;
  finishPending?: boolean;
  finishError?: string | null;
  onGoToTracks: () => void;
  onFinish: () => void;
}) {
  return (
    <>
      <div className="flex shrink-0 items-center gap-3 border-b border-line/70 px-4 py-3">
        <CompletenessRing percent={percentComplete} />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-ink" data-testid="profile-completeness-label">
            Profile {percentComplete}% complete
          </p>
          <p className="truncate text-xs text-ink-soft">{nextHint}</p>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {!finished && canStartPreparing && (
            <button
              type="button"
              data-testid="finish-onboarding"
              onClick={onFinish}
              disabled={finishPending}
              className="hidden min-h-11 rounded-xl bg-accent px-3 text-xs font-semibold text-white hover:bg-accent-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:opacity-50 sm:inline-flex sm:items-center"
            >
              {finishPending ? "Saving…" : "Start Preparing"}
            </button>
          )}
          {finished ? (
            <button
              type="button"
              data-testid="go-to-tracks"
              onClick={onGoToTracks}
              aria-label="Go to Tracks"
              title="Go to Tracks"
              className="inline-flex min-h-11 min-w-11 items-center justify-center gap-1.5 rounded-xl bg-accent px-3 text-xs font-semibold text-white hover:bg-accent-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent sm:min-w-0 sm:px-3.5"
            >
              <svg viewBox="0 0 16 16" className="h-4 w-4 sm:hidden" aria-hidden>
                <path
                  d="M3 8h10M9 4l4 4-4 4"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <span className="hidden sm:inline">Go to Tracks</span>
            </button>
          ) : canStartPreparing ? (
            <button
              type="button"
              data-testid="finish-onboarding-mobile"
              onClick={onFinish}
              disabled={finishPending}
              className="inline-flex min-h-11 items-center rounded-xl bg-accent px-3 text-xs font-semibold text-white sm:hidden disabled:opacity-50"
            >
              {finishPending ? "…" : "Start"}
            </button>
          ) : null}
        </div>
      </div>
      {finishError && (
        <p className="px-4 pt-2 text-center text-xs text-red-600">{finishError}</p>
      )}
    </>
  );
}
