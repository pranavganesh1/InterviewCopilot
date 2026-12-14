// @ts-nocheck — generated scene pack (reference visual polish)
import { ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";
import type { SceneCtx } from "./networks";

type Ctx = SceneCtx;

export function scene_dsa_array(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Array",
    camera: frameAround([[0,0],[7,0]], 150),
    entities: [
      ent("arr", "arrayCells", 2.5, 0, { label: "contiguous cells", variant: "0|1|2|3|4|5", open: Math.min(5, Math.floor(p * 6)), hot: true }),
      ent("idx", "pipelineStage", 6.5, 0, { label: "base + i×size", hot: s >= 1 }),
    ],
    links: [link("a", "arr", "idx", s >= 1 ? "solid" : "dashed", s >= 1)],
    tokens: [token("t", "a", p, "bit", s >= 1)],
    hud: hud([["op", "Access", choice.mode === "rand" ? "random" : "sequential", true], ["cost", "Cost", "O(1)"]]),
    legend: legend([["bit", "bit", "index"]]),
  });
}

export function scene_dsa_list(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Linked list",
    camera: frameAround([[0,0],[8.5,0]], 130),
    entities: [
      ent("n0", "treeNode", 0, 0, { label: "A", hot: s === 0 }),
      ent("n1", "treeNode", 2.8, 0.3, { label: "B", hot: s === 1 }),
      ent("n2", "treeNode", 5.6, -0.2, { label: "C", hot: s === 2 }),
      ent("n3", "treeNode", 8.4, 0.2, { label: "D", hot: s >= 3 }),
    ],
    links: [link("a", "n0", "n1", "dashed", s >= 0), link("b", "n1", "n2", "dashed", s >= 1), link("c", "n2", "n3", "dashed", s >= 2)],
    tokens: [token("t", (["a","b","c"] as const)[Math.min(2, s)], p, "packet", true)],
    hud: hud([["walk", "Cursor", ["A","B","C","D"][Math.min(3,s)], true]]),
    legend: legend([["pkt", "packet", "pointer walk"]]),
  });
}

export function scene_dsa_stack(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Call stack",
    camera: frameAround([[1,-2.5],[6,2.5]], 140),
    entities: [
      ent("f3", "pageCard", 2, -2.2, { label: "frame 3", hot: p > 0.75, dim: p <= 0.75 }),
      ent("f2", "pageCard", 2, -0.7, { label: "frame 2", hot: p > 0.5 }),
      ent("f1", "pageCard", 2, 0.8, { label: "frame 1", hot: p > 0.25 }),
      ent("f0", "pageCard", 2, 2.3, { label: "main", hot: true }),
      ent("cpu", "pipelineStage", 5.8, 0.2, { label: choice.mode === "pop" ? "POP" : "PUSH", hot: true }),
    ],
    links: [link("a", "cpu", "f3", "dashed", true)],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["top", "Top", p > 0.75 ? "frame 3" : p > 0.5 ? "frame 2" : "frame 1", true]]),
    legend: legend([]),
  });
}

export function scene_dsa_queue(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Queue",
    camera: frameAround([[0,0],[8,0]], 130),
    entities: [
      ent("front", "processRoom", 0, 0, { label: "front", hot: true }),
      ent("m1", "processRoom", 2.6, 0, { label: "job" }),
      ent("m2", "processRoom", 5.2, 0, { label: "job" }),
      ent("back", "processRoom", 7.8, 0, { label: "back", hot: choice.mode === "enqueue" }),
    ],
    links: [link("ab", "front", "m1", "solid", true), link("bc", "m1", "m2", "solid", true), link("cd", "m2", "back", "dashed", true)],
    tokens: [token("t", choice.mode === "dequeue" ? "ab" : "cd", p, "request", true)],
    hud: hud([["op", "Op", String(choice.mode ?? "enqueue"), true]]),
    legend: legend([["req", "request", "queued work"]]),
  });
}

export function scene_dsa_hash(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Hash table",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("key", "pipelineStage", 0, 0, { label: "key", hot: s === 0 }),
      ent("hash", "pipelineStage", 3.2, 0, { label: "hash()", hot: s >= 1 }),
      ent("bkt", "arrayCells", 7, 0, { label: "buckets", variant: "0|1|2|3|4", open: Math.floor(p * 4), hot: s >= 2 }),
    ],
    links: [link("a", "key", "hash", "dashed", true), link("b", "hash", "bkt", "dashed", s >= 1)],
    tokens: [token("t", s < 1 ? "a" : "b", p, "bit", true)],
    hud: hud([["load", "Load", choice.mode === "heavy" ? "high" : "light", choice.mode === "heavy"]]),
    legend: legend([["bit", "bit", "key → bucket"]]),
  });
}

export function scene_dsa_search(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Binary search",
    camera: frameAround([[0,0],[6,2]], 150),
    entities: [
      ent("arr", "arrayCells", 3, 0, { label: "sorted", variant: "2|5|8|12|19|27", open: Math.floor(p * 5), hot: true }),
      ent("lo", "pipelineStage", 0, 1.6, { label: "lo", hot: true }),
      ent("hi", "pipelineStage", 6, 1.6, { label: "hi", hot: true }),
    ],
    links: [link("a", "lo", "arr", "dashed"), link("b", "hi", "arr", "dashed")],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["mid", "Mid", String(Math.floor(p * 5)), true], ["left", "Range", "halving"]]),
    legend: legend([]),
  });
}

