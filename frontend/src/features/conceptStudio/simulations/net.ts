export type PacketHop = {
  id: string;
  label: string;
  kind: "host" | "switch" | "router" | "dns" | "server" | "cdn";
};

export const DEFAULT_PATH: PacketHop[] = [
  { id: "browser", label: "Browser", kind: "host" },
  { id: "nic", label: "NIC", kind: "host" },
  { id: "switch", label: "Ethernet switch", kind: "switch" },
  { id: "router", label: "Home router", kind: "router" },
  { id: "isp", label: "ISP edge", kind: "router" },
  { id: "dns", label: "DNS", kind: "dns" },
  { id: "origin", label: "Origin server", kind: "server" },
];

export function packetPath(progress: number, hops: PacketHop[] = DEFAULT_PATH) {
  const index = Math.min(hops.length - 1, Math.floor(Math.max(0, progress) * hops.length));
  return {
    hops,
    index,
    current: hops[index],
    done: index >= hops.length - 1,
  };
}

export function ethernetFrame(payloadBytes: number) {
  const payload = Math.max(46, Math.min(1500, Math.round(payloadBytes)));
  const total = 18 + payload; // dest+src+type+payload+fcs simplified teaching size
  return {
    dest: "aa:bb:cc:dd:ee:ff",
    src: "11:22:33:44:55:66",
    ethertype: "0x0800",
    payload,
    fcs: "CRC32",
    total,
  };
}

export function ipv4Subnet(address: string, prefix: number) {
  const parts = address.split(".").map((part) => Number(part));
  if (parts.length !== 4 || parts.some((n) => Number.isNaN(n) || n < 0 || n > 255)) {
    return { network: "0.0.0.0", mask: "0.0.0.0", hosts: 0, ok: false };
  }
  const bits = Math.max(0, Math.min(32, prefix));
  const mask = (bits === 0 ? 0 : (~0 << (32 - bits)) >>> 0) >>> 0;
  const ip =
    ((parts[0] << 24) >>> 0) + ((parts[1] << 16) >>> 0) + ((parts[2] << 8) >>> 0) + (parts[3] >>> 0);
  const network = (ip & mask) >>> 0;
  const hostBits = 32 - bits;
  const hosts = hostBits >= 2 ? 2 ** hostBits - 2 : 0;
  const octet = (value: number) => [
    (value >>> 24) & 255,
    (value >>> 16) & 255,
    (value >>> 8) & 255,
    value & 255,
  ].join(".");
  return { network: octet(network), mask: octet(mask), hosts, ok: true };
}

export function tcpHandshake(step: number) {
  const phases = ["idle", "SYN", "SYN-ACK", "ACK", "established"] as const;
  const index = Math.max(0, Math.min(phases.length - 1, step));
  return { phase: phases[index], index, established: index >= 4 };
}

export function tcpWindow(cwnd: number, flight: number) {
  const window = Math.max(1, Math.min(64, Math.round(cwnd)));
  const inFlight = Math.max(0, Math.min(window, Math.round(flight)));
  return {
    cwnd: window,
    inFlight,
    canSend: Math.max(0, window - inFlight),
    blocked: inFlight >= window,
  };
}

export function dnsLookup(name: string) {
  const clean = name.trim().toLowerCase() || "example.com";
  return {
    question: clean,
    answer: clean === "cdn.example.com" ? "198.51.100.20" : "203.0.113.10",
    ttl: 300,
    cacheHit: clean === "example.com",
  };
}

export function httpRequest(method: string) {
  const verb = method === "POST" ? "POST" : "GET";
  return {
    method: verb,
    path: verb === "GET" ? "/" : "/api/order",
    status: verb === "GET" ? 200 : 201,
    bytes: verb === "GET" ? 4821 : 128,
  };
}

export function natTranslate(privateIp: string, publicIp: string, port: number) {
  const srcPort = Math.max(1024, Math.min(65535, Math.round(port)));
  return {
    inside: `${privateIp}:${srcPort}`,
    outside: `${publicIp}:${srcPort}`,
    tableEntry: `${privateIp}:${srcPort} → ${publicIp}:${srcPort}`,
  };
}

export function cdnRoute(hit: boolean) {
  return {
    edge: hit ? "edge-cache HIT" : "edge MISS → origin",
    latencyMs: hit ? 18 : 140,
    bytesFrom: hit ? "CDN PoP" : "origin",
  };
}
