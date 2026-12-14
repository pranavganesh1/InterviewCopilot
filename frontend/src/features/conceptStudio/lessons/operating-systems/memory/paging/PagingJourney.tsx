import type { ReactNode } from "react";
import { formatHex, type LabResult } from "../../../../simulations/paging";
import type { JourneyScene } from "./lesson";

const CODE = [
  "#include <stdio.h>",
  "",
  "int main() {",
  "    int x = 25;",
  "    printf(\"%d\", x);",
  "    return 0;",
  "}",
];

type Focus = "case" | "cpu" | "mmu" | "ram" | "table" | "none";

export default function PagingJourney({
  scene,
  progress,
  faultMode,
  lab,
}: {
  scene: JourneyScene;
  progress: number;
  faultMode: "missing" | "forbidden";
  lab: LabResult;
}) {
  return (
    <svg viewBox="0 0 1100 640" className="h-full w-full" role="img" aria-label="Paging lesson scene">
      <defs>
        <linearGradient id="pj-pcb" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#166534" />
          <stop offset="1" stopColor="#14532d" />
        </linearGradient>
        <linearGradient id="pj-metal" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#f8fafc" />
          <stop offset="1" stopColor="#cbd5e1" />
        </linearGradient>
        <pattern id="pj-desk" width="24" height="24" patternUnits="userSpaceOnUse">
          <path d="M12 0 L24 12 L12 24 L0 12 Z" fill="none" stroke="#E5E7EB" strokeWidth="1" />
        </pattern>
      </defs>
      <rect width="1100" height="640" fill="#FAFAF8" />
      {scene === "editor" && <EditorScene />}
      {scene === "compile" && <CompileScene progress={progress} />}
      {scene === "launch" && <LaunchScene progress={progress} />}
      {scene === "space" && <AddressSpaceScene />}
      {scene === "cpu" && <CpuScene progress={progress} />}
      {scene === "mmu" && <MmuScene progress={progress} />}
      {scene === "pages" && <PagesScene />}
      {scene === "lookup" && <LookupScene progress={progress} />}
      {(scene === "physical" || scene === "laboratory" || scene === "check") && (
        <CalculationScene progress={scene === "physical" ? progress : 1} lab={lab} />
      )}
      {scene === "fault" && <FaultScene mode={faultMode} progress={progress} />}
    </svg>
  );
}

function EditorScene() {
  return (
    <g>
      <DeskBackdrop />
      <Developer x={36} y={210} />
      <Monitor x={210} y={70} w={520} h={400} title="main.c — Visual Studio Code">
        {CODE.map((line, index) => (
          <g key={index}>
            {line.includes("int x") && (
              <rect x="28" y={54 + index * 36} width="460" height="34" rx="6" fill="#FEFCE8" />
            )}
            <text x="40" y={78 + index * 36} fill="#a8a29e" fontSize="15" fontFamily="ui-monospace, monospace">
              {index + 1}
            </text>
            <text
              x="72"
              y={78 + index * 36}
              fill={line.startsWith("#") || line.includes("int ") || line.includes("return") ? "#166534" : "#111111"}
              fontSize="18"
              fontFamily="ui-monospace, monospace"
              fontWeight="700"
            >
              {line || " "}
            </text>
          </g>
        ))}
      </Monitor>
      <ClosedTower x={780} y={120} open={0} focus="none" />
      <Caption text="Source code is text. The processor cannot run this file." />
    </g>
  );
}

