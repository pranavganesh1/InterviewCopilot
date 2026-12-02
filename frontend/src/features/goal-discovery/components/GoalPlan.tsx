import type { PreparationPreferences } from "../../../lib/api";

export function GoalPlan({
  summaryBits,
  confirmError,
  preferences,
  pending,
  confirmPending,
  onConfirmGoals,
  onConfirmAndStart,
  onAdjust,
}: {
  summaryBits: string[];
  confirmError?: string | null;
  preferences: PreparationPreferences | null | undefined;
  pending?: boolean;
  confirmPending?: boolean;
  onConfirmGoals: () => void;
  onConfirmAndStart: () => void;
  onAdjust: () => void;
}) {
  return (
    <div className="rounded-md border border-emerald-200 bg-emerald-50/80 px-3 py-3">
      <p className="text-xs font-semibold uppercase tracking-wide text-emerald-800">
        Your preparation plan
      </p>
      <ul className="mt-1.5 space-y-0.5 text-sm text-emerald-950">
        {summaryBits.map((b) => (
          <li key={b}>{b}</li>
        ))}
      </ul>
      {confirmError && (
        <p
          role="alert"
          data-testid="confirm-goals-error"
          className="mt-2 rounded-md border border-red-200 bg-red-50 px-2 py-1.5 text-xs text-red-800"
        >
          {confirmError}
        </p>
      )}
      {!preferences?.confirmed && (
        <button
          type="button"
          data-testid="confirm-goals"
          disabled={pending || confirmPending}
          onClick={onConfirmGoals}
          className="mt-3 w-full rounded-md border border-emerald-600 bg-surface px-4 py-2.5 text-sm font-semibold text-emerald-900 hover:bg-emerald-100 disabled:opacity-40"
        >
          {confirmPending ? "Confirming…" : "Confirm goals"}
        </button>
      )}
      <button
        type="button"
        data-testid="start-preparing"
        disabled={pending || confirmPending}
        onClick={onConfirmAndStart}
        className="mt-3 w-full rounded-md bg-accent px-4 py-2.5 text-sm font-semibold text-white hover:bg-accent-strong disabled:opacity-40"
      >
        Start Preparing
      </button>
      <button
        type="button"
        disabled={pending || confirmPending}
        onClick={onAdjust}
        className="mt-2 w-full text-xs font-medium text-emerald-800 hover:underline"
      >
        Adjust focus
      </button>
    </div>
  );
}
