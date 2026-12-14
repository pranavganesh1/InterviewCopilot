import type { SceneOverlay, SceneScreen } from "../../engine/cutaway";
import { formatHex, type PagingResult } from "../../simulations/paging";
import { LessonLayers } from "./layers";

type Props = {
  camera: { x: number; y: number; w: number; h: number };
  open: number;
  token: number;
  showSplit: boolean;
  result: PagingResult;
  overlay?: SceneOverlay | null;
  screen?: SceneScreen | null;
};

function pictureOf(result: PagingResult, overlay?: SceneOverlay | null): PagingResult {
  if (!overlay) return result;
  return { ...result, frame: overlay.litFrame ?? null, fault: Boolean(overlay.fault) };
}

function FrameGrid({ result }: { result: PagingResult }) {
  const frames = Array.from({ length: 16 }, (_, index) => index);
  return (
    <g>
      <text x="48" y="612" fill="#F0FDF4" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="600">
        Physical memory
      </text>
      <text x="48" y="638" fill="#FACC15" fontSize="16" fontFamily="Inter, sans-serif">
        Page table lives in frames 0 and 1
      </text>
      {frames.map((frame) => {
        const col = frame % 8;
        const row = Math.floor(frame / 8);
        const x = 48 + col * 90;
        const y = 660 + row * 78;
        const table = result.tableFrames.includes(frame);
        const lit = result.frame === frame;
        return (
          <g key={frame}>
            <rect
              x={x}
              y={y}
              width="78"
              height="64"
              rx="8"
              fill={lit ? "#FACC15" : table ? "#F0FDF4" : "#0e1811"}
              stroke={lit ? "#111111" : table ? "#166534" : "#F0FDF4"}
              strokeWidth={lit || table ? 3 : 1.5}
            />
            <text
              x={x + 39}
              y={y + 38}
              textAnchor="middle"
              fill={lit || table ? "#111111" : "#F0FDF4"}
              fontSize="18"
              fontFamily="ui-monospace, monospace"
              fontWeight="650"
            >
              {frame}
            </text>
          </g>
        );
      })}
    </g>
  );
}