function CompileScene({ progress }: { progress: number }) {
  const travel = Math.min(1, progress * 1.15);
  return (
    <g>
      <DeskBackdrop />
      <Monitor x={40} y={80} w={340} h={360} title="main.c">
        <text x="36" y="90" fill="#166534" fontSize="18" fontFamily="ui-monospace, monospace" fontWeight="700">
          int x = 25;
        </text>
        <text x="36" y="130" fill="#111111" fontSize="18" fontFamily="ui-monospace, monospace">
          printf("%d", x);
        </text>
        <text x="36" y="200" fill="#78716c" fontSize="16" fontFamily="Inter, sans-serif">
          Source text for people and for GCC.
        </text>
      </Monitor>
      <g transform={`translate(${360 + travel * 160}, 230)`}>
        <rect width="140" height="72" rx="14" fill="#166534" />
        <text x="70" y="32" textAnchor="middle" fill="#FACC15" fontSize="14" fontFamily="Inter, sans-serif" fontWeight="700">
          terminal
        </text>
        <text x="70" y="56" textAnchor="middle" fill="#ffffff" fontSize="22" fontFamily="ui-monospace, monospace" fontWeight="700">
          gcc main.c
        </text>
      </g>
      <Monitor x={720} y={80} w={340} h={360} title="program (executable)">
        <text x="36" y="90" fill={travel > 0.4 ? "#111111" : "#a8a29e"} fontSize="18" fontFamily="ui-monospace, monospace" fontWeight="700">
          {travel > 0.4 ? "machine instructions" : "waiting for gcc…"}
        </text>
        {travel > 0.55 && (
          <>
            <rect x="36" y="120" width="260" height="18" rx="4" fill="#F0FDF4" stroke="#166534" />
            <rect x="36" y="152" width="200" height="18" rx="4" fill="#F0FDF4" stroke="#166534" />
            <rect x="36" y="184" width="240" height="18" rx="4" fill="#F0FDF4" stroke="#166534" />
            <text x="36" y="250" fill="#44403c" fontSize="15" fontFamily="Inter, sans-serif">
              File on disk. RAM is not full yet.
            </text>
          </>
        )}
      </Monitor>
      <Caption text="Compilation writes an executable. It does not load the whole program into RAM." />
    </g>
  );
}

function LaunchScene({ progress }: { progress: number }) {
  const phase = Math.min(3, Math.floor(progress * 4));
  const rows = [
    "Process created",
    "Private virtual address space",
    "Code and data prepared for demand",
    "Whole file is not copied into RAM",
  ];
  return (
    <g>
      <DeskBackdrop />
      <ClosedTower x={70} y={90} open={0.35} focus="none" label="executable on disk" />
      <path d="M360 280 H430" stroke="#166534" strokeWidth="6" strokeLinecap="round" markerEnd="url(#arrow)" />
      <text x="380" y="260" fill="#166534" fontSize="18" fontFamily="Inter, sans-serif" fontWeight="700">
        run
      </text>
      <WindowPanel x={450} y={70} w={600} h={460} title="Operating system · new process">
        {rows.map((row, index) => (
          <g key={row} opacity={index <= phase ? 1 : 0.25}>
            <rect
              x="28"
              y={70 + index * 78}
              width="540"
              height="64"
              rx="12"
              fill={index === phase ? "#FACC15" : "#ffffff"}
              stroke="#166534"
              strokeWidth="2"
            />
            <text x="52" y={110 + index * 78} fill="#111111" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
              {index + 1}. {row}
            </text>
          </g>
        ))}
      </WindowPanel>
      <Caption text="The OS creates a process and a virtual address space. Pages arrive when touched." />
    </g>
  );
}

function AddressSpaceScene() {
  const regions = [
    { name: "Stack", note: "calls and locals grow downward", fill: "#FEFCE8" },
    { name: "Heap", note: "dynamic allocation grows upward", fill: "#ffffff" },
    { name: "Data", note: "variable x lives here in this lesson", fill: "#FACC15" },
    { name: "Code", note: "machine instructions for main", fill: "#F0FDF4" },
  ];
  return (
    <g>
      <text x="70" y="56" fill="#166534" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
        This process only · private virtual address space
      </text>
      {regions.map((region, index) => (
        <g key={region.name} transform={`translate(70, ${90 + index * 120})`}>
          <rect width="960" height="100" rx="16" fill={region.fill} stroke="#166534" strokeWidth="2.5" />
          <text x="36" y="42" fill="#111111" fontSize="28" fontFamily="Inter, sans-serif" fontWeight="700">
            {region.name}
          </text>
          <text x="36" y="74" fill="#44403c" fontSize="18" fontFamily="Inter, sans-serif">
            {region.note}
          </text>
          <text x="900" y="58" textAnchor="end" fill="#78716c" fontSize="16" fontFamily="ui-monospace, monospace">
            VA region
          </text>
        </g>
      ))}
    </g>
  );
}

