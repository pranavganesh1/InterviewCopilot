import type { RefObject } from "react";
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

  const initActivity = () => {
    lastActivityRef.current = now();
  };
  const setStickToBottom = (value: boolean) => {
    stickToBottomRef.current = value;
  };
  const clearForceScroll = () => {
    forceScrollRef.current = false;
  };
  const clearCountdown = () => {
    if (countdownTimerRef.current) {
      window.clearInterval(countdownTimerRef.current);
      countdownTimerRef.current = null;
    }
  };
  const setSuggestedRefs = (projects: string[], skills: string[]) => {
    suggestedProjectsRef.current = projects;
    suggestedSkillsRef.current = skills;
  };
  const clearToastTimers = () => {
    for (const timer of toastTimers.current.values()) {
      window.clearTimeout(timer);
    }
    toastTimers.current.clear();
  };
  const autoSizeTextarea = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    const line = Number.parseFloat(getComputedStyle(el).lineHeight) || 20;
    const max = line * 5 + 20;
    el.style.height = `${Math.min(el.scrollHeight, max)}px`;
  };
  const jumpMessagesToBottom = () => {
    const panel = messagesRef.current;
    if (panel) panel.scrollTop = panel.scrollHeight;
  };
  const markInitialScrollDone = (count: number) => {
    initialScrollDoneRef.current = true;
    prevMsgCountRef.current = count;
  };
  const setPrevMsgCount = (count: number) => {
    prevMsgCountRef.current = count;
  };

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
