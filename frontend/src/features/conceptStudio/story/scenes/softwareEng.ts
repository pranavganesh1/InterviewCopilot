// @ts-nocheck — generated scene pack (reference visual polish)
import { ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";
import type { SceneCtx } from "./networks";

type Ctx = SceneCtx;

export function scene_se_commit(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Commit chain",
    camera: frameAround([[0,0],[8.5,0]], 140),
    entities: [
      ent("c0", "pageCard", 0, 0, { label: "c0", hot: s === 0 }),
      ent("c1", "pageCard", 2.8, 0, { label: "c1", hot: s === 1 }),
      ent("c2", "pageCard", 5.6, 0, { label: "c2", hot: s >= 2 }),
      ent("head", "pipelineStage", 8.2, 0, { label: "HEAD", hot: true }),
    ],
    links: [link("a", "c0", "c1"), link("b", "c1", "c2"), link("c", "c2", "head", "dashed")],
    tokens: [token("t", (["a","b","c"] as const)[Math.min(2,s)], p, "bit", true)],
    hud: hud([["tip", "Tip", "c" + String(Math.min(2,s)), true]]),
    legend: legend([]),
  });
}

export function scene_se_review(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Code review",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("auth", "developer", 0, 0, { label: "author", hot: true }),
      ent("pr", "pageCard", 3.5, 0, { label: "PR", hot: true }),
      ent("rev", "developer", 7, 0, { label: "reviewer", hot: s >= 1 }),
    ],
    links: [link("a", "auth", "pr"), link("b", "pr", "rev", "dashed", s >= 1)],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["state", "Review", s >= 2 ? "approved" : "open", true]]),
    legend: legend([]),
  });
}

export function scene_se_ci(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "CI",
    camera: frameAround([[0,0],[9.5,0]], 140),
    entities: [
      ent("push", "pipelineStage", 0, 0, { label: "push", hot: true }),
      ent("build", "pipelineStage", 3, 0, { label: "build", hot: s >= 1 }),
      ent("test", "pipelineStage", 6, 0, { label: "test", hot: s >= 2 }),
      ent("ok", "pipelineStage", 9, 0, { label: "green", hot: s >= 3 }),
    ],
    links: [link("a", "push", "build"), link("b", "build", "test", "dashed", s >= 1), link("c", "test", "ok", "dashed", s >= 2)],
    tokens: [token("t", (["a","b","c"] as const)[Math.min(2,s)], p, "bit", true)],
    hud: hud([["ci", "CI", s >= 3 ? "passed" : "running", true]]),
    legend: legend([]),
  });
}

export function scene_se_tests(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Test layers",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("u", "pipelineStage", 0, 0, { label: "unit", hot: s === 0 }),
      ent("i", "pipelineStage", 3.5, 0, { label: "integration", hot: s === 1 }),
      ent("e", "pipelineStage", 7, 0, { label: "e2e", hot: s >= 2 }),
    ],
    links: [link("a", "u", "i", "dashed"), link("b", "i", "e", "dashed")],
    tokens: [token("t", s < 1 ? "a" : "b", p, "bit", true)],
    hud: hud([["layer", "Layer", ["unit","integration","e2e"][Math.min(2,s)], true]]),
    legend: legend([]),
  });
}

export function scene_se_deploy(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Deploy and rollback",
    camera: frameAround([[0,0],[8,0]], 150),
    entities: [
      ent("build", "pageCard", 0, 0, { label: "build", hot: true }),
      ent("prod", "serverRack", 4, 0, { label: "prod", open: choice.mode === "stress" ? 0 : 2, hot: true }),
      ent("rb", "pipelineStage", 7.5, 0, { label: "rollback", hot: choice.mode === "stress" }),
    ],
    links: [link("a", "build", "prod"), link("b", "prod", "rb", choice.mode === "stress" ? "solid" : "muted")],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["evt", "Deploy", choice.mode === "stress" ? "rollback" : "healthy", true]]),
    legend: legend([]),
  });
}

