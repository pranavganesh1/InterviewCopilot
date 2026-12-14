import { FLOOR, FLOOR_ROOMS } from "../../../../engine/cameras";
import type { CutawaySpec, FloorState } from "../../../../engine/cutaway";
import { deadlock } from "../../../../simulations/schedule";

export const deadlockLesson: CutawaySpec = {
  id: "os-deadlock",
  choices: [
    {
      id: "order",
      label: "Order they grab the tool and the file",
      options: [
        { id: "crossed", label: "A tool, B file" },
        { id: "same", label: "Both tool, then file" },
      ],
      defaultId: "crossed",
    },
  ],
  steps: [
    {
      id: "free",
      title: "Both resources are free",
      caption: "The tool and the file start with no owner.",
      body: "A deadlock needs workers that already hold something and wait for each other. Nothing is held yet, so nothing is deadlocked. The padlock cards show ownership. They are not the kernel's lock table, but the holds and waits are the real state.",
      camera: FLOOR,
    },
    {
      id: "grab",
      title: "Each takes a first resource",
      caption: "Crossed grabs: A takes the tool and B takes the file. Same order: only A takes the tool, and B waits.",
      body: "Ownership changes on this step. A waiting worker does not yet own the resource it wants.",
      camera: FLOOR_ROOMS,
    },
    {
      id: "wait",
      title: "Each asks for the other",
      caption: "If each already holds what the other wants, both wait.",
      body: "That circular wait is deadlock. The same grab order does not form a circle: A can take the file while B is still waiting for the tool.",
      camera: FLOOR,
    },
    {
      id: "stuck",
      title: "The circle stays",
      caption: "A deadlocked pair does not progress by waiting longer.",
      body: "With one shared order, A finishes its hold and B can proceed. With the crossed order, step after step, A still holds the tool and waits for the file.",
      camera: FLOOR,
    },
    {
      id: "end",
      title: "Finish or stay stuck",
      caption: "The last step is finished only when the grabs were in the same order.",
      body: "Same order ends with B holding both, after A released them. Crossed order is still deadlock. No animation releases a resource that the rule still says is held.",
      camera: FLOOR,
    },
  ],
  checkpoint: {
    prompt: "A holds the tool and waits for the file. B holds the file and waits for the tool. What is that state?",
    options: ["Deadlock", "A finishes and releases both", "The core is idle, so nobody waits"],
    answer: 0,
    explain: "Each holds one resource and waits for the resource the other holds. Neither can run. That is deadlock. Taking the tool in the same order avoids the circle.",
  },
  present(choice, step) {
    const state = deadlock(choice.order ?? "crossed", step);
    const waitingIds = new Set(state.waiting.map((item) => item.worker));
    const holdingIds = new Set(state.holds.map((item) => item.worker));
    const floor: FloorState = {
      mode: "deadlock",
      workers: ["A", "B"].map((id) => ({
        id,
        pose: waitingIds.has(id) ? "wait" : holdingIds.has(id) ? "cpu" : "room",
      })),
      cpu: state.deadlocked ? null : (state.holds[0]?.worker ?? null),
      queue: [],
      holds: state.holds,
      waiting: state.waiting,
      counter: null,
      shared: null,
      blocked: false,
      pipe: null,
      gantt: [],
    };
    return {
      screen: { headline: state.deadlocked ? "deadlock" : "running", value: choice.order ?? "crossed", foot: state.finished ? "done" : "open" },
      readouts: [
        { label: "State", value: state.deadlocked ? "deadlock" : state.finished ? "finished" : "working" },
        { label: "Holds", value: state.holds.map((item) => `${item.worker}:${item.resource}`).join(" ") || "none" },
      ],
      note: state.deadlocked
        ? "A holds the tool and waits for the file. B holds the file and waits for the tool. Both stay there."
        : state.finished
          ? "Both asked for the tool first. A took both, released them, and B now holds the tool and the file."
          : "Resources move only when the grab order allows it. A circle has not closed yet.",
      overlay: { focus: "floor", headline: state.deadlocked ? "Deadlock" : "Ordered grabs", detail: state.finished ? "finished" : "in progress", rows: [] },
      floor,
    };
  },
};
