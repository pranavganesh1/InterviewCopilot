import type { ReactNode } from "react";

/** Detailed authored SVG props — not extruded IsoBox primitives. */

export function Desk({ x = 0, y = 0 }: { x?: number; y?: number }) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <ellipse cx="220" cy="210" rx="210" ry="28" fill="#111111" opacity="0.08" />
      <path d="M20 120 H420 L400 160 H40 Z" fill="#A8A29E" stroke="#44403C" strokeWidth="2" />
      <path d="M40 160 H400 V175 H40 Z" fill="#78716C" />
      <rect x="60" y="175" width="18" height="70" rx="3" fill="#57534E" />
      <rect x="360" y="175" width="18" height="70" rx="3" fill="#57534E" />
      <rect x="70" y="245" width="40" height="10" rx="2" fill="#44403C" />
      <rect x="340" y="245" width="40" height="10" rx="2" fill="#44403C" />
    </g>
  );
}

export function Monitor({
  x,
  y,
  title,
  lines,
  wide = 280,
}: {
  x: number;
  y: number;
  title: string;
  lines: string[];
  wide?: number;
}) {
  const h = 190;
  return (
    <g transform={`translate(${x}, ${y})`}>
      <rect width={wide} height={h} rx="14" fill="#1C1917" stroke="#111111" strokeWidth="3" />
      <rect x="10" y="10" width={wide - 20} height={h - 46} rx="8" fill="#0C1210" />
      <rect x="10" y="10" width={wide - 20} height="28" rx="8" fill="#166534" />
      <rect x="10" y="26" width={wide - 20} height="12" fill="#166534" />
      <text x="22" y="30" fill="#F0FDF4" fontSize="13" fontFamily="Inter, sans-serif" fontWeight="700">
        {title}
      </text>
      {lines.map((line, index) => (
        <text
          key={`${line}-${index}`}
          x="22"
          y={58 + index * 22}
          fill={index === 0 ? "#FACC15" : "#E7E5E4"}
          fontSize="14"
          fontFamily="ui-monospace, monospace"
        >
          {line}
        </text>
      ))}
      <rect x={wide / 2 - 16} y={h - 28} width="32" height="12" rx="2" fill="#44403C" />
      <rect x={wide / 2 - 40} y={h - 14} width="80" height="10" rx="3" fill="#292524" />
    </g>
  );
}

export function Laptop({ x, y, open = 1 }: { x: number; y: number; open?: number }) {
  const lid = -open * 55;
  return (
    <g transform={`translate(${x}, ${y})`}>
      <rect x="0" y="70" width="200" height="14" rx="4" fill="#292524" />
      <rect x="8" y="74" width="184" height="6" rx="2" fill="#57534E" />
      <g transform={`translate(0, 70) rotate(${lid})`}>
        <rect x="8" y="-110" width="184" height="110" rx="8" fill="#111111" />
        <rect x="16" y="-102" width="168" height="90" rx="4" fill="#0e1811" />
        <text x="28" y="-70" fill="#FACC15" fontSize="12" fontFamily="ui-monospace, monospace">
          ~/app
        </text>
        <text x="28" y="-50" fill="#86EFAC" fontSize="12" fontFamily="ui-monospace, monospace">
          $ npm run build
        </text>
      </g>
    </g>
  );
}

export function Phone({ x, y, label = "bank app" }: { x: number; y: number; label?: string }) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <rect width="70" height="130" rx="12" fill="#111111" stroke="#166534" strokeWidth="2" />
      <rect x="6" y="16" width="58" height="96" rx="4" fill="#F0FDF4" />
      <circle cx="35" cy="10" r="3" fill="#44403C" />
      <text x="35" y="55" textAnchor="middle" fill="#166534" fontSize="10" fontFamily="Inter, sans-serif" fontWeight="700">
        {label}
      </text>
      <rect x="22" y="118" width="26" height="4" rx="2" fill="#57534E" />
    </g>
  );
}

