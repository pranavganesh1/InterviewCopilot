/** Two cores can cache different copies of one line until they coordinate. */

export function twoCores(writer: string, coordinated: boolean): {
  writer: "A" | "B";
  A: number;
  B: number;
  memory: number;
  stale: boolean;
} {
  const which = writer === "B" ? "B" : "A";
  let a = 1;
  let b = 1;
  let memory = 1;
  if (which === "A") a = 9;
  else b = 9;
  if (coordinated) {
    a = 9;
    b = 9;
    memory = 9;
  }
  return { writer: which, A: a, B: b, memory, stale: a !== b };
}
