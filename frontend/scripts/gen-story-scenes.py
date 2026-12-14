# Generates Concept Studio story scene modules (unique compositions per lesson).
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "src/features/conceptStudio/story/scenes"
HEADER = '''import { camera, ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";
import type { SceneCtx } from "./networks";

type Ctx = SceneCtx;

'''


def S(title, entities, links=None, tokens=None, hud_items=None, legend_items=None, cam=None):
    links = links or []
    tokens = tokens or []
    hud_items = hud_items or []
    legend_items = legend_items or []
    cam = cam or "frameAround([[0,0],[6,0]], 130)"
    return f'''scene({{
    title: "{title}",
    camera: {cam},
    entities: [
      {chr(10).join("      " + e + "," for e in entities)}
    ],
    links: [{", ".join(links)}],
    tokens: [{", ".join(tokens)}],
    hud: hud([{ ", ".join(hud_items) }]),
    legend: legend([{ ", ".join(legend_items) }]),
  }})'''


def fn(name, title, body_expr):
    return f'''export function {name}({{ step, progress, choice }}: Ctx): SceneGraph {{
  void choice;
  return {body_expr};
}}

'''


OS = []
OS.append(fn("osPagingScene", "Paging", S(
    "Paging",
    [
        'ent("dev", "developer", 0, 0.3, { label: "developer", hot: step <= 1 })',
        'ent("desk", "desk", 1.5, 0.8, { scale: 0.9 })',
        'ent("laptop", "laptop", 1.8, 0.2, { label: "C program", open: 1, hot: step === 0 })',
        'ent("tower", "tower", 4, 0, { label: "PC", open: step === 0 ? 0 : step === 1 ? progress : 1, hot: step >= 1, variant: step >= 2 ? "cpu" : undefined })',
        'ent("pages", "arrayCells", 6.5, -1, { label: "virtual pages", variant: "P0|P1|P2|P3", open: step >= 3 ? 1 : -1, hot: step >= 3 })',
        'ent("frames", "arrayCells", 6.5, 1.2, { label: "physical frames", variant: "F2|F5|F1|x", open: step >= 4 ? 0 : -1, hot: step >= 4 })',
    ],
    [
        'link("a", "laptop", "tower", step >= 1 ? "solid" : "dashed", step === 1)',
        'link("b", "tower", "pages", step >= 2 ? "solid" : "dashed", step === 2)',
        'link("c", "pages", "frames", step >= 3 ? "solid" : "dashed", step >= 3)',
    ],
    ['...(step >= 2 ? [token("va", "b", progress, "bit", true)] : [])'],
    ['["va", "Virtual", "0x0725", step >= 2]', '["mmu", "MMU", step >= 3 ? "translate" : "idle", step >= 3]'],
    ['["bit", "bit", "address bits"]'],
    'frameAround([[0, 0], [2, 0], [4, 0], [6, -1], [6, 1]], 140)',
)))

OS.append(fn("osPageFaultScene", "Page fault", S(
    "Page fault",
    [
        'ent("cpu", "tower", 0, 0, { label: "CPU", open: 1, hot: true, variant: "cpu" })',
        'ent("ram", "ramStick", 3, 0, { label: "RAM", hot: step < 2 })',
        'ent("disk", "ssd", 6, 0, { label: "disk", hot: step >= 2 })',
        'ent("page", "pageCard", 4.5, 1.5, { label: "missing page", hot: step >= 1 })',
    ],
    [
        'link("a", "cpu", "ram", "solid", step < 2)',
        'link("b", "ram", "disk", step >= 2 ? "solid" : "dashed", step >= 2)',
    ],
    ['token("t", step < 2 ? "a" : "b", progress, "bit", true)'],
    ['["fault", "Fault", step >= 1 ? "yes" : "no", step >= 1]'],
)))

