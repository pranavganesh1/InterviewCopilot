/** A process cannot read another process's memory. A pipe is an explicit copy. */

export function isolation(action: string): {
  allowed: boolean;
  path: "reach" | "pipe";
  delivered: string | null;
  memoryRead: boolean;
} {
  if (action === "pipe") {
    return { allowed: true, path: "pipe", delivered: "hello", memoryRead: false };
  }
  return { allowed: false, path: "reach", delivered: null, memoryRead: false };
}
