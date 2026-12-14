// @ts-nocheck — generated scene pack (reference visual polish)
import { ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";
import type { SceneCtx } from "./networks";

type Ctx = SceneCtx;

export function scene_ml_step(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "One training step",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("x", "arrayCells", 0, 0, { label: "batch", variant: "x1|x2|x3", open: 0, hot: true }),
      ent("m", "neuralNode", 3.5, 0, { label: "model", hot: true }),
      ent("loss", "pipelineStage", 7, 0, { label: "loss↓", hot: s >= 2 }),
    ],
    links: [link("a", "x", "m"), link("b", "m", "loss", "dashed", s >= 1)],
    tokens: [token("t", s < 1 ? "a" : "b", p, "bit", true)],
    hud: hud([["batch", "Batch", String(choice.mode ?? "small"), true], ["loss", "Loss", (1 - p).toFixed(2)]]),
    legend: legend([["bit", "bit", "gradient step"]]),
  });
}

export function scene_ml_holdout(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Held-out set",
    camera: frameAround([[0,-1.5],[5,1.5]], 150),
    entities: [
      ent("all", "arrayCells", 2, -1.2, { label: "dataset", variant: "···", open: -1 }),
      ent("train", "arrayCells", 0.5, 1.2, { label: "train", variant: "80%", open: 0, hot: true }),
      ent("hold", "arrayCells", 4.5, 1.2, { label: "holdout", variant: "20%", open: 1, hot: true }),
    ],
    links: [link("a", "all", "train", "dashed"), link("b", "all", "hold", "dashed")],
    tokens: [token("t", "b", p, "bit", true)],
    hud: hud([["split", "Split", String(choice.mode ?? "80"), true]]),
    legend: legend([]),
  });
}

export function scene_ml_overfit(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Overfitting",
    camera: frameAround([[0,0],[8.5,0]], 150),
    entities: [
      ent("train", "pipelineStage", 0, 0, { label: "train acc↑", hot: true }),
      ent("val", "pipelineStage", 4, 0, { label: "val acc↓", hot: s >= 1, dim: s < 1 }),
      ent("reg", "pipelineStage", 8, 0, { label: choice.mode === "l2" ? "L2" : "none", hot: choice.mode === "l2" }),
    ],
    links: [link("a", "train", "val", "dashed"), link("b", "val", "reg", "muted")],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["gap", "Gap", s >= 1 ? "overfit" : "ok", s >= 1]]),
    legend: legend([]),
  });
}

export function scene_ml_features(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Features",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("raw", "pipelineStage", 0, 0, { label: String(choice.mode ?? "text"), hot: true }),
      ent("fe", "pipelineStage", 3.5, 0, { label: "featurize", hot: s >= 1 }),
      ent("vec", "arrayCells", 7.2, 0, { label: "vector", variant: "f1|f2|f3|f4", open: Math.floor(p * 3), hot: s >= 2 }),
    ],
    links: [link("a", "raw", "fe"), link("b", "fe", "vec", "dashed", s >= 1)],
    tokens: [token("t", s < 1 ? "a" : "b", p, "bit", true)],
    hud: hud([["src", "Source", String(choice.mode ?? "text"), true]]),
    legend: legend([]),
  });
}

export function scene_ml_threshold(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Threshold",
    camera: frameAround([[0,-1.2],[8,1.2]], 150),
    entities: [
      ent("score", "pipelineStage", 0, 0, { label: "score", hot: true }),
      ent("th", "pipelineStage", 4, 0, { label: "τ=" + String(choice.mode ?? "0.5"), hot: true }),
      ent("yes", "pipelineStage", 7.5, -1, { label: "accept", hot: p > 0.5 }),
      ent("no", "pipelineStage", 7.5, 1, { label: "reject", hot: p <= 0.5 }),
    ],
    links: [link("a", "score", "th"), link("b", "th", "yes", p > 0.5 ? "solid" : "muted"), link("c", "th", "no", p <= 0.5 ? "solid" : "muted")],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["tau", "Threshold", String(choice.mode ?? "0.5"), true]]),
    legend: legend([]),
  });
}

