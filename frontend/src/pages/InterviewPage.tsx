import { CodingWorkspace } from "../features/coding-workspace";
import { ApiError } from "../lib/api";
import ActionDock from "../features/interview/ActionDock";
import FinishExitConfirm from "../features/interview/FinishExitConfirm";
import InterviewHeader from "../features/interview/InterviewHeader";
import QuestionContent from "../features/interview/QuestionContent";
import QuestionStepper from "../features/interview/QuestionStepper";
import SessionError from "../features/interview/SessionError";
import { useInterviewSession } from "../features/interview/useInterviewSession";

export default function InterviewPage() {
  const c = useInterviewSession();

  if (c.session.isLoading) {
    return (
      <div className="grid flex-1 place-items-center px-4 text-sm text-stone-500">
        Loading session…
      </div>
    );
  }

  if (c.session.isError) {
    const message =
      c.session.error instanceof ApiError
        ? c.session.error.message
        : c.session.error instanceof Error
          ? c.session.error.message
          : "Could not load this interview session.";
    return (
      <SessionError
        message={message}
        trackId={c.trackId}
        onRetry={() => void c.session.refetch()}
      />
    );
  }

  const sess = c.session.data!.session;

  return (
    <div
      className="mx-auto flex min-h-0 w-full min-w-0 max-w-[1100px] flex-1 flex-col overflow-x-hidden px-3 py-3 sm:px-6 sm:py-4"
      data-testid="interview-session"
    >
      <InterviewHeader
        mode={sess.mode}
        personaName={sess.persona_name}
        practiceLabel={sess.practice_label}
        showCodingWorkspace={c.showCodingWorkspace}
        isGuided={c.isGuided}
        progressNum={c.progressNum}
        maxTurns={c.maxTurns}
        answeredCount={c.answeredCount}
        lengthPolicyVersion={sess.length_policy_version}
        statusLabel={c.statusLabel}
        minutesLeft={c.minutesLeft}
        interviewDone={c.interviewDone}
        exitPending={c.submit.isPending || c.finishEarly.isPending}
        onExit={() => c.setConfirmExit(true)}
      />

      <QuestionStepper
        maxTurns={c.maxTurns}
        turns={c.turns}
        focusIndex={c.focusIndex}
        onSelect={c.setViewTurnIndex}
      />

      {c.confirmExit && !c.interviewDone && (
        <FinishExitConfirm
          answeredCount={c.answeredCount}
          submitPending={c.submit.isPending}
          finishPending={c.finishEarly.isPending}
          finishError={
            c.finishEarly.isError
              ? c.finishEarly.error instanceof Error
                ? c.finishEarly.error.message
                : "Could not finish the assessment. Try again."
              : null
          }
          onConfirm={() => c.finishEarly.mutate()}
          onCancel={() => c.setConfirmExit(false)}
        />
      )}

      <div className="mt-3 flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto">
        {c.showCodingWorkspace && c.focusTurn ? (
          <CodingWorkspace
            key={c.focusTurn.turn_index}
            question={c.focusTurn.question}
            questionArea={c.focusTurn.question_area}
            turnIndex={c.focusTurn.turn_index}
            maxTurns={c.maxTurns}
            isGuided={c.isGuided}
            assistanceLevel={c.openAssistanceLevel}
            maxAssistanceLevel={c.assistMaxLevel}
            latestHelp={c.latestHint}
            assistError={c.assist.error instanceof Error ? c.assist.error.message : null}
            assistPending={c.assist.isPending}
            submitPending={c.submit.isPending}
            submitError={c.submit.error instanceof Error ? c.submit.error.message : null}
            onLeave={c.leaveSession}
            onDraftChange={c.setCodeDirty}
            onAssist={() => c.assist.mutate()}
            onSubmit={(payload) =>
              c.submit.mutate({
                answer: payload,
                turnIndex: c.focusTurn!.turn_index,
              })
            }
          />
        ) : c.focusTurn ? (
          <QuestionContent
            turn={c.focusTurn}
            maxTurns={c.maxTurns}
            focusKind={c.focusKind}
            isGuided={c.isGuided}
            answer={c.answer}
            setAnswer={c.setAnswer}
            submitPending={c.submit.isPending}
            submitError={c.submitErrorMessage}
            submitRetryable={c.submitRetryable}
            takingMoment={c.takingMoment}
            streamPreview={c.streamPreview}
            needsSubmitRetry={c.needsSubmitRetry}
            showStillEvaluating={c.showStillEvaluating}
            showFeedback={c.showFeedback}
            focusEvaluation={c.focusEvaluation}
            interviewDone={c.interviewDone}
            answeredCount={c.answeredCount}
            canSubmitAnswer={c.canSubmitAnswer}
            showCodingWorkspace={c.showCodingWorkspace}
            latestHint={c.latestHint}
            assistError={c.assist.error instanceof Error ? c.assist.error.message : null}
            onSubmit={c.sendText}
            onPasteText={c.recordPaste}
            onEditText={c.editAnswer}
          />
        ) : (
          <div className="rounded-lg border border-dashed border-stone-200 bg-stone-50 px-4 py-6 text-center text-sm text-stone-500">
            Preparing the next question…
            <button
              type="button"
              className="mt-2 block w-full text-accent-fg hover:underline"
              onClick={() => void c.session.refetch()}
            >
              Refresh
            </button>
          </div>
        )}
      </div>

      {!c.showCodingWorkspace && (
        <ActionDock
          canSubmitAnswer={c.canSubmitAnswer}
          hasAnswer={c.answer.trim().length > 0}
          submitPending={c.submit.isPending}
          canAssist={c.canAssist}
          assistPending={c.assist.isPending}
          openAssistanceLevel={c.openAssistanceLevel}
          assistMaxLevel={c.assistMaxLevel}
          isGuided={c.isGuided}
          canGoNext={c.canGoNext}
          interviewDone={c.interviewDone}
          trackId={c.trackId}
          sessionId={c.sessionId}
          onSubmit={c.sendText}
          onAssist={() => c.assist.mutate()}
          onNext={c.goNext}
          onLeave={c.leaveSession}
        />
      )}
    </div>
  );
}
