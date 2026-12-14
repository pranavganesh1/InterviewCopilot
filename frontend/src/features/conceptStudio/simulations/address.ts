/** Page-fault and TLB lookups. Paging itself stays in paging.ts. */

const RESIDENT: Record<number, number> = { 1: 4, 3: 7 };
const TABLE: Record<number, { frame: number; valid: boolean }> = {
  1: { frame: 4, valid: true },
  3: { frame: 7, valid: true },
  4: { frame: 2, valid: false },
};

export function pageFault(page: number): {
  page: number;
  fault: boolean;
  frame: number;
  loaded: boolean;
  diskBlock: number | null;
} {
  const asked = Math.max(0, Math.min(15, Math.floor(page)));
  const frame = RESIDENT[asked];
  if (frame != null) {
    return { page: asked, fault: false, frame, loaded: false, diskBlock: null };
  }
  return { page: asked, fault: true, frame: 5, loaded: true, diskBlock: asked };
}

export function tlbLookup(page: number, flushed: boolean): {
  page: number;
  hit: boolean;
  frame: number | null;
  walked: boolean;
  fault: boolean;
} {
  const asked = Math.max(0, Math.min(15, Math.floor(page)));
  if (!flushed && asked === 3) {
    return { page: asked, hit: true, frame: 7, walked: false, fault: false };
  }
  const entry = TABLE[asked];
  if (!entry || !entry.valid) {
    return { page: asked, hit: false, frame: null, walked: true, fault: true };
  }
  return { page: asked, hit: false, frame: entry.frame, walked: true, fault: false };
}
