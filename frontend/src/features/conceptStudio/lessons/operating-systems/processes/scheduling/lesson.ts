import { FLOOR, FLOOR_CORE, FLOOR_QUEUE } from "../../../../engine/cameras";
import type { CutawaySpec, FloorState } from "../../../../engine/cutaway";
import { schedule, type Job } from "../../../../simulations/schedule";

function jobsFrom(choice: Record<string, string>): Job[] {
  return [
    { id: "A", arrival: Number(choice.aArr ?? "0"), burst: Number(choice.aBurst ?? "4") },
    { id: "B", arrival: Number(choice.bArr ?? "0"), burst: Number(choice.bBurst ?? "2") },
    { id: "C", arrival: Number(choice.cArr ?? "1"), burst: Number(choice.cBurst ?? "1") },
  ];
}

const NAMES: Record<string, string> = {
  fcfs: "First come, first served runs each arrival to completion.",
  sjf: "Shortest job first, without preemption, runs the shortest job that has already arrived.",
  rr: "Round robin gives each turn at most the quantum, then the unfinished process returns to the tail.",
};

export const schedulingLesson: CutawaySpec = {
  id: "os-scheduling",
  choices: [
    {
      id: "algo",
      label: "Policy",
      options: [
        { id: "fcfs", label: "FCFS" },
        { id: "sjf", label: "SJF" },
        { id: "rr", label: "Round robin" },
      ],
      defaultId: "fcfs",
    },
    {
      id: "q",
      label: "Time quantum",
      options: [
        { id: "1", label: "1" },
        { id: "2", label: "2" },
        { id: "3", label: "3" },
      ],
      defaultId: "2",
    },
    {
      id: "aArr",
      label: "A arrival",
      options: [
        { id: "0", label: "0" },
        { id: "1", label: "1" },
        { id: "2", label: "2" },
      ],
      defaultId: "0",
    },
    {
      id: "aBurst",
      label: "A burst",
      options: [
        { id: "2", label: "2" },
        { id: "3", label: "3" },
        { id: "4", label: "4" },
      ],
      defaultId: "4",
    },
    {
      id: "bArr",
      label: "B arrival",
      options: [
        { id: "0", label: "0" },
        { id: "1", label: "1" },
        { id: "2", label: "2" },
      ],
      defaultId: "0",
    },
    {
      id: "bBurst",
      label: "B burst",
      options: [
        { id: "1", label: "1" },
        { id: "2", label: "2" },
        { id: "3", label: "3" },
      ],
      defaultId: "2",
    },
    {
      id: "cArr",
      label: "C arrival",
      options: [
        { id: "0", label: "0" },
        { id: "1", label: "1" },
        { id: "2", label: "2" },
      ],
      defaultId: "1",
    },
    {
      id: "cBurst",
      label: "C burst",
      options: [
        { id: "1", label: "1" },
        { id: "2", label: "2" },
        { id: "3", label: "3" },
      ],
      defaultId: "1",
    },
  ],
  steps: [
    {
      id: "arrive",
      title: "Arrivals wait on the rail",
      caption: "A process cannot run before it arrives. The rail is the picture of the run queue.",
      body: "Waiting time is the time from arrival until the process has finished, minus the burst. Turnaround time is finish minus arrival. Those definitions are the rule. The workers are not.",
      camera: FLOOR,
    },
    {
      id: "policy",
      title: "The policy picks the next turn",
      caption: "FCFS, SJF, and round robin can order the same three processes differently.",
      body: "SJF here is not preemptive: the core finishes the job it started. Round robin uses the quantum. FCFS ignores burst length.",
      camera: FLOOR_QUEUE,
    },
    {
      id: "run",
      title: "The core runs one slice",
      caption: "The highlighted block is the process on the core for this part of the timeline.",
      body: "Change an arrival, a burst, or the quantum and the order, the waiting times, and the turnaround times are recalculated.",
      camera: FLOOR_CORE,
    },
    {
      id: "next",
      title: "The queue moves up",
      caption: "A finished process leaves. An unfinished round-robin process returns to the tail.",
      body: "The gantt row is the execution order. Repeated letters mean the process was sliced.",
      camera: FLOOR,
    },
    {
      id: "done",
      title: "Waiting and turnaround",
      caption: "Each process shows its waiting time and its turnaround time.",
      body: "The average is the mean of the three processes. It is computed from the schedule, not drawn by hand.",
      camera: FLOOR,
    },
  ],
  checkpoint: {
    prompt: "A and B arrive at 0. A needs 4 and B needs 2. C arrives at 1 and needs 1. FCFS runs A first. What is B's waiting time?",
    options: ["0", "4", "2"],
    answer: 1,
    explain: "FCFS runs A from 0 to 4. B arrived at 0 and starts at 4, so B waits 4. B's turnaround is 6, which is the wait plus the burst of 2.",
  },
  present(choice, step) {
    const jobs = jobsFrom(choice);
    const kind = choice.algo ?? "fcfs";
    const result = schedule(kind, jobs, Number(choice.q ?? "2"));
    const shown = result.slices.slice(0, Math.max(0, step));
    const used = new Map<string, number>();
    for (const slice of shown) used.set(slice.id, (used.get(slice.id) ?? 0) + (slice.end - slice.start));
    const now = shown.length ? shown[shown.length - 1].end : 0;
    const cpu = shown.length ? shown[shown.length - 1].id : null;
    const queue = jobs
      .filter((job) => (used.get(job.id) ?? 0) < job.burst && job.id !== cpu && job.arrival <= now)
      .map((job) => job.id);
    const floor: FloorState = {
      mode: "schedule",
      workers: jobs.map((job) => ({
        id: job.id,
        pose: job.id === cpu ? "cpu" : queue.includes(job.id) ? "queue" : "room",
      })),
      cpu,
      queue,
      holds: [],
      waiting: [],
      counter: null,
      shared: null,
      blocked: false,
      pipe: null,
      gantt: shown.map((slice) => slice.id),
    };
    const wait = result.jobs.map((job) => `${job.id}${job.waiting}`).join(" ");
    const turn = result.jobs.map((job) => `${job.id}${job.turnaround}`).join(" ");
    return {
      screen: { headline: kind, value: result.order.join(" "), foot: `q ${result.quantum || "—"}` },
      readouts: [
        { label: "Order", value: result.order.join(" ") },
        { label: "Wait", value: wait },
        { label: "Turn", value: turn },
      ],
      note: `${NAMES[kind] ?? NAMES.fcfs} Order ${result.order.join(" ")}. Waiting ${wait}. Turnaround ${turn}. Average wait ${result.avgWaiting}. Quantum ${result.quantum || "not used"}.`,
      overlay: { focus: "floor", headline: kind.toUpperCase(), detail: result.order.join(" "), rows: [] },
      floor,
    };
  },
};
