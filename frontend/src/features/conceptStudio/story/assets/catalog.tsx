import type { ReactNode } from "react";
import type { AssetRenderer, EntityState, TokenArt } from "../types";
import { SoftGroup, UnderLabel } from "./primitives";

const STROKE = "#14532D";

/** Clean isometric house — reference style (green faces, white roof accents). */
const house: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <ellipse cx="0" cy="48" rx="36" ry="8" fill="#111111" opacity="0.08" />
    <path d="M-34,18 L0,-8 L34,18 Z" fill="#F0FDF4" stroke={STROKE} strokeWidth="1.4" />
    <path d="M-28,18 L-28,44 L0,56 L0,30 Z" fill="#166534" stroke={STROKE} strokeWidth="1.3" />
    <path d="M28,18 L28,44 L0,56 L0,30 Z" fill="#22C55E" stroke={STROKE} strokeWidth="1.3" />
    <path d="M-34,18 L0,30 L34,18 L0,-8 Z" fill="#86EFAC" stroke={STROKE} strokeWidth="1.3" />
    <rect x="-8" y="34" width="10" height="16" fill="#FEFCE8" stroke={STROKE} strokeWidth="1" />
    <rect x="6" y="28" width="10" height="10" fill="#F0FDF4" stroke={STROKE} strokeWidth="1" />
    <UnderLabel text={state.label ?? "Your home"} y={72} />
  </SoftGroup>
);

const office: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <ellipse cx="0" cy="52" rx="40" ry="9" fill="#111111" opacity="0.08" />
    <path d="M-36,20 L-36,-20 L0,-36 L0,4 Z" fill="#166534" stroke={STROKE} strokeWidth="1.3" />
    <path d="M36,20 L36,-20 L0,-36 L0,4 Z" fill="#22C55E" stroke={STROKE} strokeWidth="1.3" />
    <path d="M-36,-20 L0,-36 L36,-20 L0,-4 Z" fill="#86EFAC" stroke={STROKE} strokeWidth="1.3" />
    {[-18, -6, 6, 18].flatMap((x) =>
      [-8, 6].map((y) => <rect key={`${x}-${y}`} x={x - 4} y={y} width="8" height="8" fill="#F0FDF4" stroke={STROKE} strokeWidth="0.8" />),
    )}
    <UnderLabel text={state.label ?? "office"} y={68} />
  </SoftGroup>
);

const router: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <ellipse cx="0" cy="28" rx="30" ry="7" fill="#111111" opacity="0.08" />
    <path d="M-32,8 L-24,-6 H24 L32,8 Z" fill="#86EFAC" stroke={STROKE} strokeWidth="1.3" />
    <path d="M-32,8 H32 V22 H-32 Z" fill="#166534" stroke={STROKE} strokeWidth="1.3" />
    <path d="M32,8 L40,2 V16 L32,22 Z" fill="#14532D" stroke={STROKE} strokeWidth="1.2" />
    <line x1="-14" y1="-6" x2="-18" y2="-28" stroke={STROKE} strokeWidth="2" />
    <line x1="14" y1="-6" x2="18" y2="-28" stroke={STROKE} strokeWidth="2" />
    <circle cx="-18" cy="-28" r="3" fill="#65A30D" stroke={STROKE} />
    <circle cx="18" cy="-28" r="3" fill="#65A30D" stroke={STROKE} />
    {[0, 1, 2, 3].map((i) => (
      <circle key={i} cx={-12 + i * 8} cy="15" r="2" fill={state.hot ? "#FACC15" : "#F0FDF4"} />
    ))}
    <UnderLabel text={state.label ?? "Router"} y={42} />
  </SoftGroup>
);

const netSwitch: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <path d="M-40,6 L-30,-8 H30 L40,6 Z" fill="#E7E5E4" stroke={STROKE} strokeWidth="1.3" />
    <path d="M-40,6 H40 V20 H-40 Z" fill="#FFFFFF" stroke={STROKE} strokeWidth="1.3" />
    {[-28, -14, 0, 14, 28].map((x) => (
      <rect key={x} x={x - 5} y="9" width="10" height="8" rx="1" fill="#166534" />
    ))}
    <UnderLabel text={state.label ?? "Switch"} y={38} />
  </SoftGroup>
);

