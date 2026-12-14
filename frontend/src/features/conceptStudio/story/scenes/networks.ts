import { packetPath, dnsLookup, tcpHandshake, httpRequest, cdnRoute, natTranslate, tcpWindow } from "../../simulations/net";
import { camera, ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";

export type SceneCtx = { step: number; progress: number; choice: Record<string, string> };
type Ctx = SceneCtx;

export function netPacketScene({ step, progress, choice }: Ctx): SceneGraph {
  const path = packetPath(choice.pace === "fast" ? Math.min(1, progress + 0.35) : progress);
  // Map story steps 0..5 onto home → router → data centre with traveling GET.
  const phase = Math.min(5, step);
  const onFirst = phase <= 1;
  const onSecond = phase >= 2 && phase <= 3;
  const linkId = onFirst ? "home-router" : "router-dc";
  const t = onFirst ? Math.min(1, progress) : onSecond ? Math.min(1, progress) : phase >= 5 ? 1 : progress;
  return scene({
    title: "One packet's path",
    camera: frameAround([[0, 0], [3.5, 0.2], [7.5, 0.4]], 160),
    entities: [
      ent("home", "house", 0, 0, { label: "Your home", hot: phase <= 1 }),
      ent("router", "router", 3.5, 0.2, { label: "Router", hot: phase >= 1 && phase <= 4 }),
      ent("dc1", "serverRack", 7, -0.6, { label: "Data centre", hot: phase >= 4, open: phase >= 4 ? 2 : 0, scale: 0.95 }),
      ent("dc2", "serverRack", 8.2, 0.3, { label: "", open: 1, scale: 0.85, dim: phase < 4 }),
      ent("dc3", "serverRack", 7.4, 1.2, { label: "", open: 0, scale: 0.75, dim: phase < 4 }),
    ],
    links: [
      link("home-router", "home", "router", "dashed", phase >= 1 && phase <= 3),
      link("router-dc", "router", "dc1", "dashed", phase >= 3),
    ],
    tokens: phase >= 1 && phase <= 5 ? [token("pkt", linkId, t, "request", true)] : [],
    hud: hud([
      ["status", "Request status", phase === 0 ? "Ready" : phase >= 5 ? "Complete" : "In transit", phase > 0 && phase < 5],
      ["hop", "Current hop", path.current.label, true],
      ["dst", "Destination", "Server"],
      ["idx", "Path index", String(path.index)],
    ]),
    legend: legend([["req", "request", "Request packet"]]),
  });
}

export function netEthernetScene({ progress, choice }: Ctx): SceneGraph {
  const bytes = Number(choice.bytes ?? "500");
  return scene({
    title: "Ethernet frame",
    camera: camera(-220, -200, 640, 420),
    entities: [
      ent("laptop", "laptop", 0, 0, { label: "laptop", hot: true, open: 1 }),
      ent("switch", "switch", 3, 0.5, { label: "switch", hot: progress > 0.3 }),
      ent("router", "router", 6, 0.2, { label: "router", hot: progress > 0.7 }),
    ],
    links: [link("a", "laptop", "switch", "solid", true), link("b", "switch", "router", "solid", progress > 0.5)],
    tokens: [token("f", "a", Math.min(1, progress * 1.2), "packet", true)],
    hud: hud([["payload", "Payload", `${bytes} B`], ["total", "Frame", `${bytes + 26} B`]]),
    legend: legend([["pkt", "packet", "Ethernet frame"]]),
  });
}

export function netIpScene({ choice }: Ctx): SceneGraph {
  const ip = choice.ip ?? "192.168.1.42";
  const prefix = choice.prefix ?? "24";
  return scene({
    title: "IP and subnet",
    camera: frameAround([[0, 0], [3, 0], [6, 1]], 130),
    entities: [
      ent("host", "laptop", 0, 0, { label: ip, hot: true }),
      ent("lan", "switch", 3, 0.3, { label: `LAN /${prefix}`, hot: true }),
      ent("gw", "router", 6, 0.8, { label: "gateway" }),
    ],
    links: [link("a", "host", "lan"), link("b", "lan", "gw", "dashed")],
    tokens: [token("t", "a", 0.45, "packet")],
    hud: hud([["prefix", "Prefix", `/${prefix}`, true], ["addr", "Address", ip]]),
  });
}

export function netRoutingScene({ progress }: Ctx): SceneGraph {
  return scene({
    title: "Routing",
    camera: frameAround([[0, 0], [3, -1], [3, 1], [6, 0]], 130),
    entities: [
      ent("src", "laptop", 0, 0, { label: "source" }),
      ent("r1", "router", 3, -1, { label: "R1", hot: progress < 0.5 }),
      ent("r2", "router", 3, 1, { label: "R2", dim: progress < 0.5 }),
      ent("dst", "serverRack", 6, 0, { label: "dest", hot: progress > 0.7 }),
    ],
    links: [
      link("a", "src", "r1", "solid", progress < 0.5),
      link("b", "r1", "dst", progress > 0.4 ? "solid" : "dashed", progress > 0.4),
      link("c", "src", "r2", "muted"),
    ],
    tokens: [token("p", progress < 0.5 ? "a" : "b", progress < 0.5 ? progress * 2 : (progress - 0.5) * 2, "packet", true)],
    hud: hud([["route", "Chosen", "R1 → dest", true]]),
  });
}

export function netHandshakeScene({ progress }: Ctx): SceneGraph {
  const hs = tcpHandshake(Math.min(4, Math.floor(progress * 5)));
  return scene({
    title: "TCP handshake",
    camera: frameAround([[0, 0], [5, 0]], 140),
    entities: [
      ent("client", "browser", 0, 0, { label: "client", hot: true }),
      ent("server", "serverRack", 5, 0, { label: "server", hot: hs.established }),
    ],
    links: [link("wire", "client", "server", "solid", true)],
    tokens: [
      token("syn", "wire", Math.min(1, progress * 1.5), "packet", progress < 0.4),
      token("ack", "wire", Math.max(0, 1 - progress), "packet", progress > 0.5),
    ],
    hud: hud([["state", "TCP", hs.established ? "ESTABLISHED" : "HANDSHAKE", hs.established]]),
    legend: legend([["pkt", "packet", "TCP segment"]]),
  });
}

export function netWindowScene({ progress, choice }: Ctx): SceneGraph {
  const win = tcpWindow(Number(choice.cwnd ?? "8"), Math.floor(progress * 6));
  return scene({
    title: "TCP window",
    camera: camera(-200, -180, 700, 400),
    entities: [
      ent("c", "laptop", 0, 0, { label: "sender", hot: true }),
      ent("s", "serverRack", 6, 0.5, { label: "receiver" }),
      ent("buf", "arrayCells", 3, -1.2, {
        label: "window",
        variant: "1|2|3|4|5|6",
        open: win.inFlight,
        hot: true,
      }),
    ],
    links: [link("a", "c", "s", "solid", true)],
    tokens: [token("p", "a", progress, "packet", true)],
    hud: hud([
      ["cwnd", "cwnd", String(win.cwnd)],
      ["flight", "In flight", String(win.inFlight), win.blocked],
    ]),
  });
}

export function netDnsScene({ step, progress }: Ctx): SceneGraph {
  const dns = dnsLookup("example.com");
  return scene({
    title: "DNS lookup",
    camera: frameAround([[0, 0], [2, 0], [4, -1], [6, 1], [8, 0]], 130),
    entities: [
      ent("person", "developer", 0, 0.4, { label: "Alice" }),
      ent("phone", "phone", 0.8, 0, { label: "browser" }),
      ent("home", "house", 2, 0.6, { label: "home" }),
      ent("router", "router", 3.5, 0.2, { label: "router", hot: step >= 1 }),
      ent("resolver", "resolver", 5.5, -1, { label: "DNS resolver", hot: step === 1 || step === 2, variant: step >= 2 ? dns.answer : "A ?" }),
      ent("auth", "serverRack", 7.5, 1, { label: "authoritative", hot: step >= 2 }),
      ent("site", "serverRack", 9, 0, { label: "website", hot: step >= 3, open: 1 }),
    ],
    links: [
      link("a", "phone", "router", "solid", step === 0),
      link("b", "router", "resolver", "dashed", step === 1),
      link("c", "resolver", "auth", "dashed", step === 2),
      link("d", "router", "site", step >= 3 ? "solid" : "muted", step >= 3),
    ],
    tokens: [
      token("q", step < 2 ? "b" : "c", progress, "query", true),
      ...(step >= 3 ? [token("get", "d", progress, "request", true)] : []),
    ],
    hud: hud([
      ["q", "Query", dns.question, true],
      ["a", "Answer", step >= 2 ? dns.answer : "…"],
    ]),
    legend: legend([
      ["q", "query", "DNS question"],
      ["r", "request", "HTTP after resolve"],
    ]),
  });
}

export function netHttpScene({ progress, choice }: Ctx): SceneGraph {
  const http = httpRequest(choice.method ?? "GET");
  return scene({
    title: "HTTP request",
    camera: frameAround([[0, 0], [4, 0], [7, 0]], 130),
    entities: [
      ent("b", "browser", 0, 0, { label: "browser", variant: `${http.method} ${http.path}`, hot: true }),
      ent("lb", "loadBalancer", 4, 0, { label: "edge", hot: progress > 0.3 }),
      ent("app", "serverRack", 7, 0, { label: "app", hot: progress > 0.6, open: 2 }),
    ],
    links: [link("a", "b", "lb", "solid", true), link("b", "lb", "app", progress > 0.4 ? "solid" : "dashed")],
    tokens: [token("r", progress < 0.5 ? "a" : "b", progress < 0.5 ? progress * 2 : (progress - 0.5) * 2, "request", true)],
    hud: hud([["status", "HTTP", String(http.status), true]]),
  });
}

export function netNatScene({ progress }: Ctx): SceneGraph {
  const nat = natTranslate("10.0.0.5", "203.0.113.8", 49152);
  return scene({
    title: "NAT",
    camera: frameAround([[0, 0], [3, 0], [6, 0]], 130),
    entities: [
      ent("lan", "laptop", 0, 0, { label: "private IP", hot: true }),
      ent("nat", "router", 3, 0, { label: "NAT", hot: true }),
      ent("wan", "cloudNode", 6, 0, { label: "public net" }),
    ],
    links: [link("a", "lan", "nat", "solid", true), link("b", "nat", "wan", "solid", progress > 0.3)],
    tokens: [token("t", progress < 0.5 ? "a" : "b", progress, "packet", true)],
    hud: hud([
      ["priv", "Private", nat.inside],
      ["pub", "Public", nat.outside, true],
    ]),
  });
}

export function netCdnScene({ progress }: Ctx): SceneGraph {
  const hit = progress > 0.45;
  const cdn = cdnRoute(hit);
  return scene({
    title: "CDN",
    camera: frameAround([[0, 0], [3, -1], [3, 1], [6, 0]], 130),
    entities: [
      ent("user", "phone", 0, 0, { label: "shopper", hot: true }),
      ent("pop", "serverRack", 3, -1, { label: "CDN PoP", hot: hit, open: 1 }),
      ent("origin", "serverRack", 3, 1, { label: "origin", dim: hit }),
      ent("map", "cloudNode", 6, 0, { label: "DNS map" }),
    ],
    links: [
      link("a", "user", "pop", "solid", true),
      link("b", "pop", "origin", hit ? "muted" : "dashed"),
      link("c", "user", "map", "muted"),
    ],
    tokens: [token("t", "a", progress, "request", true)],
    hud: hud([
      ["route", "Served by", cdn.bytesFrom, true],
      ["lat", "Latency", `${cdn.latencyMs} ms`],
    ]),
  });
}

export const NETWORK_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {
  "net-packet": netPacketScene,
  "net-ethernet": netEthernetScene,
  "net-ip": netIpScene,
  "net-routing": netRoutingScene,
  "net-handshake": netHandshakeScene,
  "net-window": netWindowScene,
  "net-dns": netDnsScene,
  "net-http": netHttpScene,
  "net-nat": netNatScene,
  "net-cdn": netCdnScene,
};
