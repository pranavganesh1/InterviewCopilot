import type { RefObject } from "react";
import type { ToastItem } from "./helpers";

interface Props {
  toasts: ToastItem[];
  toastTimers: RefObject<Map<string, number>>;
  keyboardInset: number;
  onDismiss: (id: string) => void;
}

export default function ToastStack({
  toasts,
  toastTimers,
  keyboardInset,
  onDismiss,
}: Props) {
  return (
    <div
      className="pointer-events-none fixed inset-x-3 z-40 flex flex-col items-stretch gap-2 bottom-[max(5.75rem,calc(env(safe-area-inset-bottom)+4.5rem))] sm:inset-x-auto sm:right-4 sm:left-auto sm:bottom-6 sm:top-auto sm:w-72"
      style={
        keyboardInset > 0 ? { bottom: `calc(${keyboardInset}px + 5.5rem)` } : undefined
      }
      data-testid="toast-stack"
    >
      {toasts.map((t) => (
        <div
          key={t.id}
          role={t.kind === "error" ? "alert" : "status"}
          aria-live={t.kind === "error" ? "assertive" : "polite"}
          data-testid={`toast-${t.kind}`}
          className="coach-toast pointer-events-auto flex items-start gap-2 rounded-2xl border border-line/80 bg-surface/90 px-3 py-2.5 text-sm shadow-card backdrop-blur-md"
          onMouseEnter={() => {
            const timer = toastTimers.current.get(t.id);
            if (timer) {
              window.clearTimeout(timer);
              toastTimers.current.delete(t.id);
            }
          }}
          onMouseLeave={() => {
            const prev = toastTimers.current.get(t.id);
            if (prev) window.clearTimeout(prev);
            const timer = window.setTimeout(() => onDismiss(t.id), t.ms);
            toastTimers.current.set(t.id, timer);
          }}
        >
          <span className="mt-0.5 text-base" aria-hidden>
            {t.kind === "success" ? "✓" : t.kind === "error" ? "!" : "i"}
          </span>
          <div className="min-w-0 flex-1">
            <p className="font-medium text-ink">{t.title}</p>
            {t.detail && <p className="mt-0.5 text-xs text-ink-soft">{t.detail}</p>}
            {t.actionLabel && t.onAction && (
              <button
                type="button"
                className="mt-1 text-xs font-semibold text-accent-ink underline-offset-2 hover:underline"
                onClick={() => {
                  t.onAction?.();
                  onDismiss(t.id);
                }}
              >
                {t.actionLabel}
              </button>
            )}
          </div>
          <button
            type="button"
            aria-label="Dismiss notification"
            className="text-ink-faint hover:text-ink"
            onClick={() => onDismiss(t.id)}
          >
            ×
          </button>
        </div>
      ))}
    </div>
  );
}
