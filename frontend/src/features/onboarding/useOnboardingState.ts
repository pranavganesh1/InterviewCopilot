import { useCallback, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  api,
  type OnboardingState,
  type StartInterviewOffer,
  type Track,
} from "../../lib/api";
import { fetchDeepDiveStatus } from "../onboarding-deep-dive";
import {
  DEDUPE_WINDOW_MS,
  newMessageId,
  now,
} from "./helpers";
import { useOnboardingToasts } from "./useOnboardingToasts";
import { useOnboardingMutations } from "./useOnboardingMutations";
import { useOnboardingDerived } from "./useOnboardingDerived";
import { useOnboardingRefs } from "./useOnboardingRefs";
import { useOnboardingSync } from "./useOnboardingSync";

export function useOnboardingState() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const toasts = useOnboardingToasts();
  const { pushToast } = toasts;

  const [input, setInput] = useState("");
  const [failedMessage, setFailedMessage] = useState<string | null>(null);
  const [lastStarterId, setLastStarterId] = useState<string | null>(null);
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [showStartersOverride, setShowStartersOverride] = useState(true);
  const resumeInputRef = useRef<HTMLInputElement>(null);
  const messagesRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const stickToBottomRef = useRef(true);
  const forceScrollRef = useRef(false);
  const initialScrollDoneRef = useRef(false);
  const prevMsgCountRef = useRef(0);
  const [historyAnchor, setHistoryAnchor] = useState<number | null>(null);
  const [showNewPill, setShowNewPill] = useState(false);
  const [emojiOpen, setEmojiOpen] = useState(false);
  const [keyboardInset, setKeyboardInset] = useState(0);
  const [mobilePane, setMobilePane] = useState<"chat" | "profile">("chat");
  const [vaultChips, setVaultChips] = useState<{ id: string; title: string }[]>([]);
  const [stillThinking, setStillThinking] = useState(false);
  const [takingMoment, setTakingMoment] = useState(false);
  const [pendingUser, setPendingUser] = useState<{
    content: string;
    status: "sending" | "failed";
  } | null>(null);
  const [emptyFallback, setEmptyFallback] = useState<string | null>(null);
  const [nudge, setNudge] = useState<{ text: string; chips: string[] } | null>(null);
  const [nudgeCount, setNudgeCount] = useState(0);
  const [activityEpoch, setActivityEpoch] = useState(0);
  const [conversationKey, setConversationKey] = useState<string | null>(null);
  const [startOffer, setStartOffer] = useState<StartInterviewOffer | null>(null);
  const [startTrack, setStartTrack] = useState<{ id: string; subject: string } | null>(null);
  const [startCreating, setStartCreating] = useState(false);
  const [retryCountdown, setRetryCountdown] = useState<number | null>(null);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const startOfferSeenRef = useRef(false);
  const lastSendRef = useRef<{ text: string; at: number } | null>(null);
  const autoRetryRef = useRef<{
    message: string;
    messageId: string;
    used: boolean;
  } | null>(null);
  const countdownTimerRef = useRef<number | null>(null);
  const lastActivityRef = useRef(0);
  const orphanRecoveredRef = useRef(false);
  const suggestedProjectsRef = useRef<string[]>([]);
  const suggestedSkillsRef = useRef<string[]>([]);

  const bumpActivity = () => {
    lastActivityRef.current = now();
    setActivityEpoch((n) => n + 1);
  };

  const refs = useOnboardingRefs({
    lastActivityRef,
    stickToBottomRef,
    forceScrollRef,
    countdownTimerRef,
    suggestedProjectsRef,
    suggestedSkillsRef,
    toastTimers: toasts.toastTimers,
    textareaRef,
    messagesRef,
    initialScrollDoneRef,
    prevMsgCountRef,
  });
  const {
    initActivity,
    setStickToBottom,
    clearForceScroll,
    clearCountdown,
    setSuggestedRefs,
    clearToastTimers,
    autoSizeTextarea,
    jumpMessagesToBottom,
    markInitialScrollDone,
    setPrevMsgCount,
  } = refs;



  const state = useQuery({
    queryKey: ["onboarding-state"],
    queryFn: () => api<OnboardingState>("/onboarding/state"),
  });

  const deepDive = useQuery({
    queryKey: ["deep-dive-status"],
    queryFn: fetchDeepDiveStatus,
    enabled: state.data?.conversation_mode === "deep_dive",
  });

  const mutations = useOnboardingMutations({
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
    getStartOffer: () => startOffer,
    autoRetryRef,
    countdownTimerRef,
    startOfferSeenRef,
    stickToBottomRef,
    textareaRef,
  });
  const { chat, starter, saveGoals, upload, uploadError, uploadHints, confirmGoals, finish } =
    mutations;

  function pickResume(file: File | undefined | null) {
    if (!file || upload.isPending) return;
    setResumeFile(file);
    upload.mutate(file);
  }



  const busy =
    chat.isPending || starter.isPending || saveGoals.isPending || finish.isPending;
  const goalsBusy = busy;

  useOnboardingSync({
    orphanRecoveredRef,
    stateLoading: state.isLoading,
    stateData: state.data,
    chatPending: chat.isPending,
    setFailedMessage,
    setPendingUser,
    setErrorBanner,
    historyAnchor,
    setHistoryAnchor,
    conversationKey,
    setConversationKey,
    setEmptyFallback,
    setStickToBottom,
  });



  const scrollMessagesToBottom = useCallback((behavior: ScrollBehavior) => {
    const panel = messagesRef.current;
    if (!panel) return;
    panel.scrollTo({ top: panel.scrollHeight, behavior });
    stickToBottomRef.current = true;
    setShowNewPill(false);
  }, [messagesRef, stickToBottomRef, setShowNewPill]);

  const send = (
    override?: string,
    opts?: { force?: boolean; messageId?: string },
  ) => {
    const message = (override ?? input).trim();
    if (!message || busy || chat.isPending) return;
    const nowMs = now();
    const last = lastSendRef.current;
    if (
      !opts?.force &&
      last &&
      last.text === message &&
      nowMs - last.at < DEDUPE_WINDOW_MS
    ) {
      return;
    }
    lastSendRef.current = { text: message, at: nowMs };
    chat.reset();
    setFailedMessage(null);
    setEmptyFallback(null);
    setErrorBanner(null);
    setRetryCountdown(null);
    if (countdownTimerRef.current) {
      window.clearInterval(countdownTimerRef.current);
      countdownTimerRef.current = null;
    }
    setNudge(null);
    bumpActivity();
    forceScrollRef.current = true;
    stickToBottomRef.current = true;
    setShowNewPill(false);
    setPendingUser({ content: message, status: "sending" });
    // Keep the draft until the server accepts the message.
    setInput(message);
    const messageId =
      opts?.messageId ||
      (typeof crypto !== "undefined" && "randomUUID" in crypto
        ? crypto.randomUUID()
        : newMessageId(nowMs));
    chat.mutate({ message, messageId });
  };

  const dismissStartOffer = () => {
    setStartOffer(null);
    if (finished) navigate("/", { replace: true });
  };

  const confirmStartOffer = async () => {
    if (!startOffer?.subject || startCreating) return;
    setStartCreating(true);
    try {
      const data = await api<{ track: Track }>(
        "/onboarding/review/start-recommended",
        {
          method: "POST",
          body: JSON.stringify({
            subject: startOffer.subject,
            track_type: startOffer.track_type || "topic",
          }),
        },
      );
      setStartOffer(null);
      setStartTrack({ id: data.track.id, subject: data.track.subject });
    } catch (err) {
      pushToast(
        "error",
        "Could not start interview",
        err instanceof Error ? err.message : "Please try again.",
      );
    } finally {
      setStartCreating(false);
    }
  };

  const insertEmoji = (emoji: string) => {
    const el = textareaRef.current;
    if (!el) {
      setInput((prev) => prev + emoji);
      return;
    }
    const start = el.selectionStart ?? input.length;
    const end = el.selectionEnd ?? input.length;
    const next = input.slice(0, start) + emoji + input.slice(end);
    setInput(next);
    requestAnimationFrame(() => {
      el.focus();
      const pos = start + emoji.length;
      el.setSelectionRange(pos, pos);
    });
  };

  const retryCoach = () => {
    if (busy || retryCountdown != null) return;
    const orphan =
      pendingUser?.status === "failed" ? pendingUser.content.trim() : "";
    if (chat.error || orphan) {
      const message = (failedMessage ?? orphan ?? input).trim();
      if (!message) return;
      const reuseId = autoRetryRef.current?.messageId;
      send(message, { force: true, messageId: reuseId });
      return;
    }
    if (starter.error && lastStarterId) {
      starter.reset();
      starter.mutate(lastStarterId);
      return;
    }
    starter.reset();
    saveGoals.reset();
  };

  const derived = useOnboardingDerived({
    stateData: state.data,
    chatPending: chat.isPending,
    starterPending: starter.isPending,
    saveGoalsPending: saveGoals.isPending,
    finishPending: finish.isPending,
    busy,
    pendingUser,
    emptyFallback,
    finished: state.data?.onboarding_finished === true,
    showStartersOverride,
    uploadData: upload.data,
    chatError: chat.error,
    starterError: starter.error,
    saveGoalsError: saveGoals.error,
  });
  const {
    vaultItems,
    missing,
    finished,
    phase,
    prefs,
    goalsReady,
    showGoalMenu,
    canStartPreparing,
    starters,
    canShowStarters,
    startersVisible,
    suggestedReplies,
    baseMessages,
    messages,
    coachMood,
    coachError,
    profilePercent,
    nextHint,
    showQuickChips,
    hasResumeSignal,
  } = derived;


  return {
    qc,
    navigate,
    toasts,
    state,
    deepDive,
    chat,
    starter,
    saveGoals,
    upload,
    uploadError,
    uploadHints,
    confirmGoals,
    finish,
    input,
    setInput,
    failedMessage,
    setFailedMessage,
    lastStarterId,
    setLastStarterId,
    resumeFile,
    setResumeFile,
    dragOver,
    setDragOver,
    showStartersOverride,
    setShowStartersOverride,
    resumeInputRef,
    messagesRef,
    textareaRef,
    stickToBottomRef,
    forceScrollRef,
    initialScrollDoneRef,
    prevMsgCountRef,
    historyAnchor,
    setHistoryAnchor,
    showNewPill,
    setShowNewPill,
    emojiOpen,
    setEmojiOpen,
    keyboardInset,
    setKeyboardInset,
    mobilePane,
    setMobilePane,
    vaultChips,
    setVaultChips,
    stillThinking,
    setStillThinking,
    takingMoment,
    setTakingMoment,
    pendingUser,
    setPendingUser,
    emptyFallback,
    setEmptyFallback,
    nudge,
    setNudge,
    nudgeCount,
    setNudgeCount,
    activityEpoch,
    startOffer,
    setStartOffer,
    startTrack,
    setStartTrack,
    startCreating,
    setStartCreating,
    retryCountdown,
    setRetryCountdown,
    errorBanner,
    setErrorBanner,
    startOfferSeenRef,
    lastSendRef,
    autoRetryRef,
    countdownTimerRef,
    lastActivityRef,
    baseTitleRef: toasts.baseTitleRef,
    toastTimers: toasts.toastTimers,
    orphanRecoveredRef,
    suggestedProjectsRef,
    suggestedSkillsRef,
    bumpActivity,
    initActivity,
    setStickToBottom,
    clearForceScroll,
    clearCountdown,
    setSuggestedRefs,
    clearToastTimers,
    autoSizeTextarea,
    jumpMessagesToBottom,
    markInitialScrollDone,
    setPrevMsgCount,
    pickResume,
    scrollMessagesToBottom,
    send,
    dismissStartOffer,
    confirmStartOffer,
    insertEmoji,
    retryCoach,
    vaultItems,
    missing,
    finished,
    phase,
    prefs,
    goalsReady,
    showGoalMenu,
    canStartPreparing,
    starters,
    canShowStarters,
    startersVisible,
    suggestedReplies,
    baseMessages,
    messages,
    coachMood,
    coachError,
    profilePercent,
    nextHint,
    showQuickChips,
    hasResumeSignal,
    busy,
    goalsBusy,
  };
}