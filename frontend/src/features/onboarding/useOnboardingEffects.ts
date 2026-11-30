import { useEffect } from "react";
import {
  IDLE_NUDGE_MS,
  IDLE_NUDGE_SECOND_MS,
  STILL_THINKING_MS,
} from "./helpers";
import type { useOnboardingState } from "./useOnboardingState";

type Ctx = ReturnType<typeof useOnboardingState>;

/** DOM/effect synchronisation for the onboarding view. */
export function useOnboardingEffects(ctx: Ctx) {
  useEffect(() => {
    ctx.initActivity();
  }, []);

  useEffect(() => {
    if (!ctx.chat.isPending) return;
    const t = window.setTimeout(() => ctx.setStillThinking(true), STILL_THINKING_MS);
    return () => window.clearTimeout(t);
  }, [ctx.chat.isPending]);

  useEffect(() => {
    const vv = window.visualViewport;
    if (!vv) return;
    const sync = () => {
      const inset = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
      ctx.setKeyboardInset(inset > 40 ? inset : 0);
    };
    sync();
    vv.addEventListener("resize", sync);
    vv.addEventListener("scroll", sync);
    return () => {
      vv.removeEventListener("resize", sync);
      vv.removeEventListener("scroll", sync);
    };
  }, []);

  useEffect(() => {
    if (!ctx.vaultChips.length) return;
    const t = window.setTimeout(() => ctx.setVaultChips([]), 4200);
    return () => window.clearTimeout(t);
  }, [ctx.vaultChips]);

  useEffect(() => {
    return () => {
      ctx.clearCountdown();
      ctx.clearToastTimers();
    };
  }, []);

  useEffect(() => {
    ctx.autoSizeTextarea();
  }, [ctx.input]);

  useEffect(() => {
    const panel = ctx.messagesRef.current;
    if (!panel) return;
    const count =
      (ctx.state.data?.messages?.length ?? 0) +
      (ctx.chat.isPending || ctx.starter.isPending || ctx.saveGoals.isPending ? 1 : 0);

    if (!ctx.initialScrollDoneRef.current) {
      if (ctx.state.isLoading) return;
      ctx.jumpMessagesToBottom();
      ctx.markInitialScrollDone(count);
      ctx.setStickToBottom(true);
      return;
    }

    if (count === ctx.prevMsgCountRef.current && !ctx.forceScrollRef.current) return;
    const grew = count > ctx.prevMsgCountRef.current;
    ctx.setPrevMsgCount(count);

    const force = ctx.forceScrollRef.current;
    if (force || ctx.stickToBottomRef.current) {
      ctx.clearForceScroll();
      // Instant jump after send so a later user scroll-up is not fought by smooth scroll.
      requestAnimationFrame(() =>
        ctx.scrollMessagesToBottom(force ? "auto" : "smooth"),
      );
      return;
    }

    if (grew) queueMicrotask(() => ctx.setShowNewPill(true));
  }, [
    ctx.state.data?.messages?.length,
    ctx.state.isLoading,
    ctx.chat.isPending,
    ctx.starter.isPending,
    ctx.saveGoals.isPending,
    ctx.chat.isError,
    ctx.vaultChips.length,
  ]);

  useEffect(() => {
    if (ctx.nudgeCount >= 2 || ctx.nudge) return;
    if (ctx.chat.isPending || ctx.starter.isPending) return;

    const wait = ctx.nudgeCount === 0 ? IDLE_NUDGE_MS : IDLE_NUDGE_SECOND_MS;
    let cancelled = false;

    const showNudge = () => {
      if (cancelled) return;
      if (document.visibilityState === "hidden") return;
      if (ctx.chat.isPending || ctx.starter.isPending) return;
      const projects = ctx.suggestedProjectsRef.current;
      const skills = ctx.suggestedSkillsRef.current;
      const chips: string[] = [];
      if (projects[0]) chips.push(`Tell me about my ${projects[0]} project`);
      if (skills[0]) chips.push(`I'd like to practise ${skills[0]}`);
      if (chips.length < 2) chips.push("Add a project");
      if (chips.length < 2) chips.push("Add a skill");
      ctx.setNudge({
        text: "Still here — want a gentle prompt?",
        chips: chips.slice(0, 2),
      });
      ctx.setNudgeCount((c) => c + 1);
    };

    const id = window.setTimeout(showNudge, wait);
    const onVis = () => {
      if (document.visibilityState !== "visible" || cancelled) return;
      if (Date.now() - ctx.lastActivityRef.current >= wait) showNudge();
    };
    document.addEventListener("visibilitychange", onVis);
    return () => {
      cancelled = true;
      window.clearTimeout(id);
      document.removeEventListener("visibilitychange", onVis);
    };
  }, [ctx.activityEpoch, ctx.chat.isPending, ctx.starter.isPending, ctx.nudge, ctx.nudgeCount]);

  useEffect(() => {
    ctx.setSuggestedRefs(
      ctx.state.data?.suggested_projects ?? [],
      ctx.state.data?.suggested_skills ?? [],
    );
  }, [ctx.state.data?.suggested_projects, ctx.state.data?.suggested_skills]);
}
