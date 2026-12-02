interface Props {
  answeredCount: number;
  submitPending: boolean;
  finishPending: boolean;
  finishError: string | null;
  onConfirm: () => void;
  onCancel: () => void;
}

export default function FinishExitConfirm({
  answeredCount,
  submitPending,
  finishPending,
  finishError,
  onConfirm,
  onCancel,
}: Props) {
  return (
    <div
      className="mt-3 shrink-0 rounded-lg border border-rose-200 bg-rose-50 p-4 sm:p-5"
      role="dialog"
      aria-labelledby="finish-exit-title"
      data-testid="finish-exit-confirm"
    >
      <p id="finish-exit-title" className="text-sm font-semibold text-rose-950">
        Finish Assessment &amp; Exit
      </p>
      <p className="mt-2 text-sm leading-relaxed text-rose-900/90">
        Are you sure you want to finish this assessment and exit? Your
        submitted answers will be evaluated and your final feedback report
        will be generated.
      </p>
      {answeredCount === 0 && (
        <p className="mt-2 text-xs text-rose-800">
          You have not submitted any answers yet. The report will note that
          no questions were answered.
        </p>
      )}
      {finishError && (
        <p className="mt-2 text-sm text-red-700">{finishError}</p>
      )}
      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          data-testid="confirm-finish-exit"
          disabled={submitPending || finishPending}
          onClick={onConfirm}
          className="palette-fixed rounded-md bg-rose-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-rose-800 disabled:opacity-40"
        >
          {finishPending
            ? "Finishing…"
            : submitPending
              ? "Wait for evaluation…"
              : "Yes, finish & exit"}
        </button>
        <button
          type="button"
          onClick={onCancel}
          disabled={finishPending}
          className="rounded-md border border-stone-200 bg-surface px-4 py-2.5 text-sm font-medium text-stone-700 hover:bg-stone-50"
        >
          Keep answering
        </button>
      </div>
    </div>
  );
}
