#!/usr/bin/env python3
"""Put several stills in one picture with a label on each, so the strengths can be judged side by side.

python3 sheet.py out.jpg "지금=a.png" "약=b.png" "보통=c.png" "세게=d.png" [--cols 2] [--width 1200]
"""
import argparse, sys
from pathlib import Path
try: from PIL import Image, ImageDraw, ImageFont
except ModuleNotFoundError: sys.exit("needs Pillow: python3 -m pip install pillow")

p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("items", nargs="+", metavar="label=file"); p.add_argument("--cols", type=int, default=2); p.add_argument("--width", type=int, default=1200, help="width of one picture")
q = p.parse_args(); items = [x.split("=", 1) for x in q.items]
if bad := [x for x in items if len(x) != 2 or not Path(x[1]).exists()]: sys.exit(f"write label=file, and check that the file exists: {bad}")
ims = [Image.open(f).convert("RGB") for _, f in items]; w = q.width; h = round(w * ims[0].height / ims[0].width); gap = 12; rows = -(-len(ims) // q.cols)
font = next((ImageFont.truetype(f, w // 30) for f in ("/System/Library/Fonts/AppleSDGothicNeo.ttc", "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc") if Path(f).exists()), None) or ImageFont.load_default()
out = Image.new("RGB", (q.cols * (w + gap) - gap, rows * (h + gap) - gap), "white"); d = ImageDraw.Draw(out)
for i, ((label, _), im) in enumerate(zip(items, ims)):
    x, y = i % q.cols * (w + gap), i // q.cols * (h + gap); out.paste(im.resize((w, h), Image.LANCZOS), (x, y)); d.text((x + w // 55, y + w // 75), label, font=font, fill="white", stroke_width=max(2, w // 240), stroke_fill="black")
out.save(q.out, quality=92); print(q.out, out.size)
