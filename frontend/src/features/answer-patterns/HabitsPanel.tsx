import type { Report } from "../../lib/api";

const LABELS: Record<string, string> = {
  no_example: "Add a concrete example",
  no_tradeoff: "Name the tradeoff",
  no_complexity: "State the time or space cost",
  rambling: "Answer in fewer words",
  hedging: "Commit to the claim",
  jargon_without_explanation: "Explain the jargon",
};

export function HabitsPanel({ habits }: { habits: Report["habits"] }) {
  const rows = habits ?? [];
  if (rows.length === 0) return null;
  return (
    <section className="rounded-lg border border-line bg-surface p-4 shadow-card" data-testid="habits">
      <h2 className="text-sm font-semibold text-ink">Habits to work on</h2>
      <ul className="mt-3 space-y-2">
        {rows.slice(0, 3).map((habit) => (
          <li key={habit.pattern} data-testid="habit-row">
            <p className="text-sm font-medium text-ink">{LABELS[habit.pattern] ?? habit.pattern}</p>
            <p className="text-xs text-ink-soft">
              {Math.round(habit.rate * 100)}% of {habit.opportunities} chances
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}