OS.append(fn("osTlbScene", "TLB", S(
    "TLB",
    [
        'ent("cpu", "motherboard", 0, 0, { label: "CPU+TLB", hot: true, scale: 0.65 })',
        'ent("tlb", "arrayCells", 3.2, -0.4, { label: "TLB", variant: "hit|miss|hit", open: progress > 0.5 ? 0 : 1, hot: true })',
        'ent("pt", "pageCard", 6, 0.2, { label: "page table", dim: progress > 0.5 })',
    ],
    [
        'link("a", "cpu", "tlb", "solid", true)',
        'link("b", "tlb", "pt", progress < 0.5 ? "dashed" : "muted")',
    ],
    ['token("t", "a", progress, "bit", true)'],
    ['["tlb", "Lookup", progress > 0.5 ? "HIT" : "walk", progress > 0.5]'],
)))

for lid, title, labels in [
    ("osProcessesScene", "Processes", ["browser", "editor", "terminal"]),
    ("osThreadsScene", "Threads", ["main", "worker", "io"]),
]:
    OS.append(fn(lid, title, S(
        title,
        [
            'ent("kern", "processRoom", 3, 2, { label: "kernel", hot: step === 0 })',
            f'ent("p1", "processRoom", 0, 0, {{ label: "{labels[0]}", hot: step === 1 }})',
            f'ent("p2", "processRoom", 3, 0, {{ label: "{labels[1]}", hot: step === 2 }})',
            f'ent("p3", "processRoom", 6, 0, {{ label: "{labels[2]}", hot: step >= 3 }})',
        ],
        [
            'link("a", "kern", "p1", "dashed")',
            'link("b", "kern", "p2", "dashed")',
            'link("c", "kern", "p3", "dashed")',
        ],
        ['token("t", (["a","b","c"] as const)[Math.min(2, step)], progress, "request")'],
        [f'["n", "{title}", "3"]'],
        None,
        'frameAround([[0, 0], [3, 0], [6, 0], [3, 2]], 120)',
    )))

OS.append(fn("osSchedulingScene", "CPU scheduling", S(
    "CPU scheduling",
    [
        'ent("q0", "processRoom", 0, 0, { label: "ready A", hot: progress < 0.34 })',
        'ent("q1", "processRoom", 2.2, 0, { label: "ready B", hot: progress >= 0.34 && progress < 0.67 })',
        'ent("q2", "processRoom", 4.4, 0, { label: "ready C", hot: progress >= 0.67 })',
        'ent("cpu", "tower", 6.8, 0, { label: "CPU", open: 1, hot: true })',
    ],
    [
        'link("a", "q0", "cpu", progress < 0.34 ? "solid" : "muted", progress < 0.34)',
        'link("b", "q1", "cpu", progress >= 0.34 && progress < 0.67 ? "solid" : "muted")',
        'link("c", "q2", "cpu", progress >= 0.67 ? "solid" : "muted")',
    ],
    ['token("t", progress < 0.34 ? "a" : progress < 0.67 ? "b" : "c", progress, "bit", true)'],
    ['["run", "Running", progress < 0.34 ? "A" : progress < 0.67 ? "B" : "C", true]'],
)))

OS.append(fn("osDeadlockScene", "Deadlock", S(
    "Deadlock",
    [
        'ent("p1", "processRoom", 0, 0, { label: "P1", hot: true })',
        'ent("p2", "processRoom", 4, 0, { label: "P2", hot: true })',
        'ent("r1", "ssd", 0, 2, { label: "lock A", hot: true })',
        'ent("r2", "ssd", 4, 2, { label: "lock B", hot: true })',
    ],
    [
        'link("a", "p1", "r1", "solid", true)',
        'link("b", "p1", "r2", "dashed", true)',
        'link("c", "p2", "r2", "solid", true)',
        'link("d", "p2", "r1", "dashed", true)',
    ],
    ['token("t1", "b", progress, "key", true)', 'token("t2", "d", 1 - progress, "key", true)'],
    ['["state", "State", "deadlock", true]'],
    ['["key", "key", "waiting for lock"]'],
)))

OS.append(fn("osMutexScene", "Mutex", S(
    "Mutex",
    [
        'ent("p1", "developer", 0, 0, { label: "thread A", hot: progress < 0.5 })',
        'ent("p2", "developer", 4, 0, { label: "thread B", dim: progress < 0.5 })',
        'ent("lock", "pipelineStage", 2, 1.5, { label: "mutex", hot: true })',
    ],
    [
        'link("a", "p1", "lock", progress < 0.5 ? "solid" : "muted", progress < 0.5)',
        'link("b", "p2", "lock", progress >= 0.5 ? "solid" : "dashed", progress >= 0.5)',
    ],
    ['token("t", progress < 0.5 ? "a" : "b", progress, "key", true)'],
    ['["owner", "Owner", progress < 0.5 ? "A" : "B", true]'],
)))