export function scene_se_flag(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Feature flag",
    camera: frameAround([[0,-1.2],[5,1.5]], 150),
    entities: [
      ent("flag", "pipelineStage", 0, 0, { label: "flag", hot: true }),
      ent("on", "serverRack", 4, -1, { label: "new path", open: 1, hot: choice.mode !== "stress" }),
      ent("off", "serverRack", 4, 1.2, { label: "old path", open: 1, hot: choice.mode === "stress" }),
    ],
    links: [link("a", "flag", "on", choice.mode !== "stress" ? "solid" : "muted"), link("b", "flag", "off", choice.mode === "stress" ? "solid" : "muted")],
    tokens: [token("t", choice.mode === "stress" ? "b" : "a", p, "bit", true)],
    hud: hud([["flag", "Flag", choice.mode === "stress" ? "off" : "on", true]]),
    legend: legend([]),
  });
}

export function scene_se_log(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "One request's log",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("req", "laptop", 0, 0, { label: "request", hot: true }),
      ent("svc", "serverRack", 3.5, 0, { label: "service", open: 1 }),
      ent("log", "arrayCells", 7, 0, { label: "logs", variant: "t0|t1|t2", open: Math.floor(p * 2), hot: true }),
    ],
    links: [link("a", "req", "svc"), link("b", "svc", "log", "dashed")],
    tokens: [token("t", "b", p, "packet", true)],
    hud: hud([["trace", "Trace", "correlated", true]]),
    legend: legend([]),
  });
}

export function scene_se_contract(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "API contract",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("cli", "laptop", 0, 0, { label: "client", hot: true }),
      ent("spec", "pageCard", 3.5, 0, { label: "OpenAPI", hot: true }),
      ent("api", "serverRack", 7, 0, { label: "server", open: 1 }),
    ],
    links: [link("a", "cli", "spec"), link("b", "spec", "api", "dashed")],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["compat", "Contract", "stable", true]]),
    legend: legend([]),
  });
}

export function scene_se_seam(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Seam",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("ui", "browser", 0, 0, { label: "UI", hot: true }),
      ent("seam", "pipelineStage", 3.5, 0, { label: "seam", hot: true }),
      ent("core", "serverRack", 7, 0, { label: "core", open: 1 }),
    ],
    links: [link("a", "ui", "seam"), link("b", "seam", "core", "dashed")],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["bound", "Boundary", "stable API", true]]),
    legend: legend([]),
  });
}

export function scene_se_incident(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Incident timeline",
    camera: frameAround([[0,0],[9.5,0]], 140),
    entities: [
      ent("t0", "pipelineStage", 0, 0, { label: "detect", hot: s === 0 }),
      ent("t1", "pipelineStage", 3, 0, { label: "mitigate", hot: s === 1 }),
      ent("t2", "pipelineStage", 6, 0, { label: "fix", hot: s === 2 }),
      ent("t3", "pipelineStage", 9, 0, { label: "learn", hot: s >= 3 }),
    ],
    links: [link("a", "t0", "t1"), link("b", "t1", "t2"), link("c", "t2", "t3")],
    tokens: [token("t", (["a","b","c"] as const)[Math.min(2,s)], p, "bit", true)],
    hud: hud([["phase", "Phase", ["detect","mitigate","fix","learn"][Math.min(3,s)], true]]),
    legend: legend([]),
  });
}



export const SE_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {
  "se-commit": scene_se_commit,
  "se-review": scene_se_review,
  "se-ci": scene_se_ci,
  "se-tests": scene_se_tests,
  "se-deploy": scene_se_deploy,
  "se-flag": scene_se_flag,
  "se-log": scene_se_log,
  "se-contract": scene_se_contract,
  "se-seam": scene_se_seam,
  "se-incident": scene_se_incident,
};
