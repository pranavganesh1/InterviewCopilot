import type { StartInterviewOffer } from "../../lib/api";

interface Props {
  offer: StartInterviewOffer;
  creating: boolean;
  onDismiss: () => void;
  onConfirm: () => void;
}

export default function StartOfferDialog({ offer, creating, onDismiss, onConfirm }: Props) {
  return (
    <div
      className="fixed inset-0 z-[60] flex items-center justify-center bg-ink/40 dark:bg-black/60 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="start-interview-title"
      data-testid="start-interview-offer"
      onClick={(e) => {
        if (e.target === e.currentTarget) onDismiss();
      }}
    >
      <div className="start-modal-panel w-full max-w-md rounded-2xl border border-line bg-surface p-5 shadow-card">
        <h2 id="start-interview-title" className="text-lg font-semibold text-ink">
          Let&apos;s start your interview
        </h2>
        <p className="mt-2 text-sm text-ink-soft">
          {offer.reason === "onboarding_finished"
            ? "You're ready to practise. We can open a focused session now."
            : `Ready to practise ${offer.subject}?`}
        </p>
        <p className="mt-3 rounded-xl bg-accent-soft/70 px-3 py-2 text-sm font-medium text-accent-ink">
          Focus: {offer.subject}
        </p>
        <div className="mt-5 flex flex-wrap justify-end gap-2">
          <button
            type="button"
            className="min-h-10 rounded-xl border border-line px-3.5 text-sm font-medium text-ink-soft hover:bg-page"
            onClick={onDismiss}
            data-testid="start-interview-dismiss"
          >
            Not now
          </button>
          <button
            type="button"
            className="min-h-10 rounded-xl bg-accent px-3.5 text-sm font-semibold text-white hover:bg-accent-strong disabled:opacity-50"
            onClick={onConfirm}
            disabled={creating}
            data-testid="start-interview-confirm"
          >
            {creating ? "Starting…" : "Start interview"}
          </button>
        </div>
      </div>
    </div>
  );
}
