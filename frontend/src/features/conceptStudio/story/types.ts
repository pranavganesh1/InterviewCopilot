import type { ReactNode } from "react";
import type { ViewBox } from "./iso";

export type EntityKind = "figure" | "prop" | "block" | "structure" | "hud";

export type EntityState = {
  hot?: boolean;
  dim?: boolean;
  open?: number;
  label?: string;
  variant?: string;
  [key: string]: string | number | boolean | undefined;
};

export type WorldPos = { x: number; y: number; z?: number };

export type SceneEntity = {
  id: string;
  kind: EntityKind;
  /** Asset registry key. */
  asset: string;
  world: WorldPos;
  state?: EntityState;
  scale?: number;
};

export type LinkStyle = "solid" | "dashed" | "muted";

export type SceneLink = {
  id: string;
  from: string;
  to: string;
  /** Optional world waypoints when not using entity anchors. */
  path?: string;
  style?: LinkStyle;
  hot?: boolean;
};

export type TokenArt = "packet" | "letter" | "key" | "coin" | "bit" | "query" | "request";

export type SceneToken = {
  id: string;
  linkId: string;
  /** 0..1 along the link. */
  t: number;
  art?: TokenArt;
  hot?: boolean;
};

export type SceneLabel = {
  id: string;
  anchorId: string;
  text: string;
  offset?: { x: number; y: number };
};

export type HudItem = { id: string; label: string; value: string; hot?: boolean };

export type LegendItem = { id: string; art: TokenArt; label: string };

export type CameraFrame = ViewBox;

export type SceneCues = {
  highlightIds?: string[];
  dimIds?: string[];
  tokens?: SceneToken[];
  hud?: HudItem[];
};

export type SceneGraph = {
  camera: CameraFrame;
  entities: SceneEntity[];
  links: SceneLink[];
  tokens: SceneToken[];
  labels: SceneLabel[];
  hud: HudItem[];
  legend: LegendItem[];
  floor?: "grid" | "desk" | "hall" | "none";
  title?: string;
};

export type SceneBuilder = (step: number, progress: number, choice: Record<string, string>) => SceneGraph;

/** Asset render contract — each asset is an authored SVG group at local origin. */
export type AssetRenderer = (props: {
  state: EntityState;
  hot: boolean;
  scale: number;
}) => ReactNode;

export type AnchorMap = Record<string, { x: number; y: number }>;
