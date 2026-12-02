import { Link } from "react-router-dom";

interface Props {
  canSubmitAnswer: boolean;
  hasAnswer: boolean;
  submitPending: boolean;
  canAssist: boolean;
  assistPending: boolean;
  openAssistanceLevel: number;
  assistMaxLevel: number;
  isGuided: boolean;
  canGoNext: boolean;
  interviewDone: boolean;
  trackId: string | undefined;
  sessionId: string | undefined;
  onSubmit: () => void;
  onAssist: () => void;
  onNext: () => void;
  onLeave: (source: HTMLElement) => void;
}

export default function ActionDock({
  canSubmitAnswer,
  hasAnswer,
  submitPending,
  canAssist,
  assistPending,
  openAssistanceLevel,
  assistMaxLevel,
  isGuided,
  canGoNext,
  interviewDone,
  trackId,
  sessionId,
  onSubmit,
  onAssist,
  onNext,
  onLeave,
}: Props) {
  return (
    <div
      className="sticky bottom-0 z-20 mt-3 flex shrink-0 flex-col gap-2 border-t border-stone-200 bg-page pt-3 sm:flex-row sm:flex-wrap sm:items-center"
      data-testid="interview-action-dock"
    >
      {canSubmitAnswer && (
        <>
          <button
            type="button"
            onClick={onSubmit}
            disabled={submitPending || !hasAnswer}
            data-testid="submit-answer"
            className="w-full rounded-md bg-accent px-6 py-3 text-sm font-bold text-white shadow-sm hover:bg-accent-strong disabled:opacity-40 sm:w-auto"
          >
            {submitPending ? "Evaluating…" : "Submit Answer"}
          </button>
          {isGuided && (
            <button
              type="button"
              onClick={onAssist}
              disabled={!canAssist || assistPending || submitPending}
              className="w-full rounded-md border border-line bg-surface px-4 py-2.5 text-sm font-medium text-ink hover:bg-page disabled:opacity-40 sm:w-auto"
            >
              {assistPending
                ? "Getting help…"
                : openAssistanceLevel >= assistMaxLevel
                  ? "No more assistance for this question"
                  : openAssistanceLevel === 0
                    ? "Get a nudge"
                    : openAssistanceLevel === 1
                      ? "Get a clue"
                      : "Get an explanation"}
            </button>
          )}
        </>
      )}

      {canGoNext && (
        <button
          type="button"
          data-testid={interviewDone ? "finish-interview" : "next-question"}
          onClick={onNext}
          className="w-full rounded-md bg-accent px-6 py-3 text-sm font-bold text-white hover:bg-accent-strong sm:w-auto"
        >
          {interviewDone ? "View report" : "Next question"}
        </button>
      )}

      {interviewDone && !canGoNext && (
        <Link
          to={`/tracks/${trackId}/report/${sessionId}`}
          data-testid="finish-interview"
          className="inline-flex w-full justify-center rounded-md bg-accent px-6 py-3 text-sm font-bold text-white hover:bg-accent-strong sm:w-auto"
        >
          View report
        </Link>
      )}

      <button
        type="button"
        onClick={(event) => onLeave(event.currentTarget)}
        className="text-center text-sm text-stone-500 hover:text-accent-fg hover:underline sm:ml-auto"
      >
        Leave session
      </button>
    </div>
  );
}
