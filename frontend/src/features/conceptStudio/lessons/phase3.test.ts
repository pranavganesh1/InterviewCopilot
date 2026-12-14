import { describe, expect, it } from "vitest";
import { deadlockLesson } from "./operating-systems/processes/deadlock/lesson";
import { mutexLesson } from "./operating-systems/processes/mutex/lesson";
import { schedulingLesson } from "./operating-systems/processes/scheduling/lesson";
import { isolationLesson } from "./cybersecurity/boundaries/process-isolation/lesson";
import { schedule } from "../simulations/schedule";
import { isolation } from "../simulations/trust";

const JOBS = [
  { id: "A", arrival: 0, burst: 4 },
  { id: "B", arrival: 0, burst: 2 },
  { id: "C", arrival: 1, burst: 1 },
];

describe("process floor simulations", () => {
  it("schedules FCFS, SJF, and round robin", () => {
    expect(schedule("fcfs", JOBS, 2).order).toEqual(["A", "B", "C"]);
    expect(schedule("fcfs", JOBS, 2).jobs.find((job) => job.id === "B")?.waiting).toBe(4);
    expect(schedule("sjf", JOBS, 2).order).toEqual(["B", "C", "A"]);
    expect(schedule("rr", JOBS, 2).order).toEqual(["A", "B", "C", "A"]);
    expect(schedule("rr", JOBS, 1).order).toEqual(["A", "B", "C", "A", "B", "A", "A"]);
  });

  it("shows deadlock, the mutex counter, and a blocked reach", () => {
    const stuck = deadlockLesson.present({ order: "crossed" }, 4);
    expect(stuck.readouts.find((item) => item.label === "State")?.value).toBe("deadlock");
    const done = deadlockLesson.present({ order: "same" }, 4);
    expect(done.readouts.find((item) => item.label === "State")?.value).toBe("finished");
    expect(mutexLesson.present({ lock: "locked" }, 4).readouts.find((item) => item.label === "Counter")?.value).toBe("2");
    expect(mutexLesson.present({ lock: "open" }, 4).readouts.find((item) => item.label === "Counter")?.value).toBe("1");
    expect(isolation("reach").allowed).toBe(false);
    expect(isolationLesson.present({ action: "pipe" }, 2).readouts.find((item) => item.label === "Allowed")?.value).toBe("pipe");
    const live = schedulingLesson.present({ algo: "sjf", q: "2", aArr: "0", aBurst: "4", bArr: "0", bBurst: "2", cArr: "1", cBurst: "1" }, 4);
    expect(live.readouts.find((item) => item.label === "Order")?.value).toBe("B C A");
  });
});
