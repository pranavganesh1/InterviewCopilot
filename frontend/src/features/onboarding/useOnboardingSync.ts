import type { OnboardingState } from "../../lib/api";

interface Args {
  orphanRecoveredRef: { current: boolean };
  stateLoading: boolean;
  stateData: OnboardingState | undefined;
  chatPending: boolean;
  setFailedMessage: (value: string | null) => void;
  setPendingUser: (value: { content: string; status: "sending" | "failed" } | null) => void;
  setErrorBanner: (value: string | null) => void;
  historyAnchor: number | null;
  setHistoryAnchor: (value: number | null) => void;
  conversationKey: string | null;
  setConversationKey: (value: string) => void;
  setEmptyFallback: (value: string | null) => void;
  setStickToBottom: (value: boolean) => void;
}

/** Render-time state synchronisation (the React "adjust state" pattern). */
export function useOnboardingSync(args: Args) {
  const {
    orphanRecoveredRef,
    stateLoading: stateIsLoading,
    stateData,
    chatPending: chatIsPending,
    setFailedMessage,
    setPendingUser,
    setErrorBanner,
    historyAnchor,
    setHistoryAnchor,
    conversationKey,
    setConversationKey,
    setEmptyFallback,
    setStickToBottom,
  } = args;
  const state = { isLoading: stateIsLoading, data: stateData };
  const chat = { isPending: chatIsPending };

  // Recover stuck history: user messages with no coach reply (e.g. prior 503/empty).
  // Inline banner only — no toast on every visit.
  // Finish detecting a conversation switch before interpreting its history.
  const activeConversationId = state.data?.conversation_id ?? null;
  const conversationChanged = Boolean(
    activeConversationId && conversationKey !== activeConversationId,
  );

  if (
    !orphanRecoveredRef.current &&
    !conversationChanged &&
    !state.isLoading &&
    !chat.isPending &&
    state.data?.messages?.length
  ) {
    const msgs = state.data.messages;
    let i = msgs.length - 1;
    while (i >= 0 && msgs[i].role === "user") i -= 1;
    const trailing = msgs.slice(i + 1).filter((m) => m.role === "user");
    if (trailing.length) {
      orphanRecoveredRef.current = true;
      const last = trailing[trailing.length - 1].content;
      setFailedMessage(last);
      setPendingUser({ content: last, status: "failed" });
      setErrorBanner("Last reply didn't arrive. Tap Try Again to resend.");
    }
  }

  // Anchor the initial history so older messages do not animate in.
  if (historyAnchor === null && !state.isLoading && state.data) {
    setHistoryAnchor(state.data.messages?.length ?? 0);
  }

  // Switching conversations must reload the correct message list without mixing threads.
  if (conversationChanged && activeConversationId) {
    setConversationKey(activeConversationId);
    setHistoryAnchor(null);
    setPendingUser(null);
    setFailedMessage(null);
    setEmptyFallback(null);
    setStickToBottom(true);
    orphanRecoveredRef.current = false;
  }
}
