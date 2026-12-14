import { FLOOR, FLOOR_CORE } from "../../../../engine/cameras";
import type { CutawaySpec, FloorState } from "../../../../engine/cutaway";
import { activeProcess } from "../../../../simulations/schedule";

const shell = (headline: string, detail: string) => ({
  focus: "floor",
  headline,
  detail,
  rows: [] as { label: string; value: string }[],
});

export const processesLesson: CutawaySpec = {
  id: "os-processes",
  choices: [
    {
      id: "who",
      label: "Which process holds the core",
      options: [
        { id: "A", label: "Process A" },
        { id: "B", label: "Process B" },
      ],
      defaultId: "A",
    },
  ],
  steps: [
    {
      id: "rooms",
      title: "Two programs, two rooms",
      caption: "Each process has its own memory. The workers are the picture of that separation.",
      body: "A process is a running program plus the memory it is allowed to use. The room labeled for A is not the room labeled for B. The operating system enforces that boundary. The drawing does not.",
      camera: FLOOR,
    },
    {
      id: "core",
      title: "One core, one runner",
      caption: "The core in this lesson runs one process at a time.",
      body: "The other process stays ready. Switching the core later moves the runner. It does not merge the two memories.",
      camera: FLOOR_CORE,
    },
    {
      id: "switch",
      title: "The other room stays closed",
      caption: "Look at which process is running. Its room is the one the core is using.",
      body: "Ready does not mean it can read the running process. That separation is the process rule. Two cores, which is a different lesson, can run two processes at once. This floor has one core.",
      camera: FLOOR,
    },
  ],
  checkpoint: {
    prompt: "Process A is on the core. Can it read process B's memory?",
    options: ["No. Each process has its own memory.", "Yes. They share one room.", "Only the run queue can read it."],
    answer: 0,
    explain: "A process switch changes who runs. It does not give A a view of B's memory. The rooms in the picture stand for that rule.",
  },
  present(choice) {
    const state = activeProcess(choice.who ?? "A");
    const floor: FloorState = {
      mode: "processes",
      workers: [
        { id: "A", pose: state.running === "A" ? "cpu" : "queue" },
        { id: "B", pose: state.running === "B" ? "cpu" : "queue" },
      ],
      cpu: state.running,
      queue: [state.ready],
      holds: [],
      waiting: [],
      counter: null,
      shared: null,
      blocked: true,
      pipe: null,
      gantt: [],
    };
    return {
      screen: { headline: "run", value: state.running, foot: "one core" },
      readouts: [
        { label: "Running", value: state.running },
        { label: "Ready", value: state.ready },
      ],
      note: `Process ${state.running} is on the core. Process ${state.ready} is ready and still has its own memory.`,
      overlay: shell(`Process ${state.running}`, "Separate memory"),
      floor,
    };
  },
};
