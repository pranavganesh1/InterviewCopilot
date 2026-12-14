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
} from "../../simulations/net";
import { choice, lesson, view } from "./helpers";
import type { StudioSpec } from "../../engine/studio";

export const networkLessons: StudioSpec[] = [
  lesson(
    "net-packet",
    "Follow one browser request from a home network to a data centre.",
    "network",
    [
      ["open", "Opening", "A user opens a website", "Someone at home types a URL and presses Enter.", "The browser turns that click into network work: names, routes, and packets. Nothing useful reaches the server until a request leaves the house.", "Watch Your home — the journey starts on the local device.", "GET /shop"],
      ["dns", "Names", "DNS resolves when needed", "If the IP is not cached, the resolver answers with an address.", "DNS maps a hostname to an IP so routers know where to send the next packets. Many loads skip a full walk because of cache.", "Home stays quiet while a name lookup may run first.", "name → IP"],
      ["connect", "Transport", "A connection is established", "TCP completes its handshake toward the server.", "Reliable delivery needs agreement on sequence space before HTTP bytes ride the connection.", "The path to the router lights as the session comes up.", "SYN → ACK"],
      ["send", "Request", "Sending the request", "The browser sends an HTTP GET; the home router forwards it.", "The yellow packet is the request in transit. The router chooses the next hop toward the data centre that hosts the site.", "Follow GET along the dashed path past the router.", "Current hop: Router"],
      ["serve", "Response", "The server processes and responds", "An application in the data centre reads the request and writes a response.", "Processing is not magic: code runs on racks that share the same public IP story the DNS answered earlier.", "Data centre racks become active as the packet arrives.", "200 OK"],
      ["render", "Browser", "The browser renders the response", "HTML, CSS, and assets return; the page paints.", "What you see is reassembled from response packets. The path may differ on the way back, but the conversation is still packets.", "The loop closes: home ↔ router ↔ data centre.", "bytes → pixels"],
    ],
    [choice("pace", "Packet travel", [["slow", "Slow"], ["fast", "Fast"]], "slow")],
    {
      prompt: "What leaves your computer when you open a website?",
      options: ["Only HTML already in RAM", "Packets carrying a request", "The entire hard disk image"],
      answer: 1,
      explain: "The browser sends packets. HTML arrives later in responses.",
    },
    (choiceMap, step, progress) => {
      const path = packetPath(choiceMap.pace === "fast" ? Math.min(1, progress + 0.35) : progress);
      const hops = ["Home", "Router", "Router", "Router", "Server", "Home"];
      return view(
        `Current hop: ${hops[Math.min(hops.length - 1, step)]}. Destination: Server.`,
        [
          ["Current hop", hops[Math.min(hops.length - 1, step)]],
          ["Destination", "Server"],
          ["Path index", String(path.index)],
        ],
        {
          title: "One packet's path",
          focus: path.current.id,
          hop: path.index,
          packet: "GET /",
          caption: "Request in transit.",
          detail: path.current.label,
        },
        [
          "A page load is a packet conversation from home through a router to a data centre.",
          "DNS and TCP prepare the path; HTTP rides packets.",
          "Changing travel speed only changes how fast the same hops animate.",
        ],
      );
    },
    [
      "Home → router → data centre hops",
      "Yellow GET token in transit",
      "HTTP rides packets after DNS/TCP prepare the path",
    ],
  ),
  lesson(
    "net-ethernet",
    "See how a frame carries an IP packet across one local link.",
    "network",
    [
      ["need", "Real world", "Two devices share a cable", "Your laptop talks to the home router on Ethernet or Wi‑Fi.", "On one link, frames identify who is next using hardware addresses, not website names.", "Laptop and router on one LAN."],
      ["build", "Frame", "Build the Ethernet frame", "Destination MAC, source MAC, type, payload, FCS.", "The payload here is the IP packet. Ethernet does not parse the URL.", "Frame fields lighting in order."],
      ["size", "Frame", "Watch the size", "Payload length changes the total frame size.", "Teaching sizes stay within common limits so the picture stays honest.", "Payload and total byte counts."],
      ["check", "Practice", "What Ethernet answers", "Ethernet delivers to the next MAC on the link.", "It is local delivery paper for the IP letter inside.", "Highlighted MAC fields."],
    ],
    [choice("bytes", "Payload bytes", [["64", "64"], ["500", "500"], ["1200", "1200"]], "500")],
    {
      prompt: "Ethernet primarily uses which address to deliver on one link?",
      options: ["Domain name", "MAC address", "TCP port only"],
      answer: 1,
      explain: "On one LAN segment, frames are delivered with MAC addresses.",
    },
    (choiceMap) => {
      const frame = ethernetFrame(Number(choiceMap.bytes ?? "500"));
      return view(
        `Frame total ${frame.total} bytes with payload ${frame.payload}.`,
        [["Dest", frame.dest], ["Type", frame.ethertype], ["Total", String(frame.total)]],
        {
          title: "Ethernet frame on the LAN",
          focus: "switch",
          hop: 1,
          packet: `ETH ${frame.payload}B`,
          caption: "MAC addresses move the frame one hop on the link.",
          detail: `FCS ${frame.fcs}`,
        },
        ["Ethernet is link-local delivery.", "IP rides inside the payload.", "FCS protects the frame bits."],
      );
    },
  ),
  lesson(
    "net-ip",
    "Split an address into network and host parts with a prefix length.",
    "network",
    [
      ["need", "Real world", "Why subnets exist", "Home and office networks group machines that share a path.", "A prefix length draws the line between the shared network number and the host number.", "Router separating LAN and WAN."],
      ["mask", "Address", "Apply the mask", "Bitwise AND with the mask yields the network.", "Hosts on the same network share that network number.", "Network and mask readouts."],
      ["hosts", "Address", "Count usable hosts", "Host bits decide how many addresses fit.", "Teaching math uses the classic usable-host formula for the chosen prefix.", "Host count changing with prefix."],
      ["check", "Practice", "Read a subnet", "Prefix length is part of the address story.", "Without it, an IP number alone does not name a network edge.", "Highlighted network field."],
    ],
    [
      choice("ip", "Address", [["192.168.1.42", "192.168.1.42"], ["10.0.5.9", "10.0.5.9"]], "192.168.1.42"),
      choice("prefix", "Prefix length", [["24", "/24"], ["16", "/16"], ["8", "/8"]], "24"),
    ],
    {
      prompt: "What does the network mask separate?",
      options: ["HTTP from DNS", "Network bits from host bits", "TCP from UDP only"],
      answer: 1,
      explain: "The mask marks which bits identify the network versus the host.",
    },
    (choiceMap) => {
      const result = ipv4Subnet(choiceMap.ip ?? "192.168.1.42", Number(choiceMap.prefix ?? "24"));
      return view(
        result.ok ? `Network ${result.network} · ${result.hosts} usable hosts` : "Enter a valid IPv4 address.",
        [["Network", result.network], ["Mask", result.mask], ["Hosts", String(result.hosts)]],
        {
          title: "IP and subnet",
          focus: "router",
          hop: 2,
          packet: `${choiceMap.ip}/${choiceMap.prefix}`,
          caption: "Same network number means same local network.",
          detail: result.mask,
        },
        ["Prefix length defines the network.", "Hosts share the network number.", "Routers move between networks."],
      );
    },
  ),
  lesson(
    "net-routing",
    "Choose the next hop with a routing table, not a single global map.",
    "network",
    [
      ["need", "Real world", "Many paths exist", "The internet is a graph of networks.", "Each router only needs a good next hop, not the entire globe in one table.", "Router with multiple interfaces."],
      ["table", "Routing", "Consult the table", "Longest prefix match picks the route.", "Default routes catch what is left.", "Routing table rows."],
      ["forward", "Routing", "Forward the packet", "TTL decreases; the packet moves.", "If no route exists, the packet is dropped and an error may return.", "Packet moving to the chosen hop."],
      ["check", "Practice", "Local knowledge", "Routing is distributed judgment.", "No single box stores every path on Earth.", "Highlighted next hop."],
    ],
    [choice("dest", "Destination", [["local", "Local LAN"], ["remote", "Remote site"]], "remote")],
    {
      prompt: "A router forwards using mainly:",
      options: ["The full HTML document", "Its routing table next hop", "Only the Ethernet FCS"],
      answer: 1,
      explain: "Routers match destinations to next hops with a routing table.",
    },
    (choiceMap, step) => {
      const remote = choiceMap.dest !== "local";
      const hop = remote ? (step >= 2 ? "isp" : "router") : "switch";
      return view(
        remote ? "Longest match sends the packet toward the ISP edge." : "Local destination stays on the LAN switch path.",
        [["Match", remote ? "default /0" : "LAN /24"], ["Next", hop]],
        {
          title: "Routing decision",
          focus: hop,
          hop: remote ? 3 : 1,
          packet: "IP pkt",
          caption: "Each router answers: which interface next?",
          detail: hop,
        },
        ["Routing is hop by hop.", "Tables are local.", "Default routes cover the rest."],
      );
    },
  ),
  lesson(
    "net-handshake",
    "Watch TCP open a reliable conversation with SYN, SYN-ACK, and ACK.",
    "network",
    [
      ["need", "Real world", "Before the page body", "HTTP often rides on TCP.", "TCP first agrees that both sides are ready to number and acknowledge bytes.", "Browser waiting on connect."],
      ["syn", "Handshake", "Client sends SYN", "The client proposes starting sequence state.", "Nothing application-level has transferred yet.", "SYN on the wire."],
      ["synack", "Handshake", "Server replies SYN-ACK", "The server acknowledges and proposes its own sequence.", "Both directions are being negotiated.", "SYN-ACK highlighted."],
      ["ack", "Handshake", "Client sends ACK", "The handshake completes and the connection is established.", "Now the GET can ride safely on the stream.", "Established state."],
      ["check", "Practice", "Three steps", "Remember the three messages.", "They set up reliability before the document.", "Phase readout."],
    ],
    [choice("step", "Show phase", [["1", "After SYN"], ["2", "After SYN-ACK"], ["3", "After ACK"]], "3")],
    {
      prompt: "TCP handshake completes after which final message?",
      options: ["Only SYN", "FIN", "ACK completing the three-way exchange"],
      answer: 2,
      explain: "SYN, SYN-ACK, then ACK establish the connection.",
    },
    (choiceMap) => {
      const phase = tcpHandshake(Number(choiceMap.step ?? "3"));
      return view(
        `Phase: ${phase.phase}`,
        [["Phase", phase.phase], ["Ready", phase.established ? "yes" : "no"]],
        {
          title: "TCP handshake",
          focus: phase.established ? "server" : "browser",
          hop: phase.established ? 4 : 0,
          packet: phase.phase,
          caption: "Reliability is negotiated before HTTP bytes.",
          detail: phase.phase,
        },
        ["Three-way handshake opens TCP.", "Sequence state is agreed.", "HTTP waits until established."],
      );
    },
  ),
  lesson(
    "net-window",
    "Limit how many unacknowledged bytes may be in flight.",
    "network",
    [
      ["need", "Real world", "Fast sender, slower path", "A server can generate bytes faster than the network can absorb.", "The congestion window limits outstanding data so the path does not collapse.", "Sender and flight of segments."],
      ["cwnd", "Window", "Set the window", "cwnd is the teaching dial for how much may be in flight.", "Flight is what has been sent without ACK yet.", "Window and flight counters."],
      ["block", "Window", "Hit the limit", "When flight fills the window, sending pauses.", "ACKs free space and the sender continues.", "Blocked state."],
      ["check", "Practice", "Why windows exist", "Windows protect the network and the receiver.", "They are not optional decoration.", "canSend readout."],
    ],
    [
      choice("cwnd", "cwnd segments", [["4", "4"], ["8", "8"], ["16", "16"]], "8"),
      choice("flight", "In flight", [["2", "2"], ["8", "8"], ["16", "16"]], "8"),
    ],
    {
      prompt: "If in-flight data fills cwnd, the sender should:",
      options: ["Send more anyway", "Wait for ACKs to free window", "Delete the routing table"],
      answer: 1,
      explain: "The window caps outstanding data until ACKs advance it.",
    },
    (choiceMap) => {
      const state = tcpWindow(Number(choiceMap.cwnd ?? "8"), Number(choiceMap.flight ?? "8"));
      return view(
        state.blocked ? "Window full — wait for ACKs." : `May send ${state.canSend} more segments.`,
        [["cwnd", String(state.cwnd)], ["Flight", String(state.inFlight)], ["Can send", String(state.canSend)]],
        {
          title: "TCP window",
          focus: "router",
          hop: 2,
          packet: `win ${state.cwnd}`,
          caption: "In-flight bytes are limited on purpose.",
          detail: state.blocked ? "blocked" : "sending",
        },
        ["cwnd limits outstanding data.", "ACKs free window space.", "Blocking prevents collapse."],
      );
    },
  ),
  lesson(
    "net-dns",
    "Resolve a human name before any HTTP byte moves.",
    "network",
    [
      ["need", "Real world", "Names vs numbers", "People type names. Packets need IP addresses.", "DNS is the directory lookup that happens first for many page loads.", "Address bar with a hostname."],
      ["ask", "DNS", "Ask the resolver", "The question is the name; the answer is an address.", "Caches may answer without walking the whole hierarchy.", "DNS hop highlighted."],
      ["answer", "DNS", "Use the address", "With an IP in hand, TCP and HTTP can proceed.", "TTL says how long the answer may be reused.", "Answer and TTL."],
      ["check", "Practice", "DNS role", "DNS does not download the page body.", "It only maps names.", "Answer readout."],
    ],
    [choice("name", "Lookup", [["example.com", "example.com"], ["cdn.example.com", "cdn.example.com"]], "example.com")],
    {
      prompt: "DNS primarily returns:",
      options: ["The full HTML page", "An IP address for a name", "A TCP congestion window"],
      answer: 1,
      explain: "DNS answers name-to-address questions.",
    },
    (choiceMap) => {
      const result = dnsLookup(choiceMap.name ?? "example.com");
      return view(
        `${result.question} → ${result.answer}`,
        [["Answer", result.answer], ["TTL", String(result.ttl)], ["Cache", result.cacheHit ? "hit" : "miss"]],
        {
          title: "DNS lookup",
          focus: "dns",
          hop: 3,
          packet: "DNS?",
          caption: "Resolve first, then connect.",
          detail: result.answer,
        },
        ["DNS maps names to addresses.", "Caches shorten the walk.", "HTTP starts after resolution."],
      );
    },
  ),
  lesson(
    "net-http",
    "Send a GET or POST once the transport is ready.",
    "network",
    [
      ["need", "Real world", "The page request", "After DNS and TCP, HTTP names the resource.", "GET fetches. POST submits. Status codes report the outcome.", "Browser network panel."],
      ["send", "HTTP", "Send the request", "Method and path travel to the server.", "Headers carry extra facts such as content type.", "Request line."],
      ["status", "HTTP", "Read the status", "200 means OK for this teaching GET. 201 marks a created POST.", "Bytes returned differ by verb in this lab.", "Status and bytes."],
      ["check", "Practice", "HTTP sits above TCP", "HTTP is the application conversation.", "TCP already handled the reliable pipe.", "Status readout."],
    ],
    [choice("method", "Method", [["GET", "GET"], ["POST", "POST"]], "GET")],
    {
      prompt: "Which statement is accurate?",
      options: ["HTTP replaces IP", "HTTP rides on an established transport like TCP", "HTTP is only a MAC address"],
      answer: 1,
      explain: "HTTP is an application protocol above the transport.",
    },
    (choiceMap) => {
      const result = httpRequest(choiceMap.method ?? "GET");
      return view(
        `${result.method} ${result.path} → ${result.status}`,
        [["Method", result.method], ["Status", String(result.status)], ["Bytes", String(result.bytes)]],
        {
          title: "HTTP request",
          focus: "server",
          hop: 4,
          packet: `${result.method} ${result.path}`,
          caption: "Application meaning rides on the transport.",
          detail: String(result.status),
        },
        ["HTTP names resources.", "Status codes report outcomes.", "TCP already opened the pipe."],
      );
    },
  ),
  lesson(
    "net-nat",
    "Share one public address among private hosts with a translation table.",
    "network",
    [
      ["need", "Real world", "Home networks reuse private space", "Many devices share one public IPv4 address.", "NAT rewrites addresses at the edge and remembers how to reverse them.", "Home router."],
      ["map", "NAT", "Write a table entry", "Inside address and port map to outside address and port.", "Return traffic uses the table to find the private host.", "NAT table row."],
      ["return", "NAT", "Translate the reply", "Without the table, replies cannot find the laptop.", "NAT is stateful for this teaching story.", "Reply path."],
      ["check", "Practice", "Why NAT exists", "IPv4 scarcity and private networks drive NAT.", "It is translation, not encryption.", "Table entry readout."],
    ],
    [choice("port", "Source port", [["40001", "40001"], ["51234", "51234"]], "40001")],
    {
      prompt: "NAT mainly:",
      options: ["Encrypts HTTP bodies", "Rewrites addresses/ports at the edge", "Replaces DNS"],
      answer: 1,
      explain: "NAT translates private addresses to a shared public address using a table.",
    },
    (choiceMap) => {
      const result = natTranslate("192.168.1.20", "203.0.113.5", Number(choiceMap.port ?? "40001"));
      return view(
        result.tableEntry,
        [["Inside", result.inside], ["Outside", result.outside]],
        {
          title: "NAT at the home router",
          focus: "router",
          hop: 2,
          packet: "NAT",
          caption: "Private hosts share a public address.",
          detail: result.outside,
        },
        ["NAT rewrites at the edge.", "A table restores return traffic.", "It is not a substitute for TLS."],
      );
    },
  ),
  lesson(
    "net-cdn",
    "Serve popular bytes from an edge cache near the user.",
    "network",
    [
      ["need", "Real world", "Users are far from origin", "A global audience should not always pull from one warehouse.", "A CDN places copies at PoPs nearer to people.", "Edge versus origin."],
      ["hit", "CDN", "Edge hit", "If the object is cached, latency drops.", "Origin stays quiet.", "CDN hop."],
      ["miss", "CDN", "Edge miss", "A miss fetches origin, then often fills the cache.", "The next visitor may hit.", "Origin fetch."],
      ["check", "Practice", "CDN purpose", "CDNs move popular content closer.", "They do not remove the need for a correct origin.", "Latency readout."],
    ],
    [choice("mode", "Cache", [["hit", "Hit"], ["miss", "Miss"]], "hit")],
    {
      prompt: "A CDN edge HIT means:",
      options: ["The object was served from the nearby cache", "DNS failed", "TCP window was zero forever"],
      answer: 0,
      explain: "A hit is served from the edge cache without waiting on origin.",
    },
    (choiceMap) => {
      const result = cdnRoute(choiceMap.mode !== "miss");
      return view(
        `${result.edge} · ${result.latencyMs} ms`,
        [["Edge", result.edge], ["Latency", `${result.latencyMs} ms`], ["Bytes from", result.bytesFrom]],
        {
          title: "CDN edge decision",
          focus: "cdn",
          hop: 5,
          packet: choiceMap.mode === "miss" ? "MISS" : "HIT",
          caption: "Popular bytes should not always cross the world.",
          detail: result.bytesFrom,
        },
        ["CDN PoPs cache near users.", "Hits cut latency.", "Misses fall back to origin."],
      );
    },
  ),
];