function CpuScene({ progress }: { progress: number }) {
  const tokenX = 300 + progress * 280;
  return (
    <g>
      <DeskBackdrop />
      <Developer x={20} y={240} />
      <Monitor x={180} y={90} w={280} h={220} title="running program">
        <text x="36" y="90" fill="#FACC15" fontSize="16" fontFamily="ui-monospace, monospace">
          load
        </text>
        <text x="36" y="130" fill="#ffffff" fontSize="28" fontFamily="ui-monospace, monospace" fontWeight="700">
          0x0325
        </text>
        <text x="36" y="170" fill="#86efac" fontSize="14" fontFamily="Inter, sans-serif">
          illustrative virtual address
        </text>
      </Monitor>
      <OpenComputer x={520} y={40} open={1} focus="cpu" progress={progress} />
      <g transform={`translate(${tokenX}, 300)`}>
        <rect width="160" height="48" rx="10" fill="#FACC15" stroke="#111111" strokeWidth="2" />
        <text x="80" y="32" textAnchor="middle" fill="#111111" fontSize="18" fontFamily="ui-monospace, monospace" fontWeight="700">
          0x0325
        </text>
      </g>
      <Caption text="Teaching address 0x0325 — not an address GCC is guaranteed to assign." />
    </g>
  );
}

function MmuScene({ progress }: { progress: number }) {
  return (
    <g>
      <DeskBackdrop />
      <OpenComputer x={80} y={30} open={1} focus="mmu" progress={progress} zoom />
      <WindowPanel x={620} y={80} w={440} h={420} title="Why the MMU">
        <text x="32" y="90" fill="#111111" fontSize="20" fontFamily="Inter, sans-serif" fontWeight="700">
          Virtual address 0x0325
        </text>
        <text x="32" y="140" fill="#44403c" fontSize="17" fontFamily="Inter, sans-serif">
          The core cannot use this number to index RAM.
        </text>
        <rect x="32" y="170" width="376" height="64" rx="12" fill="#FACC15" />
        <text x="52" y="210" fill="#111111" fontSize="20" fontFamily="Inter, sans-serif" fontWeight="700">
          MMU translates before the bus
        </text>
        <text x="32" y="280" fill="#111111" fontSize="17" fontFamily="Inter, sans-serif">
          Physical address comes after the
        </text>
        <text x="32" y="308" fill="#111111" fontSize="17" fontFamily="Inter, sans-serif">
          page table lookup.
        </text>
        <text x="32" y="360" fill="#78716c" fontSize="15" fontFamily="Inter, sans-serif">
          Case open · CPU and MMU highlighted
        </text>
      </WindowPanel>
      <Caption text="RAM is never addressed with the virtual number." />
    </g>
  );
}

