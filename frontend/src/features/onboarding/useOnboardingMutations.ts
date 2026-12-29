import { useMutation } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import {
  ApiError,
  api,
  type ChatResult,
  type OnboardingState,
  type PreparationPreferences,
  type ResumeSyncResult,
  type StartInterviewOffer,
} from "../../lib/api";
import { useAuth } from "../../context/AuthContext";
import { syncSummary } from "../../lib/resumeSync";
import { isTurnRetryable, withTurnRetry } from "../../lib/turnRetry";
import { submitViaStream } from "../streaming";
import {
  CHAT_TIMEOUT_MS,
  coachErrorCopy,
  EMPTY_REPLY_FALLBACK,
  RESUME_HINTS,
  setDocumentTitle,
} from "./helpers";

interface Args {
  qc: ReturnType<typeof import("@tanstack/react-query").useQueryClient>;
  pushToast: (kind: "info" | "success" | "error", title: string, detail?: string) => void;
  bumpActivity: () => void;
  setFailedMessage: (value: string | null) => void;
  setPendingUser: (value: { content: string; status: "sending" | "failed" } | null) => void;
  setStillThinking: (value: boolean) => void;
  setTakingMoment: (value: boolean) => void;
  setErrorBanner: (value: string | null) => void;
  setRetryCountdown: (value: number | null) => void;
  setEmptyFallback: (value: string | null) => void;
  setInput: (value: string) => void;
  setVaultChips: (value: { id: string; title: string }[]) => void;
  setNudge: (value: { text: string; chips: string[] } | null) => void;
  setShowStartersOverride: (value: boolean) => void;
  setHistoryAnchor: (value: number | null) => void;
  setStartOffer: (value: StartInterviewOffer | null) => void;
  getStartOffer: () => StartInterviewOffer | null;
  autoRetryRef: { current: { message: string; messageId: string; used: boolean } | null };
  countdownTimerRef: { current: number | null };
  startOfferSeenRef: { current: boolean };
  stickToBottomRef: { current: boolean };
  textareaRef: { current: HTMLTextAreaElement | null };
}