export default function ComputerScene({ camera, open, token, showSplit, result, overlay, screen }: Props) {
  const picture = pictureOf(result, overlay);
  const lit = picture.frame;
  return (
    <svg
      viewBox={`${camera.x} ${camera.y} ${camera.w} ${camera.h}`}
      className="h-full w-full bg-white"
      role="img"
      aria-label="Desktop computer opening onto the motherboard, processor, and RAM"
    >
      <defs>
        <linearGradient id="pcb" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#166534" />
          <stop offset="1" stopColor="#14532d" />
        </linearGradient>
        <linearGradient id="metal" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#f8fafc" />
          <stop offset="1" stopColor="#cbd5e1" />
        </linearGradient>
        <linearGradient id="cutaway-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#F0FDF4" />
          <stop offset="1" stopColor="#ffffff" />
        </linearGradient>
        <pattern id="floor" width="28" height="28" patternUnits="userSpaceOnUse">
          <path d="M14 0 L28 14 L14 28 L0 14 Z" fill="none" stroke="#E5E7EB" strokeWidth="1" />
        </pattern>
      </defs>
      <rect width="1100" height="680" fill="url(#cutaway-sky)" />
      <ellipse cx="420" cy="560" rx="420" ry="90" fill="#E7E5E4" opacity="0.55" />
      <rect x="0" y="430" width="1100" height="250" fill="url(#floor)" opacity="0.7" />
      <rect x="40" y="500" width="760" height="18" rx="4" fill="#111111" />
      <rect x="70" y="518" width="700" height="92" fill="#F0FDF4" stroke="#166534" strokeWidth="2" />

      <g transform="translate(78,250)">
        <ellipse cx="78" cy="292" rx="70" ry="16" fill="#E5E7EB" />
        <path d="M46 150c-8 40-6 78 8 108h78c10-32 12-70 2-108-18 16-52 16-88 0z" fill="#166534" />
        <path d="M70 168h36" stroke="#FACC15" strokeWidth="6" strokeLinecap="round" />
        <path d="M28 176c-20 18-22 48-8 62" fill="none" stroke="#166534" strokeWidth="14" strokeLinecap="round" />
        <path d="M132 176c22 16 24 46 8 64" fill="none" stroke="#166534" strokeWidth="14" strokeLinecap="round" />
        <circle cx="78" cy="78" r="36" fill="#e7c4a8" />
        <path d="M46 70c2-36 62-40 68-4 2 14-8 22-18 18-8 16-40 18-50 0-8 4-12-8 0-14z" fill="#111111" />
        <circle cx="66" cy="80" r="3" fill="#111111" />
        <circle cx="90" cy="80" r="3" fill="#111111" />
        <path d="M70 96c6 6 14 6 20 0" fill="none" stroke="#111111" strokeWidth="2" strokeLinecap="round" />
      </g>

      <g transform="translate(250,168)">
        <rect x="18" y="150" width="70" height="14" rx="3" fill="#111111" />
        <rect x="46" y="164" width="16" height="70" fill="#111111" />
        <rect x="28" y="228" width="120" height="12" rx="3" fill="#111111" />
        <rect x="0" y="0" width="176" height="150" rx="10" fill="#111111" />
        <rect x="10" y="10" width="156" height="118" rx="6" fill="#0e1811" />
        <text x="22" y="48" fill="#FACC15" fontSize="14" fontFamily="ui-monospace, monospace">
          {screen?.headline ?? "load"}
        </text>
        <text x="22" y="72" fill="#F0FDF4" fontSize="18" fontFamily="ui-monospace, monospace">
          {screen?.value ?? formatHex(result.page * result.pageSize + result.offset)}
        </text>
        <text x="22" y="100" fill="#86efac" fontSize="12" fontFamily="Inter, sans-serif">
          {screen?.foot ?? "virtual address"}
        </text>
      </g>

      <g transform="translate(268,392)">
        {Array.from({ length: 14 }, (_, index) => (
          <rect key={index} x={index * 16} y="0" width="12" height="18" rx="2" fill="#111111" />
        ))}
        <rect x="92" y="24" width="36" height="22" rx="4" fill="#FACC15" />
      </g>

      <g transform="translate(620,120)">
        <polygon points="40,70 250,70 250,520 40,520" fill="#f8fafc" stroke="#111111" strokeWidth="3" />
        <polygon points="250,70 310,28 310,478 250,520" fill="#E5E7EB" stroke="#111111" strokeWidth="3" />
        <polygon points="40,70 100,28 310,28 250,70" fill="#ffffff" stroke="#111111" strokeWidth="3" />
        <circle cx="78" cy="108" r="7" fill="#FACC15" stroke="#111111" strokeWidth="2" />
        <rect x="70" y="150" width="150" height="10" rx="2" fill="#111111" />
        <rect x="70" y="176" width="150" height="10" rx="2" fill="#111111" />
        <rect x="70" y="202" width="110" height="46" rx="4" fill="#166534" />
        <svg x="52" y="246" width="186" height="250" viewBox="0 0 840 960">
          <Board result={picture} showSplit={showSplit && !overlay} token={token} lit={lit} overlay={overlay} />
        </svg>
        <g transform={`translate(${-open * 210}, 0)`}>
          <rect x="52" y="246" width="186" height="250" rx="6" fill="#f8fafc" stroke="#111111" strokeWidth="3" />
          <path d="M70 280h150M70 320h150M70 360h110" stroke="#E5E7EB" strokeWidth="6" />
          <circle cx="210" cy="400" r="8" fill="#166534" />
        </g>
      </g>
    </svg>
  );
}

