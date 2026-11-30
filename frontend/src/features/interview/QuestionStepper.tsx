import type { Turn } from "../../lib/api";
import { isUnansweredTurn } from "./helpers";

interface Props {
  maxTurns: number;
  turns: Turn[];
  focusIndex: number;
  onSelect: (index: number) => void;
}

export default function QuestionStepper({ maxTurns, turns, focusIndex, onSelect }: Props) {
  return (
    <nav
      className="mt-3 -mx-1 flex min-w-0 w-full shrink-0 gap-1 overflow-x-auto overscroll-x-contain px-1 pb-1"
      aria-label="Question stepper"
    >
      {Array.from({ length: maxTurns }, (_, i) => {
        const n = i + 1;
        const turn = turns.find((t) => t.turn_index === n);
        const answered = !!turn && !isUnansweredTurn(turn);
        const isCurrent = n === focusIndex;
        const reachable = answered || isUnansweredTurn(turn);
        return (
          <button
            key={n}
            type="button"
            disabled={!reachable}
            onClick={() => reachable && onSelect(n)}
            aria-current={isCurrent ? "step" : undefined}
            className={`h-7 w-7 shrink-0 rounded-lg text-[11px] font-semibold tabular-nums transition sm:h-8 sm:w-8 sm:text-xs ${
              isCurrent
                ? "bg-accent text-white"
                : answered
                  ? "bg-accent-soft text-accent-strong hover:bg-accent-soft"
                  : "bg-stone-100 text-stone-400"
            } disabled:cursor-default disabled:opacity-50`}
          >
            {n}
          </button>
        );
      })}
    </nav>
  );
}
