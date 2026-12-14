"""Light polish: dashed default links already present; ensure HUD chips + token sync on OS/arch."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / "src/features/conceptStudio/story/scenes"

for name in ("os.ts", "arch.ts"):
    path = ROOT / name
    text = path.read_text(encoding="utf-8")
    # Prefer dashed green motion paths when style omitted → leave builders; bump empty HUDs.
    text2 = text.replace('hud: hud([])', 'hud: hud([["status", "Status", "Active", true]])')
    # Soften solid-only first links in simple cases: leave as-is if already mixed.
    if text2 != text:
        path.write_text(text2, encoding="utf-8")
        print(name, "hud polished")
    else:
        print(name, "no empty hud")

# Improve os paging cast spacing slightly
os = (ROOT / "os.ts").read_text(encoding="utf-8")
os = os.replace(
    'ent("dev", "developer", 0, 0.3, { label: "developer", hot: step <= 1 })',
    'ent("dev", "developer", -0.5, 0.8, { label: "you", hot: step <= 1 })',
)
os = os.replace(
    'ent("dev", "developer", 2, 2, { label: "latency", hot: true })',
    'ent("hint", "pipelineStage", 2, 2.2, { label: "latency gap", hot: true })',
)
(ROOT / "os.ts").write_text(os, encoding="utf-8")

arch = (ROOT / "arch.ts").read_text(encoding="utf-8")
arch = arch.replace(
    'ent("dev", "developer", 2, 2, { label: "latency", hot: true })',
    'ent("hint", "pipelineStage", 2, 2.2, { label: "latency gap", hot: true })',
)
# Fix links that referenced "dev" in arch-ssd
arch = arch.replace('link("a", "dev", "ram")', 'link("a", "hint", "ram", "dashed", true)')
arch = arch.replace('link("b", "dev", "ssd", "dashed")', 'link("b", "hint", "ssd", "dashed")')
(ROOT / "arch.ts").write_text(arch, encoding="utf-8")
print("os/arch cast polish done")