export function TowerCase({
  x,
  y,
  open = 0,
  cpuHot = false,
  mmuHot = false,
  ramHot = false,
}: {
  x: number;
  y: number;
  open?: number;
  cpuHot?: boolean;
  mmuHot?: boolean;
  ramHot?: boolean;
}) {
  const door = open * 150;
  return (
    <g transform={`translate(${x}, ${y})`}>
      <path d="M20 20 H210 L250 0 H60 Z" fill="#E7E5E4" stroke="#111111" strokeWidth="2" />
      <path d="M210 20 L250 0 V360 L210 380 Z" fill="#D6D3D1" stroke="#111111" strokeWidth="2" />
      <rect x="20" y="20" width="190" height="360" fill="#FAFAF8" stroke="#111111" strokeWidth="2" />
      <circle cx="45" cy="50" r="7" fill="#FACC15" stroke="#111111" />
      <rect x="40" y="80" width="150" height="8" rx="2" fill="#292524" />
      <rect x="40" y="98" width="150" height="8" rx="2" fill="#292524" />
      <g transform="translate(40, 130)">
        <rect width="150" height="220" rx="8" fill="#14532d" stroke="#052e16" strokeWidth="3" />
        <path d="M12 30 H138 M12 90 H70 M80 90 H138 M75 30 V180" stroke="#FACC15" strokeWidth="3" opacity="0.8" />
        <rect
          x="40"
          y="40"
          width="70"
          height="70"
          rx="8"
          fill="#E7E5E4"
          stroke={cpuHot ? "#FACC15" : "#111111"}
          strokeWidth={cpuHot ? 4 : 2}
        />
        <text x="75" y="70" textAnchor="middle" fill="#111111" fontSize="12" fontFamily="Inter, sans-serif" fontWeight="700">
          CPU
        </text>
        <rect
          x="48"
          y="78"
          width="54"
          height="18"
          rx="4"
          fill={mmuHot ? "#FACC15" : "#166534"}
          stroke="#111111"
        />
        <text x="75" y="91" textAnchor="middle" fill={mmuHot ? "#111111" : "#F0FDF4"} fontSize="10" fontFamily="Inter, sans-serif" fontWeight="700">
          MMU
        </text>
        <rect x="16" y="140" width="28" height="55" rx="4" fill="#111111" stroke={ramHot ? "#FACC15" : "#F0FDF4"} strokeWidth={ramHot ? 3 : 1} />
        <rect x="106" y="140" width="28" height="55" rx="4" fill="#111111" stroke={ramHot ? "#FACC15" : "#F0FDF4"} strokeWidth={ramHot ? 3 : 1} />
        {[0, 1, 2, 3].map((i) => (
          <rect key={i} x="20" y={146 + i * 12} width="20" height="7" fill="#3F3F46" />
        ))}
      </g>
      <g transform={`translate(${-door}, 0)`} opacity={open > 0.9 ? 0 : 1 - open * 0.7}>
        <rect x="40" y="130" width="150" height="220" rx="6" fill="#F8FAFC" stroke="#111111" strokeWidth="3" />
        <path d="M55 170 H175 M55 210 H175 M55 250 H140" stroke="#D6D3D1" strokeWidth="5" />
        <circle cx="170" cy="280" r="7" fill="#166534" />
      </g>
    </g>
  );
}

export function RouterDevice({ x, y, hot = false }: { x: number; y: number; hot?: boolean }) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <ellipse cx="70" cy="70" rx="70" ry="12" fill="#111111" opacity="0.1" />
      <rect width="140" height="54" rx="10" fill={hot ? "#FACC15" : "#166534"} stroke="#111111" strokeWidth="2" />
      <circle cx="24" cy="27" r="6" fill="#F0FDF4" />
      <circle cx="44" cy="27" r="6" fill="#86EFAC" />
      <rect x="70" y="16" width="52" height="22" rx="4" fill="#052e16" />
      <path d="M30 -10 C40 -40 70 -40 80 -10" fill="none" stroke="#111111" strokeWidth="4" />
      <path d="M50 -8 C55 -28 75 -28 80 -8" fill="none" stroke="#111111" strokeWidth="3" />
      <text x="70" y="88" textAnchor="middle" fill="#111111" fontSize="13" fontFamily="Inter, sans-serif" fontWeight="700">
        Router
      </text>
    </g>
  );
}