export function useOnboardingMutations(deps: Args) {
  const navigate = useNavigate();
  const { refresh } = useAuth();
  const {
    qc,
    pushToast,
    bumpActivity,
    setFailedMessage,
    setPendingUser,
    setStillThinking,
    setTakingMoment,
    setErrorBanner,
    setRetryCountdown,
    setEmptyFallback,
    setInput,
    setVaultChips,
    setNudge,
    setShowStartersOverride,
    setHistoryAnchor,
    setStartOffer,
    autoRetryRef,
    countdownTimerRef,
    startOfferSeenRef,
    stickToBottomRef,
    textareaRef,
  } = deps;

  const chat = useMutation({
    mutationFn: ({ message, messageId }: { message: string; messageId: string }) =>
      (async () => {
        const streamed = await submitViaStream<ChatResult>(
          "/onboarding/chat/stream",
          { message, message_id: messageId },
          () => undefined,
        );
        if (streamed) return streamed;
        return withTurnRetry(
          () =>
            api<ChatResult>("/onboarding/chat", {
              method: "POST",
              body: JSON.stringify({ message, message_id: messageId }),
              signal: AbortSignal.timeout(CHAT_TIMEOUT_MS),
            }),
          () => setTakingMoment(true),
        );
      })(),
    onSuccess: (data) => {
      setTakingMoment(false);
      void qc.invalidateQueries({ queryKey: ["deep-dive-status"] });
      setFailedMessage(null);
      setPendingUser(null);
      setStillThinking(false);
      setErrorBanner(null);
      setRetryCountdown(null);
      autoRetryRef.current = null;
      if (countdownTimerRef.current) {
        window.clearInterval(countdownTimerRef.current);
        countdownTimerRef.current = null;
      }
      setInput("");
      const blank = !(data.reply || "").trim();
      setEmptyFallback(blank ? EMPTY_REPLY_FALLBACK : null);
      if (blank) {
        pushToast("info", "I didn't catch that", "Try saying it a different way?");
      }
      const added = [...(data.items_created ?? []), ...(data.items_updated ?? [])]
        .filter((item) => item?.title)
        .map((item) => ({ id: item.id, title: item.title }));
      if (added.length) {
        setVaultChips(added.slice(0, 4));
        pushToast("success", `Saved to your profile: ${added[0].title}`);
      }
      if (
        data.offer_start_interview?.subject &&
        !startOfferSeenRef.current &&
        !deps.getStartOffer()
      ) {
        startOfferSeenRef.current = true;
        setStartOffer(data.offer_start_interview);
      }
      if (typeof document !== "undefined" && document.visibilityState === "hidden") {
        setDocumentTitle("(1) New reply from Chanakya");
      }
      setNudge(null);
      bumpActivity();
      qc.invalidateQueries({ queryKey: ["onboarding-state"] });
      requestAnimationFrame(() => textareaRef.current?.focus());
    },
    onError: async (err, vars) => {
      setTakingMoment(false);
      const failedText = vars.message;
      if (isTurnRetryable(err)) {
        setFailedMessage(failedText);
        setPendingUser({ content: failedText, status: "failed" });
        setStillThinking(false);
        setErrorBanner("Please try again");
        setInput(failedText);
        return;
      }
      const copy = coachErrorCopy(err);
      // Client abort: the backend may still have finished under message_id —
      // refresh state before showing Not delivered.
      const looksTimedOut =
        copy.kind === "network" &&
        /too long|timed out|timeout|aborted/i.test(
          `${copy.text} ${err instanceof Error ? err.message : ""}`,
        );
      if (looksTimedOut) {
        await qc
          .fetchQuery({
            queryKey: ["onboarding-state"],
            queryFn: () => api<OnboardingState>("/onboarding/state"),
          })
          .then((data) => {
            const msgs = data?.messages ?? [];
            const delivered = msgs.some(m => m.role === "assistant" && m.message_id === vars.messageId && m.content.trim());
            if (delivered) {
              chat.reset();
              setInput("");
              setFailedMessage(null);
              setPendingUser(null);
              setStillThinking(false);
              setErrorBanner(null);
              setRetryCountdown(null);
              setEmptyFallback(null);
              bumpActivity();
              return;
            }
            setFailedMessage(failedText);
            setPendingUser({ content: failedText, status: "failed" });
            setStillThinking(false);
            setErrorBanner(copy.text);
          })
          .catch(() => {
            setFailedMessage(failedText);
            setPendingUser({ content: failedText, status: "failed" });
            setStillThinking(false);
            setErrorBanner(copy.text);
          });
        return;
      }
      setFailedMessage(failedText);
      setPendingUser({ content: failedText, status: "failed" });
      setStillThinking(false);
      setErrorBanner(copy.text);
      const doRetry = () => {
        if (countdownTimerRef.current) {
          window.clearInterval(countdownTimerRef.current);
          countdownTimerRef.current = null;
        }
        setRetryCountdown(null);
        setPendingUser({ content: failedText, status: "sending" });
        setFailedMessage(null);
        setErrorBanner(null);
        chat.mutate({
          message: failedText,
          // Reuse id so the backend skips a duplicate user row.
          messageId: vars.messageId || `retry-${Date.now().toString(36)}`,
        });
      };
      // Keep failures in-chat (banner + Not delivered). Auto-retry only for
      // real provider busy/rate-limit signals — not client aborts.
      if (copy.kind === "busy" && copy.retryAfter && !autoRetryRef.current?.used) {
        autoRetryRef.current = {
          message: failedText,
          messageId: vars.messageId,
          used: false,
        };
        let left = copy.retryAfter;
        setRetryCountdown(left);
        if (countdownTimerRef.current) {
          window.clearInterval(countdownTimerRef.current);
        }
        countdownTimerRef.current = window.setInterval(() => {
          left -= 1;
          if (left <= 0) {
            if (countdownTimerRef.current) {
              window.clearInterval(countdownTimerRef.current);
              countdownTimerRef.current = null;
            }
            setRetryCountdown(null);
            if (autoRetryRef.current && !autoRetryRef.current.used) {
              autoRetryRef.current.used = true;
              doRetry();
            }
            return;
          }
          setRetryCountdown(left);
        }, 1000);
      }
      requestAnimationFrame(() => textareaRef.current?.focus());
    },
  });

  const starter = useMutation({
    mutationFn: (starterId: string) =>
      api<ChatResult>("/onboarding/starter", {
        method: "POST",
        body: JSON.stringify({ starter_id: starterId }),
        signal: AbortSignal.timeout(CHAT_TIMEOUT_MS),
      }),
    onSuccess: () => {
      setShowStartersOverride(false);
      setFailedMessage(null);
      qc.invalidateQueries({ queryKey: ["onboarding-state"] });
    },
  });

  const saveGoals = useMutation({
    mutationFn: (body: Partial<PreparationPreferences> & { interests?: string[] }) =>
      api<ChatResult>("/onboarding/goals", {
        method: "POST",
        body: JSON.stringify(body),
      }),
    onSuccess: () => {
      setFailedMessage(null);
      qc.invalidateQueries({ queryKey: ["onboarding-state"] });
    },
  });

  const upload = useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return api<ResumeSyncResult>("/vault/resume", { method: "POST", headers: { "X-Resume-Consent": "process" }, body: form });
    },
    onSuccess: (data) => {
      setShowStartersOverride(true);
      setFailedMessage(null);
      setPendingUser(null);
      setEmptyFallback(null);
      setErrorBanner(null);
      // Fresh conversation after successful sync — drop local optimistic state.
      setHistoryAnchor(null);
      stickToBottomRef.current = true;
      void qc
        .fetchQuery({
          queryKey: ["onboarding-state"],
          queryFn: () => api<OnboardingState>("/onboarding/state"),
        })
        .then((stateData) => {
          qc.setQueryData(["onboarding-state"], stateData);
          // Treat the new welcome as the start of this thread (animate in).
          setHistoryAnchor(0);
        });
      qc.invalidateQueries({ queryKey: ["vault-duplicates"] });
      qc.invalidateQueries({ queryKey: ["vault-resume-reset-preview"] });
      const n = data.counts?.created ?? data.items_created?.length ?? 0;
      pushToast(
        "success",
        data.conversation_started
          ? "Resume uploaded · new conversation started"
          : n
            ? `Resume synced · ${n} new item${n === 1 ? "" : "s"}`
            : "Resume synced · no new items",
        syncSummary(data),
      );
    },
    onError: (err) => {
      pushToast(
        "error",
        "Resume upload failed",
        err instanceof Error ? err.message : undefined,
      );
    },
  });

  const uploadError =
    upload.error instanceof ApiError
      ? upload.error
      : upload.error instanceof Error
        ? new ApiError(500, upload.error.message)
        : null;
  const uploadHints = uploadError?.code ? RESUME_HINTS[uploadError.code] : undefined;

  const confirmGoals = useMutation({
    mutationFn: () =>
      api<OnboardingState>("/onboarding/goals/confirm", { method: "POST" }),
    onSuccess: (data) => {
      setFailedMessage(null);
      qc.setQueryData(["onboarding-state"], data);
      void qc.invalidateQueries({ queryKey: ["onboarding-state"] });
    },
  });

  const finish = useMutation({
    mutationFn: () =>
      api<OnboardingState & { offer_start_interview?: StartInterviewOffer | null }>(
        "/onboarding/complete",
        { method: "POST" },
      ),
    onSuccess: async (data) => {
      qc.setQueryData(["onboarding-state"], data);
      pushToast("success", "Onboarding finished");
      await refresh();
      const offer = data.offer_start_interview;
      if (offer?.subject && !startOfferSeenRef.current) {
        startOfferSeenRef.current = true;
        setStartOffer(offer);
        return;
      }
      navigate("/", { replace: true });
    },
  });

  return {
    chat,
    starter,
    saveGoals,
    upload,
    uploadError,
    uploadHints,
    confirmGoals,
    finish,
  };
}