const serverRack: AssetRenderer = ({ state }) => {
  const units = 5;
  return (
    <SoftGroup>
      <ellipse cx="0" cy="58" rx="26" ry="7" fill="#111111" opacity="0.1" />
      <path d="M-22,48 L-22,-40 H22 V48 Z" fill="#166534" stroke={STROKE} strokeWidth="1.4" />
      <path d="M22,-40 L34,-32 V56 L22,48 Z" fill="#14532D" stroke={STROKE} strokeWidth="1.2" />
      <path d="M-22,-40 L-10,-48 H34 L22,-40 Z" fill="#86EFAC" stroke={STROKE} strokeWidth="1.2" />
      {Array.from({ length: units }, (_, i) => {
        const y = -32 + i * 14;
        return (
          <g key={i}>
            <rect x="-18" y={y} width="36" height="11" rx="1" fill="#0C1210" stroke="#65A30D" strokeWidth="1" />
            <circle cx="10" cy={y + 5.5} r="1.5" fill={state.hot && i === (state.open ?? 1) ? "#FACC15" : "#65A30D"} />
          </g>
        );
      })}
      <UnderLabel text={state.label ?? "Data centre"} y={74} />
    </SoftGroup>
  );
};

/** Professional human — simple silhouette, not stick figure. */
const developer: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <ellipse cx="0" cy="36" rx="16" ry="5" fill="#111111" opacity="0.1" />
    <circle cx="0" cy="-22" r="10" fill="#F0FDF4" stroke={STROKE} strokeWidth="1.4" />
    <path d="M-12,-10 Q0,4 12,-10 L10,22 Q0,28 -10,22 Z" fill="#166534" stroke={STROKE} strokeWidth="1.3" />
    <path d="M-10,22 L-12,38 M10,22 L12,38" stroke={STROKE} strokeWidth="2.2" strokeLinecap="round" />
    <path d="M-12,-2 L-20,10 M12,-2 L20,8" stroke={STROKE} strokeWidth="2" strokeLinecap="round" />
    <UnderLabel text={state.label ?? "You"} y={54} />
  </SoftGroup>
);

const laptop: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <rect x="-46" y="12" width="92" height="10" rx="2" fill="#292524" stroke={STROKE} strokeWidth="1.2" />
    <rect x="-42" y="-42" width="84" height="52" rx="4" fill="#111111" stroke={STROKE} strokeWidth="1.3" />
    <rect x="-36" y="-36" width="72" height="40" rx="2" fill="#0e1811" />
    <text x="-28" y="-18" fill="#FACC15" fontSize="9" fontFamily="ui-monospace, monospace">
      browser
    </text>
    <text x="-28" y="-4" fill="#86EFAC" fontSize="9" fontFamily="ui-monospace, monospace">
      {(state.variant as string) || "https://…"}
    </text>
    <UnderLabel text={state.label ?? "Laptop"} y={40} />
  </SoftGroup>
);

const phone: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <rect x="-14" y="-30" width="28" height="52" rx="5" fill="#111111" stroke={STROKE} strokeWidth="1.3" />
    <rect x="-10" y="-22" width="20" height="34" rx="2" fill="#F0FDF4" />
    <UnderLabel text={state.label ?? "Phone"} y={40} />
  </SoftGroup>
);

const monitor: AssetRenderer = ({ state }) => {
  const lines = String(state.variant ?? "code").split("|");
  return (
    <SoftGroup>
      <rect x="-50" y="-36" width="100" height="64" rx="6" fill="#1C1917" stroke={STROKE} strokeWidth="1.4" />
      <rect x="-44" y="-30" width="88" height="46" rx="3" fill="url(#story-screen)" />
      <text x="-38" y="-14" fill="#FACC15" fontSize="9" fontFamily="ui-monospace, monospace">
        {lines[0]}
      </text>
      <rect x="-8" y="30" width="16" height="8" fill="#44403C" />
      <rect x="-20" y="38" width="40" height="5" rx="1" fill="#292524" />
      <UnderLabel text={state.label ?? "Display"} y={56} />
    </SoftGroup>
  );
};

