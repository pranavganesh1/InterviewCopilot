export interface PathTurn {
  index: number;
  move: string | null;
  concept: string | null;
  question: string;
  coverage: string | null;
  override_reason: string | null;
  paste_count?: number;
  anomaly?: boolean;
}

export function ExplorationPath({ path }: { path: PathTurn[] }) {
  return (
    <ol className="mt-3 space-y-3 border-l border-stone-200 pl-4" data-testid="exploration-path">
      {path.map((turn) => (
        <li key={turn.index} className="relative">
          <span className="absolute -left-[1.35rem] top-1 h-2.5 w-2.5 rounded-full bg-stone-400" />
          <p className="text-xs font-semibold uppercase tracking-wide text-stone-500">
            {turn.move ?? "turn"} · {turn.concept ?? "concept"}
          </p>
          <p className="mt-1 text-sm text-stone-800">{turn.question}</p>
          <div className="mt-1 flex flex-wrap gap-2 text-xs">
            {turn.coverage && (
              <span className="rounded-md bg-stone-100 px-1.5 py-0.5 text-stone-700">{turn.coverage}</span>
            )}
            {turn.override_reason && (
              <span className="text-amber-800">Override: {turn.override_reason}</span>
            )}
            {(turn.paste_count ?? 0) > 0 && (
              <span data-testid="integrity-paste">Paste {turn.paste_count}</span>
            )}
            {turn.anomaly && <span data-testid="integrity-anomaly">Anomaly</span>}
          </div>
        </li>
      ))}
    </ol>
  );
}
