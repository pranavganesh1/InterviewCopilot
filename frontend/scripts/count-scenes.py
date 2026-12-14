from pathlib import Path
import re

root = Path(__file__).resolve().parents[1] / "src/features/conceptStudio/story/scenes"
n = 0
for p in sorted(root.glob("*.ts")):
    if p.name == "index.ts":
        continue
    text = p.read_text(encoding="utf-8")
    m = re.search(r"export const (\w+_SCENES)", text)
    if not m:
        print(p.name, "NO MAP NAME")
        continue
    # Count quoted keys that look like lesson ids before the closing of that const
    start = text.find(f"export const {m.group(1)}")
    chunk = text[start:]
    keys = re.findall(r'\n  "([a-z0-9-]+)":\s+\w+', chunk)
    # stop at next export if any after map — keys pattern is specific enough
    n += len(keys)
    print(f"{p.name}: {len(keys)}")
print("TOTAL", n)
