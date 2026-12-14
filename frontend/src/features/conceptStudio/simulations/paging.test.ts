import { describe, expect, it } from "vitest";
import {
  PAGING_EXAMPLE_VA,
  PAGING_TABLE,
  formatHex,
  parseVirtualAddress,
  translateAddress,
} from "./paging";

describe("paging translation", () => {
  it("splits 0x0325 into page 3, offset 0x25, frame 7, physical 0x0725", () => {
    const result = translateAddress({
      virtualAddress: PAGING_EXAMPLE_VA,
      offsetBits: 8,
      pageTable: PAGING_TABLE,
    });
    expect(result.fault).toBe(false);
    expect(result.page).toBe(3);
    expect(result.offset).toBe(0x25);
    expect(result.frame).toBe(7);
    expect(result.physical).toBe(0x0725);
    expect(formatHex(result.physical ?? 0)).toBe("0x0725");
    expect(result.tableFrames).toEqual([0, 1]);
  });

  it("faults when the page table row is missing", () => {
    const result = translateAddress({
      virtualAddress: 0x0500,
      offsetBits: 8,
      pageTable: PAGING_TABLE,
    });
    expect(result.page).toBe(5);
    expect(result.fault).toBe(true);
    expect(result.physical).toBeNull();
    expect(result.faultKind).toBe("unmapped");
  });

  it("faults when the page is marked invalid", () => {
    const result = translateAddress({
      virtualAddress: 0x0410,
      offsetBits: 8,
      pageTable: PAGING_TABLE,
    });
    expect(result.page).toBe(4);
    expect(result.offset).toBe(0x10);
    expect(result.fault).toBe(true);
    expect(result.faultKind).toBe("invalid");
  });

  it("rejects an address that is not hex", () => {
    expect(parseVirtualAddress("0x0325")).toBe(0x0325);
    expect(parseVirtualAddress("zz")).toBeNull();
  });
});
