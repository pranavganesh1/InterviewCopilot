import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CodingWorkspace } from "../features/coding-workspace";
import { StreamingText, submitViaStream } from "../features/streaming";
import EvaluationFeedback from "../components/EvaluationFeedback";
import {
  ApiError,
  api,
  type AssistanceResult,
  type SessionInfo,
  type Turn,
  type TurnEvaluation,
  type TurnResult,
} from "../lib/api";
import { requestLeave, setLeaveGuard } from "../lib/leaveGuard";
import { isTurnRetryable, withTurnRetry } from "../lib/turnRetry";
import { isCodeFriendly, resolveKind } from "../features/coding-workspace";

const DEFAULT_MAX_TURNS = 15;

type SessionPayload = { session: SessionInfo; turns: Turn[] };

function mergeSubmitIntoCache(
  old: SessionPayload | undefined,
  vars: { answer: string; turnIndex: number },
  d: TurnResult,
): SessionPayload | undefined {
  if (!old) return old;
  const turns = old.turns.map((t) =>
    t.turn_index === vars.turnIndex
      ? { ...t, answer: vars.answer, evaluation: d.evaluation }
      : t,
  );
  if (d.turn && !turns.some((t) => t.turn_index === d.turn!.turn_index)) {
    turns.push({ ...d.turn, answer: d.turn.answer ?? null });
  }
  return {
    session: {
      ...old.session,
      status: d.completed ? "completed" : old.session.status,
    },
    turns,
  };
}