const browser: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <rect x="-48" y="-28" width="96" height="56" rx="6" fill="#111111" stroke={STROKE} strokeWidth="1.3" />
    <rect x="-42" y="-14" width="84" height="36" rx="3" fill="#F0FDF4" />
    <circle cx="-34" cy="-20" r="2.5" fill="#FACC15" />
    <circle cx="-24" cy="-20" r="2.5" fill="#65A30D" />
    <text x="-36" y="6" fill="#111111" fontSize="9" fontFamily="ui-monospace, monospace">
      {state.variant ?? "https://shop.example"}
    </text>
    <UnderLabel text={state.label ?? "Browser"} y={46} />
  </SoftGroup>
);

const desk: AssetRenderer = () => (
  <SoftGroup>
    <path d="M-64,0 H64 L52,16 H-52 Z" fill="#A8A29E" stroke={STROKE} strokeWidth="1.2" />
    <path d="M-52,16 H52 V22 H-52 Z" fill="#78716C" />
  </SoftGroup>
);

const tower: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <path d="M-24,40 L-24,-36 H24 V40 Z" fill="#E7E5E4" stroke={STROKE} strokeWidth="1.3" />
    <path d="M24,-36 L34,-28 V48 L24,40 Z" fill="#A8A29E" stroke={STROKE} strokeWidth="1.2" />
    {(state.open ?? 0) > 0.2 ? (
      <g>
        <rect x="-14" y="-18" width="18" height="14" rx="2" fill={state.variant === "cpu" ? "#FACC15" : "#166534"} stroke={STROKE} />
        <text x="-5" y="-7" textAnchor="middle" fill="#FFFFFF" fontSize="8" fontFamily="ui-monospace, monospace">
          CPU
        </text>
        <rect x="-14" y="2" width="28" height="8" fill="#65A30D" />
        <text x="0" y="9" textAnchor="middle" fill="#FFFFFF" fontSize="7" fontFamily="ui-monospace, monospace">
          MMU
        </text>
        <rect x="-14" y="16" width="28" height="12" fill="#FEFCE8" stroke={STROKE} />
        <text x="0" y="25" textAnchor="middle" fill="#111111" fontSize="7" fontFamily="ui-monospace, monospace">
          RAM
        </text>
      </g>
    ) : null}
    <UnderLabel text={state.label ?? "PC"} y={58} />
  </SoftGroup>
);

const cloudNode: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <ellipse cx="0" cy="6" rx="34" ry="12" fill="#F0FDF4" stroke={STROKE} strokeWidth="1.3" />
    <circle cx="-14" cy="-4" r="12" fill="#FFFFFF" stroke={STROKE} strokeWidth="1.2" />
    <circle cx="6" cy="-10" r="16" fill="#FFFFFF" stroke={STROKE} strokeWidth="1.2" />
    <circle cx="20" cy="0" r="10" fill="#FFFFFF" stroke={STROKE} strokeWidth="1.2" />
    <UnderLabel text={state.label ?? "Cloud"} y={36} />
  </SoftGroup>
);

const dbCylinder: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <ellipse cx="0" cy="-24" rx="26" ry="9" fill="#FEFCE8" stroke={STROKE} strokeWidth="1.3" />
    <path d="M-26,-24 V18" fill="none" stroke={STROKE} strokeWidth="1.3" />
    <path d="M26,-24 V18" fill="none" stroke={STROKE} strokeWidth="1.3" />
    <ellipse cx="0" cy="18" rx="26" ry="9" fill="#FACC15" stroke={STROKE} strokeWidth="1.3" />
    <UnderLabel text={state.label ?? "Database"} y={42} />
  </SoftGroup>
);

const loadBalancer: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <path d="M-34,6 L-22,-14 H22 L34,6 Z" fill="#FACC15" stroke={STROKE} strokeWidth="1.4" />
    <path d="M-34,6 H34 V20 H-34 Z" fill="#FEFCE8" stroke={STROKE} strokeWidth="1.3" />
    <text textAnchor="middle" y="5" fill="#111111" fontSize="12" fontFamily="ui-sans-serif, sans-serif" fontWeight="700">
      LB
    </text>
    <UnderLabel text={state.label ?? "Load balancer"} y={40} />
  </SoftGroup>
);

