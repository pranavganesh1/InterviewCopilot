import ConfirmPhase from "../features/start-interview/ConfirmPhase";
import ResumePhase from "../features/start-interview/ResumePhase";
import SetupPhase from "../features/start-interview/SetupPhase";
import { useStartInterviewController } from "../features/start-interview/useStartInterviewController";
import type { StartTrack } from "../features/start-interview/helpers";

export type { StartTrack } from "../features/start-interview/helpers";

export default function StartInterviewModal({
  track,
  onClose,
  initialFocusWeak = false,
  initialUseResume = false,
  initialDefenseMode = false,
  claimSeeds = [],
}: {
  track: StartTrack | null;
  onClose: () => void;
  initialFocusWeak?: boolean;
  initialUseResume?: boolean;
  initialDefenseMode?: boolean;
  claimSeeds?: { vault_item_id?: string; claim: string; excerpt?: string; title?: string }[];
}) {
  const c = useStartInterviewController({
    track,
    onClose,
    initialFocusWeak,
    initialUseResume,
    initialDefenseMode,
    claimSeeds,
  });

  if (!track) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center overflow-x-hidden bg-stone-900/40 p-0 backdrop-blur-sm sm:items-center sm:p-4"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !c.requestBusy) c.close();
      }}
    >
      <div
        ref={c.panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="start-interview-title"
        className="start-modal-panel flex max-h-[85vh] w-full max-w-[480px] flex-col overflow-x-hidden rounded-t-2xl bg-white shadow-xl sm:rounded-lg"
      >
        <div className="flex shrink-0 items-start justify-between gap-3 border-b border-line/70 px-5 pb-3 pt-5">
          <div className="min-w-0">
            <h2 id="start-interview-title" className="break-words text-lg font-semibold text-ink">
              {track.subject}
            </h2>
            {c.phase === "resume" && c.unfinished && (
              <span className="mt-2 inline-flex rounded-md bg-accent-soft px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-accent-strong">
                {c.unfinished.mode === "guided" ? "Guided" : "Strict"}
              </span>
            )}
          </div>
          <button
            type="button"
            aria-label="Close"
            onClick={c.close}
            className="grid h-9 w-9 shrink-0 place-items-center rounded-md text-ink-soft hover:bg-accent-soft hover:text-accent-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
              <path strokeLinecap="round" d="M6 6l12 12M18 6L6 18" />
            </svg>
          </button>
        </div>

        <div className="min-h-0 flex-1 overflow-x-hidden overflow-y-auto px-5 py-4 pb-[max(1.25rem,env(safe-area-inset-bottom))]">
          {c.phase === "loading" && (
            <div className="space-y-3" aria-busy="true" aria-label="Checking this track">
              <div className="h-4 w-2/3 animate-pulse rounded bg-stone-100" />
              <div className="h-24 animate-pulse rounded-lg bg-stone-100" />
              <div className="h-10 animate-pulse rounded-md bg-stone-100" />
              <div className="h-10 animate-pulse rounded-md bg-stone-100" />
            </div>
          )}

          {c.phase === "resume" && (
            <ResumePhase
              unfinished={c.unfinished}
              olderSessions={c.olderSessions}
              olderOpen={c.olderOpen}
              emptyCount={c.emptyCount}
              setOlderOpen={c.setOlderOpen}
              setFinishId={c.setFinishId}
              choose={c.choose}
              onResume={(id) => c.navigateToSession(id)}
            />
          )}

          {(c.phase === "confirm-finish" ||
            c.phase === "confirm-close-empty" ||
            c.phase === "confirm-new") && (
            <ConfirmPhase
              phase={c.phase}
              requestBusy={c.requestBusy}
              closeEmptyPending={c.closeEmpty.isPending}
              onScore={() => void c.finish()}
              onCloseEmpty={() => c.closeEmpty.mutate()}
              onContinue={() => c.choose("setup")}
              onBack={() => c.choose("resume")}
            />
          )}

          {c.phase === "setup" && c.openSessions.length === 0 && !c.openSessionsLoading && (
            <p className="mb-4 text-sm text-ink-soft">No unfinished interview on this track.</p>
          )}

          {c.phase === "setup" && (
            <SetupPhase
              isBriefAuthoring={c.isBriefAuthoring}
              mode={c.mode}
              setMode={c.setMode}
              guidedUnlocked={c.guidedUnlocked}
              personaId={c.personaId}
              setPersonaId={c.setPersonaId}
              requestBusy={c.requestBusy}
              panelRef={c.panelRef}
              useResume={c.useResume}
              setUseResume={c.setUseResume}
              defenseMode={c.defenseMode}
              setDefenseMode={c.setDefenseMode}
              focusWeak={c.focusWeak}
              setFocusWeak={c.setFocusWeak}
              vaultReady={c.vaultReady}
              projectReady={c.projectReady}
              weakReady={c.weakReady}
              duration={c.duration}
              setDuration={c.setDuration}
              custom={c.custom}
              setCustom={c.setCustom}
              useCustom={c.useCustom}
              setUseCustom={c.setUseCustom}
              startMinutes={c.startMinutes}
              starting={c.starting}
              startPending={c.start.isPending}
              onStart={c.requestStart}
            />
          )}

          {c.error && (
            <div className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-700">
              <p>{c.error}</p>
              <button
                type="button"
                onClick={c.tryAgain}
                className="mt-2 font-semibold text-accent-strong underline-offset-2 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
              >
                Try again
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