function PagesScene() {
  return (
    <g>
      <text x="70" y="50" fill="#166534" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
        Virtual memory · pages of 256 bytes (teaching size)
      </text>
      <text x="70" y="330" fill="#166534" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
        Physical memory · frames of the same size
      </text>
      {Array.from({ length: 8 }, (_, index) => (
        <g key={index}>
          <rect
            x={70 + index * 120}
            y={80}
            width="104"
            height="88"
            rx="12"
            fill={index === 3 ? "#FACC15" : "#ffffff"}
            stroke="#166534"
            strokeWidth="2.5"
          />
          <text x={122 + index * 120} y={122} textAnchor="middle" fill="#111111" fontSize="18" fontFamily="Inter, sans-serif" fontWeight="700">
            page {index}
          </text>
          <text x={122 + index * 120} y={148} textAnchor="middle" fill="#44403c" fontSize="14" fontFamily="Inter, sans-serif">
            256 B
          </text>
          <rect
            x={70 + index * 120}
            y={360}
            width="104"
            height="88"
            rx="12"
            fill={index === 7 ? "#F0FDF4" : "#ffffff"}
            stroke="#111111"
            strokeWidth="2"
          />
          <text x={122 + index * 120} y={402} textAnchor="middle" fill="#111111" fontSize="18" fontFamily="Inter, sans-serif" fontWeight="700">
            frame {index}
          </text>
          <text x={122 + index * 120} y={428} textAnchor="middle" fill="#44403c" fontSize="14" fontFamily="Inter, sans-serif">
            256 B
          </text>
        </g>
      ))}
      <path d="M422 180 V340" stroke="#FACC15" strokeWidth="4" strokeDasharray="8 6" />
      <text x="70" y={520} fill="#111111" fontSize="18" fontFamily="Inter, sans-serif">
        Page 3 will map to frame 7. Modern systems commonly use 4 KiB pages.
      </text>
      <text x="70" y={560} fill="#78716c" fontSize="15" fontFamily="Inter, sans-serif">
        Diagram blocks, not individual RAM chips.
      </text>
    </g>
  );
}

function LookupScene({ progress }: { progress: number }) {
  const highlight = progress > 0.35;
  return (
    <g>
      <OpenComputer x={40} y={40} open={1} focus="table" progress={progress} />
      <WindowPanel x={480} y={50} w={580} h={500} title="Page table · data structure in RAM">
        <text x="28" y="72" fill="#78716c" fontSize="15" fontFamily="Inter, sans-serif" fontWeight="700">
          Page
        </text>
        <text x="120" y="72" fill="#78716c" fontSize="15" fontFamily="Inter, sans-serif" fontWeight="700">
          Allowed
        </text>
        <text x="240" y="72" fill="#78716c" fontSize="15" fontFamily="Inter, sans-serif" fontWeight="700">
          Resident
        </text>
        <text x="380" y="72" fill="#78716c" fontSize="15" fontFamily="Inter, sans-serif" fontWeight="700">
          Frame
        </text>
        {[
          ["1", "yes", "yes", "4"],
          ["3", "yes", "yes", "7"],
          ["4", "no", "—", "—"],
        ].map((row, index) => (
          <g key={row[0]}>
            {row[0] === "3" && highlight && (
              <rect x="20" y={92 + index * 72} width="540" height="60" rx="10" fill="#FACC15" />
            )}
            <text x="40" y={130 + index * 72} fill="#111111" fontSize="22" fontFamily="ui-monospace, monospace" fontWeight="700">
              {row[0]}
            </text>
            <text x="140" y={130 + index * 72} fill="#111111" fontSize="22" fontFamily="Inter, sans-serif">
              {row[1]}
            </text>
            <text x="270" y={130 + index * 72} fill="#111111" fontSize="22" fontFamily="Inter, sans-serif">
              {row[2]}
            </text>
            <text x="400" y={130 + index * 72} fill="#111111" fontSize="22" fontFamily="ui-monospace, monospace" fontWeight="700">
              {row[3]}
            </text>
          </g>
        ))}
        <text x="28" y="360" fill="#111111" fontSize="17" fontFamily="Inter, sans-serif">
          Lookup: virtual page 3 → physical frame 7.
        </text>
        <text x="28" y="400" fill="#44403c" fontSize="15" fontFamily="Inter, sans-serif">
          The operating system chooses where this table lives. It is not fixed to particular frames in every machine.
        </text>
      </WindowPanel>
    </g>
  );
}

