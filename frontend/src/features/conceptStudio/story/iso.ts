/** Isometric world (right, down, up) → screen. Shared by all story scenes. */

export type Point = { x: number; y: number };

export const ISO = {
  ox: 0,
  oy: 0,
  tileX: 28,
  tileY: 16,
  tileZ: 22,
} as const;

export function iso(x: number, y: number, z = 0, origin: Point = { x: ISO.ox, y: ISO.oy }): Point {
  return {
    x: origin.x + (x - y) * ISO.tileX,
    y: origin.y + (x + y) * ISO.tileY - z * ISO.tileZ,
  };
}

export function isoPath(points: Array<[number, number, number?]>, origin?: Point): string {
  return points
    .map(([x, y, z], index) => {
      const p = iso(x, y, z ?? 0, origin);
      return `${index === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`;
    })
    .join(" ");
}

/** Sample a point along an SVG path `d` string using a temporary path element. */
export function pointOnPath(d: string, t: number): Point {
  if (typeof document === "undefined") {
    return { x: 0, y: 0 };
  }
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", d);
  const length = path.getTotalLength();
  const pt = path.getPointAtLength(Math.max(0, Math.min(1, t)) * length);
  return { x: pt.x, y: pt.y };
}

export function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

export function easeInOut(t: number): number {
  return t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
}

export type ViewBox = { x: number; y: number; w: number; h: number };

export function viewBoxString(v: ViewBox): string {
  return `${v.x} ${v.y} ${v.w} ${v.h}`;
}

export function lerpViewBox(from: ViewBox, to: ViewBox, t: number): ViewBox {
  const e = easeInOut(Math.max(0, Math.min(1, t)));
  return {
    x: lerp(from.x, to.x, e),
    y: lerp(from.y, to.y, e),
    w: lerp(from.w, to.w, e),
    h: lerp(from.h, to.h, e),
  };
}

/** Build a screen-space polyline between isometric world anchors. */
export function linkPath(
  from: [number, number, number?],
  to: [number, number, number?],
  origin?: Point,
): string {
  const a = iso(from[0], from[1], from[2] ?? 0, origin);
  const b = iso(to[0], to[1], to[2] ?? 0, origin);
  const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 - 18 };
  return `M${a.x.toFixed(1)},${a.y.toFixed(1)} Q${mid.x.toFixed(1)},${mid.y.toFixed(1)} ${b.x.toFixed(1)},${b.y.toFixed(1)}`;
}
