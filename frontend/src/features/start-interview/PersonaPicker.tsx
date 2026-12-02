import type { RefObject } from "react";
import { PERSONA_OPTIONS, type PersonaId } from "../../lib/personas";

interface Props {
  personaId: PersonaId;
  setPersonaId: (id: PersonaId) => void;
  requestBusy: boolean;
  panelRef: RefObject<HTMLDivElement | null>;
}

export default function PersonaPicker({
  personaId,
  setPersonaId,
  requestBusy,
  panelRef,
}: Props) {
  return (
    <div>
      <p id="persona-label" className="text-xs font-semibold uppercase tracking-wide text-ink-soft">
        Choose your interviewer
      </p>
      <div
        role="radiogroup"
        aria-labelledby="persona-label"
        className="mt-2 flex snap-x snap-mandatory gap-2 overflow-x-auto pb-1 [-ms-overflow-style:none] [scrollbar-width:none] sm:grid sm:grid-cols-2 sm:overflow-visible [&::-webkit-scrollbar]:hidden"
      >
        {PERSONA_OPTIONS.map((persona, index) => {
          const selected = personaId === persona.id;
          return (
            <button
              key={persona.id}
              type="button"
              role="radio"
              aria-checked={selected}
              data-persona-id={persona.id}
              disabled={requestBusy}
              tabIndex={selected ? 0 : -1}
              onClick={() => setPersonaId(persona.id)}
              onKeyDown={(event) => {
                const move =
                  event.key === "ArrowRight" || event.key === "ArrowDown"
                    ? 1
                    : event.key === "ArrowLeft" || event.key === "ArrowUp"
                      ? -1
                      : 0;
                if (event.key === " " || event.key === "Enter") {
                  event.preventDefault();
                  setPersonaId(persona.id);
                  return;
                }
                if (!move) return;
                event.preventDefault();
                const next =
                  PERSONA_OPTIONS[
                    (index + move + PERSONA_OPTIONS.length) % PERSONA_OPTIONS.length
                  ];
                setPersonaId(next.id);
                const nextBtn = panelRef.current?.querySelector<HTMLElement>(
                  `[data-persona-id="${next.id}"]`,
                );
                nextBtn?.focus();
              }}
              className={`min-w-[12.5rem] shrink-0 snap-start rounded-lg border p-3 text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:opacity-60 sm:min-w-0 ${
                selected
                  ? "border-accent bg-accent-soft"
                  : "border-line bg-surface hover:bg-page"
              }`}
            >
              <span className="flex items-start gap-2.5">
                <span
                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-xs font-bold text-white"
                  style={{ backgroundColor: persona.accent }}
                  aria-hidden="true"
                >
                  <svg viewBox="0 0 24 24" className="h-4 w-4" fill="currentColor">
                    <circle cx="12" cy="8" r="3.2" />
                    <path d="M5 19c0-3.4 3-5.5 7-5.5s7 2.1 7 5.5" />
                  </svg>
                  <span className="sr-only">{persona.initials}</span>
                </span>
                <span className="min-w-0">
                  <span className="block text-sm font-semibold text-ink">
                    {persona.name}
                  </span>
                  <span className="mt-0.5 block text-xs text-ink-soft">
                    {persona.description}
                  </span>
                  <span className="mt-1.5 flex flex-wrap gap-1">
                    {persona.tags.map((tag) => (
                      <span
                        key={tag}
                        className="rounded bg-surface/80 px-1.5 py-0.5 text-[10px] font-medium text-accent-ink ring-1 ring-accent/20"
                      >
                        {tag}
                      </span>
                    ))}
                  </span>
                </span>
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
