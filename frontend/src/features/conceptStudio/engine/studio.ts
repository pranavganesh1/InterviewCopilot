import type { JourneyStep } from "./journey";
import type { CutawayChoice } from "./cutaway";

export type StudioEnvironment =
  | "network"
  | "structure"
  | "table"
  | "model"
  | "datahall"
  | "service"
  | "delivery";

export type StudioReadout = { label: string; value: string };

export type StudioView = {
  note: string;
  readouts: StudioReadout[];
  /** Environment-specific drawing payload. */
  picture: Record<string, string | number | boolean | null | string[]>;
  takeaways: string[];
};

export type StudioSpec = {
  id: string;
  objective: string;
  environment: StudioEnvironment;
  steps: JourneyStep[];
  choices: CutawayChoice[];
  checkpoint: { prompt: string; options: string[]; answer: number; explain: string };
  present: (choice: Record<string, string>, step: number, progress: number) => StudioView;
};
