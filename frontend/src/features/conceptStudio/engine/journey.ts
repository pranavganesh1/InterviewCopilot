import type { ReactNode } from "react";

/** Shared step copy for the reusable journey player. */
export type JourneyStep = {
  id: string;
  chapter: string;
  title: string;
  lead: string;
  body: string;
  look: string;
  formula: string | null;
};

export type JourneyContext = {
  step: number;
  progress: number;
  playing: boolean;
  speed: number;
  current: JourneyStep;
};

export type JourneyAsideSlot = ReactNode | ((ctx: JourneyContext) => ReactNode);
