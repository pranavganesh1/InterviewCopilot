import { describe, expect, it } from "vitest";
import { PAGING_EXAMPLE_VA, runPagingLab, translateAddress, PAGING_TABLE } from "../../../../simulations/paging";
import { PAGING_CHECKPOINT, PAGING_STEPS } from "./lesson";

describe("paging lesson document", () => {
  it("walks from the editor to the physical address before the laboratory", () => {
    expect(PAGING_STEPS.map((step) => step.id)).toEqual([
      "editor",
      "compile",
      "launch",
      "space",
      "cpu",
      "mmu",
      "pages",
      "lookup",
      "physical",
      "faults",
      "laboratory",
      "check",
    ]);
    expect(PAGING_STEPS[0].scene).toBe("editor");
    expect(PAGING_STEPS.find((step) => step.id === "physical")?.formula).toContain("1829");
    expect(PAGING_CHECKPOINT.options[PAGING_CHECKPOINT.answer]).toBe("0x0725");
    const result = translateAddress({
      virtualAddress: PAGING_EXAMPLE_VA,
      offsetBits: 8,
      pageTable: PAGING_TABLE,
    });
    expect(result.physical).toBe(1829);
    const lab = runPagingLab({
      virtualAddress: PAGING_EXAMPLE_VA,
      pageSize: 256,
      frame: 7,
      resident: true,
      allowed: true,
    });
    expect(lab.kind).toBe("hit");
    expect(lab.page).toBe(3);
    expect(lab.offset).toBe(37);
    expect(lab.physical).toBe(1829);
    expect(runPagingLab({ virtualAddress: 0x0325, pageSize: 256, frame: 7, resident: false, allowed: true }).kind).toBe("not-resident");
    expect(runPagingLab({ virtualAddress: 0x0325, pageSize: 256, frame: 7, resident: true, allowed: false }).kind).toBe("forbidden");
  });
});
