import { useEffect } from "react";
import {
  IDLE_NUDGE_MS,
  IDLE_NUDGE_SECOND_MS,
  STILL_THINKING_MS,
} from "./helpers";
import type { useOnboardingState } from "./useOnboardingState";

type Ctx = ReturnType<typeof useOnboardingState>;

/**
 * DOM/effect synchronisation for the onboarding view. Values are destructured
 * from the controller so each effect declares the actual stable value it uses
 * instead of the controller object (which is recreated on every render).
 */
export function useOnboardingEffects(ctx: Ctx) {
  const {
    chat,
    starter,
    saveGoals,
    state,
    input,
    vaultChips,
    activityEpoch,
    nudge,
    nudgeCount,
    messagesRef,
    initialScrollDoneRef,
    prevMsgCountRef,
    forceScrollRef,
    stickToBottomRef,
    lastActivityRef,
    suggestedProjectsRef,
    suggestedSkillsRef,
    setStillThinking,
    setKeyboardInset,
    setVaultChips,
    setShowNewPill,
    setNudge,
    setNudgeCount,
    initActivity,
    clearCountdown,
    clearToastTimers,
    autoSizeTextarea,
    jumpMessagesToBottom,
    markInitialScrollDone,
    setPrevMsgCount,
    clearForceScroll,
    setStickToBottom,
    scrollMessagesToBottom,
    setSuggestedRefs,
  } = ctx;
  const stateData = state.data;
  const stateLoading = state.isLoading;
  const chatPending = chat.isPending;
  const chatIsError = chat.isError;
  const starterPending = starter.isPending;
  const saveGoalsPending = saveGoals.isPending;

  useEffect(() => {
    initActivity();
  }, [initActivity]);

  useEffect(() => {
    if (!chatPending) return;
    const t = window.setTimeout(() => setStillThinking(true), STILL_THINKING_MS);
    return () => window.clearTimeout(t);
  }, [chatPending, setStillThinking]);

  useEffect(() => {
    const vv = window.visualViewport;
    if (!vv) return;
    const sync = () => {
      const inset = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
      setKeyboardInset(inset > 40 ? inset : 0);
    };
    sync();
    vv.addEventListener("resize", sync);
    vv.addEventListener("scroll", sync);
    return () => {
      vv.removeEventListener("resize", sync);
      vv.removeEventListener("scroll", sync);
    };
  }, [setKeyboardInset]);

  useEffect(() => {
    if (!vaultChips.length) return;
    const t = window.setTimeout(() => setVaultChips([]), 4200);
    return () => window.clearTimeout(t);
  }, [vaultChips, setVaultChips]);

  useEffect(() => {
    return () => {
      clearCountdown();
      clearToastTimers();
    };
  }, [clearCountdown, clearToastTimers]);

  useEffect(() => {
    autoSizeTextarea();
  }, [input, autoSizeTextarea]);

  useEffect(() => {
    const panel = messagesRef.current;
    if (!panel) return;
    const count =
      (stateData?.messages?.length ?? 0) +
      (chatPending || starterPending || saveGoalsPending ? 1 : 0);

    if (!initialScrollDoneRef.current) {
      if (stateLoading) return;
      jumpMessagesToBottom();
      markInitialScrollDone(count);
      setStickToBottom(true);
      return;
    }

    if (count === prevMsgCountRef.current && !forceScrollRef.current) return;
    const grew = count > prevMsgCountRef.current;
    setPrevMsgCount(count);

    const force = forceScrollRef.current;
    if (force || stickToBottomRef.current) {
      clearForceScroll();
      // Instant jump after send so a later user scroll-up is not fought by smooth scroll.
      requestAnimationFrame(() =>
        scrollMessagesToBottom(force ? "auto" : "smooth"),
      );
      return;
    }

    if (grew) queueMicrotask(() => setShowNewPill(true));
  }, [
    messagesRef,
    stateData?.messages?.length,
    stateLoading,
    chatPending,
    starterPending,
    saveGoalsPending,
    chatIsError,
    vaultChips.length,
    initialScrollDoneRef,
    prevMsgCountRef,
    forceScrollRef,
    stickToBottomRef,
    jumpMessagesToBottom,
    markInitialScrollDone,
    setStickToBottom,
    setPrevMsgCount,
    clearForceScroll,
    scrollMessagesToBottom,
    setShowNewPill,
  ]);

  useEffect(() => {
    if (nudgeCount >= 2 || nudge) return;
    if (chatPending || starterPending) return;

    const wait = nudgeCount === 0 ? IDLE_NUDGE_MS : IDLE_NUDGE_SECOND_MS;
    let cancelled = false;

    const showNudge = () => {
      if (cancelled) return;
      if (document.visibilityState === "hidden") return;
      if (chatPending || starterPending) return;
      const projects = suggestedProjectsRef.current;
      const skills = suggestedSkillsRef.current;
      const chips: string[] = [];
      if (projects[0]) chips.push(`Tell me about my ${projects[0]} project`);
      if (skills[0]) chips.push(`I'd like to practise ${skills[0]}`);
      if (chips.length < 2) chips.push("Add a project");
      if (chips.length < 2) chips.push("Add a skill");
      setNudge({
        text: "Still here — want a gentle prompt?",
        chips: chips.slice(0, 2),
      });
      setNudgeCount((c) => c + 1);
    };

    const id = window.setTimeout(showNudge, wait);
    const onVis = () => {
      if (document.visibilityState !== "visible" || cancelled) return;
      if (Date.now() - lastActivityRef.current >= wait) showNudge();
    };
    document.addEventListener("visibilitychange", onVis);
    return () => {
      cancelled = true;
      window.clearTimeout(id);
      document.removeEventListener("visibilitychange", onVis);
    };
  }, [
    activityEpoch,
    chatPending,
    starterPending,
    nudge,
    nudgeCount,
    setNudge,
    setNudgeCount,
    lastActivityRef,
    suggestedProjectsRef,
    suggestedSkillsRef,
  ]);

  useEffect(() => {
    setSuggestedRefs(
      stateData?.suggested_projects ?? [],
      stateData?.suggested_skills ?? [],
    );
  }, [
    setSuggestedRefs,
    stateData?.suggested_projects,
    stateData?.suggested_skills,
  ]);
}
