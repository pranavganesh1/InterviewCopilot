import { FLOOR } from "../../../../engine/cameras";
import type { CutawaySpec, FloorState } from "../../../../engine/cutaway";
import { mutex } from "../../../../simulations/schedule";

export const mutexLesson: CutawaySpec = {
  id: "os-mutex",
  choices: [
    {
      id: "lock",
      label: "The shared counter",
      options: [
        { id: "locked", label: "With the mutex" },
        { id: "open", label: "Without the mutex" },
      ],
      defaultId: "locked",
    },
  ],
  steps: [
    {
      id: "zero",
      title: "The counter starts at 0",
      caption: "Two workers will each add 1. The lock decides whether those adds can overlap.",
      body: "The counter is the shared state. The mutex is the rule that only one worker may read and write it at a time. The bench and the workers are the picture of that critical section.",
      camera: FLOOR,
    },
    {
      id: "enter",
      title: "A enters",
      caption: "With the mutex, A holds the lock before it changes the counter. B waits.",
      body: "Without the mutex, this step is both workers reading 0. Neither has written yet, so the counter is still 0.",
      camera: FLOOR,
    },
    {
      id: "add",
      title: "The counter changes",
      caption: "With the lock, A writes 1. Without the lock, both still believe the value was 0.",
      body: "The lost update is one real interleaving: both read 0, then both write 1. It is not the only interleaving a machine can produce. It is the one this lesson shows.",
      camera: FLOOR,
    },
    {
      id: "leave",
      title: "A leaves the lock",
      caption: "With the mutex, the lock is free and the counter stays 1 until B enters.",
      body: "Without the mutex there is no owner to leave. Both writes are about to store 1.",
      camera: FLOOR,
    },
    {
      id: "second",
      title: "B adds, or the update is lost",
      caption: "With the mutex the counter becomes 2. Without it, this interleaving ends at 1.",
      body: "B waited, then added 1 to the value A stored. In the unlocked interleaving, B's write of 1 replaces A's write of 1.",
      camera: FLOOR,
    },
  ],
  checkpoint: {
    prompt: "The mutex is used. The counter starts at 0, and both workers add 1. What is the counter afterward?",
    options: ["2", "1", "0"],
    answer: 0,
    explain: "A holds the lock, writes 1, and releases it. B then holds the lock and writes 2. Without the lock, the interleaving in this lesson loses one update and ends at 1.",
  },
  present(choice, step) {
    const locked = choice.lock !== "open";
    const state = mutex(locked, step);
    const floor: FloorState = {
      mode: "mutex",
      workers: [
        { id: "A", pose: state.owner === "A" || state.race ? "cpu" : "room" },
        { id: "B", pose: state.owner === "B" || state.race ? "cpu" : locked && step > 0 && step < 4 ? "wait" : "room" },
      ],
      cpu: state.owner,
      queue: [],
      holds: state.owner ? [{ worker: state.owner, resource: "lock" }] : [],
      waiting: locked && state.owner === "A" ? [{ worker: "B", resource: "lock" }] : [],
      counter: state.counter,
      shared: null,
      blocked: false,
      pipe: null,
      gantt: [],
    };
    return {
      screen: { headline: locked ? "mutex" : "race", value: String(state.counter), foot: state.owner ?? "free" },
      readouts: [
        { label: "Counter", value: String(state.counter) },
        { label: "Lock", value: state.owner ?? "free" },
      ],
      note: state.race
        ? `Without the mutex, both read 0 and both write 1. The counter ends at ${state.counter}. That is one interleaving, not every possible one.`
        : `A and B take the mutex one at a time. The counter is ${state.counter}${state.owner ? `, and ${state.owner} holds the lock` : ""}.`,
      overlay: { focus: "floor", headline: locked ? "Mutex" : "No lock", detail: `counter ${state.counter}`, rows: [] },
      floor,
    };
  },
};