const arrayCells: AssetRenderer = ({ state }) => {
  const cells = String(state.variant ?? "A|B|C|D").split("|");
  const active = Number(state.open ?? -1);
  return (
    <SoftGroup>
      {cells.map((cell, i) => (
        <g key={`${cell}-${i}`} transform={`translate(${i * 34 - ((cells.length - 1) * 34) / 2}, 0)`}>
          <rect
            x="-14"
            y="-14"
            width="28"
            height="28"
            rx="4"
            fill={i === active ? "#FACC15" : "#FFFFFF"}
            stroke={STROKE}
            strokeWidth="1.4"
          />
          <text textAnchor="middle" y="5" fill="#111111" fontSize="12" fontFamily="ui-monospace, monospace" fontWeight="700">
            {cell}
          </text>
        </g>
      ))}
      <UnderLabel text={state.label ?? "array"} y={36} />
    </SoftGroup>
  );
};

const treeNode: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <circle cx="0" cy="0" r="16" fill={state.hot ? "#FACC15" : "#F0FDF4"} stroke={STROKE} strokeWidth="1.4" />
    <text textAnchor="middle" y="4" fill="#111111" fontSize="11" fontFamily="ui-monospace, monospace" fontWeight="700">
      {state.label ?? "N"}
    </text>
  </SoftGroup>
);

const neuralNode: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <circle cx="0" cy="0" r="12" fill={state.hot ? "#FACC15" : "#FFFFFF"} stroke={STROKE} strokeWidth="1.4" />
    <circle cx="0" cy="0" r="5" fill="#166534" opacity={state.hot ? 1 : 0.35} />
    {state.label ? <UnderLabel text={String(state.label)} y={28} /> : null}
  </SoftGroup>
);

const pipelineStage: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <rect x="-36" y="-16" width="72" height="32" rx="6" fill={state.hot ? "#FACC15" : "#FFFFFF"} stroke={STROKE} strokeWidth="1.4" />
    <text textAnchor="middle" y="5" fill="#111111" fontSize="11" fontFamily="ui-sans-serif, sans-serif" fontWeight="700">
      {state.label ?? "stage"}
    </text>
  </SoftGroup>
);

const pageCard: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <rect x="-20" y="-26" width="40" height="52" rx="3" fill={state.hot ? "#FEFCE8" : "#FFFFFF"} stroke={STROKE} strokeWidth="1.3" />
    <line x1="-12" y1="-12" x2="12" y2="-12" stroke="#166534" strokeWidth="1.4" />
    <line x1="-12" y1="-2" x2="12" y2="-2" stroke="#E5E7EB" strokeWidth="1.3" />
    <UnderLabel text={state.label ?? "page"} y={40} />
  </SoftGroup>
);

const processRoom: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <rect x="-36" y="-18" width="72" height="36" rx="4" fill={state.hot ? "#FEFCE8" : "#FFFFFF"} stroke={STROKE} strokeWidth="1.3" />
    <text textAnchor="middle" y="4" fill="#111111" fontSize="11" fontFamily="ui-sans-serif, sans-serif" fontWeight="700">
      {state.label ?? "P"}
    </text>
  </SoftGroup>
);

const resolver: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <rect x="-38" y="-24" width="76" height="48" rx="6" fill="#1C1917" stroke={STROKE} strokeWidth="1.3" />
    <rect x="-32" y="-18" width="64" height="14" rx="2" fill="#166534" />
    <text x="-26" y="-7" fill="#F0FDF4" fontSize="9" fontFamily="ui-monospace, monospace" fontWeight="700">
      DNS
    </text>
    <text x="-26" y="12" fill="#FACC15" fontSize="9" fontFamily="ui-monospace, monospace">
      {state.variant ?? "A ?"}
    </text>
    <UnderLabel text={state.label ?? "DNS resolver"} y={42} />
  </SoftGroup>
);

const ssd: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <rect x="-34" y="-10" width="68" height="24" rx="3" fill="#1C1917" stroke={STROKE} strokeWidth="1.3" />
    <rect x="-26" y="-4" width="36" height="12" rx="2" fill="#166534" />
    <UnderLabel text={state.label ?? "SSD"} y={32} />
  </SoftGroup>
);

