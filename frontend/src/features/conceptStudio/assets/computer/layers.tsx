import type { SceneOverlay, SceneRow } from "../../engine/cutaway";

function valueOf(rows: SceneRow[], label: string): string {
  return rows.find((row) => row.label === label)?.value ?? "";
}

function Card({ overlay }: { overlay: SceneOverlay }) {
  return (
    <g transform="translate(170,468)">
      <rect width="500" height="128" rx="16" fill="#ffffff" stroke="#111111" strokeWidth="4" />
      <text x="18" y="36" fill="#111111" fontSize="26" fontFamily="Inter, sans-serif" fontWeight="700">
        {overlay.headline}
      </text>
      <text x="18" y="68" fill="#166534" fontSize="18" fontFamily="Inter, sans-serif">
        {overlay.detail}
      </text>
      <text x="18" y="104" fill="#111111" fontSize="18" fontFamily="ui-monospace, monospace">
        {overlay.rows.map((row) => `${row.label} ${row.value}`).join("   ")}
      </text>
    </g>
  );
}

function DieGraphic({ overlay }: { overlay: SceneOverlay }) {
  const focus = overlay.focus;
  if (focus === "tlb") {
    const hit = valueOf(overlay.rows, "TLB") === "hit";
    return (
      <g transform="translate(430,200)">
        <rect width="110" height="70" rx="8" fill={hit ? "#FACC15" : "#ffffff"} stroke="#111111" strokeWidth="3" />
        <text x="55" y="28" textAnchor="middle" fill="#111111" fontSize="16" fontFamily="Inter, sans-serif" fontWeight="700">
          TLB
        </text>
        <text x="55" y="52" textAnchor="middle" fill="#111111" fontSize="14" fontFamily="ui-monospace, monospace">
          {hit ? "page 3" : "empty"}
        </text>
      </g>
    );
  }
  if (focus === "alu") {
    return (
      <g transform="translate(250,250)">
        <rect width="90" height="48" rx="8" fill="#F0FDF4" stroke="#166534" strokeWidth="3" />
        <rect x="110" width="90" height="48" rx="8" fill="#F0FDF4" stroke="#166534" strokeWidth="3" />
        <rect x="230" width="110" height="48" rx="8" fill="#FACC15" stroke="#111111" strokeWidth="3" />
        <text x="45" y="30" textAnchor="middle" fontSize="16" fontFamily="ui-monospace, monospace">
          {valueOf(overlay.rows, "A")}
        </text>
        <text x="155" y="30" textAnchor="middle" fontSize="16" fontFamily="ui-monospace, monospace">
          {valueOf(overlay.rows, "B")}
        </text>
        <text x="285" y="30" textAnchor="middle" fontSize="16" fontFamily="ui-monospace, monospace" fontWeight="700">
          {valueOf(overlay.rows, "R3")}
        </text>
      </g>
    );
  }
  if (focus === "pipeline" || focus === "branch") {
    const stages = ["IF", "ID", "EX", "WB"];
    return (
      <g transform="translate(250,250)">
        {stages.map((name, index) => {
          const held = valueOf(overlay.rows, name);
          const bubble = held === "·" || held === "";
          return (
            <g key={name} transform={`translate(${index * 78},0)`}>
              <rect width="70" height="64" rx="8" fill={bubble ? "#FACC15" : "#ffffff"} stroke="#111111" strokeWidth="3" />
              <text x="35" y="26" textAnchor="middle" fill="#111111" fontSize="14" fontFamily="Inter, sans-serif" fontWeight="700">
                {name}
              </text>
              <text x="35" y="48" textAnchor="middle" fill="#111111" fontSize="16" fontFamily="ui-monospace, monospace">
                {bubble ? "—" : held}
              </text>
            </g>
          );
        })}
      </g>
    );
  }
  if (focus === "cores") {
    return (
      <g transform="translate(250,240)">
        <rect width="120" height="80" rx="10" fill="#FACC15" stroke="#111111" strokeWidth="3" />
        <rect x="150" width="120" height="80" rx="10" fill={valueOf(overlay.rows, "Stale") === "yes" ? "#ffffff" : "#FACC15"} stroke="#111111" strokeWidth="3" />
        <text x="60" y="32" textAnchor="middle" fontSize="16" fontFamily="Inter, sans-serif" fontWeight="700">
          Core A
        </text>
        <text x="60" y="58" textAnchor="middle" fontSize="18" fontFamily="ui-monospace, monospace">
          {valueOf(overlay.rows, "A")}
        </text>
        <text x="210" y="32" textAnchor="middle" fontSize="16" fontFamily="Inter, sans-serif" fontWeight="700">
          Core B
        </text>
        <text x="210" y="58" textAnchor="middle" fontSize="18" fontFamily="ui-monospace, monospace">
          {valueOf(overlay.rows, "B")}
        </text>
      </g>
    );
  }
  if (focus === "interrupt" || focus === "syscall") {
    return (
      <g transform="translate(250,250)">
        <rect width="140" height="56" rx="8" fill="#F0FDF4" stroke="#166534" strokeWidth="3" />
        <rect x="170" width="28" height="56" fill="#FACC15" stroke="#111111" strokeWidth="3" />
        <rect x="230" width="150" height="56" rx="8" fill="#166534" stroke="#111111" strokeWidth="3" />
        <text x="70" y="34" textAnchor="middle" fill="#111111" fontSize="16" fontFamily="Inter, sans-serif">
          {focus === "syscall" ? "Program" : "Saved PC"}
        </text>
        <text x="305" y="34" textAnchor="middle" fill="#F0FDF4" fontSize="16" fontFamily="Inter, sans-serif">
          {focus === "syscall" ? "Kernel" : "Handler"}
        </text>
      </g>
    );
  }
  if (focus === "cache" || focus === "hierarchy") {
    return (
      <g transform="translate(250,200)">
        {["Register", "L1", "RAM", "SSD"].map((name, index) => (
          <g key={name} transform={`translate(0,${index * 36})`}>
            <rect width="150" height="30" rx="6" fill={valueOf(overlay.rows, "Stop") === name ? "#FACC15" : "#ffffff"} stroke="#111111" strokeWidth="2" />
            <text x="12" y="21" fill="#111111" fontSize="16" fontFamily="Inter, sans-serif">
              {name}
            </text>
          </g>
        ))}
      </g>
    );
  }
  return null;
}

function DiskStrip({ overlay }: { overlay: SceneOverlay }) {
  const storage = overlay.focus === "disk" || overlay.focus === "blocks" || overlay.focus === "dma" || overlay.focus === "ssd";
  if (!storage) return null;
  return (
    <g transform="translate(48,820)">
      <rect width="744" height="90" rx="14" fill="#111111" />
      <circle cx="70" cy="45" r="28" fill="#FACC15" stroke="#F0FDF4" strokeWidth="4" />
      <text x="120" y="40" fill="#F0FDF4" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
        {overlay.focus === "ssd" ? "SSD" : overlay.focus === "dma" ? "Device DMA" : "Disk blocks"}
      </text>
      <text x="120" y="68" fill="#FACC15" fontSize="18" fontFamily="ui-monospace, monospace">
        {overlay.detail}
      </text>
    </g>
  );
}

export function LessonLayers({ overlay }: { overlay: SceneOverlay }) {
  return (
    <g>
      <DieGraphic overlay={overlay} />
      <DiskStrip overlay={overlay} />
      <Card overlay={overlay} />
    </g>
  );
}