export default function InterviewPage() {
  const { trackId, sessionId } = useParams();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [answer, setAnswer] = useState("");
  const [takingMoment, setTakingMoment] = useState(false);
  const [codeDirty, setCodeDirty] = useState(false);
  const [completed, setCompleted] = useState(false);
  const [confirmExit, setConfirmExit] = useState(false);
  const [latestHint, setLatestHint] = useState<AssistanceResult["assistance"] | null>(
    null,
  );
  const [reportedMaxLevel, setReportedMaxLevel] = useState<number | null>(null);
  const [lastEvaluation, setLastEvaluation] = useState<{
    turnIndex: number;
    evaluation: TurnEvaluation;
  } | null>(null);
  /** Which turn is on screen; null = follow the live open question. */
  const [viewTurnIndex, setViewTurnIndex] = useState<number | null>(null);
  const [stillEvaluating, setStillEvaluating] = useState(false);

  const session = useQuery({
    queryKey: ["session", sessionId],
    queryFn: () => api<SessionPayload>(`/sessions/${sessionId}`),
  });

  // Ticking clock for the timed-interview display (M9.2).
  const [now, setTick] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setTick(Date.now()), 30000);
    return () => clearInterval(t);
  }, []);

  // Quiet time-remaining display (presentation only — the backend enforces
  // the actual deadline). Final 5 minutes turn the text red.
  const minutesLeft = (() => {
    const sess = session.data?.session;
    if (!sess || !sess.created_at || !sess.duration_minutes) return null;
    const end = new Date(sess.created_at).getTime() + sess.duration_minutes * 60_000;
    return Math.max(0, Math.round((end - now) / 60_000));
  })();

  const [streamPreview, setStreamPreview] = useState("");
  const timing = useRef({
    paste_count: 0,
    chars_pasted: 0,
    shownAt: Date.now(),
    firstKey: 0,
  });
  const integrityBody = () => ({
    paste_count: timing.current.paste_count,
    chars_pasted: timing.current.chars_pasted,
    ms_to_first_key: timing.current.firstKey,
    ms_to_submit: Date.now() - timing.current.shownAt,
  });
  const submit = useMutation({
    mutationFn: async (payload: { answer: string; turnIndex: number }) => {
      setStreamPreview("");
      const integrity = integrityBody();
      const streamed = await submitViaStream<TurnResult>(
        `/sessions/${sessionId}/turns/stream`,
        { answer: payload.answer, integrity },
        (token) => setStreamPreview((current) => current + token),
      );
      if (streamed) return streamed;
      return withTurnRetry(
        () =>
          api<TurnResult>(`/sessions/${sessionId}/turns`, {
            method: "POST",
            body: JSON.stringify({ answer: payload.answer, integrity }),
          }),
        () => setTakingMoment(true),
      );
    },
    onSuccess: (d, vars) => {
      setTakingMoment(false);
      setLastEvaluation({
        turnIndex: vars.turnIndex,
        evaluation: d.evaluation,
      });
      // Stay on this question so feedback + Next are visible (one screen at a time).
      setViewTurnIndex(vars.turnIndex);
      if (d.completed) setCompleted(true);
      setLatestHint(null);
      setReportedMaxLevel(null);
      setAnswer("");
      qc.setQueryData<SessionPayload>(["session", sessionId], (old) =>
        mergeSubmitIntoCache(old, vars, d),
      );
      void session.refetch();
    },
    onError: () => setTakingMoment(false),
  });

  useEffect(() => {
    if (!submit.isPending) {
      setStillEvaluating(false);
      return;
    }
    const t = window.setTimeout(() => setStillEvaluating(true), 12_000);
    return () => window.clearTimeout(t);
  }, [submit.isPending]);

  const assist = useMutation({
    mutationFn: () =>
      api<AssistanceResult>(`/sessions/${sessionId}/assistance`, {
        method: "POST",
      }),
    onSuccess: (d) => {
      setLatestHint(d.assistance);
      setReportedMaxLevel(d.max_level || 3);
      session.refetch();
    },
  });

  const finishEarly = useMutation({
    mutationFn: () =>
      api<{ session: SessionInfo }>(`/sessions/${sessionId}/complete`, {
        method: "POST",
      }),
    onSuccess: () => {
      setCompleted(true);
      setConfirmExit(false);
      qc.setQueryData<SessionPayload>(["session", sessionId], (old) =>
        old
          ? {
              ...old,
              session: { ...old.session, status: "completed" },
            }
          : old,
      );
      navigate(`/tracks/${trackId}/report/${sessionId}`);
    },
  });

  const turns = session.data?.turns ?? [];
  const interviewDone =
    completed || session.data?.session.status === "completed";
  const guardActive = !!session.data && !interviewDone;
  const finishRef = useRef(finishEarly.mutateAsync);

  useEffect(() => {
    finishRef.current = finishEarly.mutateAsync;
    if (!guardActive || !sessionId) {
      setLeaveGuard(null);
      return;
    }
    setLeaveGuard({
      active: true,
      dirty: answer.trim().length > 0 || codeDirty,
      timed: (session.data?.session.duration_minutes ?? 0) > 0,
      finish: () => finishRef.current().then(() => undefined),
      // Navigation is handled by LeaveGuardProvider after a successful abort.
      abort: async () => {
        await api(`/sessions/${sessionId}/abort`, { method: "POST" });
      },
    });
  }, [
    guardActive,
    answer,
    codeDirty,
    session.data?.session.duration_minutes,
    finishEarly.mutateAsync,
    sessionId,
  ]);

  useEffect(() => () => setLeaveGuard(null), []);

  const leaveSession = (source: HTMLElement) => {
    const href = `/tracks/${trackId}`;
    if (!requestLeave({ kind: "href", href, focus: source })) navigate(href);
  };
  const isGuided = session.data?.session.mode === "guided";
  const isUnanswered = (t: Turn | null | undefined) =>
    !!t && (t.answer === null || t.answer === undefined || t.answer === "");
  const openQuestion = [...turns].reverse().find((t) => isUnanswered(t));
  const latestTurn = turns.length ? turns[turns.length - 1] : null;
  const maxTurns = session.data?.session.max_turns ?? DEFAULT_MAX_TURNS;
  const answeredCount = turns.filter((t) => !isUnanswered(t)).length;

  const focusIndex =
    viewTurnIndex ??
    openQuestion?.turn_index ??
    latestTurn?.turn_index ??
    1;
  const focusTurn =
    turns.find((t) => t.turn_index === focusIndex) ?? openQuestion ?? null;
  useEffect(() => {
    timing.current = { paste_count: 0, chars_pasted: 0, shownAt: Date.now(), firstKey: 0 };
  }, [focusTurn?.turn_index]);

  const awaitingAnswer =
    !interviewDone && !!focusTurn && isUnanswered(focusTurn);
  // Answer was saved but evaluation / next question never landed (e.g. LLM
  // failure after persist). Backend allows retrying the same turn — show Submit.
  const needsSubmitRetry =
    !interviewDone &&
    !!focusTurn &&
    !!latestTurn &&
    focusTurn.turn_index === latestTurn.turn_index &&
    !isUnanswered(focusTurn) &&
    !focusTurn.evaluation &&
    !openQuestion;
  const canSubmitAnswer = awaitingAnswer || needsSubmitRetry;
  const openAssistanceLevel = focusTurn?.assistance_level ?? 0;
  const focusKind = focusTurn
    ? resolveKind(focusTurn, session.data?.session.domain_profile)
    : "text";
  const assistMaxLevel =
    reportedMaxLevel ?? (focusKind === "coding" ? 5 : 3);
  const canAssist =
    isGuided &&
    canSubmitAnswer &&
    openAssistanceLevel < assistMaxLevel &&
    !submit.isPending;
  const showCodingWorkspace = canSubmitAnswer && focusKind === "coding";

  const focusEvaluation =
    focusTurn?.evaluation ??
    (lastEvaluation && lastEvaluation.turnIndex === focusTurn?.turn_index
      ? lastEvaluation.evaluation
      : undefined);
  const showFeedback =
    !!focusTurn &&
    !isUnanswered(focusTurn) &&
    !!focusEvaluation &&
    !needsSubmitRetry;

  const progressNum = interviewDone
    ? answeredCount
    : (openQuestion?.turn_index ?? (answeredCount || focusIndex));
  const statusLabel = interviewDone
    ? "Completed"
    : submit.isPending
      ? "Evaluating"
      : canSubmitAnswer
        ? "Awaiting answer"
        : showFeedback
          ? "Feedback ready"
          : "In progress";

  const canGoNext =
    !!focusTurn &&
    !isUnanswered(focusTurn) &&
    !needsSubmitRetry &&
    !submit.isPending &&
    (interviewDone || !!openQuestion);

  // Prefill the composer when recovering a stuck saved answer.
  useEffect(() => {
    if (!needsSubmitRetry || !focusTurn?.answer) return;
    setAnswer((prev) => (prev.trim() ? prev : String(focusTurn.answer)));
  }, [needsSubmitRetry, focusTurn?.turn_index, focusTurn?.answer]);

  const sendText = () => {
    const a = answer.trim();
    if (!a || submit.isPending || !canSubmitAnswer || !focusTurn) return;
    submit.mutate({ answer: a, turnIndex: focusTurn.turn_index });
  };

  const goNext = () => {
    if (interviewDone) {
      navigate(`/tracks/${trackId}/report/${sessionId}`);
      return;
    }
    if (openQuestion) {
      setViewTurnIndex(openQuestion.turn_index);
      setAnswer("");
      setLatestHint(null);
    }
  };

  if (session.isLoading) {
    return (
      <div className="grid flex-1 place-items-center px-4 text-sm text-stone-500">
        Loading session…
      </div>
    );
  }

  if (session.isError) {
    const message =
      session.error instanceof ApiError
        ? session.error.message
        : session.error instanceof Error
          ? session.error.message
          : "Could not load this interview session.";
    return (
      <div
        className="mx-auto flex min-h-0 w-full max-w-lg flex-1 flex-col items-stretch justify-center gap-4 px-4 py-8"
        data-testid="interview-session-error"
      >
        <div
          role="alert"
          className="rounded-lg border border-red-200 bg-red-50 px-4 py-4 text-sm text-red-800"
        >
          <p className="font-semibold text-red-900">Couldn’t load this interview</p>
          <p className="mt-1 text-red-800/90">{message}</p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            data-testid="interview-session-retry"
            onClick={() => void session.refetch()}
            className="inline-flex min-h-11 items-center justify-center rounded-md bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-strong"
          >
            Retry
          </button>
          <Link
            to={trackId ? `/tracks/${trackId}` : "/"}
            data-testid="interview-session-back"
            className="text-sm font-medium text-accent hover:underline"
          >
            ← Back to track
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div
      className="mx-auto flex min-h-0 w-full min-w-0 max-w-[1100px] flex-1 flex-col overflow-x-hidden px-3 py-3 sm:px-6 sm:py-4"
      data-testid="interview-session"
    >
      {/* Top bar: title + progress + exit */}
      <div className="flex shrink-0 flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <p className="text-xs font-medium uppercase tracking-wide text-accent">
              {session.data?.session.mode} interview
            </p>
            {session.data?.session.persona_name && (
              <span
                className="rounded-md border border-accent/30 bg-accent-soft px-2 py-0.5 text-[11px] font-medium text-accent-strong"
                data-testid="persona-badge"
              >
                Interviewer: {session.data.session.persona_name}
              </span>
            )}
          </div>
          <h1 className="text-lg font-semibold tracking-tight sm:text-xl">
            Interview session
          </h1>
          {session.data?.session.practice_label && (
            <p
              className="mt-1 max-w-full text-xs font-medium text-amber-800"
              data-testid="practice-label"
            >
              {session.data.session.practice_label}
            </p>
          )}
          <p className="mt-0.5 hidden text-sm text-stone-500 sm:block">
            {showCodingWorkspace
              ? "Write your own solution, then submit for evaluation."
              : isGuided
                ? "Answer one question at a time — live feedback is on."
                : "Answer one question at a time. Your full evaluation arrives in the final report."}
          </p>
        </div>
        <div className="flex flex-wrap items-center justify-end gap-2">
          <div
            className="rounded-md border border-line bg-page px-3 py-1.5 text-right sm:min-w-[9rem] sm:py-2"
            aria-label={`Question progress ${progressNum} of ${maxTurns}`}
          >
            <p className="text-[10px] font-medium uppercase tracking-wide text-ink-soft">
              Progress
            </p>
            <p className="text-base font-semibold tabular-nums text-ink sm:text-lg">
              {progressNum}
              <span className="text-sm font-medium text-ink-faint">
                /{maxTurns}
              </span>
            </p>
            <p className="text-[11px] font-medium text-ink-soft">
              {statusLabel}
            </p>
            {minutesLeft != null && (
              <p
                className={`text-[11px] font-medium tabular-nums ${
                  minutesLeft <= 5 ? "text-red-600" : "text-ink-faint"
                }`}
              >
                {minutesLeft <= 0 ? "Time is up" : `${minutesLeft} min left`}
              </p>
            )}
          </div>
          {!interviewDone && (
            <button
              type="button"
              data-testid="finish-assessment-exit"
              onClick={() => setConfirmExit(true)}
              disabled={submit.isPending || finishEarly.isPending}
              className="rounded-md border border-rose-200 bg-white px-3 py-2 text-sm font-semibold text-rose-700 hover:bg-rose-50 disabled:opacity-40"
            >
              <span className="sm:hidden">Finish & Exit</span>
              <span className="hidden sm:inline">Finish Assessment & Exit</span>
            </button>
          )}
        </div>
      </div>

      {!interviewDone && minutesLeft != null && minutesLeft <= 0 && (
        <div
          className="mt-3 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800"
          data-testid="interview-deadline-passed"
          role="status"
        >
          The interview deadline has passed. Finish &amp; Exit to save your progress —
          new answers cannot be submitted.
        </div>
      )}

      <div
        className="h-1 shrink-0 overflow-hidden rounded-full bg-line"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={maxTurns}
        aria-valuenow={answeredCount}
        aria-label="Answered questions"
      >
        <div
          className="h-full rounded-full bg-accent transition-all"
          style={{
            width: `${Math.round((answeredCount / Math.max(1, maxTurns)) * 100)}%`,
          }}
        />
      </div>

      {/* Question stepper */}
      <nav
        className="mt-3 -mx-1 flex min-w-0 w-full shrink-0 gap-1 overflow-x-auto overscroll-x-contain px-1 pb-1"
        aria-label="Question stepper"
      >
        {Array.from({ length: maxTurns }, (_, i) => {
          const n = i + 1;
          const turn = turns.find((t) => t.turn_index === n);
          const answered = !!turn && !isUnanswered(turn);
          const isCurrent = n === focusIndex;
          const reachable = answered || isUnanswered(turn);
          return (
            <button
              key={n}
              type="button"
              disabled={!reachable}
              onClick={() => reachable && setViewTurnIndex(n)}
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

      {confirmExit && !interviewDone && (
        <div
          className="mt-3 shrink-0 rounded-lg border border-rose-200 bg-rose-50 p-4 sm:p-5"
          role="dialog"
          aria-labelledby="finish-exit-title"
          data-testid="finish-exit-confirm"
        >
          <p id="finish-exit-title" className="text-sm font-semibold text-rose-950">
            Finish Assessment & Exit
          </p>
          <p className="mt-2 text-sm leading-relaxed text-rose-900/90">
            Are you sure you want to finish this assessment and exit? Your
            submitted answers will be evaluated and your final feedback report
            will be generated.
          </p>
          {answeredCount === 0 && (
            <p className="mt-2 text-xs text-rose-800">
              You have not submitted any answers yet. The report will note that
              no questions were answered.
            </p>
          )}
          {finishEarly.isError && (
            <p className="mt-2 text-sm text-red-700">
              {finishEarly.error instanceof Error
                ? finishEarly.error.message
                : "Could not finish the assessment. Try again."}
            </p>
          )}
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="button"
              data-testid="confirm-finish-exit"
              disabled={submit.isPending || finishEarly.isPending}
              onClick={() => finishEarly.mutate()}
              className="rounded-md bg-rose-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-rose-800 disabled:opacity-40"
            >
              {finishEarly.isPending
                ? "Finishing…"
                : submit.isPending
                  ? "Wait for evaluation…"
                  : "Yes, finish & exit"}
            </button>
            <button
              type="button"
              onClick={() => setConfirmExit(false)}
              disabled={finishEarly.isPending}
              className="rounded-md border border-stone-200 bg-white px-4 py-2.5 text-sm font-medium text-stone-700 hover:bg-stone-50"
            >
              Keep answering
            </button>
          </div>
        </div>
      )}

      {/* Main content fills remaining height */}
      <div className="mt-3 flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto">
        {showCodingWorkspace && focusTurn ? (
          <CodingWorkspace
            key={focusTurn.turn_index}
            question={focusTurn.question}
            questionArea={focusTurn.question_area}
            turnIndex={focusTurn.turn_index}
            maxTurns={maxTurns}
            isGuided={isGuided}
            assistanceLevel={openAssistanceLevel}
            maxAssistanceLevel={assistMaxLevel}
            latestHelp={latestHint}
            assistError={
              assist.error instanceof Error ? assist.error.message : null
            }
            assistPending={assist.isPending}
            submitPending={submit.isPending}
            submitError={
              submit.error instanceof Error ? submit.error.message : null
            }
            onLeave={leaveSession}
            onDraftChange={setCodeDirty}
            onAssist={() => assist.mutate()}
            onSubmit={(payload) =>
              submit.mutate({
                answer: payload,
                turnIndex: focusTurn.turn_index,
              })
            }
          />
        ) : focusTurn ? (
          <>
            <section className="shrink-0 rounded-lg border border-line bg-white p-4 sm:p-5">
              <div className="mb-2 flex flex-wrap items-center gap-2">
                <span className="rounded-md bg-stone-100 px-2 py-0.5 text-[11px] font-semibold tabular-nums text-stone-600">
                  Q{focusTurn.turn_index}/{maxTurns}
                </span>
                <span className="rounded-md bg-stone-100 px-2 py-0.5 text-[11px] font-medium text-stone-600">
                  {focusTurn.question_area}
                </span>
                {focusKind === "coding" && (
                  <span className="rounded-md bg-stone-100 px-2 py-0.5 text-[10px] font-semibold uppercase text-stone-600">
                    Coding
                  </span>
                )}
                {focusTurn.probe_label && (
                  <span
                    className="max-w-[14rem] truncate rounded-md bg-violet-50 px-2 py-0.5 text-[10px] font-semibold text-violet-700"
                    title={focusTurn.probe_label}
                  >
                    {focusTurn.probe_label}
                  </span>
                )}
                {canSubmitAnswer && (
                  <span className="rounded-md bg-accent-soft px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-accent-strong">
                    Current
                  </span>
                )}
              </div>
              <p className="text-lg font-medium leading-relaxed text-ink sm:text-xl">
                {focusTurn.question}
                <StreamingText text={streamPreview} />
              </p>
              {(focusTurn.objective || focusTurn.project_name) && (
                <p className="mt-2 text-xs text-ink-soft">
                  {[focusTurn.project_name, focusTurn.objective]
                    .filter(Boolean)
                    .join(" · ")}
                </p>
              )}
            </section>

            {!isUnanswered(focusTurn) && !needsSubmitRetry && (
              <section className="shrink-0 rounded-lg border border-line bg-page px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap text-ink sm:px-5">
                <p className="mb-1 text-[10px] font-semibold uppercase tracking-wide text-ink-faint">
                  Your answer
                </p>
                {focusTurn.answer}
              </section>
            )}

            {submit.isPending && (
              <div
                className="rounded-lg border border-dashed border-line bg-page px-4 py-3 text-sm text-ink-soft"
                data-testid="interview-evaluating"
              >
                {takingMoment
                  ? "Taking a moment…"
                  : stillEvaluating
                    ? "Still evaluating… this can take a moment."
                    : "Evaluating your answer… please wait."}
              </div>
            )}

            {showFeedback && focusEvaluation && (
              <EvaluationFeedback
                evaluation={focusEvaluation}
                questionIndex={focusTurn.turn_index}
                coding={focusKind === "coding"}
              />
            )}
            {isGuided && showFeedback && focusTurn.explanation && (
              <p className="rounded-md border border-line bg-page px-3 py-2 text-sm text-ink" data-testid="mcq-explanation">
                {focusTurn.explanation}
              </p>
            )}

            {interviewDone && showFeedback && (
              <div
                className="rounded-lg border border-line p-4"
                data-testid="interview-complete"
              >
                <p className="text-base font-semibold text-ink">
                  Interview completed.
                </p>
                <p className="mt-1 text-sm text-ink-soft">
                  You finished the question set ({answeredCount}/{maxTurns}).
                  Feedback is pending — the report is generated asynchronously.
                </p>
              </div>
            )}

            {!showCodingWorkspace && canSubmitAnswer && (
              <div className="space-y-2" data-testid="assistance-panel">
                {(focusTurn.assistance_events ?? []).map((event) => (
                  <div
                    key={event.assistance_event_id}
                    className="rounded-lg border border-line bg-page p-3 text-sm text-ink"
                  >
                    <p className="text-[10px] font-semibold uppercase tracking-wide text-ink-soft">
                      {event.assistance_type} · level {event.level}
                    </p>
                    <p className="mt-1.5 whitespace-pre-wrap leading-relaxed">
                      {event.content}
                    </p>
                  </div>
                ))}
                {latestHint &&
                  !(focusTurn.assistance_events ?? []).some(
                    (e) => e.assistance_event_id === latestHint.assistance_event_id,
                  ) && (
                    <div className="rounded-lg border border-line bg-surface p-4 text-sm text-ink">
                      <p className="text-xs font-semibold uppercase tracking-wide text-ink-soft">
                        {latestHint.assistance_type} · level {latestHint.level}
                      </p>
                      <p className="mt-2 whitespace-pre-wrap leading-relaxed">
                        {latestHint.content}
                      </p>
                    </div>
                  )}
              </div>
            )}

            {canSubmitAnswer && focusTurn.question_type === "mcq" && (
              <McqOptions
                options={focusTurn.options ?? []}
                selected={answer}
                onSelect={setAnswer}
                disabled={submit.isPending}
              />
            )}

            {canSubmitAnswer && focusTurn.question_type === "numeric" && (
              <label className="flex min-w-0 items-center gap-2 rounded-lg border border-line bg-white p-3">
                <input
                  data-testid="numeric-answer"
                  inputMode="decimal"
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  disabled={submit.isPending}
                  className="min-w-0 flex-1 rounded-md border border-stone-200 px-4 py-3 text-sm outline-none focus:border-accent"
                />
                {focusTurn.unit && (
                  <span data-testid="numeric-unit" className="shrink-0 text-sm text-stone-500">
                    {focusTurn.unit}
                  </span>
                )}
              </label>
            )}

            {canSubmitAnswer &&
              focusTurn.question_type !== "mcq" &&
              focusTurn.question_type !== "numeric" && (
              <div
                data-testid="answer-composer"
                className="flex min-h-0 flex-1 flex-col rounded-lg border border-line bg-white p-3 sm:p-4"
              >
                {needsSubmitRetry && (
                  <p className="mb-2 shrink-0 rounded-md bg-amber-50 px-3 py-2 text-xs text-amber-900">
                    Your answer was saved but not fully evaluated yet. Edit if
                    needed, then submit again to continue.
                  </p>
                )}
                {focusTurn.scenario && (
                  <p
                    data-testid="case-scenario"
                    className="mb-3 shrink-0 whitespace-pre-wrap rounded-md bg-amber-50 p-3 text-sm leading-relaxed text-amber-950"
                  >
                    {focusTurn.scenario}
                  </p>
                )}
                {focusTurn.code_snippet && (
                  <pre
                    data-testid="code-snippet"
                    className="mb-3 max-h-40 max-w-full shrink-0 overflow-x-auto overflow-y-auto rounded-md bg-stone-900 p-3 font-mono text-xs leading-relaxed text-stone-100"
                  >
                    {focusTurn.code_snippet}
                  </pre>
                )}
                <label className="mb-2 block shrink-0 text-xs font-medium uppercase tracking-wide text-stone-500">
                  Your answer · Q{focusTurn.turn_index}/{maxTurns}
                </label>
                {isCodeFriendly(focusTurn.question_type) && (
                  <label className="mb-2 flex shrink-0 items-center gap-2 text-xs text-stone-500">
                    Language
                    <select
                      data-testid="answer-language"
                      className="rounded-lg border border-stone-200 bg-white px-2 py-1"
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
                  onPaste={(event) => {
                    const text = event.clipboardData.getData("text") || "";
                    timing.current.paste_count += 1;
                    timing.current.chars_pasted += text.length;
                  }}
                  onChange={(e) => {
                    if (timing.current.firstKey === 0) {
                      timing.current.firstKey = Date.now() - timing.current.shownAt;
                    }
                    setAnswer(e.target.value);
                  }}
                  onKeyDown={(e) => {
                    if (!isCodeFriendly(focusTurn.question_type)) return;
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
                    isCodeFriendly(focusTurn.question_type) ? "font-mono" : ""
                  }`}
                  disabled={submit.isPending}
                />
                <button
                  type="button"
                  onClick={sendText}
                  disabled={submit.isPending || !answer.trim()}
                  data-testid="submit-answer-inline"
                  className="mt-3 w-full shrink-0 rounded-md bg-accent px-6 py-3 text-sm font-bold text-white hover:bg-accent-strong disabled:opacity-40 sm:w-auto"
                >
                  {submit.isPending ? "Evaluating…" : "Submit Answer"}
                </button>
              </div>
            )}

            {submit.isError && isTurnRetryable(submit.error) && (
              <button
                type="button"
                className="shrink-0 text-sm font-medium text-accent hover:underline"
                data-testid="turn-retry"
                onClick={sendText}
              >
                Please try again
              </button>
            )}
            {submit.isError && !isTurnRetryable(submit.error) && (
              <p className="shrink-0 text-sm text-red-600">
                {submit.error instanceof Error
                  ? submit.error.message
                  : "Submission failed. Try again."}
              </p>
            )}
            {!showCodingWorkspace && assist.error instanceof Error && (
              <p className="shrink-0 text-sm text-red-600">{assist.error.message}</p>
            )}
          </>
        ) : (
          <div className="rounded-lg border border-dashed border-stone-200 bg-stone-50 px-4 py-6 text-center text-sm text-stone-500">
            Preparing the next question…
            <button
              type="button"
              className="mt-2 block w-full text-accent hover:underline"
              onClick={() => void session.refetch()}
            >
              Refresh
            </button>
          </div>
        )}
      </div>

      {/* Fixed action dock — always on-screen for Submit / Next / Leave. */}
      {!showCodingWorkspace && (
        <div
          className="sticky bottom-0 z-20 mt-3 flex shrink-0 flex-col gap-2 border-t border-stone-200 bg-page pt-3 sm:flex-row sm:flex-wrap sm:items-center"
          data-testid="interview-action-dock"
        >
          {canSubmitAnswer && (
            <>
              <button
                type="button"
                onClick={sendText}
                disabled={submit.isPending || !answer.trim()}
                data-testid="submit-answer"
                className="w-full rounded-md bg-accent px-6 py-3 text-sm font-bold text-white shadow-sm hover:bg-accent-strong disabled:opacity-40 sm:w-auto"
              >
                {submit.isPending ? "Evaluating…" : "Submit Answer"}
              </button>
              {isGuided && (
                <button
                  type="button"
                  onClick={() => assist.mutate()}
                  disabled={!canAssist || assist.isPending || submit.isPending}
                  className="w-full rounded-md border border-line bg-surface px-4 py-2.5 text-sm font-medium text-ink hover:bg-page disabled:opacity-40 sm:w-auto"
                >
                  {assist.isPending
                    ? "Getting help…"
                    : openAssistanceLevel >= assistMaxLevel
                      ? "No more assistance for this question"
                      : openAssistanceLevel === 0
                        ? "Get a nudge"
                        : openAssistanceLevel === 1
                          ? "Get a clue"
                          : "Get an explanation"}
                </button>
              )}
            </>
          )}

          {canGoNext && (
            <button
              type="button"
              data-testid={interviewDone ? "finish-interview" : "next-question"}
              onClick={goNext}
              className="w-full rounded-md bg-accent px-6 py-3 text-sm font-bold text-white hover:bg-accent-strong sm:w-auto"
            >
              {interviewDone ? "View report" : "Next question"}
            </button>
          )}

          {interviewDone && !canGoNext && (
            <Link
              to={`/tracks/${trackId}/report/${sessionId}`}
              data-testid="finish-interview"
              className="inline-flex w-full justify-center rounded-md bg-accent px-6 py-3 text-sm font-bold text-white hover:bg-accent-strong sm:w-auto"
            >
              View report
            </Link>
          )}

          <button
            type="button"
            onClick={(event) => leaveSession(event.currentTarget)}
            className="text-center text-sm text-stone-500 hover:text-accent hover:underline sm:ml-auto"
          >
            Leave session
          </button>
        </div>
      )}
    </div>
  );
}

function McqOptions({
  options,
  selected,
  onSelect,
  disabled,
}: {
  options: string[];
  selected: string;
  onSelect: (value: string) => void;
  disabled: boolean;
}) {
  const move = (delta: number, from: number) => {
    const current = selected === "" ? from : Number(selected);
    const next = (current + delta + options.length) % options.length;
    onSelect(String(next));
  };
  return (
    <div
      role="radiogroup"
      aria-label="Answer options"
      data-testid="mcq-options"
      tabIndex={0}
      className="grid gap-2 outline-none"
      onKeyDown={(e) => {
        if (disabled || options.length === 0) return;
        const raw = (e.target as HTMLInputElement).value;
        const from = raw === undefined || raw === "" ? -1 : Number(raw);
        if (e.key === "ArrowDown" || e.key === "ArrowRight") {
          e.preventDefault();
          move(1, Number.isNaN(from) ? -1 : from);
        } else if (e.key === "ArrowUp" || e.key === "ArrowLeft") {
          e.preventDefault();
          move(-1, Number.isNaN(from) ? 0 : from);
        }
      }}
    >
      {options.map((option, index) => {
        const value = String(index);
        const checked = selected === value;
        return (
          <label
            key={option}
            data-testid={`mcq-option-${index}`}
            className={`flex cursor-pointer items-start gap-3 rounded-lg border px-4 py-3 text-sm ${
              checked ? "border-accent bg-accent-soft" : "border-stone-200 bg-white"
            }`}
          >
            <input
              type="radio"
              name="mcq"
              value={value}
              checked={checked}
              disabled={disabled}
              onChange={() => onSelect(value)}
              className="mt-1"
            />
            <span>{option}</span>
          </label>
        );
      })}
    </div>
  );
}