export function SwitchDevice({ x, y, hot = false }: { x: number; y: number; hot?: boolean }) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <rect width="180" height="60" rx="8" fill={hot ? "#FACC15" : "#292524"} stroke="#111111" strokeWidth="2" />
      {Array.from({ length: 8 }, (_, i) => (
        <rect key={i} x={12 + i * 20} y="18" width="14" height="24" rx="2" fill={hot ? "#166534" : "#FACC15"} />
      ))}
      <text x="90" y="84" textAnchor="middle" fill="#111111" fontSize="13" fontFamily="Inter, sans-serif" fontWeight="700">
        Switch
      </text>
    </g>
  );
}

export function ServerRack2D({ x, y, hot = false, label = "Rack" }: { x: number; y: number; hot?: boolean; label?: string }) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <rect width="120" height="260" rx="6" fill="#1C1917" stroke={hot ? "#FACC15" : "#111111"} strokeWidth={hot ? 3 : 2} />
      {Array.from({ length: 10 }, (_, i) => (
        <g key={i}>
          <rect x="10" y={14 + i * 24} width="100" height="18" rx="2" fill={i % 3 === 0 ? "#166534" : "#44403C"} />
          <circle cx="100" y={23 + i * 24} r="3" fill={hot && i === 2 ? "#FACC15" : "#86EFAC"} />
        </g>
      ))}
      <text x="60" y="280" textAnchor="middle" fill="#111111" fontSize="14" fontFamily="Inter, sans-serif" fontWeight="700">
        {label}
      </text>
    </g>
  );
}

export function House({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <path d="M20 90 L110 20 L200 90 Z" fill="#166534" stroke="#111111" strokeWidth="2" />
      <rect x="40" y="90" width="140" height="100" fill="#FAFAF8" stroke="#111111" strokeWidth="2" />
      <rect x="60" y="110" width="40" height="36" fill="#FEFCE8" stroke="#111111" />
      <rect x="130" y="120" width="30" height="70" fill="#292524" stroke="#111111" />
      <text x="110" y="220" textAnchor="middle" fill="#111111" fontSize="14" fontFamily="Inter, sans-serif" fontWeight="700">
        Home
      </text>
    </g>
  );
}

export function Developer({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <ellipse cx="50" cy="170" rx="42" ry="12" fill="#111111" opacity="0.1" />
      <path d="M20 70 C14 120 22 150 40 160 H70 C88 145 92 115 80 70 C60 82 40 82 20 70 Z" fill="#166534" />
      <path d="M40 84 H66" stroke="#FACC15" strokeWidth="5" strokeLinecap="round" />
      <circle cx="54" cy="42" r="24" fill="#E7C4A8" />
      <path d="M34 36 C38 8 78 8 78 38 C72 48 64 44 54 44 C46 52 36 48 34 36 Z" fill="#111111" />
      <circle cx="46" cy="44" r="2.5" fill="#111111" />
      <circle cx="62" cy="44" r="2.5" fill="#111111" />
      <path d="M46 56 C52 62 60 62 66 56" fill="none" stroke="#111111" strokeWidth="2" />
    </g>
  );
}

export function FullStage({ title, children, caption, detail }: { title: string; children: ReactNode; caption?: string; detail?: string }) {
  return (
    <svg viewBox="0 0 1100 640" className="h-full w-full" role="img" aria-label={title}>
      <defs>
        <linearGradient id="auth-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ECFDF5" />
          <stop offset="0.55" stopColor="#FAFAF8" />
          <stop offset="1" stopColor="#F5F5F4" />
        </linearGradient>
      </defs>
      <rect width="1100" height="640" fill="url(#auth-sky)" />
      <rect x="0" y="470" width="1100" height="170" fill="#E7E5E4" opacity="0.45" />
      <text x="36" y="40" fill="#166534" fontSize="24" fontFamily="Inter, sans-serif" fontWeight="700">
        {title}
      </text>
      {children}
      {caption ? (
        <text x="36" y="560" fill="#111111" fontSize="18" fontFamily="Inter, sans-serif">
          {caption}
        </text>
      ) : null}
      {detail ? (
        <text x="36" y="592" fill="#57534E" fontSize="14" fontFamily="Inter, sans-serif">
          {detail}
        </text>
      ) : null}
    </svg>
  );
}
