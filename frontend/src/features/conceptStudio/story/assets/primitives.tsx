import type { ReactNode } from "react";

/** Reference visual language: clean forest-green isometric faces, soft shadow, no glow. */
export function StoryDefs() {
  return (
    <defs>
      <linearGradient id="story-sky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#F0FDF4" />
        <stop offset="1" stopColor="#FFFFFF" />
      </linearGradient>
      <linearGradient id="story-green-top" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stopColor="#86EFAC" />
        <stop offset="1" stopColor="#4ADE80" />
      </linearGradient>
      <linearGradient id="story-green-side" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#166534" />
        <stop offset="1" stopColor="#14532D" />
      </linearGradient>
      <linearGradient id="story-green-face" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stopColor="#22C55E" />
        <stop offset="1" stopColor="#166534" />
      </linearGradient>
      <linearGradient id="story-slab-top" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stopColor="#FFFFFF" />
        <stop offset="1" stopColor="#E7E5E4" />
      </linearGradient>
      <linearGradient id="story-screen" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#0C1210" />
        <stop offset="1" stopColor="#14532D" />
      </linearGradient>
      <filter id="story-soft" x="-20%" y="-20%" width="140%" height="140%">
        <feDropShadow dx="0" dy="2" stdDeviation="2.5" floodColor="#111111" floodOpacity="0.1" />
      </filter>
      <marker id="story-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
        <path d="M0,1.5 L8,5 L0,8.5 Z" fill="#166534" />
      </marker>
      <marker id="story-arrow-muted" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
        <path d="M0,1.5 L8,5 L0,8.5 Z" fill="#A8A29E" />
      </marker>
      <pattern id="story-iso-grid" width="48" height="28" patternUnits="userSpaceOnUse">
        <path d="M24,0 L48,14 L24,28 L0,14 Z" fill="none" stroke="#166534" strokeOpacity="0.07" strokeWidth="1" />
      </pattern>
      <radialGradient id="story-grid-fade" cx="50%" cy="55%" r="58%">
        <stop offset="0" stopColor="#FFFFFF" stopOpacity="1" />
        <stop offset="1" stopColor="#FFFFFF" stopOpacity="0" />
      </radialGradient>
      <mask id="story-grid-mask">
        <rect x="-2000" y="-2000" width="4000" height="4000" fill="url(#story-grid-fade)" />
      </mask>
    </defs>
  );
}

export function SoftGroup({ children }: { hot?: boolean; children: ReactNode }) {
  return <g filter="url(#story-soft)">{children}</g>;
}

/** Label under an object — reference style. */
export function UnderLabel({ text, y = 42 }: { text: string; y?: number }) {
  return (
    <text
      textAnchor="middle"
      y={y}
      fill="#111111"
      fontSize="12"
      fontFamily="ui-sans-serif, system-ui, sans-serif"
      fontWeight="600"
    >
      {text}
    </text>
  );
}

/** Isometric box: top diamond + left + right faces in brand greens/greys. */
export function IsoBlock({
  w = 40,
  d = 28,
  h = 36,
  top = "url(#story-green-top)",
  left = "url(#story-green-side)",
  right = "#15803D",
  stroke = "#14532D",
}: {
  w?: number;
  d?: number;
  h?: number;
  top?: string;
  left?: string;
  right?: string;
  stroke?: string;
}) {
  const hw = w / 2;
  const hd = d / 2;
  // screen offsets for iso diamond
  const ox = hw;
  const oy = hd * 0.55;
  return (
    <g>
      {/* right face */}
      <path
        d={`M${ox},${oy} L${ox},${oy + h} L${ox + hw},${oy + h - oy} L${ox + hw},${oy - oy} Z`}
        fill={right}
        stroke={stroke}
        strokeWidth="1.2"
      />
      {/* left face */}
      <path
        d={`M${-ox},${oy} L${-ox},${oy + h} L${ox},${oy + h} L${ox},${oy} Z`}
        transform={`translate(0,0)`}
        fill={left}
        stroke={stroke}
        strokeWidth="1.2"
      />
      {/* Actually draw proper iso using diamond top */}
      <path
        d={`M0,${-oy} L${ox},${0} L0,${oy} L${-ox},${0} Z`}
        fill={top}
        stroke={stroke}
        strokeWidth="1.2"
      />
      <path
        d={`M${-ox},0 L0,${oy} L0,${oy + h} L${-ox},${h} Z`}
        fill={left}
        stroke={stroke}
        strokeWidth="1.2"
      />
      <path
        d={`M${ox},0 L0,${oy} L0,${oy + h} L${ox},${h} Z`}
        fill={right}
        stroke={stroke}
        strokeWidth="1.2"
      />
    </g>
  );
}
