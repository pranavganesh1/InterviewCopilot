import { describe, expect, it } from "vitest";
import {
  cdnRoute,
  dnsLookup,
  ethernetFrame,
  httpRequest,
  ipv4Subnet,
  natTranslate,
  packetPath,
  tcpHandshake,
  tcpWindow,
} from "./net";

describe("network simulations", () => {
  it("walks a packet path and builds an ethernet frame", () => {
    expect(packetPath(0).current.id).toBe("browser");
    expect(packetPath(1).done).toBe(true);
    expect(ethernetFrame(500).payload).toBe(500);
    expect(ethernetFrame(10).payload).toBe(46);
  });

  it("computes subnets, TCP state, DNS, HTTP, NAT, and CDN", () => {
    expect(ipv4Subnet("192.168.1.42", 24)).toMatchObject({ network: "192.168.1.0", hosts: 254 });
    expect(tcpHandshake(4).established).toBe(true);
    expect(tcpWindow(8, 8).blocked).toBe(true);
    expect(dnsLookup("example.com").answer).toBe("203.0.113.10");
    expect(httpRequest("GET").status).toBe(200);
    expect(natTranslate("192.168.1.20", "203.0.113.5", 40001).outside).toBe("203.0.113.5:40001");
    expect(cdnRoute(true).latencyMs).toBe(18);
  });
});
