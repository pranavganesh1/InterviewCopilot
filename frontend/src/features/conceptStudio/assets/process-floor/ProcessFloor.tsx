import type { Camera } from "../../engine/clock";
import type { FloorState } from "../../engine/cutaway";

const SPOT: Record<string, { room: [number, number]; cpu: [number, number]; queue: [number, number]; wait: [number, number] }> = {
  A: { room: [140, 170], cpu: [570, 150], queue: [960, 188], wait: [640, 510] },
  B: { room: [390, 170], cpu: [570, 150], queue: [960, 188], wait: [780, 510] },
  C: { room: [80, 350], cpu: [570, 150], queue: [960, 188], wait: [860, 510] },
  T1: { room: [120, 248], cpu: [570, 150], queue: [960, 188], wait: [640, 510] },
  T2: { room: [150, 248], cpu: [570, 150], queue: [960, 188], wait: [780, 510] },
};

const OFF_CORE: Record<string, [number, number]> = {
  A: [80, 350],
  B: [200, 350],
  C: [320, 350],
};

function Worker({ x, y, name, hot }: { x: number; y: number; name: string; hot: boolean }) {
  return (
    <g transform={`translate(${x},${y})`}>
      <ellipse cx="0" cy="70" rx="26" ry="7" fill="#E5E7EB" />
      <path d="M-16 8c-8 26-4 46 8 58h22c10-16 12-38 2-58-10 10-22 10-32 0z" fill={hot ? "#166534" : "#14532d"} />
      <path d="M-6 18h16" stroke="#FACC15" strokeWidth="4" strokeLinecap="round" />
      <circle cy="-8" r="15" fill="#e7c4a8" />
      <path d="M-14 -16c2-16 28-16 30 0-4 6-8 4-12 0-6 8-16 8-18 0z" fill="#111111" />
      <text y="92" textAnchor="middle" fill="#111111" fontSize="16" fontFamily="Inter, sans-serif" fontWeight="700">
        {name}
      </text>
    </g>
  );
}

function place(id: string, pose: string, progress: number): [number, number] {
  const spot = SPOT[id] ?? SPOT.A;
  const from = spot.room;
  const to = pose === "cpu" ? spot.cpu : pose === "queue" ? spot.queue : pose === "wait" ? spot.wait : spot.room;
  return [from[0] + (to[0] - from[0]) * progress, from[1] + (to[1] - from[1]) * progress];
}

