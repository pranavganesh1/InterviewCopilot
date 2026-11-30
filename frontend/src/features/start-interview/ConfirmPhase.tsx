import type { Phase } from "./helpers";

interface Props {
  phase: Phase;
  requestBusy: boolean;
  closeEmptyPending: boolean;
  onScore: () => void;
  onCloseEmpty: () => void;
  onContinue: () => void;
  onBack: () => void;
}

export default function ConfirmPhase({
  phase,
  requestBusy,
  closeEmptyPending,
  onScore,
  onCloseEmpty,
  onContinue,
  onBack,
}: Props) {
  if (phase === "confirm-finish") {
    return (
      <div className="space-y-4">
        <p className="text-sm leading-relaxed text-ink-soft">
          Your answered questions will be scored. Unanswered ones will not count against you.
        </p>
        <button
          type="button"
          data-autofocus
          disabled={requestBusy}
          onClick={onScore}
          className="w-full rounded-md bg-accent py-3 text-sm font-semibold text-white hover:bg-accent-strong disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
        >
          Score my answers
        </button>
        <button
          type="button"
          onClick={onBack}
          className="w-full text-sm font-semibold text-accent-strong underline-offset-2 hover:underline"
        >
          Back
        </button>
      </div>
    );
  }

  if (phase === "confirm-close-empty") {
    return (
      <div className="space-y-4">
        <p className="text-sm leading-relaxed text-ink-soft">
          Close interviews with no answers on this track? Nothing is deleted — they are
          only marked closed so they stop cluttering this list.
        </p>
        <button
          type="button"
          data-autofocus
          disabled={requestBusy}
          onClick={onCloseEmpty}
          className="w-full rounded-md bg-accent py-3 text-sm font-semibold text-white hover:bg-accent-strong disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
        >
          {closeEmptyPending ? "Closing…" : "Close empty interviews"}
        </button>
        <button
          type="button"
          onClick={onBack}
          className="w-full text-sm font-semibold text-accent-strong underline-offset-2 hover:underline"
        >
          Back
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <p className="text-sm leading-relaxed text-ink-soft">
        Starting a new interview finishes this one first. Answered questions will be scored.
        Nothing is deleted.
      </p>
      <button
        type="button"
        data-autofocus
        onClick={onContinue}
        className="w-full rounded-md bg-accent py-3 text-sm font-semibold text-white hover:bg-accent-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
      >
        Continue
      </button>
      <button
        type="button"
        onClick={onBack}
        className="w-full text-sm font-semibold text-accent-strong underline-offset-2 hover:underline"
      >
        Back
      </button>
    </div>
  );
}