function CalculationScene({ progress, lab }: { progress: number; lab: LabResult }) {
  const lines = [
    `${lab.pageSize === 256 && lab.page === 3 ? "805" : "address"} // ${lab.pageSize} = ${lab.page}`,
    `offset = ${lab.offset}`,
    lab.kind === "hit" && lab.physical != null
      ? `(${lab.frame} × ${lab.pageSize}) + ${lab.offset} = ${lab.physical}`
      : lab.kind === "not-resident"
        ? "page is not in RAM"
        : "access is not allowed",
    lab.physical != null ? `${formatHex(lab.physical)} · ${lab.physical}` : "no physical address",
  ];
  const visible = Math.max(1, Math.ceil(progress * lines.length));
  return (
    <g>
      <WindowPanel x={40} y={40} w={580} h={520} title="Physical address arithmetic">
        {lines.slice(0, visible).map((line, index) => (
          <g key={line}>
            <rect x="24" y={70 + index * 90} width="530" height="72" rx="12" fill={index === visible - 1 ? "#FEFCE8" : "#ffffff"} stroke="#E5E7EB" />
            <text x="44" y={116 + index * 90} fill="#111111" fontSize="24" fontFamily="ui-monospace, monospace" fontWeight="700">
              {line}
            </text>
          </g>
        ))}
      </WindowPanel>
      <g transform="translate(660, 80)">
        <text x="0" y="0" fill="#166534" fontSize="18" fontFamily="Inter, sans-serif" fontWeight="700">
          Frame map (diagram)
        </text>
        {Array.from({ length: 8 }, (_, frame) => (
          <g key={frame} transform={`translate(${(frame % 4) * 100}, ${40 + Math.floor(frame / 4) * 100})`}>
            <rect
              width="88"
              height="80"
              rx="12"
              fill={lab.kind === "hit" && frame === lab.frame ? "#FACC15" : "#ffffff"}
              stroke="#166534"
              strokeWidth="2.5"
            />
            <text x="44" y="48" textAnchor="middle" fill="#111111" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
              {frame}
            </text>
          </g>
        ))}
        <text x="0" y="280" fill="#44403c" fontSize="15" fontFamily="Inter, sans-serif">
          Teaching page size 256 B. Common modern size: 4 KiB.
        </text>
      </g>
    </g>
  );
}

function FaultScene({ mode, progress }: { mode: "missing" | "forbidden"; progress: number }) {
  const steps =
    mode === "missing"
      ? ["CPU raises a page fault", "Operating system runs", "Page may be loaded if appropriate", "Table updated · instruction retries"]
      : ["CPU raises a fault", "Access is not allowed", "No page is loaded from disk", "The process is told · not a disk read"];
  const active = Math.min(steps.length - 1, Math.floor(progress * steps.length));
  return (
    <g>
      <OpenComputer x={40} y={60} open={1} focus={mode === "missing" ? "ram" : "cpu"} progress={progress} />
      <g transform="translate(520, 60)">
        <text x="0" y="24" fill="#166534" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
          {mode === "missing" ? "Allowed, not resident" : "Unauthorized or invalid"}
        </text>
        {steps.map((step, index) => (
          <g key={step} transform={`translate(0, ${50 + index * 110})`}>
            <rect
              width="540"
              height="88"
              rx="14"
              fill={index === active ? "#FACC15" : "#ffffff"}
              stroke="#111111"
              strokeWidth="2"
            />
            <text x="28" y="52" fill="#111111" fontSize="20" fontFamily="Inter, sans-serif" fontWeight="700">
              {index + 1}. {step}
            </text>
          </g>
        ))}
      </g>
    </g>
  );
}

function DeskBackdrop() {
  return (
    <g>
      <rect x="0" y="470" width="1100" height="170" fill="url(#pj-desk)" />
      <rect x="40" y="470" width="1020" height="16" rx="4" fill="#111111" />
    </g>
  );
}

