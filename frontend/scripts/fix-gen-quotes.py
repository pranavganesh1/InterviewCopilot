from pathlib import Path
p = Path(__file__).with_name("gen-story-scenes-2.py")
text = p.read_text(encoding="utf-8")
fixed = text.replace("true)')]),", "true)']),")
# ensure remaining broken true)], patterns are fixed (without over-fixing)
while "true)]," in fixed:
    fixed = fixed.replace("true)],", "true)'],")
p.write_text(fixed, encoding="utf-8")
print("ok", "bad leftover", fixed.count("true)')]),"), "true)],", fixed.count("true)],"))