function Board({
  result,
  showSplit,
  token,
  lit,
  overlay,
}: {
  result: PagingResult;
  showSplit: boolean;
  token: number;
  lit: number | null;
  overlay?: SceneOverlay | null;
}) {
  const tokenX = 250 + token * 280;
  const tokenY = 210 + Math.sin(token * Math.PI) * -30 + token * 80;
  return (
    <g>
      <rect x="16" y="16" width="808" height="928" rx="28" fill="url(#pcb)" stroke="#052e16" strokeWidth="8" />
      <path
        d="M120 80 H720 M120 160 H300 M540 160 H720 M420 300 V520 M180 520 H660"
        fill="none"
        stroke="#FACC15"
        strokeWidth="6"
        strokeLinecap="round"
        opacity="0.85"
      />
      <path d="M200 240 H640 M200 400 H640" fill="none" stroke="#F0FDF4" strokeWidth="3" opacity="0.45" />

      <g transform="translate(70,70)">
        <rect x="0" y="40" width="70" height="430" rx="10" fill="#111111" />
        {Array.from({ length: 8 }, (_, index) => (
          <rect key={index} x="10" y={58 + index * 48} width="50" height="28" rx="3" fill="#3f3f46" />
        ))}
        {Array.from({ length: 12 }, (_, index) => (
          <rect key={`c${index}`} x="8" y={480 + index * 8} width="10" height="5" fill="#FACC15" />
        ))}
        <text x="0" y="28" fill="#F0FDF4" fontSize="20" fontFamily="Inter, sans-serif">
          RAM
        </text>
      </g>
      <g transform="translate(700,70)">
        <rect x="0" y="40" width="70" height="430" rx="10" fill="#111111" />
        {Array.from({ length: 8 }, (_, index) => (
          <rect key={index} x="10" y={58 + index * 48} width="50" height="28" rx="3" fill="#3f3f46" />
        ))}
        <text x="-8" y="28" fill="#F0FDF4" fontSize="20" fontFamily="Inter, sans-serif">
          RAM
        </text>
      </g>

      <g transform="translate(230,90)">
        {Array.from({ length: 18 }, (_, index) => (
          <rect key={`t${index}`} x={-16} y={20 + index * 18} width="10" height="8" fill="#FACC15" />
        ))}
        {Array.from({ length: 18 }, (_, index) => (
          <rect key={`b${index}`} x={366} y={20 + index * 18} width="10" height="8" fill="#FACC15" />
        ))}
        <rect width="360" height="360" rx="18" fill="url(#metal)" stroke="#111111" strokeWidth="6" />
        <rect x="70" y="70" width="220" height="180" rx="12" fill="#0e1811" />
        <rect x="88" y="96" width="120" height="72" rx="8" fill={result.fault ? "#FACC15" : "#166534"} stroke="#F0FDF4" strokeWidth="3" />
        <text x="148" y="140" textAnchor="middle" fill={result.fault ? "#111111" : "#F0FDF4"} fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
          MMU
        </text>
        <text x="180" y="286" textAnchor="middle" fill="#111111" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="650">
          Processor
        </text>
        {(!overlay || overlay.focus === "ram" || overlay.focus === "tlb" || overlay.focus === "disk") && (
          <text x="180" y="318" textAnchor="middle" fill="#14532d" fontSize="16" fontFamily="Inter, sans-serif">
            table address, not the table
          </text>
        )}
        {showSplit && (
          <g>
            <text x="180" y="40" textAnchor="middle" fill="#111111" fontSize="20" fontFamily="ui-monospace, monospace">
              page {formatHex(result.page, 2)}
            </text>
          </g>
        )}
      </g>

      <g opacity={0.15 + token}>
        <circle cx={tokenX} cy={tokenY} r="16" fill="#FACC15" stroke="#111111" strokeWidth="3" />
      </g>

      <FrameGrid result={result} />
      {!overlay && lit != null && (
        <text x="420" y="900" textAnchor="middle" fill="#FACC15" fontSize="22" fontFamily="ui-monospace, monospace">
          frame {lit} lit
        </text>
      )}
      {!overlay && result.fault && (
        <text x="420" y="900" textAnchor="middle" fill="#FACC15" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
          page fault
        </text>
      )}
      {overlay && <LessonLayers overlay={overlay} />}
    </g>
  );
}