function Developer({ x, y }: { x: number; y: number }) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <ellipse cx="70" cy="210" rx="64" ry="14" fill="#E5E7EB" />
      <path d="M40 90c-8 36-4 70 10 96h70c8-28 10-62 0-96-16 14-46 14-80 0z" fill="#166534" />
      <path d="M62 104h28" stroke="#FACC15" strokeWidth="5" strokeLinecap="round" />
      <circle cx="74" cy="48" r="30" fill="#e7c4a8" />
      <path d="M48 42c2-28 52-32 56-2 2 12-6 18-14 14-6 14-34 16-42 0-6 4-10-6 0-12z" fill="#111111" />
      <circle cx="64" cy="50" r="2.5" fill="#111111" />
      <circle cx="84" cy="50" r="2.5" fill="#111111" />
      <path d="M66 62c5 5 12 5 16 0" fill="none" stroke="#111111" strokeWidth="2" strokeLinecap="round" />
    </g>
  );
}

function Monitor({
  x,
  y,
  w,
  h,
  title,
  children,
}: {
  x: number;
  y: number;
  w: number;
  h: number;
  title: string;
  children: ReactNode;
}) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <rect width={w} height={h} rx="14" fill="#111111" />
      <rect x="10" y="10" width={w - 20} height={h - 48} rx="8" fill="#0e1811" />
      <rect x="10" y="10" width={w - 20} height="36" rx="8" fill="#166534" />
      <rect x="10" y="30" width={w - 20} height="16" fill="#166534" />
      <text x="24" y="34" fill="#ffffff" fontSize="14" fontFamily="Inter, sans-serif" fontWeight="700">
        {title}
      </text>
      <g transform="translate(10, 46)">{children}</g>
      <rect x={w / 2 - 18} y={h - 30} width="36" height="12" rx="3" fill="#44403c" />
      <rect x={w / 2 - 48} y={h - 14} width="96" height="10" rx="3" fill="#111111" />
    </g>
  );
}

function ClosedTower({
  x,
  y,
  open,
  focus,
  label,
}: {
  x: number;
  y: number;
  open: number;
  focus: Focus;
  label?: string;
}) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <OpenComputer x={0} y={0} open={open} focus={focus} progress={1} compact />
      {label && (
        <text x="120" y="420" textAnchor="middle" fill="#111111" fontSize="16" fontFamily="Inter, sans-serif" fontWeight="700">
          {label}
        </text>
      )}
    </g>
  );
}

