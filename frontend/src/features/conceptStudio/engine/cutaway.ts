import type { Camera } from "./clock";

export type SceneRow = { label: string; value: string; hot?: boolean };

export type SceneOverlay = {
  focus: string;
  headline: string;
  detail: string;
  rows: SceneRow[];
  litFrame?: number | null;
  fault?: boolean;
};

export type SceneScreen = { headline: string; value: string; foot: string };

export type FloorPose = "room" | "cpu" | "queue" | "wait";

export type FloorState = {
  mode: "processes" | "schedule" | "threads" | "deadlock" | "mutex" | "isolation";
  workers: { id: string; pose: FloorPose }[];
  cpu: string | null;
  queue: string[];
  holds: { worker: string; resource: string }[];
  waiting: { worker: string; resource: string }[];
  counter: number | null;
  shared: string | null;
  blocked: boolean;
  pipe: string | null;
  gantt: string[];
};

export type CutawayView = {
  overlay: SceneOverlay;
  screen: SceneScreen;
  readouts: { label: string; value: string }[];
  note: string;
  floor?: FloorState;
};

export type CutawayStep = {
  id: string;
  title: string;
  caption: string;
  body: string;
  camera: Camera;
};

export type CutawayChoice = {
  id: string;
  label: string;
  options: { id: string; label: string }[];
  defaultId: string;
};

export type CutawaySpec = {
  id: string;
  steps: CutawayStep[];
  choices: CutawayChoice[];
  checkpoint: { prompt: string; options: string[]; answer: number; explain: string };
  present: (choice: Record<string, string>, step: number) => CutawayView;
};
