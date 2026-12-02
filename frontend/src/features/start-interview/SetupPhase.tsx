import type { RefObject } from "react";
import type { PersonaId } from "../../lib/personas";
import PersonaPicker from "./PersonaPicker";
import { durationLabel, PRESETS, type Mode } from "./helpers";

interface Props {
  isBriefAuthoring: boolean;
  mode: Mode;
  setMode: (mode: Mode) => void;
  guidedAvailable: boolean;
  strictCompleted: number;
  personaId: PersonaId;
  setPersonaId: (id: PersonaId) => void;
  requestBusy: boolean;
  panelRef: RefObject<HTMLDivElement | null>;
  useResume: boolean;
  setUseResume: (value: boolean) => void;
  defenseMode: boolean;
  setDefenseMode: (value: boolean) => void;
  focusWeak: boolean;
  setFocusWeak: (value: boolean) => void;
  vaultReady: boolean;
  projectReady: boolean;
  weakReady: boolean;
  duration: number;
  setDuration: (value: number) => void;
  custom: string;
  setCustom: (value: string) => void;
  useCustom: boolean;
  setUseCustom: (value: boolean) => void;
  startMinutes: number | null;
  starting: boolean;
  startPending: boolean;
  onStart: () => void;
}

export default function SetupPhase({
  isBriefAuthoring,
  mode,
  setMode,
  guidedAvailable,
  strictCompleted,
  personaId,
  setPersonaId,
  requestBusy,
  panelRef,
  useResume,
  setUseResume,
  defenseMode,
  setDefenseMode,
  focusWeak,
  setFocusWeak,
  vaultReady,
  projectReady,
  weakReady,
  duration,
  setDuration,
  custom,
  setCustom,
  useCustom,
  setUseCustom,
  startMinutes,
  starting,
  startPending,
  onStart,
}: Props) {
  return (
    <div className="space-y-5">
      {isBriefAuthoring && (
        <div className="flex items-center gap-3 rounded-lg border border-amber-200 bg-amber-50 p-3.5 text-amber-900">
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-amber-600 border-t-transparent shrink-0" />
          <div className="text-sm">
            <p className="font-semibold">Generating interview brief…</p>
            <p className="text-xs text-amber-800 mt-0.5">
              The AI is preparing competencies and questions (takes ~30s). The start button will activate as soon as it is ready.
            </p>
          </div>
        </div>
      )}
      <div className="grid gap-2 sm:grid-cols-2">
        <button
          type="button"
          data-autofocus
          aria-pressed={mode === "strict"}
          onClick={() => setMode("strict")}
          className={`rounded-lg border p-3 text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent ${
            mode === "strict"
              ? "border-accent bg-accent-soft"
              : "border-line bg-surface hover:bg-page"
          }`}
        >
          <span className="block text-sm font-semibold text-ink">Strict</span>
          <span className="mt-1 block text-xs text-ink-soft">No hints, scored at the end</span>
        </button>
        <button
          type="button"
          aria-pressed={mode === "guided"}
          disabled={!guidedAvailable}
          onClick={() => setMode("guided")}
          className={`rounded-lg border p-3 text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:cursor-not-allowed disabled:opacity-60 ${
            mode === "guided"
              ? "border-accent bg-accent-soft"
              : "border-line bg-surface"
          }`}
        >
          <span className="flex items-center gap-1.5 text-sm font-semibold text-ink">
            {!guidedAvailable && (
              <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="currentColor" aria-hidden="true">
                <path d="M12 2a5 5 0 0 0-5 5v3H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8a2 2 0 0 0-2-2h-1V7a5 5 0 0 0-5-5Zm-3 8V7a3 3 0 1 1 6 0v3H9Z" />
              </svg>
            )}
            Guided
          </span>
          <span className="mt-1 block text-xs text-ink-soft">
            {guidedAvailable
              ? "Hints and coaching"
              : `Guided unlocks after 3 strict interviews (${strictCompleted} of 3 done).`}
          </span>
        </button>
      </div>
      <PersonaPicker
        personaId={personaId}
        setPersonaId={setPersonaId}
        requestBusy={requestBusy}
        panelRef={panelRef}
      />
      <div className="space-y-3 rounded-lg border border-line bg-page/60 p-3">
        <label className="flex items-start gap-2.5 text-sm text-ink">
          <input
            type="checkbox"
            className="mt-0.5"
            checked={useResume}
            disabled={!vaultReady || requestBusy}
            onChange={(e) => {
              setUseResume(e.target.checked);
              if (!e.target.checked) setDefenseMode(false);
            }}
          />
          <span>
            <span className="font-semibold">Use my resume and projects</span>
            <span className="mt-0.5 block text-xs text-ink-soft">
              {vaultReady
                ? "Ask Socratic questions about your vault projects and skills."
                : "Add a project or skill in onboarding to enable this."}
            </span>
          </span>
        </label>
        <label className="flex items-start gap-2.5 text-sm text-ink">
          <input
            type="checkbox"
            className="mt-0.5"
            data-testid="defend-projects"
            checked={defenseMode}
            disabled={!projectReady || requestBusy}
            onChange={(e) => {
              setDefenseMode(e.target.checked);
              if (e.target.checked) setUseResume(true);
            }}
          />
          <span>
            <span className="font-semibold">Defend my projects</span>
            <span className="mt-0.5 block text-xs text-ink-soft">
              {projectReady
                ? "Architecture, trade-offs, ownership, and results from your Profile Vault projects."
                : "Add a project in Profile Vault to enable project defense."}
            </span>
          </span>
        </label>
        <label className="flex items-start gap-2.5 text-sm text-ink">
          <input
            type="checkbox"
            className="mt-0.5"
            checked={focusWeak}
            disabled={!weakReady || requestBusy}
            onChange={(e) => setFocusWeak(e.target.checked)}
          />
          <span>
            <span className="font-semibold">Focus on weak areas</span>
            <span className="mt-0.5 block text-xs text-ink-soft">
              {weakReady
                ? "About 30% of questions re-test concepts you struggled with."
                : "Complete an interview first to unlock weakness focus."}
            </span>
          </span>
        </label>
      </div>
      <div>
        <p className="text-xs font-semibold uppercase tracking-wide text-ink-soft">
          Interview duration
        </p>
        <div className="mt-2 flex flex-wrap gap-2">
          {PRESETS.map((minutes) => (
            <button
              key={minutes}
              type="button"
              onClick={() => {
                setUseCustom(false);
                setCustom("");
                setDuration(minutes);
              }}
              className={`rounded-md border px-3 py-2 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent ${
                !useCustom && duration === minutes
                  ? "border-accent bg-accent-soft text-accent-ink"
                  : "border-line text-ink-soft hover:bg-page"
              }`}
            >
              {durationLabel(minutes)}
            </button>
          ))}
          <button
            type="button"
            onClick={() => setUseCustom(true)}
            className={`rounded-md border px-3 py-2 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent ${
              useCustom
                ? "border-accent bg-accent-soft text-accent-ink"
                : "border-line text-ink-soft hover:bg-page"
            }`}
          >
            Custom
          </button>
        </div>
        {useCustom && (
          <input
            type="number"
            min={15}
            max={240}
            inputMode="numeric"
            aria-label="Custom duration in minutes"
            placeholder="15–240"
            value={custom}
            onChange={(event) => setCustom(event.target.value)}
            className="mt-2 w-28 rounded-md border border-line px-3 py-2 text-sm text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
          />
        )}
      </div>
      <button
        type="button"
        disabled={requestBusy || startMinutes == null || isBriefAuthoring}
        onClick={onStart}
        className="inline-flex w-full items-center justify-center gap-2 rounded-md bg-accent py-3 text-sm font-semibold text-white hover:bg-accent-strong disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
      >
        {(startPending || starting || isBriefAuthoring) && (
          <span className="h-4 w-4 motion-safe:animate-spin rounded-full border-2 border-white/40 border-t-white" />
        )}
        {isBriefAuthoring ? "Preparing brief…" : "Start interview"}
      </button>
    </div>
  );
}
