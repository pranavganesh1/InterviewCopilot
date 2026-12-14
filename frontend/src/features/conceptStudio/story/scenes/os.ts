// @ts-nocheck — generated scene pack
import { ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";
import type { SceneCtx } from "./networks";

type Ctx = SceneCtx;

export function osPagingScene(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Paging",
    camera: frameAround([[0, 0], [2, 0], [4, 0], [6, -1], [6, 1]], 140),
    entities: [
            ent("dev", "developer", -0.5, 0.8, { label: "you", hot: step <= 1 }),
      ent("desk", "desk", 1.5, 0.8, { scale: 0.9 }),
      ent("laptop", "laptop", 1.8, 0.2, { label: "C program", open: 1, hot: step === 0 }),
      ent("tower", "tower", 4, 0, { label: "PC", open: step === 0 ? 0 : step === 1 ? progress : 1, hot: step >= 1, variant: step >= 2 ? "cpu" : undefined }),
      ent("pages", "arrayCells", 6.5, -1, { label: "virtual pages", variant: "P0|P1|P2|P3", open: step >= 3 ? 1 : -1, hot: step >= 3 }),
      ent("frames", "arrayCells", 6.5, 1.2, { label: "physical frames", variant: "F2|F5|F1|x", open: step >= 4 ? 0 : -1, hot: step >= 4 }),
    ],
    links: [link("a", "laptop", "tower", step >= 1 ? "solid" : "dashed", step === 1), link("b", "tower", "pages", step >= 2 ? "solid" : "dashed", step === 2), link("c", "pages", "frames", step >= 3 ? "solid" : "dashed", step >= 3)],
    tokens: [...(step >= 2 ? [token("va", "b", progress, "bit", true)] : [])],
    hud: hud([["va", "Virtual", "0x0725", step >= 2], ["mmu", "MMU", step >= 3 ? "translate" : "idle", step >= 3]]),
    legend: legend([["bit", "bit", "address bits"]]),
  });
}

export function osPageFaultScene(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Page fault",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("cpu", "tower", 0, 0, { label: "CPU", open: 1, hot: true, variant: "cpu" }),
      ent("ram", "ramStick", 3, 0, { label: "RAM", hot: step < 2 }),
      ent("disk", "ssd", 6, 0, { label: "disk", hot: step >= 2 }),
      ent("page", "pageCard", 4.5, 1.5, { label: "missing page", hot: step >= 1 }),
    ],
    links: [link("a", "cpu", "ram", "solid", step < 2), link("b", "ram", "disk", step >= 2 ? "solid" : "dashed", step >= 2)],
    tokens: [token("t", step < 2 ? "a" : "b", progress, "bit", true)],
    hud: hud([["fault", "Fault", step >= 1 ? "yes" : "no", step >= 1]]),
    legend: legend([]),
  });
}

export function osTlbScene(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "TLB",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("cpu", "motherboard", 0, 0, { label: "CPU+TLB", hot: true, scale: 0.65 }),
      ent("tlb", "arrayCells", 3.2, -0.4, { label: "TLB", variant: "hit|miss|hit", open: progress > 0.5 ? 0 : 1, hot: true }),
      ent("pt", "pageCard", 6, 0.2, { label: "page table", dim: progress > 0.5 }),
    ],
    links: [link("a", "cpu", "tlb", "solid", true), link("b", "tlb", "pt", progress < 0.5 ? "dashed" : "muted")],
    tokens: [token("t", "a", progress, "bit", true)],
    hud: hud([["tlb", "Lookup", progress > 0.5 ? "HIT" : "walk", progress > 0.5]]),
    legend: legend([]),
  });
}

export function osProcessesScene(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Processes",
    camera: frameAround([[0, 0], [3, 0], [6, 0], [3, 2]], 120),
    entities: [
            ent("kern", "processRoom", 3, 2, { label: "kernel", hot: step === 0 }),
      ent("p1", "processRoom", 0, 0, { label: "browser", hot: step === 1 }),
      ent("p2", "processRoom", 3, 0, { label: "editor", hot: step === 2 }),
      ent("p3", "processRoom", 6, 0, { label: "terminal", hot: step >= 3 }),
    ],
    links: [link("a", "kern", "p1", "dashed"), link("b", "kern", "p2", "dashed"), link("c", "kern", "p3", "dashed")],
    tokens: [token("t", (["a","b","c"] as const)[Math.min(2, step)], progress, "request")],
    hud: hud([["n", "Processes", "3"]]),
    legend: legend([]),
  });
}

export function osThreadsScene(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Threads",
    camera: frameAround([[0, 0], [3, 0], [6, 0], [3, 2]], 120),
    entities: [
            ent("kern", "processRoom", 3, 2, { label: "kernel", hot: step === 0 }),
      ent("p1", "processRoom", 0, 0, { label: "main", hot: step === 1 }),
      ent("p2", "processRoom", 3, 0, { label: "worker", hot: step === 2 }),
      ent("p3", "processRoom", 6, 0, { label: "io", hot: step >= 3 }),
    ],
    links: [link("a", "kern", "p1", "dashed"), link("b", "kern", "p2", "dashed"), link("c", "kern", "p3", "dashed")],
    tokens: [token("t", (["a","b","c"] as const)[Math.min(2, step)], progress, "request")],
    hud: hud([["n", "Threads", "3"]]),
    legend: legend([]),
  });
}

