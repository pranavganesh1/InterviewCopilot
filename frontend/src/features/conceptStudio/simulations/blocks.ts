/** File maps, DMA, and the RAM versus SSD fault path. */

export const FILE_BLOCKS = [2, 5, 9] as const;

export function readBlock(index: number): { index: number; block: number | null; fault: boolean } {
  const asked = Math.floor(index);
  if (asked < 0 || asked >= FILE_BLOCKS.length) return { index: asked, block: null, fault: true };
  return { index: asked, block: FILE_BLOCKS[asked], fault: false };
}

const DMA_SIZES = [64, 128, 256];

export function dma(bytes: number): { bytes: number; chunks: number; cpuOps: number; programmedOps: number } {
  const n = DMA_SIZES.includes(bytes) ? bytes : 128;
  return { bytes: n, chunks: n / 64, cpuOps: 2, programmedOps: n };
}

export function ssdVersusRam(resident: boolean): { where: "ram" | "ssd"; cost: number; ssd: boolean } {
  if (resident) return { where: "ram", cost: 100, ssd: false };
  return { where: "ssd", cost: 100000, ssd: true };
}
