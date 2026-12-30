import { useEffect, useRef, useState } from "react";

export type Camera = { x: number; y: number; w: number; h: number };

export function lerpCamera(from: Camera, to: Camera, t: number): Camera {
  const eased = t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
  return {
    x: from.x + (to.x - from.x) * eased,
    y: from.y + (to.y - from.y) * eased,
    w: from.w + (to.w - from.w) * eased,
    h: from.h + (to.h - from.h) * eased,
  };
}

export function useLessonClock(stepCount: number, startPlaying = true) {
  const [step, setStep] = useState(0);
  const [progress, setProgress] = useState(0);
  const [playing, setPlaying] = useState(startPlaying);
  const [speed, setSpeedState] = useState(1);
  const playingRef = useRef(playing);
  const stepRef = useRef(step);
  const speedRef = useRef(1);

  useEffect(() => {
    playingRef.current = playing;
    stepRef.current = step;
    speedRef.current = speed;
  }, [playing, step, speed]);

  const reduced =
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  useEffect(() => {
    if (reduced) return;
    let frame = 0;
    let last = performance.now();
    const tick = (now: number) => {
      const dt = Math.min(48, now - last);
      last = now;
      if (playingRef.current && stepRef.current < stepCount) {
        setProgress((value) => Math.min(1, value + (dt / 2600) * speedRef.current));
      }
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [reduced, stepCount]);

  useEffect(() => {
    if (!playing || reduced || progress < 1 || step >= stepCount - 1) return;
    const hold = window.setTimeout(() => {
      setStep((value) => Math.min(stepCount - 1, value + 1));
      setProgress(0);
    }, 1100);
    return () => window.clearTimeout(hold);
  }, [playing, progress, reduced, step, stepCount]);

  function go(next: number) {
    setStep(Math.max(0, Math.min(stepCount - 1, next)));
    setProgress(reduced ? 1 : 0);
  }

  return {
    step,
    progress: reduced ? 1 : progress,
    playing,
    speed,
    reduced,
    toggle() {
      setPlaying((value) => !value);
    },
    replay() {
      setStep(0);
      setProgress(0);
      setPlaying(true);
    },
    next() {
      go(step + 1);
    },
    prev() {
      go(step - 1);
    },
    jump(index: number) {
      go(index);
    },
    setSpeed(next: number) {
      const value = next === 0.5 || next === 1.5 ? next : 1;
      speedRef.current = value;
      setSpeedState(value);
    },
  };
}