const ramStick: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <rect x="-38" y="-8" width="76" height="16" rx="2" fill="#F0FDF4" stroke={STROKE} strokeWidth="1.3" />
    {[-28, -16, -4, 8, 20, 32].map((x) => (
      <rect key={x} x={x - 3} y="-4" width="6" height="8" fill="#166534" />
    ))}
    <UnderLabel text={state.label ?? "RAM"} y={28} />
  </SoftGroup>
);

const motherboard: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <rect x="-64" y="-44" width="128" height="88" rx="4" fill="#14532D" stroke={STROKE} strokeWidth="1.4" />
    <rect x="-18" y="-18" width="36" height="36" rx="2" fill="#FACC15" stroke="#111111" />
    <text textAnchor="middle" y="4" fill="#111111" fontSize="10" fontFamily="ui-monospace, monospace" fontWeight="700">
      CPU
    </text>
    <UnderLabel text={state.label ?? "Board"} y={58} />
  </SoftGroup>
);

const bank: AssetRenderer = office;
const cellTower: AssetRenderer = ({ state }) => (
  <SoftGroup>
    <line x1="0" y1="36" x2="0" y2="-40" stroke={STROKE} strokeWidth="3" />
    <path d="M-14,24 L0,36 L14,24" fill="none" stroke="#166534" strokeWidth="2" />
    <circle cx="0" cy="-44" r="5" fill="#65A30D" stroke={STROKE} />
    <UnderLabel text={state.label ?? "Tower"} y={52} />
  </SoftGroup>
);

export const ASSET_CATALOG: Record<string, AssetRenderer> = {
  developer,
  human: developer,
  house,
  office,
  bank,
  monitor,
  laptop,
  phone,
  router,
  switch: netSwitch,
  serverRack,
  tower,
  desk,
  cellTower,
  cloudNode,
  dbCylinder,
  loadBalancer,
  arrayCells,
  treeNode,
  neuralNode,
  pipelineStage,
  pageCard,
  processRoom,
  resolver,
  browser,
  ssd,
  ramStick,
  motherboard,
};

export function renderAsset(name: string, state: EntityState = {}, _hot = false, scale = 1): ReactNode {
  const renderer = ASSET_CATALOG[name];
  const merged = { ...state, hot: state.hot || _hot };
  if (!renderer) {
    return (
      <SoftGroup>
        <rect x="-18" y="-18" width="36" height="36" fill="#FEFCE8" stroke={STROKE} />
        <UnderLabel text={name} />
      </SoftGroup>
    );
  }
  return <g transform={scale !== 1 ? `scale(${scale})` : undefined}>{renderer({ state: merged, hot: Boolean(merged.hot), scale })}</g>;
}

export function TokenGlyph({ art, hot = false }: { art: TokenArt; hot?: boolean }) {
  if (art === "request" || art === "packet" || art === "letter") {
    return (
      <g>
        <ellipse cx="0" cy="0" rx="16" ry="10" fill="#FACC15" stroke="#14532D" strokeWidth="1.4" />
        <text textAnchor="middle" y="4" fill="#111111" fontSize="9" fontFamily="ui-sans-serif, sans-serif" fontWeight="700">
          {art === "request" ? "GET" : "PKT"}
        </text>
      </g>
    );
  }
  if (art === "query") {
    return (
      <g>
        <circle cx="0" cy="0" r="8" fill="#F0FDF4" stroke="#14532D" strokeWidth="1.3" />
        <text textAnchor="middle" y="4" fontSize="10" fontWeight="700" fill="#166534">
          ?
        </text>
      </g>
    );
  }
  if (art === "key") {
    return <circle cx="0" cy="0" r="6" fill="#FACC15" stroke="#14532D" strokeWidth="1.2" />;
  }
  if (art === "coin") {
    return <circle cx="0" cy="0" r="7" fill="#FACC15" stroke="#14532D" strokeWidth="1.3" />;
  }
  return <circle cx="0" cy="0" r="5" fill={hot ? "#FACC15" : "#65A30D"} stroke="#14532D" strokeWidth="1.2" />;
}
