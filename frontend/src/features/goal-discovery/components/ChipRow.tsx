import type { GoalOption } from "../types";

export function ChipRow({
  items,
  activeValues,
  pending,
  onToggle,
  activeClass = "bg-accent text-white",
}: {
  items: GoalOption[];
  activeValues: string[];
  pending?: boolean;
  onToggle: (id: string) => void;
  activeClass?: string;
}) {
  if (!items.length) return null;
  return (
    <div className="mt-1.5 flex flex-wrap gap-1.5">
      {items.map((item) => {
        const active = activeValues.includes(item.id);
        return (
          <button
            key={item.id}
            type="button"
            disabled={pending}
            title={item.subtitle || item.label}
            onClick={() => onToggle(item.id)}
            className={`rounded-md px-2.5 py-1 text-left text-xs transition ${active ? activeClass : "bg-surface text-ink ring-1 ring-stone-200 hover:ring-accent"
              }`}
          >
            <span className="font-medium">{item.label}</span>
            {item.subtitle ? (
              <span
                className={`mt-0.5 block text-[10px] ${active ? "text-white/80" : "text-ink-faint"
                  }`}
              >
                {item.subtitle}
              </span>
            ) : null}
          </button>
        );
      })}
    </div>
  );
}
