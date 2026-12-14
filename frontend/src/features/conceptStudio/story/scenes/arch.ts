// @ts-nocheck — generated scene pack
import { ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";
import type { SceneCtx } from "./networks";

type Ctx = SceneCtx;

export function scene_arch_cycle(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Fetch decode execute",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("board", "motherboard", 2, 0, { label: "CPU", hot: true, scale: 0.75 }),
      ent("mon", "monitor", 5.5, 0, { label: "pipeline view", variant: "fetch|decode|execute", hot: step >= 1 }),
    ],
    links: [link("a", "board", "mon", "solid", true)],
    tokens: [token("t", "a", progress, "bit", true)],
    hud: hud([["phase", "Phase", step === 0 ? "fetch" : step === 1 ? "decode" : "execute", true]]),
    legend: legend([]),
  });
}

export function scene_arch_alu(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Registers and ALU",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("regs", "arrayCells", 0, 0, { label: "registers", variant: "R1|R2|R3|R4", open: Math.floor(progress * 3), hot: true }),
      ent("alu", "pipelineStage", 3.5, 0, { label: "ALU", hot: true }),
      ent("out", "arrayCells", 6.5, 0, { label: "result", variant: "42", open: 0, hot: progress > 0.7 }),
    ],
    links: [link("a", "regs", "alu"), link("b", "alu", "out")],
    tokens: [token("t", progress < 0.5 ? "a" : "b", progress, "bit", true)],
    hud: hud([["status", "Status", "Active", true]]),
    legend: legend([]),
  });
}

export function scene_arch_cache(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Cache hit and miss",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("cpu", "tower", 0, 0, { label: "core", open: 1, hot: true }),
      ent("l1", "pageCard", 2.5, -0.8, { label: "L1", hot: progress < 0.4 }),
      ent("l2", "pageCard", 4.2, 0, { label: "L2", hot: progress >= 0.4 && progress < 0.7 }),
      ent("ram", "ramStick", 6.5, 0.5, { label: "RAM", hot: progress >= 0.7 }),
    ],
    links: [link("a", "cpu", "l1"), link("b", "l1", "l2"), link("c", "l2", "ram")],
    tokens: [token("t", progress < 0.4 ? "a" : progress < 0.7 ? "b" : "c", progress, "bit", true)],
    hud: hud([["hit", "Cache", progress < 0.7 ? "probe" : "MISS", progress >= 0.7]]),
    legend: legend([]),
  });
}

export function scene_arch_pipeline(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "CPU pipeline",
    camera: frameAround([[0,0],[9,0]], 120),
    entities: [
            ent("f", "pipelineStage", 0, 0, { label: "Fetch", hot: step === 0 }),
      ent("d", "pipelineStage", 2.2, 0, { label: "Decode", hot: step === 1 }),
      ent("e", "pipelineStage", 4.4, 0, { label: "Execute", hot: step === 2 }),
      ent("m", "pipelineStage", 6.6, 0, { label: "Memory", hot: step === 3 }),
      ent("w", "pipelineStage", 8.8, 0, { label: "Writeback", hot: step >= 4 }),
    ],
    links: [link("a", "f", "d"), link("b", "d", "e"), link("c", "e", "m"), link("d", "m", "w")],
    tokens: [token("t", (["a","b","c","d"] as const)[Math.min(3, step)], progress, "bit", true)],
    hud: hud([["status", "Status", "Active", true]]),
    legend: legend([]),
  });
}

export function scene_arch_branch(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Branch prediction",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("cpu", "motherboard", 0, 0, { label: "predictor", hot: true, scale: 0.65 }),
      ent("taken", "pipelineStage", 4, -1, { label: "taken", hot: progress > 0.5 }),
      ent("not", "pipelineStage", 4, 1, { label: "not taken", dim: progress > 0.5 }),
    ],
    links: [link("a", "cpu", "taken", progress > 0.5 ? "solid" : "dashed"), link("b", "cpu", "not", progress <= 0.5 ? "solid" : "muted")],
    tokens: [token("t", progress > 0.5 ? "a" : "b", progress, "bit", true)],
    hud: hud([["status", "Status", "Active", true]]),
    legend: legend([]),
  });
}

