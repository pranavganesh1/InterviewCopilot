import { Link } from "react-router-dom";
import type { AssessmentFocus } from "../lib/api";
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
  assessment,
}: {
  track: StartTrack | null;
  onClose: () => void;
  assessment?: AssessmentFocus;
  initialFocusWeak?: boolean;
  initialUseResume?: boolean;
  initialDefenseMode?: boolean;
  claimSeeds?: { vault_item_id?: string; claim: string; excerpt?: string; title?: string }[];
}) {
  const {
    panelRef, phase, mode, setMode, duration, setDuration, custom, setCustom,
    useCustom, setUseCustom, useResume, setUseResume, defenseMode, setDefenseMode,
    focusWeak, setFocusWeak, personaId, setPersonaId, error, errorNeedsKey, setFinishId, olderOpen,
    setOlderOpen, starting, start, closeEmpty, finish, requestBusy, isBriefAuthoring,
    guidedAvailable, strictCompleted, openSessions, openSessionsLoading, navigateToSession, unfinished,
    olderSessions, emptyCount, vaultReady, projectReady, weakReady, startMinutes,
    choose, close, tryAgain, requestStart
  } = useStartInterviewController({
    track,
    onClose,
    initialFocusWeak,
    initialUseResume,
    initialDefenseMode,
    claimSeeds,
    assessment,
  });

  if (!track) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center overflow-x-hidden bg-stone-900/40 p-0 dark:bg-black/60 sm:items-center sm:p-4"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !requestBusy) close();
      }}
    >
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="start-interview-title"
        className="start-modal-panel flex max-h-[85vh] w-full max-w-[480px] flex-col overflow-x-hidden rounded-t-2xl bg-surface shadow-xl sm:rounded-lg"
      >
        <div className="flex shrink-0 items-start justify-between gap-3 border-b border-line/70 px-5 pb-3 pt-5">
          <div className="min-w-0">
            <h2 id="start-interview-title" className="break-words text-lg font-semibold text-ink">
              {track.subject}
            </h2>
            {phase === "resume" && unfinished && (
              <span className="mt-2 inline-flex rounded-md bg-accent-soft px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-accent-ink">
                {unfinished.mode === "guided" ? "Guided" : "Strict"}
              </span>
            )}
          </div>
          <button
            type="button"
            aria-label="Close"
            onClick={close}
            className="grid h-9 w-9 shrink-0 place-items-center rounded-md text-ink-soft hover:bg-accent-soft hover:text-accent-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
              <path strokeLinecap="round" d="M6 6l12 12M18 6L6 18" />
            </svg>
          </button>
        </div>

        <div className="min-h-0 flex-1 overflow-x-hidden overflow-y-auto px-5 py-4 pb-[max(1.25rem,env(safe-area-inset-bottom))]">
          {phase === "loading" && (
            <div className="space-y-3" aria-busy="true" aria-label="Checking this track">
              <div className="h-4 w-2/3 animate-pulse rounded bg-stone-100" />
              <div className="h-24 animate-pulse rounded-lg bg-stone-100" />
              <div className="h-10 animate-pulse rounded-md bg-stone-100" />
              <div className="h-10 animate-pulse rounded-md bg-stone-100" />
            </div>
          )}

          {phase === "resume" && (
            <ResumePhase
              unfinished={unfinished}
              olderSessions={olderSessions}
              olderOpen={olderOpen}
              emptyCount={emptyCount}
              setOlderOpen={setOlderOpen}
              setFinishId={setFinishId}
              choose={choose}
              onResume={(id) => navigateToSession(id)}
            />
          )}

          {(phase === "confirm-finish" ||
            phase === "confirm-close-empty" ||
            phase === "confirm-new") && (
            <ConfirmPhase
              phase={phase}
              requestBusy={requestBusy}
              closeEmptyPending={closeEmpty.isPending}
              onScore={() => void finish()}
              onCloseEmpty={() => closeEmpty.mutate()}
              onContinue={() => choose("setup")}
              onBack={() => choose("resume")}
            />
          )}

          {phase === "setup" && openSessions.length === 0 && !openSessionsLoading && (
            <p className="mb-4 text-sm text-ink-soft">No unfinished interview on this track.</p>
          )}

          {phase === "setup" && assessment && (
            <div className="space-y-3 text-sm">
              <h3 className="text-lg font-semibold [overflow-wrap:anywhere]">{assessment.name}</h3>
              <p>Start with a focused question, then continue your strict track interview.
                Complete the session to record the evidence. Code is reviewed without execution.</p>
              <label className="block">Duration in minutes
                <select className="ml-2 rounded border border-line p-2" value={duration}
                  onChange={event => setDuration(Number(event.target.value))}>
                  {[15,30,45,60].map(value => <option key={value}>{value}</option>)}
                </select>
              </label>
              <button className="w-full rounded-lg bg-[#166534] p-3 font-semibold text-white"
                onClick={requestStart} disabled={requestBusy || isBriefAuthoring}>
                {requestBusy ? "Starting…" : "Start strict interview"}
              </button>
            </div>
          )}
          {phase === "setup" && !assessment && (
            <SetupPhase
              isBriefAuthoring={isBriefAuthoring}
              mode={mode}
              setMode={setMode}
              guidedAvailable={guidedAvailable}
              strictCompleted={strictCompleted}
              personaId={personaId}
              setPersonaId={setPersonaId}
              requestBusy={requestBusy}
              panelRef={panelRef}
              useResume={useResume}
              setUseResume={setUseResume}
              defenseMode={defenseMode}
              setDefenseMode={setDefenseMode}
              focusWeak={focusWeak}
              setFocusWeak={setFocusWeak}
              vaultReady={vaultReady}
              projectReady={projectReady}
              weakReady={weakReady}
              duration={duration}
              setDuration={setDuration}
              custom={custom}
              setCustom={setCustom}
              useCustom={useCustom}
              setUseCustom={setUseCustom}
              startMinutes={startMinutes}
              starting={starting}
              startPending={start.isPending}
              onStart={requestStart}
            />
          )}

          {error && (
            <div className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-700">
              <p data-testid="start-error">{error}</p>
              {errorNeedsKey ? (
                <Link
                  to="/profile#ai-providers"
                  data-testid="start-add-key"
                  onClick={close}
                  className="mt-2 inline-block font-semibold text-accent-ink underline-offset-2 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
                >
                  Add a key in Profile
                </Link>
              ) : (
                <button
                  type="button"
                  onClick={tryAgain}
                  className="mt-2 font-semibold text-accent-ink underline-offset-2 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
                >
                  Try again
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
