import pathlib

base = pathlib.Path('/Users/saicharanbk/.local/share/opencode/worktree/0f9eaa/ensemble-interviewcopilot-interviewcopilot-hardening#rcckde-frontend-decomposer/frontend/src/features/onboarding')
src = (base / 'useOnboardingState.ts').read_text().splitlines()

refs_block = '\n'.join(src[76:120])  # lines 77..120
sync_block = '\n'.join(src[164:200])  # lines 165..200
sync_block = sync_block.replace('stickToBottomRef.current = true;', 'setStickToBottom(true);')

refs_header = '''import type { RefObject } from "react";
import { now } from "./helpers";

interface Args {
  lastActivityRef: { current: number };
  stickToBottomRef: { current: boolean };
  forceScrollRef: { current: boolean };
  countdownTimerRef: { current: number | null };
  suggestedProjectsRef: { current: string[] };
  suggestedSkillsRef: { current: string[] };
  toastTimers: RefObject<Map<string, number>>;
  textareaRef: RefObject<HTMLTextAreaElement | null>;
  messagesRef: RefObject<HTMLDivElement | null>;
  initialScrollDoneRef: { current: boolean };
  prevMsgCountRef: { current: number };
}

/** Ref-touching helpers kept out of the main hook body. */
export function useOnboardingRefs(args: Args) {
  const {
    lastActivityRef,
    stickToBottomRef,
    forceScrollRef,
    countdownTimerRef,
    suggestedProjectsRef,
    suggestedSkillsRef,
    toastTimers,
    textareaRef,
    messagesRef,
    initialScrollDoneRef,
    prevMsgCountRef,
  } = args;

'''
refs_footer = '''

  return {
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
  };
}
'''
(base / 'useOnboardingRefs.ts').write_text(refs_header + refs_block + refs_footer)

sync_header = '''import type { OnboardingState } from "../../lib/api";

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

'''
sync_footer = '''}
'''
(base / 'useOnboardingSync.ts').write_text(sync_header + sync_block + '\n' + sync_footer)

refs_call = '''  const refs = useOnboardingRefs({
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

'''
sync_call = '''  useOnboardingSync({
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

'''

newlines = src[:76] + [refs_call] + src[120:164] + [sync_call] + src[200:]
state = '\n'.join(newlines)
state = state.replace(
    'import { useOnboardingDerived } from "./useOnboardingDerived";',
    'import { useOnboardingDerived } from "./useOnboardingDerived";\nimport { useOnboardingRefs } from "./useOnboardingRefs";\nimport { useOnboardingSync } from "./useOnboardingSync";',
)
(base / 'useOnboardingState.ts').write_text(state)
print('refs', len((base / 'useOnboardingRefs.ts').read_text().splitlines()))
print('sync', len((base / 'useOnboardingSync.ts').read_text().splitlines()))
print('state', len(state.splitlines()))
