// @ts-nocheck — generated scene pack (reference visual polish)
import { ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";
import type { SceneCtx } from "./networks";

type Ctx = SceneCtx;

export function scene_sec_verifier(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Stored verifier",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("pwd", "pipelineStage", 0, 0, { label: "password", hot: true }),
      ent("hash", "pipelineStage", 3.5, 0, { label: "hash+salt", hot: s >= 1 }),
      ent("store", "dbCylinder", 7, 0, { label: "verifier", hot: s >= 2 }),
    ],
    links: [link("a", "pwd", "hash"), link("b", "hash", "store", "dashed", s >= 1)],
    tokens: [token("t", s < 1 ? "a" : "b", p, "bit", true)],
    hud: hud([["store", "Stored", "hash only", true]]),
    legend: legend([]),
  });
}

export function scene_sec_session(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Session cookie",
    camera: frameAround([[0,0],[8,0]], 150),
    entities: [
      ent("cli", "browser", 0, 0, { label: "browser", hot: true }),
      ent("api", "serverRack", 4, 0, { label: "API", open: 1 }),
      ent("sid", "pipelineStage", 7.5, 0, { label: "session id", hot: s >= 1 }),
    ],
    links: [link("a", "cli", "api"), link("b", "api", "sid", "dashed", s >= 1)],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["cookie", "Cookie", "HttpOnly", true]]),
    legend: legend([]),
  });
}

export function scene_sec_query(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Query and data",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("input", "pipelineStage", 0, 0, { label: "user input", hot: true }),
      ent("bind", "pipelineStage", 3.5, 0, { label: "bind params", hot: s >= 1 }),
      ent("db", "dbCylinder", 7, 0, { label: "DB", hot: s >= 2 }),
    ],
    links: [link("a", "input", "bind"), link("b", "bind", "db", "dashed", s >= 1)],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["safe", "Injection", choice.mode === "stress" ? "risk" : "bound", choice.mode === "stress"]]),
    legend: legend([]),
  });
}

export function scene_sec_text(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Page and text",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("raw", "pipelineStage", 0, 0, { label: "raw text", hot: true }),
      ent("esc", "pipelineStage", 3.5, 0, { label: "escape", hot: s >= 1 }),
      ent("dom", "browser", 7, 0, { label: "DOM", hot: s >= 2 }),
    ],
    links: [link("a", "raw", "esc"), link("b", "esc", "dom", "dashed", s >= 1)],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["xss", "XSS", choice.mode === "stress" ? "unsafe" : "escaped", choice.mode === "stress"]]),
    legend: legend([]),
  });
}

export function scene_sec_tls(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "TLS states",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("cli", "laptop", 0, 0, { label: "client", hot: true }),
      ent("hs", "pipelineStage", 3.5, 0, { label: "handshake", hot: s < 2 }),
      ent("srv", "serverRack", 7, 0, { label: "server", open: 1, hot: s >= 2 }),
    ],
    links: [link("a", "cli", "hs", "dashed"), link("b", "hs", "srv", "solid", s >= 1)],
    tokens: [token("t", s < 1 ? "a" : "b", p, "packet", true)],
    hud: hud([["tls", "TLS", s >= 2 ? "encrypted" : "handshake", true]]),
    legend: legend([]),
  });
}

export function scene_sec_cert(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Certificate name",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("host", "browser", 0, 0, { label: "shop.example", hot: true }),
      ent("cert", "pageCard", 3.5, 0, { label: "cert CN", hot: true }),
      ent("ca", "pipelineStage", 7, 0, { label: "trust store", hot: s >= 1 }),
    ],
    links: [link("a", "host", "cert"), link("b", "cert", "ca", "dashed", s >= 1)],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["match", "Name match", "yes", true]]),
    legend: legend([]),
  });
}

export function scene_sec_firewall(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Firewall",
    camera: frameAround([[0,0],[7.5,2.2]], 140),
    entities: [
      ent("inet", "cloudNode", 0, 0, { label: "internet", hot: true }),
      ent("fw", "router", 3.5, 0, { label: "firewall", hot: true }),
      ent("app", "serverRack", 7, 0, { label: "app :443", open: 1, hot: true }),
      ent("deny", "pipelineStage", 3.5, 2, { label: "drop :22", dim: true }),
    ],
    links: [link("a", "inet", "fw"), link("b", "fw", "app", "solid", true), link("c", "fw", "deny", "muted")],
    tokens: [token("t", "b", p, "packet", true)],
    hud: hud([["rule", "Allow", "443", true]]),
    legend: legend([]),
  });
}

export function scene_sec_privilege(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Least privilege",
    camera: frameAround([[0,-1.5],[5.5,1.5]], 150),
    entities: [
      ent("admin", "developer", 0, -1, { label: "admin", dim: true }),
      ent("svc", "developer", 0, 1.2, { label: "service", hot: true }),
      ent("res", "dbCylinder", 5, 0, { label: "resource", hot: true }),
    ],
    links: [link("a", "svc", "res", "solid", true), link("b", "admin", "res", "muted")],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["priv", "Privilege", "minimal", true]]),
    legend: legend([]),
  });
}

export function scene_sec_identity(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Check the identity",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("tok", "pipelineStage", 0, 0, { label: "token", hot: true }),
      ent("authz", "pipelineStage", 3.5, 0, { label: "verify", hot: s >= 1 }),
      ent("api", "serverRack", 7, 0, { label: "API", open: 1, hot: s >= 2 }),
    ],
    links: [link("a", "tok", "authz"), link("b", "authz", "api", "dashed", s >= 1)],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["id", "Identity", "checked", true]]),
    legend: legend([]),
  });
}

export function scene_sec_isolation(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Process isolation",
    camera: frameAround([[0,0],[4.5,2.2]], 150),
    entities: [
      ent("p1", "processRoom", 0, 0, { label: "proc A", hot: true }),
      ent("p2", "processRoom", 4, 0, { label: "proc B", hot: true }),
      ent("ker", "pipelineStage", 2, 2, { label: "kernel boundary", hot: true }),
    ],
    links: [link("a", "p1", "ker", "dashed"), link("b", "p2", "ker", "dashed")],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["iso", "Memory", "isolated", true]]),
    legend: legend([]),
  });
}



export const SEC_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {
  "sec-verifier": scene_sec_verifier,
  "sec-session": scene_sec_session,
  "sec-query": scene_sec_query,
  "sec-text": scene_sec_text,
  "sec-tls": scene_sec_tls,
  "sec-cert": scene_sec_cert,
  "sec-firewall": scene_sec_firewall,
  "sec-privilege": scene_sec_privilege,
  "sec-identity": scene_sec_identity,
  "sec-isolation": scene_sec_isolation,
};