export function scene_arch_cores(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Two cores",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("c0", "tower", 0, 0, { label: "core 0", open: 1, hot: true }),
      ent("c1", "tower", 3, 0, { label: "core 1", open: 1, hot: progress > 0.4 }),
      ent("bus", "ramStick", 1.5, 2, { label: "shared bus", hot: true }),
    ],
    links: [link("a", "c0", "bus"), link("b", "c1", "bus")],
    tokens: [token("t", "a", progress, "bit"), token("u", "b", 1-progress, "bit")],
    hud: hud([["status", "Status", "Active", true]]),
    legend: legend([]),
  });
}

export function scene_arch_interrupt(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Interrupt",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("cpu", "tower", 0, 0, { label: "CPU", open: 1 }),
      ent("dev", "ssd", 4, 0, { label: "device", hot: true }),
      ent("isr", "processRoom", 2, 2, { label: "ISR", hot: step >= 1 }),
    ],
    links: [link("a", "dev", "cpu", "dashed", true), link("b", "cpu", "isr", step >= 1 ? "solid" : "muted")],
    tokens: [token("t", step < 1 ? "a" : "b", progress, "request", true)],
    hud: hud([["status", "Status", "Active", true]]),
    legend: legend([]),
  });
}

export function scene_arch_dma(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "DMA",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("cpu", "tower", 0, 0, { label: "CPU", open: 0.3, dim: progress > 0.3 }),
      ent("dma", "pipelineStage", 3, 0, { label: "DMA", hot: true }),
      ent("disk", "ssd", 6, -0.5, { label: "disk" }),
      ent("ram", "ramStick", 6, 1, { label: "RAM", hot: progress > 0.4 }),
    ],
    links: [link("a", "disk", "dma"), link("b", "dma", "ram", "solid", true)],
    tokens: [token("t", "b", progress, "packet", true)],
    hud: hud([["status", "Status", "Active", true]]),
    legend: legend([]),
  });
}

export function scene_arch_hierarchy(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "Memory hierarchy",
    camera: frameAround([[0,-1.5],[8,1.8]], 120),
    entities: [
            ent("reg", "arrayCells", 0, -1.5, { label: "regs", variant: "R", open: 0, hot: step === 0 }),
      ent("l1", "pageCard", 2, -0.5, { label: "L1", hot: step === 1 }),
      ent("l2", "pageCard", 4, 0.3, { label: "L2", hot: step === 2 }),
      ent("ram", "ramStick", 6, 1, { label: "RAM", hot: step === 3 }),
      ent("disk", "ssd", 8, 1.8, { label: "SSD", hot: step >= 4 }),
    ],
    links: [link("a", "reg", "l1"), link("b", "l1", "l2"), link("c", "l2", "ram"), link("d", "ram", "disk")],
    tokens: [token("t", (["a","b","c","d"] as const)[Math.min(3, step)], progress, "bit", true)],
    hud: hud([["status", "Status", "Active", true]]),
    legend: legend([]),
  });
}

export function scene_arch_ssd(ctx: Ctx): SceneGraph {
  const { step, progress, choice: _choice } = ctx;
  void _choice;
  return scene({
    title: "SSD versus RAM",
    camera: frameAround([[0,0],[6,0]], 130),
    entities: [
            ent("ram", "ramStick", 0, 0, { label: "RAM ns", hot: true }),
      ent("ssd", "ssd", 4, 0, { label: "SSD us", hot: progress > 0.4 }),
      ent("hint", "pipelineStage", 2, 2.2, { label: "latency gap", hot: true }),
    ],
    links: [link("a", "hint", "ram", "dashed", true), link("b", "hint", "ssd", "dashed")],
    tokens: [token("t", progress > 0.5 ? "b" : "a", progress, "bit", true)],
    hud: hud([["status", "Status", "Active", true]]),
    legend: legend([]),
  });
}


export const ARCH_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {
  "arch-cycle": scene_arch_cycle,
  "arch-alu": scene_arch_alu,
  "arch-cache": scene_arch_cache,
  "arch-pipeline": scene_arch_pipeline,
  "arch-branch": scene_arch_branch,
  "arch-cores": scene_arch_cores,
  "arch-interrupt": scene_arch_interrupt,
  "arch-dma": scene_arch_dma,
  "arch-hierarchy": scene_arch_hierarchy,
  "arch-ssd": scene_arch_ssd,
};