export function scene_ml_forward(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Forward pass",
    camera: frameAround([[0,-1.2],[7,1.2]], 150),
    entities: [
      ent("in", "neuralNode", 0, 0, { label: "in", hot: true }),
      ent("h1", "neuralNode", 3, -1, { label: "h1", hot: s >= 1 }),
      ent("h2", "neuralNode", 3, 1, { label: "h2", hot: s >= 1 }),
      ent("out", "neuralNode", 6.5, 0, { label: "ŷ", hot: s >= 2 }),
    ],
    links: [link("a", "in", "h1"), link("b", "in", "h2"), link("c", "h1", "out", "dashed", s >= 1), link("d", "h2", "out", "dashed", s >= 1)],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["depth", "Depth", String(choice.mode ?? "shallow"), true]]),
    legend: legend([]),
  });
}

export function scene_ml_backward(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "One backward step",
    camera: frameAround([[0,0],[7,0]], 150),
    entities: [
      ent("out", "neuralNode", 6.5, 0, { label: "δ", hot: true }),
      ent("h", "neuralNode", 3.2, 0, { label: "∂L/∂w", hot: s >= 1 }),
      ent("w", "pipelineStage", 0, 0, { label: "w ← w−ηg", hot: s >= 2 }),
    ],
    links: [link("a", "out", "h", "dashed"), link("b", "h", "w", "dashed", s >= 1)],
    tokens: [token("t", s < 1 ? "a" : "b", p, "bit", true)],
    hud: hud([["lr", "η", String(choice.mode ?? "low"), true]]),
    legend: legend([]),
  });
}

export function scene_ml_neighbors(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Neighbors",
    camera: frameAround([[0,-1.5],[7,2.8]], 140),
    entities: [
      ent("q", "treeNode", 3.5, 0, { label: "query", hot: true }),
      ent("n1", "treeNode", 0.5, -1.2, { label: "n1", hot: s >= 1 }),
      ent("n2", "treeNode", 0.5, 1.2, { label: "n2", hot: s >= 1 }),
      ent("n3", "treeNode", 6.5, -1, { label: "n3", hot: s >= 1 }),
      ent("vote", "pipelineStage", 3.5, 2.4, { label: "vote k=" + String(choice.mode ?? "3"), hot: s >= 2 }),
    ],
    links: [link("a", "q", "n1", "dashed"), link("b", "q", "n2", "dashed"), link("c", "q", "n3", "dashed"), link("d", "q", "vote", "solid", s >= 2)],
    tokens: [token("t", "a", p, "packet", true)],
    hud: hud([["k", "k", String(choice.mode ?? "3"), true]]),
    legend: legend([]),
  });
}

export function scene_ml_serve(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Train and serve",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("train", "serverRack", 0, 0, { label: "train", open: 1, hot: choice.mode !== "online" }),
      ent("art", "pageCard", 3.5, 0, { label: "artifact", hot: true }),
      ent("srv", "cloudNode", 7, 0, { label: "serve", hot: choice.mode === "online" }),
    ],
    links: [link("a", "train", "art"), link("b", "art", "srv", "dashed", true)],
    tokens: [token("t", "b", p, "request", true)],
    hud: hud([["mode", "Mode", String(choice.mode ?? "online"), true]]),
    legend: legend([["req", "request", "prediction"]]),
  });
}

export function scene_ml_batch(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Batch and single",
    camera: frameAround([[0,-1.5],[5.5,1.5]], 150),
    entities: [
      ent("one", "pipelineStage", 0, -1, { label: "n=1", dim: choice.mode !== "1", hot: choice.mode === "1" }),
      ent("bat", "arrayCells", 0, 1.2, { label: "batch", variant: "···32", open: 2, hot: choice.mode !== "1" }),
      ent("step", "pipelineStage", 5, 0, { label: "train step", hot: true }),
    ],
    links: [link("a", "one", "step", choice.mode === "1" ? "solid" : "muted"), link("b", "bat", "step", choice.mode !== "1" ? "solid" : "muted")],
    tokens: [token("t", choice.mode === "1" ? "a" : "b", p, "bit", true)],
    hud: hud([["bs", "Batch size", String(choice.mode ?? "32"), true]]),
    legend: legend([]),
  });
}



export const ML_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {
  "ml-step": scene_ml_step,
  "ml-holdout": scene_ml_holdout,
  "ml-overfit": scene_ml_overfit,
  "ml-features": scene_ml_features,
  "ml-threshold": scene_ml_threshold,
  "ml-forward": scene_ml_forward,
  "ml-backward": scene_ml_backward,
  "ml-neighbors": scene_ml_neighbors,
  "ml-serve": scene_ml_serve,
  "ml-batch": scene_ml_batch,
};
