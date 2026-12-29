import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  api,
  type AssistanceResult,
  type SessionInfo,
  type TurnEvaluation,
  type TurnResult,
} from "../../lib/api";
import { requestLeave, setLeaveGuard } from "../../lib/leaveGuard";
import { isTurnRetryable, withTurnRetry } from "../../lib/turnRetry";
import { resolveKind } from "../coding-workspace";
import { submitViaStream } from "../streaming";
import {
  DEFAULT_MAX_TURNS,
  isUnansweredTurn,
  mergeSubmitIntoCache,
  type SessionPayload,
} from "./helpers";

export function useInterviewSession() {
  const { trackId, sessionId } = useParams();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [answer, setAnswer] = useState("");
  const [takingMoment, setTakingMoment] = useState(false);
  const [codeDirty, setCodeDirty] = useState(false);
  const [completed, setCompleted] = useState(false);
  const [confirmExit, setConfirmExit] = useState(false);
  const [latestHint, setLatestHint] = useState<AssistanceResult["assistance"] | null>(null);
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
    shownAt: 0,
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
      const submission = {
        answer: payload.answer,
        integrity: integrityBody(),
        expected_turn_index: payload.turnIndex,
      };
      const streamed = await submitViaStream<TurnResult>(
        `/sessions/${sessionId}/turns/stream`,
        submission,
        (token) => setStreamPreview((current) => current + token),
      );
      if (streamed) return streamed;
      return withTurnRetry(
        () =>
          api<TurnResult>(`/sessions/${sessionId}/turns`, {
            method: "POST",
            body: JSON.stringify(submission),
          }),
        () => setTakingMoment(true),
      );
    },
    onSuccess: (d, vars) => {
      setTakingMoment(false);
      setLastEvaluation({ turnIndex: vars.turnIndex, evaluation: d.evaluation });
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

  // Only show the "still evaluating" hint while the mutation is in flight.
  const showStillEvaluating = stillEvaluating && submit.isPending;

  useEffect(() => {
    if (!submit.isPending) return;
    const t = window.setTimeout(() => setStillEvaluating(true), 12_000);
    return () => window.clearTimeout(t);
  }, [submit.isPending]);

  const assist = useMutation({
    mutationFn: () =>
      api<AssistanceResult>(`/sessions/${sessionId}/assistance`, { method: "POST" }),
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
        old ? { ...old, session: { ...old.session, status: "completed" } } : old,
      );
      navigate(`/tracks/${trackId}/report/${sessionId}`);
    },
  });

  const turns = session.data?.turns ?? [];
  const interviewDone = completed || session.data?.session.status === "completed";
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
  const openQuestion = [...turns].reverse().find((t) => isUnansweredTurn(t));
  const latestTurn = turns.length ? turns[turns.length - 1] : null;
  const maxTurns = session.data?.session.max_turns ?? DEFAULT_MAX_TURNS;
  const answeredCount = turns.filter((t) => !isUnansweredTurn(t)).length;

  const focusIndex = viewTurnIndex ?? openQuestion?.turn_index ?? latestTurn?.turn_index ?? 1;
  const focusTurn =
    turns.find((t) => t.turn_index === focusIndex) ?? openQuestion ?? null;
  useEffect(() => {
    timing.current = { paste_count: 0, chars_pasted: 0, shownAt: Date.now(), firstKey: 0 };
  }, [focusTurn?.turn_index]);

  const awaitingAnswer = !interviewDone && !!focusTurn && isUnansweredTurn(focusTurn);
  // Answer was saved but evaluation / next question never landed (e.g. LLM
  // failure after persist). Backend allows retrying the same turn — show Submit.
  const needsSubmitRetry =
    !interviewDone &&
    !!focusTurn &&
    !!latestTurn &&
    focusTurn.turn_index === latestTurn.turn_index &&
    !isUnansweredTurn(focusTurn) &&
    !focusTurn.evaluation &&
    !openQuestion;
  const canSubmitAnswer = awaitingAnswer || needsSubmitRetry;
  const openAssistanceLevel = focusTurn?.assistance_level ?? 0;
  const focusKind = focusTurn
    ? resolveKind(focusTurn, session.data?.session.domain_profile)
    : "text";
  const assistMaxLevel = reportedMaxLevel ?? (focusKind === "coding" ? 5 : 3);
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
    !!focusTurn && !isUnansweredTurn(focusTurn) && !!focusEvaluation && !needsSubmitRetry;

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
    !isUnansweredTurn(focusTurn) &&
    !needsSubmitRetry &&
    !submit.isPending &&
    (interviewDone || !!openQuestion);

  // Prefill the composer when recovering a stuck saved answer (render-time
  // adjustment, so the effect does not cascade renders).
  const [prefillKey, setPrefillKey] = useState<string | null>(null);
  if (needsSubmitRetry && focusTurn?.answer) {
    const key = `${focusTurn.turn_index}:${focusTurn.answer}`;
    if (prefillKey !== key) {
      setPrefillKey(key);
      setAnswer((prev) => (prev.trim() ? prev : String(focusTurn.answer)));
    }
  }

  // Retryable turn failures get a "Please try again" button; anything else
  // surfaces the error message.
  const submitRetryable = submit.isError && isTurnRetryable(submit.error);
  const submitErrorMessage =
    submit.isError && !submitRetryable
      ? submit.error instanceof Error
        ? submit.error.message
        : "Submission failed. Try again."
      : null;

  // Integrity signals (paste count / typing latency) for the free-text composer.
  const recordPaste = (text: string) => {
    timing.current.paste_count += 1;
    timing.current.chars_pasted += text.length;
  };
  const editAnswer = (value: string) => {
    if (timing.current.firstKey === 0) {
      timing.current.firstKey = Date.now() - timing.current.shownAt;
    }
    setAnswer(value);
  };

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

  return {
    session,
    trackId,
    sessionId,
    answer,
    setAnswer,
    setViewTurnIndex,
    setCodeDirty,
    confirmExit,
    setConfirmExit,
    latestHint,
    assistMaxLevel,
    openAssistanceLevel,
    canAssist,
    showCodingWorkspace,
    isGuided,
    focusTurn,
    focusIndex,
    focusKind,
    turns,
    maxTurns,
    answeredCount,
    progressNum,
    statusLabel,
    minutesLeft,
    interviewDone,
    needsSubmitRetry,
    canSubmitAnswer,
    canGoNext,
    showFeedback,
    focusEvaluation,
    showStillEvaluating,
    takingMoment,
    streamPreview,
    recordPaste,
    editAnswer,
    submitRetryable,
    submitErrorMessage,
    submit,
    assist,
    finishEarly,
    leaveSession,
    sendText,
    goNext,
  };
}