function OpenComputer({
  x,
  y,
  open,
  focus,
  progress,
  zoom,
  compact,
}: {
  x: number;
  y: number;
  open: number;
  focus: Focus;
  progress: number;
  zoom?: boolean;
  compact?: boolean;
}) {
  const scale = zoom ? 1.15 : compact ? 0.85 : 1;
  const cpuHot = focus === "cpu" || focus === "mmu";
  const mmuHot = focus === "mmu";
  const ramHot = focus === "ram" || focus === "table";
  const door = open * (compact ? 120 : 160);
  return (
    <g transform={`translate(${x}, ${y}) scale(${scale})`}>
      <polygon points="40,40 280,40 280,420 40,420" fill="#f8fafc" stroke="#111111" strokeWidth="3" />
      <polygon points="280,40 340,10 340,390 280,420" fill="#E5E7EB" stroke="#111111" strokeWidth="3" />
      <polygon points="40,40 100,10 340,10 280,40" fill="#ffffff" stroke="#111111" strokeWidth="3" />
      <circle cx="70" cy="70" r="7" fill="#FACC15" stroke="#111111" strokeWidth="2" />
      <rect x="60" y="100" width="190" height="8" rx="2" fill="#111111" />
      <rect x="60" y="120" width="190" height="8" rx="2" fill="#111111" />

      <g transform="translate(55, 150)">
        <rect width="200" height="240" rx="10" fill="url(#pj-pcb)" stroke="#052e16" strokeWidth="3" />
        <path d="M20 40 H180 M20 120 H100 M120 120 H180 M100 40 V200" fill="none" stroke="#FACC15" strokeWidth="3" opacity="0.85" />

        <g transform="translate(55, 30)">
          <rect
            width="100"
            height="100"
            rx="10"
            fill="url(#pj-metal)"
            stroke={cpuHot ? "#FACC15" : "#111111"}
            strokeWidth={cpuHot ? 4 : 2}
          />
          <rect x="18" y="22" width="64" height="40" rx="6" fill="#0e1811" />
          <text x="50" y="48" textAnchor="middle" fill="#F0FDF4" fontSize="14" fontFamily="Inter, sans-serif" fontWeight="700">
            CPU
          </text>
          <rect
            x="22"
            y="58"
            width="56"
            height="22"
            rx="5"
            fill={mmuHot ? "#FACC15" : "#166534"}
            stroke="#111111"
            strokeWidth="1.5"
          />
          <text x="50" y="74" textAnchor="middle" fill={mmuHot ? "#111111" : "#F0FDF4"} fontSize="11" fontFamily="Inter, sans-serif" fontWeight="700">
            MMU
          </text>
        </g>

        <g transform="translate(18, 150)">
          <rect
            width="40"
            height="70"
            rx="6"
            fill="#111111"
            stroke={ramHot ? "#FACC15" : "#F0FDF4"}
            strokeWidth={ramHot ? 3 : 1}
          />
          {Array.from({ length: 5 }, (_, i) => (
            <rect key={i} x="6" y={8 + i * 12} width="28" height="8" rx="1" fill="#3f3f46" />
          ))}
          <text x="20" y="-8" textAnchor="middle" fill="#F0FDF4" fontSize="11" fontFamily="Inter, sans-serif" fontWeight="700">
            RAM
          </text>
        </g>
        <g transform="translate(142, 150)">
          <rect
            width="40"
            height="70"
            rx="6"
            fill="#111111"
            stroke={ramHot ? "#FACC15" : "#F0FDF4"}
            strokeWidth={ramHot ? 3 : 1}
          />
          {Array.from({ length: 5 }, (_, i) => (
            <rect key={i} x="6" y={8 + i * 12} width="28" height="8" rx="1" fill="#3f3f46" />
          ))}
        </g>

        {focus === "table" && (
          <text x="100" y="230" textAnchor="middle" fill="#FACC15" fontSize="12" fontFamily="Inter, sans-serif" fontWeight="700">
            page table in RAM
          </text>
        )}
        {mmuHot && (
          <line
            x1="105"
            y1="90"
            x2={105 + progress * 40}
            y2="150"
            stroke="#FACC15"
            strokeWidth="3"
            strokeDasharray="6 4"
          />
        )}
      </g>

      {open < 0.92 && (
        <g transform={`translate(${-door}, 0)`} opacity={Math.max(0, 1 - open)}>
          <rect x="55" y="150" width="200" height="240" rx="8" fill="#f8fafc" stroke="#111111" strokeWidth="3" />
          <path d="M75 190h160M75 230h160M75 270h120" stroke="#E5E7EB" strokeWidth="5" />
          <circle cx="220" cy="300" r="8" fill="#166534" />
        </g>
      )}
    </g>
  );
}

function WindowPanel({
  x,
  y,
  w,
  h,
  title,
  children,
}: {
  x: number;
  y: number;
  w: number;
  h: number;
  title: string;
  children: ReactNode;
}) {
  return (
    <g transform={`translate(${x}, ${y})`}>
      <rect width={w} height={h} rx="16" fill="#ffffff" stroke="#E5E7EB" strokeWidth="2" />
      <rect width={w} height="48" rx="16" fill="#166534" />
      <rect y="24" width={w} height="24" fill="#166534" />
      <text x="20" y="32" fill="#ffffff" fontSize="16" fontFamily="Inter, sans-serif" fontWeight="700">
        {title}
      </text>
      {children}
    </g>
  );
}

function Caption({ text }: { text: string }) {
  return (
    <text x="550" y={610} textAnchor="middle" fill="#111111" fontSize="17" fontFamily="Inter, sans-serif">
      {text}
    </text>
  );
}
