// @ts-nocheck — generated scene pack (reference visual polish)
import { ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";
import type { SceneCtx } from "./networks";

type Ctx = SceneCtx;

export function scene_sd_short(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Short link",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("cli", "laptop", 0, 0, { label: "client", hot: true }),
      ent("api", "serverRack", 3.5, 0, { label: "shortener", open: 1, hot: true }),
      ent("store", "dbCylinder", 7, 0, { label: "kv", hot: s >= 1 }),
    ],
    links: [link("a", "cli", "api"), link("b", "api", "store", "dashed", s >= 1)],
    tokens: [token("t", s < 1 ? "a" : "b", p, "request", true)],
    hud: hud([["path", "Path", String(choice.mode ?? "typical"), true]]),
    legend: legend([]),
  });
}

export function scene_sd_feed(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Feed",
    camera: frameAround([[0,0],[7,0]], 150),
    entities: [
      ent("u", "phone", 0, 0, { label: "user", hot: true }),
      ent("api", "serverRack", 3, 0, { label: "feed API", open: 1 }),
      ent("fan", "arrayCells", 6.5, 0, { label: "fan-out", variant: "f1|f2|f3", open: Math.floor(p * 2), hot: true }),
    ],
    links: [link("a", "u", "api"), link("b", "api", "fan", "dashed")],
    tokens: [token("t", "b", p, "packet", true)],
    hud: hud([["mode", "Mode", String(choice.mode ?? "typical"), true]]),
    legend: legend([]),
  });
}

export function scene_sd_rate(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Rate limit",
    camera: frameAround([[0,-1.2],[7.5,1.4]], 140),
    entities: [
      ent("cli", "laptop", 0, 0, { label: "client", hot: true }),
      ent("gw", "loadBalancer", 3.5, 0, { label: "gateway", hot: true }),
      ent("ok", "serverRack", 7, -1, { label: "allow", open: 1, hot: choice.mode !== "stress" }),
      ent("deny", "pipelineStage", 7, 1.2, { label: "429", hot: choice.mode === "stress" }),
    ],
    links: [link("a", "cli", "gw"), link("b", "gw", "ok", choice.mode !== "stress" ? "solid" : "muted"), link("c", "gw", "deny", choice.mode === "stress" ? "solid" : "muted")],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["load", "Load", String(choice.mode ?? "typical"), true]]),
    legend: legend([]),
  });
}

export function scene_sd_chat(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Chat delivery",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("a", "phone", 0, 0, { label: "Alice", hot: true }),
      ent("bus", "serverRack", 3.5, 0, { label: "chat svc", open: 2, hot: true }),
      ent("b", "phone", 7, 0, { label: "Bob", hot: s >= 2 }),
    ],
    links: [link("a", "a", "bus", "dashed"), link("b", "bus", "b", "dashed", s >= 1)],
    tokens: [token("t", s < 1 ? "a" : "b", p, "packet", true)],
    hud: hud([["status", "Delivery", s >= 2 ? "delivered" : "in flight", true]]),
    legend: legend([]),
  });
}

export function scene_sd_search(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Search index",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("doc", "pageCard", 0, 0, { label: "docs", hot: true }),
      ent("idx", "arrayCells", 3.5, 0, { label: "inverted idx", variant: "t1|t2|t3", open: 1, hot: true }),
      ent("q", "pipelineStage", 7, 0, { label: "query", hot: s >= 1 }),
    ],
    links: [link("a", "doc", "idx"), link("b", "idx", "q", "dashed", s >= 1)],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["mode", "Mode", String(choice.mode ?? "typical"), true]]),
    legend: legend([]),
  });
}

export function scene_sd_upload(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Upload and edge",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("u", "laptop", 0, 0, { label: "upload", hot: true }),
      ent("origin", "serverRack", 3.5, 0, { label: "origin", open: 1 }),
      ent("edge", "cloudNode", 7, 0, { label: "CDN edge", hot: s >= 2 }),
    ],
    links: [link("a", "u", "origin"), link("b", "origin", "edge", "dashed", s >= 1)],
    tokens: [token("t", s < 1 ? "a" : "b", p, "request", true)],
    hud: hud([["path", "Path", String(choice.mode ?? "typical"), true]]),
    legend: legend([]),
  });
}

export function scene_sd_idempotent(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Idempotent request",
    camera: frameAround([[0,0],[8,0]], 150),
    entities: [
      ent("cli", "laptop", 0, 0, { label: "client", hot: true }),
      ent("api", "serverRack", 4, 0, { label: "API", open: 1, hot: true }),
      ent("key", "pipelineStage", 7.5, 0, { label: "idem key", hot: s >= 1 }),
    ],
    links: [link("a", "cli", "api"), link("b", "api", "key", "dashed", s >= 1)],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["retry", "Retry safe", "yes", true]]),
    legend: legend([]),
  });
}

export function scene_sd_ring(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Hash ring",
    camera: frameAround([[0,-2],[7,2]], 140),
    entities: [
      ent("k", "pipelineStage", 3.5, -1.8, { label: "key", hot: true }),
      ent("n0", "serverRack", 0.5, 0.8, { label: "N0", open: 1 }),
      ent("n1", "serverRack", 3.5, 1.6, { label: "N1", open: 1, hot: true }),
      ent("n2", "serverRack", 6.5, 0.8, { label: "N2", open: 1 }),
    ],
    links: [link("a", "k", "n1", "dashed"), link("b", "k", "n0", "muted"), link("c", "k", "n2", "muted")],
    tokens: [token("t", "a", p, "packet", true)],
    hud: hud([["owner", "Owner", "N1", true]]),
    legend: legend([]),
  });
}

export function scene_sd_pressure(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Backpressure",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("fast", "serverRack", 0, 0, { label: "producer", open: 2, hot: true }),
      ent("buf", "arrayCells", 3.5, 0, { label: "buffer", variant: "···", open: choice.mode === "stress" ? 3 : 1, hot: true }),
      ent("slow", "serverRack", 7, 0, { label: "consumer", open: 1, dim: choice.mode === "stress" }),
    ],
    links: [link("a", "fast", "buf"), link("b", "buf", "slow", choice.mode === "stress" ? "muted" : "solid")],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["load", "Pressure", String(choice.mode ?? "typical"), true]]),
    legend: legend([]),
  });
}

export function scene_sd_reads(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Read your writes",
    camera: frameAround([[0,-1.5],[7.5,1.8]], 140),
    entities: [
      ent("w", "laptop", 0, -1, { label: "writer", hot: true }),
      ent("pri", "dbCylinder", 3.5, -1, { label: "primary" }),
      ent("rep", "dbCylinder", 3.5, 1.4, { label: "replica", hot: choice.mode === "stress" }),
      ent("r", "laptop", 7, 0.2, { label: "reader", hot: true }),
    ],
    links: [link("a", "w", "pri"), link("b", "pri", "rep", "dashed"), link("c", "r", choice.mode === "stress" ? "rep" : "pri", "solid")],
    tokens: [token("t", "a", p, "packet", true)],
    hud: hud([["read", "Read from", choice.mode === "stress" ? "replica?" : "primary", true]]),
    legend: legend([]),
  });
}



export const SD_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {
  "sd-short": scene_sd_short,
  "sd-feed": scene_sd_feed,
  "sd-rate": scene_sd_rate,
  "sd-chat": scene_sd_chat,
  "sd-search": scene_sd_search,
  "sd-upload": scene_sd_upload,
  "sd-idempotent": scene_sd_idempotent,
  "sd-ring": scene_sd_ring,
  "sd-pressure": scene_sd_pressure,
  "sd-reads": scene_sd_reads,
};
