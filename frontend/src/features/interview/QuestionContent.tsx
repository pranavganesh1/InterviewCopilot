import EvaluationFeedback from "../../components/EvaluationFeedback";
import type { AssistanceResult, Turn, TurnEvaluation } from "../../lib/api";
import AnswerComposer from "./AnswerComposer";
import { isUnansweredTurn } from "./helpers";

interface Props {
  turn: Turn;
  maxTurns: number;
  focusKind: string;
  isGuided: boolean;
  answer: string;
  setAnswer: (value: string) => void;
  submitPending: boolean;
  submitError: string | null;
  needsSubmitRetry: boolean;
  showStillEvaluating: boolean;
  showFeedback: boolean;
  focusEvaluation: TurnEvaluation | undefined;
  interviewDone: boolean;
  answeredCount: number;
  canSubmitAnswer: boolean;
  showCodingWorkspace: boolean;
  latestHint: AssistanceResult["assistance"] | null;
  assistError: string | null;
  onSubmit: () => void;
}

export default function QuestionContent({
  turn,
  maxTurns,
  focusKind,
  isGuided,
  answer,
  setAnswer,
  submitPending,
  submitError,
  needsSubmitRetry,
  showStillEvaluating,
  showFeedback,
  focusEvaluation,
  interviewDone,
  answeredCount,
  canSubmitAnswer,
  showCodingWorkspace,
  latestHint,
  assistError,
  onSubmit,
}: Props) {
  return (
    <>
      <section className="shrink-0 rounded-lg border border-line bg-white p-4 sm:p-5">
        <div className="mb-2 flex flex-wrap items-center gap-2">
          <span className="rounded-md bg-stone-100 px-2 py-0.5 text-[11px] font-semibold tabular-nums text-stone-600">
            Q{turn.turn_index}/{maxTurns}
          </span>
          <span className="rounded-md bg-stone-100 px-2 py-0.5 text-[11px] font-medium text-stone-600">
            {turn.question_area}
          </span>
          {focusKind === "coding" && (
            <span className="rounded-md bg-stone-100 px-2 py-0.5 text-[10px] font-semibold uppercase text-stone-600">
              Coding
            </span>
          )}
          {turn.probe_label && (
            <span
              className="max-w-[14rem] truncate rounded-md bg-violet-50 px-2 py-0.5 text-[10px] font-semibold text-violet-700"
              title={turn.probe_label}
            >
              {turn.probe_label}
            </span>
          )}
          {canSubmitAnswer && (
            <span className="rounded-md bg-accent-soft px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-accent-strong">
              Current
            </span>
          )}
        </div>
        <p className="text-lg font-medium leading-relaxed text-ink sm:text-xl">
          {turn.question}
        </p>
        {(turn.objective || turn.project_name) && (
          <p className="mt-2 text-xs text-ink-soft">
            {[turn.project_name, turn.objective].filter(Boolean).join(" · ")}
          </p>
        )}
      </section>

      {!isUnansweredTurn(turn) && !needsSubmitRetry && (
        <section className="shrink-0 rounded-lg border border-line bg-page px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap text-ink sm:px-5">
          <p className="mb-1 text-[10px] font-semibold uppercase tracking-wide text-ink-faint">
            Your answer
          </p>
          {turn.answer}
        </section>
      )}

      {submitPending && (
        <div
          className="rounded-lg border border-dashed border-line bg-page px-4 py-3 text-sm text-ink-soft"
          data-testid="interview-evaluating"
        >
          {showStillEvaluating
            ? "Still evaluating… this can take a moment."
            : "Evaluating your answer… please wait."}
        </div>
      )}

      {showFeedback && focusEvaluation && (
        <EvaluationFeedback
          evaluation={focusEvaluation}
          questionIndex={turn.turn_index}
          coding={focusKind === "coding"}
        />
      )}
      {isGuided && showFeedback && turn.explanation && (
        <p className="rounded-md border border-line bg-page px-3 py-2 text-sm text-ink" data-testid="mcq-explanation">
          {turn.explanation}
        </p>
      )}

      {interviewDone && showFeedback && (
        <div className="rounded-lg border border-line p-4" data-testid="interview-complete">
          <p className="text-base font-semibold text-ink">Interview completed.</p>
          <p className="mt-1 text-sm text-ink-soft">
            You finished the question set ({answeredCount}/{maxTurns}).
            Feedback is pending — the report is generated asynchronously.
          </p>
        </div>
      )}

      {!showCodingWorkspace && canSubmitAnswer && (
        <div className="space-y-2" data-testid="assistance-panel">
          {(turn.assistance_events ?? []).map((event) => (
            <div key={event.assistance_event_id} className="rounded-lg border border-line bg-page p-3 text-sm text-ink">
              <p className="text-[10px] font-semibold uppercase tracking-wide text-ink-soft">
                {event.assistance_type} · level {event.level}
              </p>
              <p className="mt-1.5 whitespace-pre-wrap leading-relaxed">{event.content}</p>
            </div>
          ))}
          {latestHint &&
            !(turn.assistance_events ?? []).some(
              (e) => e.assistance_event_id === latestHint.assistance_event_id,
            ) && (
              <div className="rounded-lg border border-line bg-surface p-4 text-sm text-ink">
                <p className="text-xs font-semibold uppercase tracking-wide text-ink-soft">
                  {latestHint.assistance_type} · level {latestHint.level}
                </p>
                <p className="mt-2 whitespace-pre-wrap leading-relaxed">{latestHint.content}</p>
              </div>
            )}
        </div>
      )}

      {canSubmitAnswer && (
        <AnswerComposer
          turn={turn}
          answer={answer}
          setAnswer={setAnswer}
          maxTurns={maxTurns}
          isGuided={isGuided}
          submitPending={submitPending}
          needsSubmitRetry={needsSubmitRetry}
          onSubmit={onSubmit}
        />
      )}

      {submitError && (
        <p className="shrink-0 text-sm text-red-600">{submitError}</p>
      )}
      {!showCodingWorkspace && assistError && (
        <p className="shrink-0 text-sm text-red-600">{assistError}</p>
      )}
    </>
  );
}
