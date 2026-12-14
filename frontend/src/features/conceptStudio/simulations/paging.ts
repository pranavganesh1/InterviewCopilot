/** Closed paging translation. The picture highlights whatever this returns. */

export type PageEntry = { frame: number; valid: boolean };

export type PagingInput = {
  virtualAddress: number;
  offsetBits: number;
  pageTable: Record<number, PageEntry>;
};

export type PagingResult = {
  pageSize: number;
  page: number;
  offset: number;
  frame: number | null;
  physical: number | null;
  fault: boolean;
  /** Missing row, or a row whose valid bit is false. A hit is "none". */
  faultKind: "none" | "unmapped" | "invalid";
  /** The table itself occupies these physical frames. */
  tableFrames: number[];
};

export const PAGING_OFFSET_BITS = 8;

/** Worked example: page 3 is valid in frame 7. Page 4 is present but invalid. */
export const PAGING_TABLE: Record<number, PageEntry> = {
  1: { frame: 4, valid: true },
  3: { frame: 7, valid: true },
  4: { frame: 2, valid: false },
};

export const PAGING_EXAMPLE_VA = 0x0325;

export function clampOffsetBits(bits: number): number {
  if (!Number.isFinite(bits)) return PAGING_OFFSET_BITS;
  return Math.min(12, Math.max(4, Math.round(bits)));
}

export function parseVirtualAddress(text: string): number | null {
  const raw = text.trim().toLowerCase();
  if (!raw) return null;
  const hex = raw.startsWith("0x") ? raw.slice(2) : raw;
  if (!/^[0-9a-f]+$/.test(hex)) return null;
  const value = Number.parseInt(hex, 16);
  if (!Number.isFinite(value) || value < 0 || value > 0xffff) return null;
  return value;
}

export function formatHex(value: number, width = 4): string {
  return `0x${value.toString(16).toUpperCase().padStart(width, "0")}`;
}

export function translateAddress(input: PagingInput): PagingResult {
  const offsetBits = clampOffsetBits(input.offsetBits);
  const pageSize = 2 ** offsetBits;
  const va = Math.max(0, Math.min(0xffff, Math.floor(input.virtualAddress)));
  const page = Math.floor(va / pageSize);
  const offset = va % pageSize;
  const entry = input.pageTable[page];
  const tableFrames = [0, 1];
  if (!entry) {
    return { pageSize, page, offset, frame: null, physical: null, fault: true, faultKind: "unmapped", tableFrames };
  }
  if (!entry.valid) {
    return { pageSize, page, offset, frame: null, physical: null, fault: true, faultKind: "invalid", tableFrames };
  }
  const physical = entry.frame * pageSize + offset;
  return {
    pageSize,
    page,
    offset,
    frame: entry.frame,
    physical,
    fault: false,
    faultKind: "none",
    tableFrames,
  };
}

export type PageSizeChoice = 256 | 1024 | 4096;

export type LabResult = {
  pageSize: number;
  page: number;
  offset: number;
  frame: number;
  physical: number | null;
  kind: "hit" | "not-resident" | "forbidden";
  reason: string;
};

/** Teaching laboratory. Page size is one of the three selectable powers of two. */
export function runPagingLab(input: {
  virtualAddress: number;
  pageSize: number;
  frame: number;
  resident: boolean;
  allowed: boolean;
}): LabResult {
  const pageSize: PageSizeChoice = input.pageSize === 1024 || input.pageSize === 4096 ? input.pageSize : 256;
  const va = Math.max(0, Math.min(0xffff, Math.floor(input.virtualAddress)));
  const frame = Math.max(0, Math.min(15, Math.floor(input.frame)));
  const page = Math.floor(va / pageSize);
  const offset = va % pageSize;
  if (!input.allowed) {
    return {
      pageSize,
      page,
      offset,
      frame,
      physical: null,
      kind: "forbidden",
      reason: "The access is not allowed. The processor raises a fault, and the operating system does not load a page for it.",
    };
  }
  if (!input.resident) {
    return {
      pageSize,
      page,
      offset,
      frame,
      physical: null,
      kind: "not-resident",
      reason: "The page is allowed, but it is not in RAM. The processor faults. The operating system may bring the page in and retry. That is not automatically a disk read.",
    };
  }
  const physical = frame * pageSize + offset;
  return {
    pageSize,
    page,
    offset,
    frame,
    physical,
    kind: "hit",
    reason: `The page is allowed and resident. Physical address = ${frame} × ${pageSize} + ${offset} = ${physical}.`,
  };
}
