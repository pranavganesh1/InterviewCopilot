import {
  Developer,
  FullStage,
  House,
  Monitor,
  Phone,
  RouterDevice,
  ServerRack2D,
  SwitchDevice,
} from "../authored/props";
import type { Picture } from "../shared/iso";
import { picNumber, picString } from "../shared/iso";

const HOPS = ["browser", "switch", "router", "dns", "server", "cdn"] as const;

export default function NetworkPath({ picture, progress }: { picture: Picture; progress: number }) {
  const hop = picNumber(picture, "hop", Math.floor(progress * (HOPS.length - 1)));
  const focus = picString(picture, "focus", HOPS[Math.min(HOPS.length - 1, hop)]);
  const packet = picString(picture, "packet", "GET /");
  const positions = [
    { x: 80, y: 180 },
    { x: 300, y: 250 },
    { x: 500, y: 250 },
    { x: 500, y: 80 },
    { x: 740, y: 200 },
    { x: 940, y: 200 },
  ];
  const token = positions[Math.max(0, Math.min(positions.length - 1, hop))];

  return (
    <FullStage
      title={picString(picture, "title", "Opening a website")}
      caption={picString(picture, "caption", "A person, a home network, then the wider internet.")}
      detail={picString(picture, "detail")}
    >
      <House x={40} y={300} />
      <Developer x={40} y={200} />
      <Phone x={150} y={240} label="browser" />
      <Monitor
        x={200}
        y={120}
        wide={240}
        title="Browser"
        lines={["https://example.com", packet, focus === "browser" ? "resolving…" : "connected"]}
      />
      <SwitchDevice x={300} y={320} hot={focus === "switch" || hop >= 1} />
      <RouterDevice x={500} y={320} hot={focus === "router" || hop >= 2} />
      <Monitor
        x={470}
        y={40}
        wide={200}
        title="DNS resolver"
        lines={["A?", focus === "dns" ? "203.0.113.10" : "…", "TTL 300"]}
      />
      <ServerRack2D x={760} y={160} hot={focus === "server" || hop >= 4} label="Origin" />
      <ServerRack2D x={940} y={160} hot={focus === "cdn" || hop >= 5} label="CDN PoP" />

      <path
        d="M260 300 C320 300, 340 340, 390 340 S470 340, 500 340 M570 340 C620 340, 700 300, 760 260 M860 260 H940"
        fill="none"
        stroke="#166534"
        strokeWidth="4"
        strokeDasharray="10 8"
        opacity="0.55"
      />
      <path d="M570 320 C560 220, 560 160, 560 120" fill="none" stroke="#FACC15" strokeWidth="4" strokeDasharray="8 6" />

      <g transform={`translate(${token.x}, ${token.y})`}>
        <rect width="92" height="36" rx="10" fill="#166534" stroke="#FACC15" strokeWidth="2" />
        <text x="46" y="23" textAnchor="middle" fill="#ffffff" fontSize="12" fontFamily="ui-monospace, monospace" fontWeight="700">
          {packet}
        </text>
      </g>
    </FullStage>
  );
}