export default function ProcessFloor({
  camera,
  progress,
  floor,
}: {
  camera: Camera;
  progress: number;
  floor: FloorState;
}) {
  const threads = floor.mode === "threads";
  const showRooms = floor.mode !== "schedule";
  return (
    <svg
      viewBox={`${camera.x} ${camera.y} ${camera.w} ${camera.h}`}
      className="h-full w-full bg-white"
      role="img"
      aria-label="Process floor with memory rooms, one core, a run queue, and a waiting bench"
    >
      <defs>
        <linearGradient id="floor-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#F0FDF4" />
          <stop offset="1" stopColor="#FAFAF8" />
        </linearGradient>
        <pattern id="floor-tile" width="28" height="28" patternUnits="userSpaceOnUse">
          <path d="M14 0 L28 14 L14 28 L0 14 Z" fill="none" stroke="#E5E7EB" strokeWidth="1" />
        </pattern>
        <filter id="floor-soft" x="-20%" y="-20%" width="140%" height="140%">
          <feDropShadow dx="0" dy="3" stdDeviation="3" floodColor="#111111" floodOpacity="0.12" />
        </filter>
      </defs>
      <rect width="1100" height="680" fill="url(#floor-sky)" />
      <ellipse cx="520" cy="420" rx="480" ry="160" fill="#E7E5E4" opacity="0.45" />
      <rect x="0" y="80" width="1100" height="560" fill="url(#floor-tile)" opacity="0.65" />
      <text x="36" y="42" fill="#166534" fontSize="22" fontFamily="Inter, sans-serif" fontWeight="700">
        Process floor
      </text>
      <text x="220" y="42" fill="#111111" fontSize="16" fontFamily="Inter, sans-serif">
        Workers and rooms are the picture. The times, the lock, and the wall are the rule.
      </text>

      {showRooms && (
        <g>
          <rect x="40" y="78" width={threads ? 500 : 240} height="270" rx="16" fill="#F0FDF4" stroke="#166534" strokeWidth="3" />
          {!threads && (
            <rect x="300" y="78" width="240" height="270" rx="16" fill="#ffffff" stroke="#166534" strokeWidth="3" />
          )}
          <text x="70" y="110" fill="#166534" fontSize="18" fontFamily="Inter, sans-serif" fontWeight="700">
            {threads ? "One process, shared heap" : "Process A memory"}
          </text>
          {!threads && (
            <text x="320" y="110" fill="#166534" fontSize="18" fontFamily="Inter, sans-serif" fontWeight="700">
              Process B memory
            </text>
          )}
          {threads && (
            <g>
              <rect x="80" y="140" width="200" height="70" rx="10" fill={floor.shared === "set" ? "#FACC15" : "#ffffff"} stroke="#111111" strokeWidth="3" />
              <text x="180" y="182" textAnchor="middle" fill="#111111" fontSize="18" fontFamily="Inter, sans-serif">
                Shared flag {floor.shared}
              </text>
              <rect x="320" y="150" width="70" height="140" rx="8" fill="#111111" />
              <rect x="410" y="150" width="70" height="140" rx="8" fill="#111111" />
              <text x="355" y="180" textAnchor="middle" fill="#FACC15" fontSize="14" fontFamily="Inter, sans-serif">
                T1
              </text>
              <text x="445" y="180" textAnchor="middle" fill="#FACC15" fontSize="14" fontFamily="Inter, sans-serif">
                T2
              </text>
              <text x="355" y="320" textAnchor="middle" fill="#F0FDF4" fontSize="13" fontFamily="Inter, sans-serif">
                stack
              </text>
              <text x="445" y="320" textAnchor="middle" fill="#F0FDF4" fontSize="13" fontFamily="Inter, sans-serif">
                stack
              </text>
            </g>
          )}
          {floor.mode === "isolation" && (
            <g>
              <rect x="272" y="78" width="16" height="270" fill="#111111" />
              {floor.blocked && (
                <text x="156" y="310" textAnchor="middle" fill="#111111" fontSize="16" fontFamily="Inter, sans-serif" fontWeight="700">
                  Reach stops
                </text>
              )}
              {floor.pipe && (
                <g>
                  <rect x="120" y="300" width="360" height="36" rx="18" fill="#FACC15" stroke="#111111" strokeWidth="3" />
                  <text x="300" y="324" textAnchor="middle" fill="#111111" fontSize="16" fontFamily="ui-monospace, monospace">
                    pipe: {floor.pipe}
                  </text>
                </g>
              )}
            </g>
          )}
        </g>
      )}

      <g>
        <rect x="600" y="110" width="230" height="160" rx="16" fill="#ffffff" stroke="#111111" strokeWidth="3" />
        <rect x="660" y="140" width="110" height="72" rx="12" fill="#0e1811" />
        <rect x="684" y="156" width="62" height="40" rx="6" fill={floor.cpu ? "#FACC15" : "#166534"} stroke="#F0FDF4" strokeWidth="2" />
        <text x="715" y="182" textAnchor="middle" fill={floor.cpu ? "#111111" : "#F0FDF4"} fontSize="16" fontFamily="Inter, sans-serif" fontWeight="700">
          {floor.cpu ?? "idle"}
        </text>
        <text x="715" y="246" textAnchor="middle" fill="#111111" fontSize="16" fontFamily="Inter, sans-serif">
          One core
        </text>
      </g>

      <g>
        <text x="900" y="96" fill="#111111" fontSize="18" fontFamily="Inter, sans-serif" fontWeight="700">
          Run queue
        </text>
        <rect x="880" y="108" width="180" height="200" rx="12" fill="#ffffff" stroke="#111111" strokeWidth="3" />
        {floor.queue.length === 0 && (
          <text x="970" y="210" textAnchor="middle" fill="#166534" fontSize="16" fontFamily="Inter, sans-serif">
            empty
          </text>
        )}
        {floor.queue.map((id, index) => (
          <g key={`${id}-${index}`}>
            <rect x="896" y={124 + index * 44} width="148" height="36" rx="8" fill="#F0FDF4" stroke="#166534" strokeWidth="2" />
            <text x="970" y={148 + index * 44} textAnchor="middle" fill="#111111" fontSize="16" fontFamily="Inter, sans-serif" fontWeight="700">
              {id}
            </text>
          </g>
        ))}
      </g>

      <g>
        <rect x="600" y="430" width="240" height="56" rx="12" fill="#FEFCE8" stroke="#111111" strokeWidth="2" />
        <text x="720" y="464" textAnchor="middle" fill="#111111" fontSize="16" fontFamily="Inter, sans-serif">
          Waiting bench
        </text>
      </g>

      {floor.mode === "deadlock" && (
        <g>
          {["tool", "file"].map((resource, index) => {
            const owner = floor.holds.find((hold) => hold.resource === resource)?.worker;
            const waiter = floor.waiting.find((wait) => wait.resource === resource)?.worker;
            const x = 80 + index * 160;
            return (
              <g key={resource} transform={`translate(${x},430)`}>
                <rect width="130" height="90" rx="10" fill={owner ? "#FACC15" : "#ffffff"} stroke="#111111" strokeWidth="3" />
                <text x="65" y="36" textAnchor="middle" fill="#111111" fontSize="18" fontFamily="Inter, sans-serif" fontWeight="700">
                  {resource}
                </text>
                <text x="65" y="62" textAnchor="middle" fill="#111111" fontSize="14" fontFamily="Inter, sans-serif">
                  {owner ? `held by ${owner}` : "free"}
                </text>
                {waiter && (
                  <text x="65" y="82" textAnchor="middle" fill="#166534" fontSize="13" fontFamily="Inter, sans-serif">
                    {waiter} waits
                  </text>
                )}
              </g>
            );
          })}
        </g>
      )}

      {floor.mode === "mutex" && floor.counter != null && (
        <g transform="translate(80,450)">
          <rect width="280" height="80" rx="12" fill="#ffffff" stroke="#166534" strokeWidth="3" />
          <text x="20" y="34" fill="#111111" fontSize="18" fontFamily="Inter, sans-serif" fontWeight="700">
            Shared counter {floor.counter}
          </text>
          <text x="20" y="60" fill="#166534" fontSize="16" fontFamily="Inter, sans-serif">
            {floor.cpu ? `lock held by ${floor.cpu}` : "lock is free"}
          </text>
        </g>
      )}

      {floor.mode === "schedule" && floor.workers.some((worker) => worker.pose === "room") && (
        <text x="80" y="300" fill="#166534" fontSize="14" fontFamily="Inter, sans-serif" fontWeight="700">
          Off the core
        </text>
      )}

      {floor.mode === "schedule" && (
        <g transform="translate(48,520)">
          {floor.gantt.map((id, index) => (
            <g key={`${id}-${index}`}>
              <rect x={index * 54} y="0" width="48" height="48" rx="8" fill={index === floor.gantt.length - 1 ? "#FACC15" : "#166534"} />
              <text x={index * 54 + 24} y="30" textAnchor="middle" fill={index === floor.gantt.length - 1 ? "#111111" : "#ffffff"} fontSize="18" fontFamily="Inter, sans-serif" fontWeight="700">
                {id}
              </text>
            </g>
          ))}
        </g>
      )}

      {floor.workers.map((worker) => {
        const onCpu = floor.workers.filter((item) => item.pose === "cpu");
        const queued = floor.workers.filter((item) => item.pose === "queue");
        let [x, y] = place(worker.id, worker.pose, worker.pose === "room" ? 1 : progress);
        if (floor.mode === "schedule" && worker.pose === "room") {
          const parked = OFF_CORE[worker.id] ?? OFF_CORE.A;
          x = parked[0];
          y = parked[1];
        }
        if (worker.pose === "queue" && queued.length > 1) {
          const slot = queued.findIndex((item) => item.id === worker.id);
          x = 900 + (slot % 2) * 90;
          y = 340;
        }
        if (worker.pose === "cpu" && onCpu.length > 1) {
          const slot = onCpu.findIndex((item) => item.id === worker.id);
          x = 640 + slot * 100;
          y = 300;
        }
        return <Worker key={worker.id} x={x} y={y} name={worker.id} hot={floor.cpu === worker.id} />;
      })}
    </svg>
  );
}