OS.append(fn("osFileBlocksScene", "File blocks", S(
    "File blocks",
    [
        'ent("app", "monitor", 0, 0, { label: "file API", variant: "open|read|write", hot: true })',
        'ent("inode", "pageCard", 3, -0.5, { label: "inode", hot: step >= 1 })',
        'ent("b0", "pageCard", 5.5, -1, { label: "blk0", hot: progress > 0.2 })',
        'ent("b1", "pageCard", 5.5, 0.5, { label: "blk1", hot: progress > 0.5 })',
        'ent("b2", "pageCard", 5.5, 2, { label: "blk2", hot: progress > 0.8 })',
    ],
    [
        'link("a", "app", "inode", "solid", true)',
        'link("b", "inode", "b0", "dashed")',
        'link("c", "inode", "b1", "dashed")',
        'link("d", "inode", "b2", "dashed")',
    ],
    ['token("t", "a", progress, "packet")'],
    ['["file", "File", "notes.txt"]'],
)))

OS.append(fn("osSyscallScene", "System call", S(
    "System call",
    [
        'ent("user", "laptop", 0, 0, { label: "user mode", hot: step < 2, open: 1 })',
        'ent("gate", "pipelineStage", 3, 0, { label: "syscall gate", hot: step === 1 })',
        'ent("kern", "tower", 6, 0, { label: "kernel", open: 1, hot: step >= 2 })',
    ],
    [
        'link("a", "user", "gate", "solid", step <= 1)',
        'link("b", "gate", "kern", step >= 1 ? "solid" : "dashed", step >= 2)',
    ],
    ['token("t", step < 2 ? "a" : "b", progress, "request", true)'],
    ['["mode", "Mode", step >= 2 ? "kernel" : "user", step >= 2]'],
)))

OS_MAP = '''
export const OS_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {
  "os-paging": osPagingScene,
  "os-page-fault": osPageFaultScene,
  "os-tlb": osTlbScene,
  "os-processes": osProcessesScene,
  "os-scheduling": osSchedulingScene,
  "os-threads": osThreadsScene,
  "os-deadlock": osDeadlockScene,
  "os-mutex": osMutexScene,
  "os-file-blocks": osFileBlocksScene,
  "os-syscall": osSyscallScene,
};
'''

(ROOT / "os.ts").write_text(HEADER + "".join(OS) + OS_MAP, encoding="utf-8")
print("os.ts")


def domain_file(filename, prefix, lessons, builder):
    parts = []
    mapping = []
    for lid, title in lessons:
        fname = prefix + "".join(p.capitalize() for p in lid.split("-")[1:]) + "Scene"
        # simplify: use lid-based function names
        safe = lid.replace("-", "_")
        fname = f"scene_{safe}"
        parts.append(fn(fname, title, builder(lid, title)))
        mapping.append(f'  "{lid}": {fname},')
    body = "".join(parts) + f"\nexport const {prefix.upper()}_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {{\n" + "\n".join(mapping) + "\n};\n"
    # fix export const name
    export_name = {
        "arch": "ARCH_SCENES",
        "dsa": "DSA_SCENES",
        "db": "DB_SCENES",
        "sec": "SEC_SCENES",
        "ml": "ML_SCENES",
        "cloud": "CLOUD_SCENES",
        "sd": "SD_SCENES",
        "se": "SE_SCENES",
    }[prefix]
    body = body.replace(f"{prefix.upper()}_SCENES", export_name)
    (ROOT / filename).write_text(HEADER + body, encoding="utf-8")
    print(filename)


