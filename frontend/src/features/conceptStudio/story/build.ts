import type {
  CameraFrame,
  HudItem,
  LegendItem,
  SceneEntity,
  SceneGraph,
  SceneLabel,
  SceneLink,
  SceneToken,
} from "./types";

export function camera(x: number, y: number, w: number, h: number): CameraFrame {
  return { x, y, w, h };
}

export function ent(
  id: string,
  asset: string,
  x: number,
  y: number,
  opts: {
    z?: number;
    label?: string;
    hot?: boolean;
    dim?: boolean;
    open?: number;
    variant?: string;
    kind?: SceneEntity["kind"];
    scale?: number;
    state?: SceneEntity["state"];
  } = {},
): SceneEntity {
  const { z, label, hot, dim, open, variant, kind, scale, state } = opts;
  return {
    id,
    asset,
    kind: kind ?? (asset === "developer" ? "figure" : "prop"),
    world: { x, y, z },
    scale,
    state: {
      label,
      hot,
      dim,
      open,
      variant,
      ...state,
    },
  };
}

export function link(
  id: string,
  from: string,
  to: string,
  style: SceneLink["style"] = "solid",
  hot = false,
): SceneLink {
  return { id, from, to, style, hot };
}

export function token(
  id: string,
  linkId: string,
  t: number,
  art: SceneToken["art"] = "packet",
  hot = false,
): SceneToken {
  return { id, linkId, t, art, hot };
}

export function label(id: string, anchorId: string, text: string, offset?: { x: number; y: number }): SceneLabel {
  return { id, anchorId, text, offset };
}

export function hud(items: Array<[string, string, string?, boolean?]>): HudItem[] {
  return items.map(([id, labelText, value, hot]) => ({
    id,
    label: labelText,
    value: value ?? "—",
    hot,
  }));
}

export function legend(items: Array<[string, LegendItem["art"], string]>): LegendItem[] {
  return items.map(([id, art, labelText]) => ({ id, art, label: labelText }));
}

export function scene(partial: Partial<SceneGraph> & Pick<SceneGraph, "camera" | "entities">): SceneGraph {
  return {
    links: [],
    tokens: [],
    labels: [],
    hud: [],
    legend: [],
    floor: "grid",
    ...partial,
  };
}

export function frameAround(points: Array<[number, number, number?]>, pad = 120): CameraFrame {
  if (points.length === 0) return camera(-400, -280, 900, 560);
  const xs: number[] = [];
  const ys: number[] = [];
  for (const [x, y, z] of points) {
    xs.push((x - y) * 28);
    ys.push((x + y) * 16 - (z ?? 0) * 22);
  }
  const minX = Math.min(...xs) - pad;
  const maxX = Math.max(...xs) + pad;
  const minY = Math.min(...ys) - pad;
  const maxY = Math.max(...ys) + pad;
  return camera(minX, minY, Math.max(420, maxX - minX), Math.max(280, maxY - minY));
}
