import type { OpenSession } from "../../lib/api";
import { remainingLabel, sessionSummary, startedLabel } from "./helpers";
import type { Phase } from "./helpers";

interface Props {
  unfinished: OpenSession | null;
  olderSessions: OpenSession[];
  olderOpen: boolean;
  emptyCount: number;
  setOlderOpen: (open: boolean) => void;
  setFinishId: (id: string) => void;
  choose: (phase: Phase) => void;
  onResume: (id: string) => void;
}

export default function ResumePhase({
  unfinished,
  olderSessions,
  olderOpen,
  emptyCount,
  setOlderOpen,
  setFinishId,
  choose,
  onResume,
}: Props) {
  if (!unfinished) return null;
  const started = startedLabel(unfinished.created_at);
  const remaining = remainingLabel(unfinished.created_at, unfinished.duration_minutes);
  const progress =
    unfinished.max_turns > 0
      ? Math.min(100, Math.round((unfinished.question_index / unfinished.max_turns) * 100))
      : 0;

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-line bg-accent-soft/60 p-4">
        <p className="text-sm font-semibold text-ink">Unfinished interview</p>
        <p className="mt-1 text-sm text-ink-soft">
          Question {unfinished.question_index} of {unfinished.max_turns}
        </p>
        <p className="mt-1 text-xs text-ink-soft">{sessionSummary(unfinished)}</p>
        <div
          className="mt-3 h-1.5 overflow-hidden rounded-full bg-accent-soft"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={unfinished.max_turns}
          aria-valuenow={unfinished.question_index}
          aria-label="Interview progress"
        >
          <div className="h-full rounded-full bg-accent" style={{ width: `${progress}%` }} />
        </div>
        <p className="mt-3 text-xs text-ink-soft">
          {[started, remaining].filter(Boolean).join(" · ")}
        </p>
      </div>
      <button
        type="button"
        data-autofocus
        onClick={() => onResume(unfinished.id)}
        className="w-full rounded-md bg-accent py-3 text-sm font-semibold text-white hover:bg-accent-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
      >
        Resume interview
      </button>
      <button
        type="button"
        onClick={() => {
          setFinishId(unfinished.id);
          choose("confirm-finish");
        }}
        className="w-full rounded-md border border-line bg-white py-3 text-sm font-semibold text-accent-strong hover:bg-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
      >
        Finish and get feedback
      </button>

      {olderSessions.length > 0 && (
        <div className="rounded-lg border border-line">
          <button
            type="button"
            aria-expanded={olderOpen}
            onClick={() => setOlderOpen(!olderOpen)}
            className="flex w-full items-center justify-between gap-2 px-3 py-2.5 text-left text-sm font-semibold text-accent-strong hover:bg-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
          >
            <span>
              {olderSessions.length} older unfinished interview
              {olderSessions.length === 1 ? "" : "s"}
            </span>
            <span aria-hidden="true">{olderOpen ? "▾" : "▸"}</span>
          </button>
          {olderOpen && (
            <ul className="max-h-40 space-y-2 overflow-y-auto border-t border-line p-2">
              {olderSessions.map((row) => (
                <li key={row.id} className="rounded-md border border-line/80 bg-page/50 p-2.5">
                  <p className="text-xs text-ink-soft">{sessionSummary(row)}</p>
                  <p className="mt-0.5 text-[11px] text-ink-faint">
                    {startedLabel(row.created_at) ?? "Started earlier"}
                  </p>
                  <div className="mt-2 flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => onResume(row.id)}
                      className="rounded-md bg-accent px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-accent-strong"
                    >
                      Resume
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setFinishId(row.id);
                        choose("confirm-finish");
                      }}
                      className="rounded-md border border-line bg-white px-2.5 py-1.5 text-xs font-semibold text-accent-strong hover:bg-accent-soft"
                    >
                      Finish and get feedback
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {emptyCount > 1 && (
        <button
          type="button"
          onClick={() => choose("confirm-close-empty")}
          className="w-full rounded-md border border-amber-200 bg-amber-50 py-2.5 text-sm font-semibold text-amber-900 hover:bg-amber-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
        >
          Close empty interviews
        </button>
      )}

      <button
        type="button"
        onClick={() => choose("confirm-new")}
        className="w-full py-1 text-sm font-semibold text-accent-strong underline-offset-2 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
      >
        Start a new interview
      </button>
    </div>
  );
}