def arch_builder(lid, title):
    layouts = {
        "arch-cycle": S(title, [
            'ent("board", "motherboard", 2, 0, { label: "CPU", hot: true, scale: 0.75 })',
            'ent("mon", "monitor", 5.5, 0, { label: "pipeline view", variant: "fetch|decode|execute", hot: step >= 1 })',
        ], ['link("a", "board", "mon", "solid", true)'], ['token("t", "a", progress, "bit", true)'],
           ['["phase", "Phase", step === 0 ? "fetch" : step === 1 ? "decode" : "execute", true]']),
        "arch-alu": S(title, [
            'ent("regs", "arrayCells", 0, 0, { label: "registers", variant: "R1|R2|R3|R4", open: Math.floor(progress * 3), hot: true })',
            'ent("alu", "pipelineStage", 3.5, 0, { label: "ALU", hot: true })',
            'ent("out", "arrayCells", 6.5, 0, { label: "result", variant: "42", open: 0, hot: progress > 0.7 })',
        ], ['link("a", "regs", "alu")', 'link("b", "alu", "out")'], ['token("t", progress < 0.5 ? "a" : "b", progress, "bit", true)']),
        "arch-cache": S(title, [
            'ent("cpu", "tower", 0, 0, { label: "core", open: 1, hot: true })',
            'ent("l1", "pageCard", 2.5, -0.8, { label: "L1", hot: progress < 0.4 })',
            'ent("l2", "pageCard", 4.2, 0, { label: "L2", hot: progress >= 0.4 && progress < 0.7 })',
            'ent("ram", "ramStick", 6.5, 0.5, { label: "RAM", hot: progress >= 0.7 })',
        ], ['link("a", "cpu", "l1")', 'link("b", "l1", "l2")', 'link("c", "l2", "ram")'],
           ['token("t", progress < 0.4 ? "a" : progress < 0.7 ? "b" : "c", progress, "bit", true)'],
           ['["hit", "Cache", progress < 0.7 ? "probe" : "MISS", progress >= 0.7]']),
        "arch-pipeline": S(title, [
            'ent("f", "pipelineStage", 0, 0, { label: "Fetch", hot: step === 0 })',
            'ent("d", "pipelineStage", 2.2, 0, { label: "Decode", hot: step === 1 })',
            'ent("e", "pipelineStage", 4.4, 0, { label: "Execute", hot: step === 2 })',
            'ent("m", "pipelineStage", 6.6, 0, { label: "Memory", hot: step === 3 })',
            'ent("w", "pipelineStage", 8.8, 0, { label: "Writeback", hot: step >= 4 })',
        ], ['link("a", "f", "d")', 'link("b", "d", "e")', 'link("c", "e", "m")', 'link("d", "m", "w")'],
           ['token("t", (["a","b","c","d"] as const)[Math.min(3, step)], progress, "bit", true)'],
           None, None, 'frameAround([[0,0],[9,0]], 120)'),
        "arch-branch": S(title, [
            'ent("cpu", "motherboard", 0, 0, { label: "predictor", hot: true, scale: 0.65 })',
            'ent("taken", "pipelineStage", 4, -1, { label: "taken", hot: progress > 0.5 })',
            'ent("not", "pipelineStage", 4, 1, { label: "not taken", dim: progress > 0.5 })',
        ], ['link("a", "cpu", "taken", progress > 0.5 ? "solid" : "dashed")', 'link("b", "cpu", "not", progress <= 0.5 ? "solid" : "muted")'],
           ['token("t", progress > 0.5 ? "a" : "b", progress, "bit", true)']),
        "arch-cores": S(title, [
            'ent("c0", "tower", 0, 0, { label: "core 0", open: 1, hot: true })',
            'ent("c1", "tower", 3, 0, { label: "core 1", open: 1, hot: progress > 0.4 })',
            'ent("bus", "ramStick", 1.5, 2, { label: "shared bus", hot: true })',
        ], ['link("a", "c0", "bus")', 'link("b", "c1", "bus")'], ['token("t", "a", progress, "bit")', 'token("u", "b", 1-progress, "bit")']),
        "arch-interrupt": S(title, [
            'ent("cpu", "tower", 0, 0, { label: "CPU", open: 1 })',
            'ent("dev", "ssd", 4, 0, { label: "device", hot: true })',
            'ent("isr", "processRoom", 2, 2, { label: "ISR", hot: step >= 1 })',
        ], ['link("a", "dev", "cpu", "dashed", true)', 'link("b", "cpu", "isr", step >= 1 ? "solid" : "muted")'],
           ['token("t", step < 1 ? "a" : "b", progress, "request", true)']),
        "arch-dma": S(title, [
            'ent("cpu", "tower", 0, 0, { label: "CPU", open: 0.3, dim: progress > 0.3 })',
            'ent("dma", "pipelineStage", 3, 0, { label: "DMA", hot: true })',
            'ent("disk", "ssd", 6, -0.5, { label: "disk" })',
            'ent("ram", "ramStick", 6, 1, { label: "RAM", hot: progress > 0.4 })',
        ], ['link("a", "disk", "dma")', 'link("b", "dma", "ram", "solid", true)'],
           ['token("t", "b", progress, "packet", true)']),
        "arch-hierarchy": S(title, [
            'ent("reg", "arrayCells", 0, -1.5, { label: "regs", variant: "R", open: 0, hot: step === 0 })',
            'ent("l1", "pageCard", 2, -0.5, { label: "L1", hot: step === 1 })',
            'ent("l2", "pageCard", 4, 0.3, { label: "L2", hot: step === 2 })',
            'ent("ram", "ramStick", 6, 1, { label: "RAM", hot: step === 3 })',
            'ent("disk", "ssd", 8, 1.8, { label: "SSD", hot: step >= 4 })',
        ], ['link("a", "reg", "l1")', 'link("b", "l1", "l2")', 'link("c", "l2", "ram")', 'link("d", "ram", "disk")'],
           ['token("t", (["a","b","c","d"] as const)[Math.min(3, step)], progress, "bit", true)'],
           None, None, 'frameAround([[0,-1.5],[8,1.8]], 120)'),
        "arch-ssd": S(title, [
            'ent("ram", "ramStick", 0, 0, { label: "RAM ns", hot: true })',
            'ent("ssd", "ssd", 4, 0, { label: "SSD us", hot: progress > 0.4 })',
            'ent("dev", "developer", 2, 2, { label: "latency", hot: true })',
        ], ['link("a", "dev", "ram")', 'link("b", "dev", "ssd", "dashed")'], ['token("t", progress > 0.5 ? "b" : "a", progress, "bit", true)']),
    }
    return layouts.get(lid, S(title, ['ent("board", "motherboard", 2, 0, { label: title, hot: true, scale: 0.7 })']))


