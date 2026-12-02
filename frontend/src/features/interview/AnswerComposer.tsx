import type { Turn } from "../../lib/api";
import { isCodeFriendly } from "../coding-workspace";
import McqOptions from "./McqOptions";

interface Props {
  turn: Turn;
  answer: string;
  setAnswer: (value: string) => void;
  maxTurns: number;
  isGuided: boolean;
  submitPending: boolean;
  needsSubmitRetry: boolean;
  onSubmit: () => void;
  onPasteText: (text: string) => void;
  onEditText: (value: string) => void;
}

export default function AnswerComposer({
  turn,
  answer,
  setAnswer,
  maxTurns,
  isGuided,
  submitPending,
  needsSubmitRetry,
  onSubmit,
  onPasteText,
  onEditText,
}: Props) {
  if (turn.question_type === "mcq") {
    return (
      <McqOptions
        options={turn.options ?? []}
        selected={answer}
        onSelect={setAnswer}
        disabled={submitPending}
      />
    );
  }

  if (turn.question_type === "numeric") {
    return (
      <label className="flex min-w-0 items-center gap-2 rounded-lg border border-line bg-surface p-3">
        <input
          data-testid="numeric-answer"
          inputMode="decimal"
          value={answer}
          onChange={(e) => setAnswer(e.target.value)}
          disabled={submitPending}
          className="min-w-0 flex-1 rounded-md border border-stone-200 px-4 py-3 text-sm outline-none focus:border-accent"
        />
        {turn.unit && (
          <span data-testid="numeric-unit" className="shrink-0 text-sm text-stone-500">
            {turn.unit}
          </span>
        )}
      </label>
    );
  }

  const codeFriendly = isCodeFriendly(turn.question_type);
  return (
    <div
      data-testid="answer-composer"
      className="flex min-h-0 flex-1 flex-col rounded-lg border border-line bg-surface p-3 sm:p-4"
    >
      {needsSubmitRetry && (
        <p className="mb-2 shrink-0 rounded-md bg-amber-50 px-3 py-2 text-xs text-amber-900">
          Your answer was saved but not fully evaluated yet. Edit if
          needed, then submit again to continue.
        </p>
      )}
      {turn.scenario && (
        <p
          data-testid="case-scenario"
          className="mb-3 shrink-0 whitespace-pre-wrap rounded-md bg-amber-50 p-3 text-sm leading-relaxed text-amber-950"
        >
          {turn.scenario}
        </p>
      )}
      {turn.code_snippet && (
        <pre
          data-testid="code-snippet"
          className="mb-3 max-h-40 max-w-full shrink-0 overflow-x-auto overflow-y-auto palette-fixed rounded-md bg-stone-900 p-3 font-mono text-xs leading-relaxed text-stone-100"
        >
          {turn.code_snippet}
        </pre>
      )}
      <label className="mb-2 block shrink-0 text-xs font-medium uppercase tracking-wide text-stone-500">
        Your answer · Q{turn.turn_index}/{maxTurns}
      </label>
      {codeFriendly && (
        <label className="mb-2 flex shrink-0 items-center gap-2 text-xs text-stone-500">
          Language
          <select
            data-testid="answer-language"
            className="rounded-lg border border-stone-200 bg-surface px-2 py-1"
            defaultValue="python"
          >
            <option value="python">Python</option>
            <option value="java">Java</option>
            <option value="c">C</option>
          </select>
        </label>
      )}
      <textarea
        value={answer}
        onPaste={(event) => onPasteText(event.clipboardData.getData("text") || "")}
        onChange={(e) => onEditText(e.target.value)}
        onKeyDown={(e) => {
          if (!codeFriendly) return;
          if (e.key === "Tab") {
            e.preventDefault();
            const el = e.currentTarget;
            const start = el.selectionStart ?? answer.length;
            const next = `${answer.slice(0, start)}  ${answer.slice(el.selectionEnd ?? start)}`;
            setAnswer(next);
          }
        }}
        placeholder={
          isGuided
            ? "Type your answer… (optional hints available)"
            : "Type your answer… (no hints in strict mode!)"
        }
        className={`min-h-[8rem] w-full flex-1 resize-none rounded-md border border-line bg-surface px-4 py-3 text-base leading-relaxed outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20 sm:min-h-[10rem] ${
          codeFriendly ? "font-mono" : ""
        }`}
        disabled={submitPending}
      />
      <button
        type="button"
        onClick={onSubmit}
        disabled={submitPending || !answer.trim()}
        data-testid="submit-answer-inline"
        className="mt-3 w-full shrink-0 rounded-md bg-accent px-6 py-3 text-sm font-bold text-white hover:bg-accent-strong disabled:opacity-40 sm:w-auto"
      >
        {submitPending ? "Evaluating…" : "Submit Answer"}
      </button>
    </div>
  );
}
