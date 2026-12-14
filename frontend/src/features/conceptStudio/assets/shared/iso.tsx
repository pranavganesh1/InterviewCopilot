import type { ReactNode } from "react";

/** Isometric project: world (right, down) → screen. */
export function iso(x: number, y: number, z = 0): { x: number; y: number } {
  return {
    x: 550 + (x - y) * 26,
    y: 320 + (x + y) * 15 - z * 22,
  };
}

export function Stage({
  title,
  caption,
  detail,
  children,
}: {
  title: string;
  caption?: string;
  detail?: string;
  children: ReactNode;
}) {
  return (
    <svg viewBox="0 0 1100 640" className="h-full w-full" role="img" aria-label={title}>
      <defs>
        <linearGradient id="iso-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#F0FDF4" />
          <stop offset="1" stopColor="#FAFAF8" />
        </linearGradient>
        <linearGradient id="iso-ground" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#E7E5E4" />
          <stop offset="1" stopColor="#F5F5F4" />
        </linearGradient>
        <filter id="iso-soft" x="-20%" y="-20%" width="140%" height="140%">
          <feDropShadow dx="0" dy="4" stdDeviation="4" floodColor="#111111" floodOpacity="0.12" />
        </filter>
      </defs>
      <rect width="1100" height="640" fill="url(#iso-sky)" />
      <ellipse cx="550" cy="430" rx="460" ry="140" fill="url(#iso-ground)" opacity="0.9" />
      <text x="40" y="42" fill="#166534" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
        {title}
      </text>
      {children}
      {caption ? (
        <text x="40" y="560" fill="#111111" fontSize="17" fontFamily="Inter, sans-serif">
          {caption}
        </text>
      ) : null}
      {detail ? (
        <text x="40" y="592" fill="#44403c" fontSize="14" fontFamily="Inter, sans-serif">
          {detail}
        </text>
      ) : null}
    </svg>
  );
}

/** Extruded isometric box. */
export function IsoBox({
  x,
  y,
  z = 0,
  w = 2,
  d = 2,
  h = 2,
  top = "#ffffff",
  left = "#F0FDF4",
  right = "#E5E7EB",
  stroke = "#166534",
  hot = false,
  label,
}: {
  x: number;
  y: number;
  z?: number;
  w?: number;
  d?: number;
  h?: number;
  top?: string;
  left?: string;
  right?: string;
  stroke?: string;
  hot?: boolean;
  label?: string;
}) {
  const a = iso(x, y, z + h);
  const b = iso(x + w, y, z + h);
  const c = iso(x + w, y + d, z + h);
  const e = iso(x, y, z);
  const f = iso(x + w, y, z);
  const g = iso(x + w, y + d, z);
  const i = iso(x, y + d, z);
  const j = iso(x, y + d, z + h);
  const edge = hot ? "#FACC15" : stroke;
  const width = hot ? 3 : 1.6;
  return (
    <g filter="url(#iso-soft)">
      <polygon points={`${e.x},${e.y} ${f.x},${f.y} ${g.x},${g.y} ${i.x},${i.y}`} fill={right} stroke={edge} strokeWidth={width} />
      <polygon points={`${a.x},${a.y} ${b.x},${b.y} ${f.x},${f.y} ${e.x},${e.y}`} fill={left} stroke={edge} strokeWidth={width} />
      <polygon points={`${b.x},${b.y} ${c.x},${c.y} ${g.x},${g.y} ${f.x},${f.y}`} fill={right} stroke={edge} strokeWidth={width} />
      <polygon points={`${a.x},${a.y} ${b.x},${b.y} ${c.x},${c.y} ${j.x},${j.y}`} fill={hot ? "#FACC15" : top} stroke={edge} strokeWidth={width} />
      {label ? (
        <text x={(a.x + c.x) / 2} y={(a.y + c.y) / 2 + 4} textAnchor="middle" fill="#111111" fontSize="13" fontFamily="Inter, sans-serif" fontWeight="700">
          {label}
        </text>
      ) : null}
    </g>
  );
}

