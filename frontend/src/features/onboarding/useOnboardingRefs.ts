import { useCallback, type RefObject } from "react";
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

/**
 * Ref-touching helpers kept out of the main hook body. Each callback closes
 * only over stable refs/setters, so it keeps its identity across renders and
 * can safely be listed in effect dependency arrays.
 */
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

  const initActivity = useCallback(() => {
    lastActivityRef.current = now();
  }, [lastActivityRef]);

  const setStickToBottom = useCallback((value: boolean) => {
    stickToBottomRef.current = value;
  }, [stickToBottomRef]);

  const clearForceScroll = useCallback(() => {
    forceScrollRef.current = false;
  }, [forceScrollRef]);

  const clearCountdown = useCallback(() => {
    if (countdownTimerRef.current) {
      window.clearInterval(countdownTimerRef.current);
      countdownTimerRef.current = null;
    }
  }, [countdownTimerRef]);

  const setSuggestedRefs = useCallback((projects: string[], skills: string[]) => {
    suggestedProjectsRef.current = projects;
    suggestedSkillsRef.current = skills;
  }, [suggestedProjectsRef, suggestedSkillsRef]);

  const clearToastTimers = useCallback(() => {
    for (const timer of toastTimers.current.values()) {
      window.clearTimeout(timer);
    }
    toastTimers.current.clear();
  }, [toastTimers]);

  const autoSizeTextarea = useCallback(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    const line = Number.parseFloat(getComputedStyle(el).lineHeight) || 20;
    const max = line * 5 + 20;
    el.style.height = `${Math.min(el.scrollHeight, max)}px`;
  }, [textareaRef]);

  const jumpMessagesToBottom = useCallback(() => {
    const panel = messagesRef.current;
    if (panel) panel.scrollTop = panel.scrollHeight;
  }, [messagesRef]);

  const markInitialScrollDone = useCallback((count: number) => {
    initialScrollDoneRef.current = true;
    prevMsgCountRef.current = count;
  }, [initialScrollDoneRef, prevMsgCountRef]);

  const setPrevMsgCount = useCallback((count: number) => {
    prevMsgCountRef.current = count;
  }, [prevMsgCountRef]);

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
