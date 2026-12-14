/** Cache and the four-level probe. Costs are textbook orders of magnitude, not a measurement of this machine. */

export const LEVELS = [
  { id: "register", label: "Register", cost: 1 },
  { id: "l1", label: "L1", cost: 4 },
  { id: "ram", label: "RAM", cost: 100 },
  { id: "ssd", label: "SSD", cost: 100000 },
] as const;

export type LevelId = (typeof LEVELS)[number]["id"];

export function probe(holder: string): { holder: LevelId; visited: LevelId[]; cost: number } {
  const index = LEVELS.findIndex((level) => level.id === holder);
  const stop = index < 0 ? 2 : index;
  const chosen = LEVELS[stop];
  return {
    holder: chosen.id,
    visited: LEVELS.slice(0, stop + 1).map((level) => level.id),
    cost: chosen.cost,
  };
}

/** L1 holds the line at 0x1000. Any other address misses and is filled from RAM. */
export function cacheAccess(address: number): { address: number; hit: boolean; cost: number; filled: boolean } {
  if (address === 0x1000) return { address, hit: true, cost: 4, filled: false };
  return { address, hit: false, cost: 100, filled: true };
}