export function osSchedulingScene(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "CPU scheduling",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("q0", "processRoom", 0, 0, { label: "ready A", hot: progress < 0.34 }),
      ent("q1", "processRoom", 2.2, 0, { label: "ready B", hot: progress >= 0.34 && progress < 0.67 }),
      ent("q2", "processRoom", 4.4, 0, { label: "ready C", hot: progress >= 0.67 }),
      ent("cpu", "tower", 6.8, 0, { label: "CPU", open: 1, hot: true }),
    ],
    links: [link("a", "q0", "cpu", progress < 0.34 ? "solid" : "muted", progress < 0.34), link("b", "q1", "cpu", progress >= 0.34 && progress < 0.67 ? "solid" : "muted"), link("c", "q2", "cpu", progress >= 0.67 ? "solid" : "muted")],
    tokens: [token("t", progress < 0.34 ? "a" : progress < 0.67 ? "b" : "c", progress, "bit", true)],
    hud: hud([["run", "Running", progress < 0.34 ? "A" : progress < 0.67 ? "B" : "C", true]]),
    legend: legend([]),
  });
}

export function osDeadlockScene(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Deadlock",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("p1", "processRoom", 0, 0, { label: "P1", hot: true }),
      ent("p2", "processRoom", 4, 0, { label: "P2", hot: true }),
      ent("r1", "ssd", 0, 2, { label: "lock A", hot: true }),
      ent("r2", "ssd", 4, 2, { label: "lock B", hot: true }),
    ],
    links: [link("a", "p1", "r1", "solid", true), link("b", "p1", "r2", "dashed", true), link("c", "p2", "r2", "solid", true), link("d", "p2", "r1", "dashed", true)],
    tokens: [token("t1", "b", progress, "key", true), token("t2", "d", 1 - progress, "key", true)],
    hud: hud([["state", "State", "deadlock", true]]),
    legend: legend([["key", "key", "waiting for lock"]]),
  });
}

export function osMutexScene(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Mutex",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("p1", "developer", 0, 0, { label: "thread A", hot: progress < 0.5 }),
      ent("p2", "developer", 4, 0, { label: "thread B", dim: progress < 0.5 }),
      ent("lock", "pipelineStage", 2, 1.5, { label: "mutex", hot: true }),
    ],
    links: [link("a", "p1", "lock", progress < 0.5 ? "solid" : "muted", progress < 0.5), link("b", "p2", "lock", progress >= 0.5 ? "solid" : "dashed", progress >= 0.5)],
    tokens: [token("t", progress < 0.5 ? "a" : "b", progress, "key", true)],
    hud: hud([["owner", "Owner", progress < 0.5 ? "A" : "B", true]]),
    legend: legend([]),
  });
}

export function osFileBlocksScene(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "File blocks",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("app", "monitor", 0, 0, { label: "file API", variant: "open|read|write", hot: true }),
      ent("inode", "pageCard", 3, -0.5, { label: "inode", hot: step >= 1 }),
      ent("b0", "pageCard", 5.5, -1, { label: "blk0", hot: progress > 0.2 }),
      ent("b1", "pageCard", 5.5, 0.5, { label: "blk1", hot: progress > 0.5 }),
      ent("b2", "pageCard", 5.5, 2, { label: "blk2", hot: progress > 0.8 }),
    ],
    links: [link("a", "app", "inode", "solid", true), link("b", "inode", "b0", "dashed"), link("c", "inode", "b1", "dashed"), link("d", "inode", "b2", "dashed")],
    tokens: [token("t", "a", progress, "packet")],
    hud: hud([["file", "File", "notes.txt"]]),
    legend: legend([]),
  });
}

export function osSyscallScene(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "System call",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("user", "laptop", 0, 0, { label: "user mode", hot: step < 2, open: 1 }),
      ent("gate", "pipelineStage", 3, 0, { label: "syscall gate", hot: step === 1 }),
      ent("kern", "tower", 6, 0, { label: "kernel", open: 1, hot: step >= 2 }),
    ],
    links: [link("a", "user", "gate", "solid", step <= 1), link("b", "gate", "kern", step >= 1 ? "solid" : "dashed", step >= 2)],
    tokens: [token("t", step < 2 ? "a" : "b", progress, "request", true)],
    hud: hud([["mode", "Mode", step >= 2 ? "kernel" : "user", step >= 2]]),
    legend: legend([]),
  });
}


export const OS_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {
  "os-paging": osPagingScene,
  "os-page-fault": osPageFaultScene,
  "os-tlb": osTlbScene,
  "os-processes": osProcessesScene,
  "os-scheduling": osSchedulingScene,
  "os-threads": osThreadsScene,
  "os-deadlock": osDeadlockScene,
  "os-mutex": osMutexScene,
  "os-file-blocks": osFileBlocksScene,
  "os-syscall": osSyscallScene,
};