domain_file("arch.ts", "arch", [
    ("arch-cycle", "Fetch decode execute"),
    ("arch-alu", "Registers and ALU"),
    ("arch-cache", "Cache hit and miss"),
    ("arch-pipeline", "CPU pipeline"),
    ("arch-branch", "Branch prediction"),
    ("arch-cores", "Two cores"),
    ("arch-interrupt", "Interrupt"),
    ("arch-dma", "DMA"),
    ("arch-hierarchy", "Memory hierarchy"),
    ("arch-ssd", "SSD versus RAM"),
], arch_builder)


def dsa_builder(lid, title):
    layouts = {
        "dsa-array": S(title, [
            'ent("dev", "developer", -1.5, 0.5, { label: "you" })',
            'ent("arr", "arrayCells", 3, 0, { label: "array", variant: "A|B|C|D|E|F", open: Math.floor(progress * 5), hot: true })',
            'ent("mon", "monitor", 6.5, 0, { label: "index i", variant: "arr[i]" })',
        ], ['link("a", "dev", "arr")'], ['token("t", "a", progress, "bit")']),
        "dsa-list": S(title, [
            'ent("n0", "treeNode", 0, 0, { label: "A", hot: step === 0 })',
            'ent("n1", "treeNode", 2.5, 0, { label: "B", hot: step === 1 })',
            'ent("n2", "treeNode", 5, 0, { label: "C", hot: step === 2 })',
            'ent("n3", "treeNode", 7.5, 0, { label: "D", hot: step >= 3 })',
        ], ['link("a", "n0", "n1")', 'link("b", "n1", "n2")', 'link("c", "n2", "n3")'],
           ['token("t", (["a","b","c"] as const)[Math.min(2, step)], progress, "packet", true)'],
           None, None, 'frameAround([[0,0],[8,0]], 110)'),
        "dsa-stack": S(title, [
            'ent("s3", "pageCard", 2, -2, { label: "frame3", hot: progress > 0.75 })',
            'ent("s2", "pageCard", 2, -0.5, { label: "frame2", hot: progress > 0.5 })',
            'ent("s1", "pageCard", 2, 1, { label: "frame1", hot: progress > 0.25 })',
            'ent("s0", "pageCard", 2, 2.5, { label: "main", hot: true })',
            'ent("cpu", "monitor", 5.5, 0, { label: "call", variant: "push|pop" })',
        ], ['link("a", "cpu", "s3", "dashed")'], ['token("t", "a", progress, "bit", true)'],
           None, None, 'frameAround([[2,-2],[5.5,2.5]], 120)'),
        "dsa-queue": S(title, [
            'ent("a", "processRoom", 0, 0, { label: "front", hot: true })',
            'ent("b", "processRoom", 2.5, 0, { label: "2" })',
            'ent("c", "processRoom", 5, 0, { label: "3" })',
            'ent("d", "processRoom", 7.5, 0, { label: "back", hot: progress > 0.5 })',
        ], ['link("ab", "a", "b")', 'link("bc", "b", "c")', 'link("cd", "c", "d")'],
           ['token("t", "cd", progress, "request", true)'], None, None, 'frameAround([[0,0],[8,0]], 110)'),
        "dsa-hash": S(title, [
            'ent("key", "pipelineStage", 0, 0, { label: "key", hot: true })',
            'ent("hash", "pipelineStage", 3, 0, { label: "hash()", hot: true })',
            'ent("b0", "arrayCells", 6, -1.2, { label: "buckets", variant: "0|1|2|3|4", open: Math.floor(progress * 4), hot: true })',
        ], ['link("a", "key", "hash")', 'link("b", "hash", "b0")'], ['token("t", progress < 0.5 ? "a" : "b", progress, "bit", true)']),
        "dsa-search": S(title, [
            'ent("arr", "arrayCells", 3, 0, { label: "sorted", variant: "2|5|8|11|19|23", open: Math.floor(progress * 5), hot: true })',
            'ent("lo", "pipelineStage", 0, 1.5, { label: "lo" })',
            'ent("hi", "pipelineStage", 6, 1.5, { label: "hi" })',
        ], ['link("a", "lo", "arr", "dashed")', 'link("b", "hi", "arr", "dashed")'], ['token("t", "a", progress, "query", true)']),
        "dsa-bst": S(title, [
            'ent("r", "treeNode", 3, -1.5, { label: "8", hot: true })',
            'ent("l", "treeNode", 1, 0.5, { label: "3", hot: step >= 1 })',
            'ent("ri", "treeNode", 5, 0.5, { label: "10", hot: step >= 1 })',
            'ent("ll", "treeNode", 0, 2.2, { label: "1", hot: step >= 2 })',
            'ent("lr", "treeNode", 2, 2.2, { label: "6", hot: step >= 2 })',
        ], ['link("a", "r", "l")', 'link("b", "r", "ri")', 'link("c", "l", "ll")', 'link("d", "l", "lr")'],
           ['token("t", "a", progress, "query", true)'], None, None, 'frameAround([[0,-1.5],[5,2.2]], 120)'),
        "dsa-bfs": S(title, [
            'ent("s", "treeNode", 0, 0, { label: "S", hot: true })',
            'ent("a", "treeNode", 2.5, -1, { label: "A", hot: progress > 0.25 })',
            'ent("b", "treeNode", 2.5, 1, { label: "B", hot: progress > 0.25 })',
            'ent("c", "treeNode", 5, 0, { label: "C", hot: progress > 0.6 })',
            'ent("q", "arrayCells", 2.5, 2.5, { label: "queue", variant: "S|A|B", open: Math.floor(progress * 2), hot: true })',
        ], ['link("sa", "s", "a")', 'link("sb", "s", "b")', 'link("ac", "a", "c")', 'link("bc", "b", "c")'],
           ['token("t", "sa", progress, "packet", true)']),
        "dsa-merge": S(title, [
            'ent("left", "arrayCells", 0, 0, { label: "left", variant: "1|4|7", open: 1, hot: true })',
            'ent("right", "arrayCells", 5, 0, { label: "right", variant: "2|5|9", open: 1, hot: true })',
            'ent("out", "arrayCells", 2.5, 2, { label: "merged", variant: "1|2|4|5|7|9", open: Math.floor(progress * 5), hot: progress > 0.3 })',
        ], ['link("a", "left", "out")', 'link("b", "right", "out")'], ['token("t", "a", progress, "bit")', 'token("u", "b", progress, "bit")']),
        "dsa-heap": S(title, [
            'ent("r", "treeNode", 3, -1.2, { label: "9", hot: true })',
            'ent("l", "treeNode", 1.5, 0.8, { label: "6" })',
            'ent("ri", "treeNode", 4.5, 0.8, { label: "7" })',
            'ent("arr", "arrayCells", 3, 2.5, { label: "heap array", variant: "9|6|7", open: 0, hot: true })',
        ], ['link("a", "r", "l")', 'link("b", "r", "ri")'], ['token("t", "a", progress, "bit")']),
    }
    return layouts.get(lid, S(title, ['ent("arr", "arrayCells", 3, 0, { label: title, variant: "A|B|C", hot: true })']))