export function IsoFloorTile({ x, y, hot = false }: { x: number; y: number; hot?: boolean }) {
  const a = iso(x, y, 0);
  const b = iso(x + 1, y, 0);
  const c = iso(x + 1, y + 1, 0);
  const d = iso(x, y + 1, 0);
  return (
    <polygon
      points={`${a.x},${a.y} ${b.x},${b.y} ${c.x},${c.y} ${d.x},${d.y}`}
      fill={hot ? "#FEFCE8" : "#ffffff"}
      stroke="#E5E7EB"
      strokeWidth="1"
      opacity="0.95"
    />
  );
}

export function DataToken({
  x,
  y,
  z = 3,
  text,
  progress = 1,
}: {
  x: number;
  y: number;
  z?: number;
  text: string;
  progress?: number;
}) {
  const p = iso(x, y, z + progress * 0.2);
  return (
    <g transform={`translate(${p.x}, ${p.y})`} opacity={0.55 + progress * 0.45}>
      <ellipse cx="0" cy="10" rx="28" ry="8" fill="#111111" opacity="0.12" />
      <rect x="-36" y="-18" width="72" height="32" rx="10" fill="#166534" stroke="#FACC15" strokeWidth="2" />
      <text x="0" y="4" textAnchor="middle" fill="#ffffff" fontSize="12" fontFamily="ui-monospace, monospace" fontWeight="700">
        {text}
      </text>
    </g>
  );
}

export function Cable({
  from,
  to,
  hot = false,
  dashed = false,
}: {
  from: { x: number; y: number; z?: number };
  to: { x: number; y: number; z?: number };
  hot?: boolean;
  dashed?: boolean;
}) {
  const a = iso(from.x, from.y, from.z ?? 1);
  const b = iso(to.x, to.y, to.z ?? 1);
  return (
    <path
      d={`M${a.x} ${a.y} L${b.x} ${b.y}`}
      fill="none"
      stroke={hot ? "#FACC15" : "#166534"}
      strokeWidth={hot ? 4 : 2.5}
      strokeLinecap="round"
      strokeDasharray={dashed ? "8 6" : undefined}
      opacity={0.85}
    />
  );
}

export function Person({ x, y, z = 0 }: { x: number; y: number; z?: number }) {
  const p = iso(x, y, z);
  return (
    <g transform={`translate(${p.x}, ${p.y})`}>
      <ellipse cx="0" cy="18" rx="16" ry="6" fill="#111111" opacity="0.12" />
      <path d="M-14 8 C-16 28 -8 40 0 42 C8 40 16 28 14 8 Z" fill="#166534" />
      <circle cx="0" cy="-6" r="11" fill="#e7c4a8" />
      <path d="M-10 -10 C-6 -22 10 -22 10 -8" fill="#111111" />
    </g>
  );
}

export function Screen({
  x,
  y,
  z = 2,
  lines,
  hot = false,
}: {
  x: number;
  y: number;
  z?: number;
  lines: string[];
  hot?: boolean;
}) {
  const p = iso(x, y, z);
  return (
    <g transform={`translate(${p.x - 70}, ${p.y - 70})`}>
      <rect width="140" height="100" rx="10" fill="#111111" stroke={hot ? "#FACC15" : "#166534"} strokeWidth={hot ? 3 : 2} />
      <rect x="8" y="8" width="124" height="72" rx="6" fill="#0e1811" />
      {lines.slice(0, 3).map((line, index) => (
        <text key={line + index} x="16" y={30 + index * 18} fill={index === 0 ? "#FACC15" : "#F0FDF4"} fontSize="11" fontFamily="ui-monospace, monospace">
          {line}
        </text>
      ))}
    </g>
  );
}

export type Picture = Record<string, string | number | boolean | null | string[]>;

export function picString(picture: Picture, key: string, fallback = ""): string {
  const value = picture[key];
  return value == null ? fallback : String(value);
}

export function picNumber(picture: Picture, key: string, fallback = 0): number {
  const value = picture[key];
  return typeof value === "number" ? value : Number(value ?? fallback) || fallback;
}

export function picList(picture: Picture, key: string, fallback: string[]): string[] {
  const value = picture[key];
  return Array.isArray(value) ? value.map(String) : fallback;
}
