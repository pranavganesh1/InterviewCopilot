import type { GoalOption } from "../types";

export function InterestPicker({
  options,
  draft,
  pending,
  highlightSkills,
  highlightProjects,
  onToggleInterest,
  onContinue,
}: {
  options: GoalOption[];
  draft: string[];
  pending?: boolean;
  highlightSkills: string[];
  highlightProjects: string[];
  onToggleInterest: (id: string) => void;
  onContinue: () => void;
}) {
  return (
    <>
      <p className="text-sm font-semibold text-ink">
        What would you like to prepare for?
      </p>
      {(highlightSkills.length > 0 || highlightProjects.length > 0) && (
        <p className="text-xs text-ink-soft">
          Based on your resume
          {highlightSkills.length ? ` (${highlightSkills.join(", ")})` : ""}
          {highlightProjects.length
            ? `${highlightSkills.length ? " and" : ""} projects like ${highlightProjects
              .map((p) => `“${p}”`)
              .join(", ")}`
            : ""}
          .
        </p>
      )}
      <p className="text-xs text-ink-soft">Select one or more focuses.</p>
      <div className="flex flex-wrap gap-2">
        {options.map((opt) => {
          const active = draft.includes(opt.id);
          return (
            <button
              key={opt.id}
              type="button"
              disabled={pending}
              data-testid={`goal-interest-${opt.id}`}
              onClick={() => onToggleInterest(opt.id)}
              className={`rounded-xl px-3 py-2.5 text-left text-xs font-medium shadow-sm transition ${active
                ? "bg-accent text-white shadow-md"
                : "bg-surface text-ink ring-1 ring-stone-200 hover:bg-accent-soft/50 hover:ring-accent"
                }`}
            >
              {opt.label}
            </button>
          );
        })}
      </div>
      <button
        type="button"
        disabled={pending || draft.length === 0}
        onClick={onContinue}
        className="rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white hover:bg-accent-strong disabled:opacity-40"
      >
        Continue
      </button>
    </>
  );
}
