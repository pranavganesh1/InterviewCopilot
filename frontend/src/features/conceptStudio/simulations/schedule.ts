/** Process-floor rules: scheduling, a process switch, threads, deadlock, and a mutex. */

export type Job = { id: string; arrival: number; burst: number };
export type Slice = { id: string; start: number; end: number };
export type JobResult = { id: string; finish: number; waiting: number; turnaround: number };

export type ScheduleResult = {
  kind: "fcfs" | "sjf" | "rr";
  quantum: number;
  slices: Slice[];
  jobs: JobResult[];
  order: string[];
  avgWaiting: number;
  avgTurnaround: number;
};

const DEFAULTS: Job[] = [
  { id: "A", arrival: 0, burst: 4 },
  { id: "B", arrival: 0, burst: 2 },
  { id: "C", arrival: 1, burst: 1 },
];

function clampJob(job: Job): Job {
  const arrival = Math.max(0, Math.min(2, Math.round(job.arrival)));
  const burst = Math.max(1, Math.min(4, Math.round(job.burst)));
  return { id: job.id, arrival, burst };
}

function byArrival(a: Job, b: Job): number {
  return a.arrival - b.arrival || a.id.localeCompare(b.id);
}

function summarize(kind: ScheduleResult["kind"], quantum: number, jobs: Job[], slices: Slice[]): ScheduleResult {
  const results = jobs.map((job) => {
    const mine = slices.filter((slice) => slice.id === job.id);
    const finish = mine.length ? mine[mine.length - 1].end : job.arrival;
    const turnaround = finish - job.arrival;
    return { id: job.id, finish, waiting: turnaround - job.burst, turnaround };
  });
  const n = Math.max(1, results.length);
  const avg = (pick: (job: JobResult) => number) => Math.round((results.reduce((sum, job) => sum + pick(job), 0) / n) * 10) / 10;
  return {
    kind,
    quantum,
    slices,
    jobs: results,
    order: slices.map((slice) => slice.id),
    avgWaiting: avg((job) => job.waiting),
    avgTurnaround: avg((job) => job.turnaround),
  };
}

export function schedule(kind: string, jobs: Job[], quantum: number): ScheduleResult {
  const work = (jobs.length ? jobs : DEFAULTS).map(clampJob);
  const q = quantum === 1 || quantum === 3 ? quantum : 2;
  if (kind === "sjf") return shortestJob(work);
  if (kind === "rr") return roundRobin(work, q);
  return firstCome(work);
}

function firstCome(jobs: Job[]): ScheduleResult {
  const ordered = [...jobs].sort(byArrival);
  const slices: Slice[] = [];
  let time = 0;
  for (const job of ordered) {
    time = Math.max(time, job.arrival);
    const start = time;
    time += job.burst;
    slices.push({ id: job.id, start, end: time });
  }
  return summarize("fcfs", 0, jobs, slices);
}

function shortestJob(jobs: Job[]): ScheduleResult {
  const left = jobs.map((job) => ({ ...job, done: false }));
  const slices: Slice[] = [];
  let time = 0;
  while (left.some((job) => !job.done)) {
    const ready = left.filter((job) => !job.done && job.arrival <= time);
    if (ready.length === 0) {
      time = Math.min(...left.filter((job) => !job.done).map((job) => job.arrival));
      continue;
    }
    ready.sort((a, b) => a.burst - b.burst || a.arrival - b.arrival || a.id.localeCompare(b.id));
    const job = ready[0];
    const start = time;
    time += job.burst;
    job.done = true;
    slices.push({ id: job.id, start, end: time });
  }
  return summarize("sjf", 0, jobs, slices);
}

function roundRobin(jobs: Job[], quantum: number): ScheduleResult {
  const state = jobs.map((job) => ({ ...job, remaining: job.burst }));
  const queue: string[] = [];
  const seen = new Set<string>();
  const slices: Slice[] = [];
  let time = 0;

  function enqueue(upto: number) {
    const arriving = state
      .filter((job) => !seen.has(job.id) && job.arrival <= upto && job.remaining > 0)
      .sort(byArrival);
    for (const job of arriving) {
      seen.add(job.id);
      queue.push(job.id);
    }
  }

  enqueue(0);
  while (state.some((job) => job.remaining > 0)) {
    if (queue.length === 0) {
      time = Math.max(time, Math.min(...state.filter((job) => job.remaining > 0).map((job) => job.arrival)));
      enqueue(time);
      continue;
    }
    const id = queue.shift() as string;
    const job = state.find((item) => item.id === id) as (typeof state)[number];
    const run = Math.min(quantum, job.remaining);
    const start = time;
    time += run;
    job.remaining -= run;
    enqueue(time);
    if (job.remaining > 0) queue.push(id);
    slices.push({ id, start, end: time });
  }
  return summarize("rr", quantum, jobs, slices);
}

export function activeProcess(which: string): { running: "A" | "B"; ready: "A" | "B" } {
  const running = which === "B" ? "B" : "A";
  return { running, ready: running === "A" ? "B" : "A" };
}

export function threadShare(flag: boolean): { shared: "set" | "clear"; stacks: ["T1", "T2"] } {
  return { shared: flag ? "set" : "clear", stacks: ["T1", "T2"] };
}

export type HoldState = {
  deadlocked: boolean;
  finished: boolean;
  holds: { worker: string; resource: string }[];
  waiting: { worker: string; resource: string }[];
};

export function deadlock(order: string, step: number): HoldState {
  const crossed = order === "crossed";
  const at = Math.max(0, Math.min(4, Math.floor(step)));
  if (at <= 0) return { deadlocked: false, finished: false, holds: [], waiting: [] };
  if (crossed) {
    if (at === 1) {
      return {
        deadlocked: false,
        finished: false,
        holds: [
          { worker: "A", resource: "tool" },
          { worker: "B", resource: "file" },
        ],
        waiting: [],
      };
    }
    return {
      deadlocked: true,
      finished: false,
      holds: [
        { worker: "A", resource: "tool" },
        { worker: "B", resource: "file" },
      ],
      waiting: [
        { worker: "A", resource: "file" },
        { worker: "B", resource: "tool" },
      ],
    };
  }
  if (at === 1) {
    return {
      deadlocked: false,
      finished: false,
      holds: [{ worker: "A", resource: "tool" }],
      waiting: [{ worker: "B", resource: "tool" }],
    };
  }
  if (at === 2) {
    return {
      deadlocked: false,
      finished: false,
      holds: [
        { worker: "A", resource: "tool" },
        { worker: "A", resource: "file" },
      ],
      waiting: [{ worker: "B", resource: "tool" }],
    };
  }
  if (at === 3) {
    return {
      deadlocked: false,
      finished: false,
      holds: [{ worker: "B", resource: "tool" }],
      waiting: [],
    };
  }
  return {
    deadlocked: false,
    finished: true,
    holds: [
      { worker: "B", resource: "tool" },
      { worker: "B", resource: "file" },
    ],
    waiting: [],
  };
}

export function mutex(locked: boolean, step: number): { counter: number; owner: string | null; race: boolean } {
  const at = Math.max(0, Math.min(4, Math.floor(step)));
  if (locked) {
    const counters = [0, 0, 1, 1, 2];
    const owners = [null, "A", "A", null, "B"];
    return { counter: counters[at], owner: owners[at], race: false };
  }
  const counters = [0, 0, 1, 1, 1];
  return { counter: counters[at], owner: null, race: at >= 1 };
}
