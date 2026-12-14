"""Network teaching simulations. Not an agent."""

from __future__ import annotations


DEFAULT_PATH = [
    {"id": "browser", "label": "Browser", "kind": "host"},
    {"id": "nic", "label": "NIC", "kind": "host"},
    {"id": "switch", "label": "Ethernet switch", "kind": "switch"},
    {"id": "router", "label": "Home router", "kind": "router"},
    {"id": "isp", "label": "ISP edge", "kind": "router"},
    {"id": "dns", "label": "DNS", "kind": "dns"},
    {"id": "origin", "label": "Origin server", "kind": "server"},
]


def packet_path(progress: float, hops: list[dict] | None = None) -> dict:
    path = hops or DEFAULT_PATH
    index = min(len(path) - 1, int(max(0.0, progress) * len(path)))
    return {"hops": path, "index": index, "current": path[index], "done": index >= len(path) - 1}


def ethernet_frame(payload_bytes: int) -> dict:
    payload = max(46, min(1500, int(round(payload_bytes))))
    return {
        "dest": "aa:bb:cc:dd:ee:ff",
        "src": "11:22:33:44:55:66",
        "ethertype": "0x0800",
        "payload": payload,
        "fcs": "CRC32",
        "total": 18 + payload,
    }


def ipv4_subnet(address: str, prefix: int) -> dict:
    parts = address.split(".")
    if len(parts) != 4:
        return {"network": "0.0.0.0", "mask": "0.0.0.0", "hosts": 0, "ok": False}
    try:
        nums = [int(part) for part in parts]
    except ValueError:
        return {"network": "0.0.0.0", "mask": "0.0.0.0", "hosts": 0, "ok": False}
    if any(n < 0 or n > 255 for n in nums):
        return {"network": "0.0.0.0", "mask": "0.0.0.0", "hosts": 0, "ok": False}
    bits = max(0, min(32, int(prefix)))
    mask = 0 if bits == 0 else ((0xFFFFFFFF << (32 - bits)) & 0xFFFFFFFF)
    ip = (nums[0] << 24) + (nums[1] << 16) + (nums[2] << 8) + nums[3]
    network = ip & mask
    host_bits = 32 - bits
    hosts = (2**host_bits - 2) if host_bits >= 2 else 0

    def octet(value: int) -> str:
        return ".".join(str((value >> shift) & 255) for shift in (24, 16, 8, 0))

    return {"network": octet(network), "mask": octet(mask), "hosts": hosts, "ok": True}


def tcp_handshake(step: int) -> dict:
    phases = ["idle", "SYN", "SYN-ACK", "ACK", "established"]
    index = max(0, min(len(phases) - 1, int(step)))
    return {"phase": phases[index], "index": index, "established": index >= 4}


def tcp_window(cwnd: int, flight: int) -> dict:
    window = max(1, min(64, int(round(cwnd))))
    in_flight = max(0, min(window, int(round(flight))))
    return {
        "cwnd": window,
        "inFlight": in_flight,
        "canSend": max(0, window - in_flight),
        "blocked": in_flight >= window,
    }


def dns_lookup(name: str) -> dict:
    clean = (name or "example.com").strip().lower() or "example.com"
    return {
        "question": clean,
        "answer": "198.51.100.20" if clean == "cdn.example.com" else "203.0.113.10",
        "ttl": 300,
        "cacheHit": clean == "example.com",
    }


def http_request(method: str) -> dict:
    verb = "POST" if method == "POST" else "GET"
    return {
        "method": verb,
        "path": "/" if verb == "GET" else "/api/order",
        "status": 200 if verb == "GET" else 201,
        "bytes": 4821 if verb == "GET" else 128,
    }


def nat_translate(private_ip: str, public_ip: str, port: int) -> dict:
    src_port = max(1024, min(65535, int(round(port))))
    return {
        "inside": f"{private_ip}:{src_port}",
        "outside": f"{public_ip}:{src_port}",
        "tableEntry": f"{private_ip}:{src_port} → {public_ip}:{src_port}",
    }


def cdn_route(hit: bool) -> dict:
    return {
        "edge": "edge-cache HIT" if hit else "edge MISS → origin",
        "latencyMs": 18 if hit else 140,
        "bytesFrom": "CDN PoP" if hit else "origin",
    }
