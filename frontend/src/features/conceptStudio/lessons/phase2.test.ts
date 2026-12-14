import { describe, expect, it } from "vitest";
import { CUTAWAYS } from "./index";
import { pageFault } from "../simulations/address";
import { readBlock, dma, ssdVersusRam } from "../simulations/blocks";
import { twoCores } from "../simulations/cores";
import { alu, branch, interrupt, pipeline, syscall } from "../simulations/cycle";
import { cacheAccess, probe } from "../simulations/hierarchy";
import { tlbLookup } from "../simulations/address";

describe("phase 2 simulations", () => {
  it("matches the paging-family, storage, cache, cycle, and two-core examples", () => {
    expect(pageFault(3).frame).toBe(7);
    expect(pageFault(5)).toMatchObject({ fault: true, frame: 5, diskBlock: 5 });
    expect(tlbLookup(3, false).hit).toBe(true);
    expect(tlbLookup(3, true)).toMatchObject({ hit: false, walked: true, frame: 7 });
    expect(readBlock(1).block).toBe(5);
    expect(dma(128)).toMatchObject({ chunks: 2, cpuOps: 2, programmedOps: 128 });
    expect(ssdVersusRam(false).cost).toBe(100000);
    expect(cacheAccess(0x1000).hit).toBe(true);
    expect(cacheAccess(0x2000).filled).toBe(true);
    expect(probe("ssd").cost).toBe(100000);
    expect(alu(2, 3).result).toBe(5);
    expect(pipeline(4, false).stages).toEqual(["D", "C", "B", "A"]);
    expect(pipeline(4, true).stages).toEqual(["C", "B", null, "A"]);
    expect(branch(true).flushed).toEqual(["TAKEN"]);
    expect(interrupt(true).saved).toBe(2);
    expect(syscall("read").result).toBe("4 bytes loaded");
    const stale = twoCores("A", false);
    expect(stale).toMatchObject({ A: 9, B: 1, stale: true });
    expect(twoCores("B", true)).toMatchObject({ A: 9, B: 9, memory: 9, stale: false });
  });
});

describe("phase 2 lessons", () => {
  it("gives every published cutaway a checkpoint and a live result", () => {
    expect(CUTAWAYS.length).toBeGreaterThanOrEqual(14);
    expect(new Set(CUTAWAYS.map((lesson) => lesson.id)).size).toBe(CUTAWAYS.length);
    for (const lesson of CUTAWAYS) {
      expect(lesson.steps.length).toBeGreaterThanOrEqual(3);
      expect(lesson.checkpoint.answer).toBeGreaterThanOrEqual(0);
      expect(lesson.checkpoint.answer).toBeLessThan(lesson.checkpoint.options.length);
      const defaults = Object.fromEntries(lesson.choices.map((choice) => [choice.id, choice.defaultId]));
      const view = lesson.present(defaults, lesson.steps.length - 1);
      expect(view.note.length).toBeGreaterThan(10);
      expect(view.readouts.length).toBeGreaterThan(0);
      expect(view.overlay.headline.length).toBeGreaterThan(0);
    }
  });

  it("keeps the worked examples on the last step", () => {
    const byId = Object.fromEntries(CUTAWAYS.map((lesson) => [lesson.id, lesson]));
    const fault = byId["os-page-fault"].present({ page: "5" }, 4);
    expect(fault.readouts.find((item) => item.label === "Frame")?.value).toBe("5");
    const tlb = byId["os-tlb"].present({ lookup: "3" }, 2);
    expect(tlb.readouts.find((item) => item.label === "Walk")?.value).toBe("no");
    const blocks = byId["os-file-blocks"].present({ index: "1" }, 2);
    expect(blocks.readouts.find((item) => item.label === "Block")?.value).toBe("5");
    const resident = byId["os-page-fault"].present({ page: "3" }, 4);
    expect(resident.readouts.find((item) => item.label === "Disk")?.value).toBe("idle");
  });
});