export function scene_dsa_bst(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Binary search tree",
    camera: frameAround([[0,-1.5],[7,2.5]], 140),
    entities: [
      ent("r", "treeNode", 4, -1.5, { label: "8", hot: s === 0 }),
      ent("l", "treeNode", 1.5, 0.5, { label: "3", hot: s === 1 }),
      ent("rr", "treeNode", 6.5, 0.5, { label: "10", hot: s === 2 }),
      ent("ll", "treeNode", 0, 2.2, { label: "1", hot: s >= 3 }),
      ent("lr", "treeNode", 3, 2.2, { label: "6", dim: s < 2 }),
    ],
    links: [link("rl", "r", "l", "solid", s >= 0), link("rr", "r", "rr", "solid", s >= 0), link("ll", "l", "ll", "dashed", s >= 1), link("lr", "l", "lr", "dashed", s >= 1)],
    tokens: [token("t", s < 1 ? "rl" : s < 2 ? "rr" : "ll", p, "packet", true)],
    hud: hud([["walk", "Compare", s < 1 ? "root" : "branch", true]]),
    legend: legend([]),
  });
}

export function scene_dsa_bfs(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Breadth-first search",
    camera: frameAround([[0,-1.5],[6.5,3.2]], 130),
    entities: [
      ent("s0", "treeNode", 0, 0, { label: "S", hot: true }),
      ent("a", "treeNode", 3, -1.2, { label: "A", hot: s >= 1 }),
      ent("b", "treeNode", 3, 1.2, { label: "B", hot: s >= 1 }),
      ent("c", "treeNode", 6, -1.2, { label: "C", hot: s >= 2 }),
      ent("d", "treeNode", 6, 1.2, { label: "D", hot: s >= 2 }),
      ent("q", "arrayCells", 3, 3, { label: "queue", variant: "S|A|B", open: Math.min(2, s), hot: true }),
    ],
    links: [link("sa", "s0", "a", "dashed", s >= 0), link("sb", "s0", "b", "dashed", s >= 0), link("ac", "a", "c", "dashed", s >= 1), link("bd", "b", "d", "dashed", s >= 1)],
    tokens: [token("t", s < 1 ? "sa" : "ac", p, "packet", true)],
    hud: hud([["layer", "Layer", String(Math.min(2, s)), true]]),
    legend: legend([]),
  });
}

export function scene_dsa_merge(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Merge sort",
    camera: frameAround([[0,-2],[7,3]], 140),
    entities: [
      ent("top", "arrayCells", 3.5, -1.5, { label: "input", variant: "5|2|8|1", open: -1, hot: s === 0 }),
      ent("l", "arrayCells", 1, 0.8, { label: "left", variant: "2|5", open: s >= 1 ? 0 : -1, hot: s === 1 }),
      ent("r", "arrayCells", 6, 0.8, { label: "right", variant: "1|8", open: s >= 1 ? 1 : -1, hot: s === 1 }),
      ent("out", "arrayCells", 3.5, 2.8, { label: "merged", variant: "1|2|5|8", open: s >= 2 ? Math.floor(p * 3) : -1, hot: s >= 2 }),
    ],
    links: [link("a", "top", "l", "dashed", s >= 1), link("b", "top", "r", "dashed", s >= 1), link("c", "l", "out", "solid", s >= 2), link("d", "r", "out", "solid", s >= 2)],
    tokens: [token("t", s < 2 ? "a" : "c", p, "bit", true)],
    hud: hud([["phase", "Phase", s < 1 ? "divide" : s < 2 ? "sort" : "merge", true]]),
    legend: legend([]),
  });
}

export function scene_dsa_heap(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Heap",
    camera: frameAround([[1,-1.5],[7,3]], 140),
    entities: [
      ent("r", "treeNode", 4, -1.2, { label: "1", hot: true }),
      ent("l", "treeNode", 2, 0.8, { label: "3", hot: s >= 1 }),
      ent("rr", "treeNode", 6, 0.8, { label: "4", hot: s >= 1 }),
      ent("arr", "arrayCells", 4, 2.8, { label: "array form", variant: "1|3|4|8|7", open: Math.floor(p * 4), hot: true }),
    ],
    links: [link("rl", "r", "l"), link("rr", "r", "rr"), link("map", "r", "arr", "dashed", true)],
    tokens: [token("t", "map", p, "bit", true)],
    hud: hud([["op", "Op", String(choice.mode ?? "extract"), true]]),
    legend: legend([]),
  });
}



export const DSA_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {
  "dsa-array": scene_dsa_array,
  "dsa-list": scene_dsa_list,
  "dsa-stack": scene_dsa_stack,
  "dsa-queue": scene_dsa_queue,
  "dsa-hash": scene_dsa_hash,
  "dsa-search": scene_dsa_search,
  "dsa-bst": scene_dsa_bst,
  "dsa-bfs": scene_dsa_bfs,
  "dsa-merge": scene_dsa_merge,
  "dsa-heap": scene_dsa_heap,
};