domain_file("dsa.ts", "dsa", [
    ("dsa-array", "Array"),
    ("dsa-list", "Linked list"),
    ("dsa-stack", "Call stack"),
    ("dsa-queue", "Queue"),
    ("dsa-hash", "Hash table"),
    ("dsa-search", "Binary search"),
    ("dsa-bst", "Binary search tree"),
    ("dsa-bfs", "Breadth-first search"),
    ("dsa-merge", "Merge sort"),
    ("dsa-heap", "Heap"),
], dsa_builder)


def db_builder(lid, title):
    layouts = {
        "db-pages": S(title, [
            'ent("sql", "monitor", 0, 0, { label: "SQL", variant: "SELECT *", hot: true })',
            'ent("engine", "dbCylinder", 3.5, 0, { label: "engine", hot: true })',
            'ent("p0", "pageCard", 6.5, -1, { label: "page 0", hot: progress > 0.3 })',
            'ent("p1", "pageCard", 6.5, 0.8, { label: "page 1", hot: progress > 0.6 })',
        ], ['link("a", "sql", "engine")', 'link("b", "engine", "p0")', 'link("c", "engine", "p1")'],
           ['token("t", "a", progress, "query", true)']),
        "db-btree": S(title, [
            'ent("sql", "monitor", -1, 0, { label: "WHERE id=42", variant: "index scan", hot: true })',
            'ent("root", "treeNode", 2.5, -1.2, { label: "20", hot: true })',
            'ent("n1", "treeNode", 1, 0.6, { label: "10" })',
            'ent("n2", "treeNode", 4, 0.6, { label: "40", hot: progress > 0.4 })',
            'ent("leaf", "pageCard", 5.5, 2, { label: "row 42", hot: progress > 0.7 })',
        ], ['link("a", "sql", "root")', 'link("b", "root", "n1")', 'link("c", "root", "n2")', 'link("d", "n2", "leaf")'],
           ['token("t", progress < 0.4 ? "a" : progress < 0.7 ? "c" : "d", progress, "query", true)']),
        "db-plan": S(title, [
            'ent("sql", "monitor", 0, 0, { label: "query", variant: "EXPLAIN", hot: true })',
            'ent("scan", "pipelineStage", 3, -1, { label: "seq scan", hot: step === 0 })',
            'ent("idx", "pipelineStage", 3, 1, { label: "index", hot: step >= 1 })',
            'ent("out", "dbCylinder", 6, 0, { label: "result" })',
        ], ['link("a", "sql", "scan", step === 0 ? "solid" : "muted")', 'link("b", "sql", "idx", step >= 1 ? "solid" : "dashed")', 'link("c", "idx", "out")'],
           ['token("t", step >= 1 ? "b" : "a", progress, "query", true)']),
        "db-join": S(title, [
            'ent("t1", "dbCylinder", 0, -0.5, { label: "orders", hot: true })',
            'ent("t2", "dbCylinder", 0, 1.5, { label: "users", hot: true })',
            'ent("join", "pipelineStage", 3.5, 0.5, { label: "hash join", hot: true })',
            'ent("out", "arrayCells", 6.5, 0.5, { label: "rows", variant: "r1|r2|r3", open: Math.floor(progress * 2) })',
        ], ['link("a", "t1", "join")', 'link("b", "t2", "join")', 'link("c", "join", "out")'],
           ['token("t", "a", progress, "query")', 'token("u", "b", progress, "query")']),
        "db-wal": S(title, [
            'ent("app", "monitor", 0, 0, { label: "COMMIT", variant: "BEGIN", hot: true })',
            'ent("wal", "pageCard", 3, 0, { label: "WAL", hot: true })',
            'ent("data", "dbCylinder", 6, 0, { label: "data files", hot: progress > 0.6 })',
        ], ['link("a", "app", "wal", "solid", true)', 'link("b", "wal", "data", progress > 0.5 ? "solid" : "dashed")'],
           ['token("t", progress < 0.5 ? "a" : "b", progress, "packet", true)']),
        "db-isolation": S(title, [
            'ent("t1", "developer", 0, 0, { label: "tx A", hot: true })',
            'ent("t2", "developer", 0, 2, { label: "tx B", hot: progress > 0.4 })',
            'ent("db", "dbCylinder", 4, 1, { label: "DB", hot: true })',
        ], ['link("a", "t1", "db")', 'link("b", "t2", "db", "dashed")'], ['token("t", "a", progress, "key", true)']),
        "db-locks": S(title, [
            'ent("t1", "processRoom", 0, 0, { label: "writer", hot: true })',
            'ent("row", "pageCard", 3, 0, { label: "row 7", hot: true })',
            'ent("t2", "processRoom", 6, 0, { label: "waiter", dim: progress < 0.7 })',
        ], ['link("a", "t1", "row", "solid", true)', 'link("b", "t2", "row", "dashed")'],
           ['token("t", "a", 0.5, "key", true)'], ['["lock", "Lock", "exclusive", true]']),
        "db-replica": S(title, [
            'ent("pri", "serverRack", 0, 0, { label: "primary", open: 2, hot: true })',
            'ent("r1", "serverRack", 4, -1, { label: "replica 1", open: 1, hot: progress > 0.3 })',
            'ent("r2", "serverRack", 4, 1, { label: "replica 2", open: 1, hot: progress > 0.6 })',
        ], ['link("a", "pri", "r1")', 'link("b", "pri", "r2")'], ['token("t", "a", progress, "packet", true)']),
        "db-pool": S(title, [
            'ent("app", "office", 0, 0, { label: "app", hot: true, scale: 0.85 })',
            'ent("pool", "arrayCells", 3.5, 0, { label: "pool", variant: "c1|c2|c3|c4", open: Math.floor(progress * 3), hot: true })',
            'ent("db", "dbCylinder", 7, 0, { label: "DB" })',
        ], ['link("a", "app", "pool")', 'link("b", "pool", "db")'], ['token("t", "b", progress, "request", true)']),
        "db-split": S(title, [
            'ent("big", "dbCylinder", 0, 0, { label: "users", hot: step === 0 })',
            'ent("a", "dbCylinder", 4, -1, { label: "users_a", hot: step >= 1 })',
            'ent("b", "dbCylinder", 4, 1, { label: "users_b", hot: step >= 1 })',
        ], ['link("a", "big", "a", step >= 1 ? "solid" : "dashed")', 'link("b", "big", "b", step >= 1 ? "solid" : "dashed")'],
           ['token("t", "a", progress, "packet")']),
    }
    return layouts.get(lid, S(title, ['ent("db", "dbCylinder", 3, 0, { label: title, hot: true })']))


domain_file("database.ts", "db", [
    ("db-pages", "Table pages"),
    ("db-btree", "B-tree index"),
    ("db-plan", "Query plan"),
    ("db-join", "Join"),
    ("db-wal", "Write-ahead log"),
    ("db-isolation", "Isolation"),
    ("db-locks", "Row locks"),
    ("db-replica", "Primary and replica"),
    ("db-pool", "Connection pool"),
    ("db-split", "Splitting a table"),
], db_builder)

print("done partial")
