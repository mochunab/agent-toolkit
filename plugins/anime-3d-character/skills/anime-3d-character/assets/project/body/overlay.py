"""Overlay a fitted body on the chosen sheet: overlay.py OUT.png BODY.json=OBJ ... (front and side)."""
import json, sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import character
SHEET, PX = character.SHEET, character.PX
CHIN, SOLE, CX = PX["chin_y"], PX["sole_y"], PX["front_x"]   # sheet pixels: chin, bare sole inside the shoe, front centre line
CHIN_X_SIDE = PX["side_chin_x"]                # sheet x of the lowest chin point in the side view
K = 2

def load(p):
    v, f = [], []
    for l in open(p):
        if l.startswith("v "): v.append([float(x) for x in l.split()[1:4]])
        elif l.startswith("f "): f.append([int(x.split("/")[0]) - 1 for x in l.split()[1:]])
    return np.array(v), f

def chin_y(v):
    """Chin tip: the centre-line head point furthest forward and down (45 degrees)."""
    top = v[:, 1].max()
    c = v[(abs(v[:, 0]) < 0.004) & (v[:, 1] > top * 0.835)]
    return c[(c[:, 2] - c[:, 1]).argmax()]

def width(v, f, y, xmin=None, xmax=None):
    xs = []
    for q in f:
        for a, b in zip(q, q[1:] + q[:1]):
            A, B = v[a], v[b]
            if (A[1] - y) * (B[1] - y) < 0:
                xs.append((A + (B - A) * (y - A[1]) / (B[1] - A[1])))
    xs = np.array(xs)
    if xmin is not None: xs = xs[(xs[:, 0] > xmin) & (xs[:, 0] < xmax)]
    return xs

def panel(obj, label):
    v, f = load(obj)
    ch = chin_y(v); low = v[:, 1].min(); s = (SOLE - CHIN) / (ch[1] - low)
    base = Image.open(SHEET).convert("RGB")
    out = Image.new("RGB", (560 * K, 740 * K), "white")
    for i, (box, tx) in enumerate((((110, 20, 460, 750), lambda p: CX + p[:, 0] * s), ((560, 20, 770, 750), lambda p: CHIN_X_SIDE + (p[:, 2] - ch[2]) * s))):
        im = base.crop(box).resize(((box[2] - box[0]) * K, (box[3] - box[1]) * K), Image.LANCZOS).convert("RGBA")
        X = (tx(v) - box[0]) * K; Y = (SOLE - (v[:, 1] - low) * s - box[1]) * K
        m = Image.new("L", im.size, 0); d = ImageDraw.Draw(m)
        for q in f: d.polygon([(X[a], Y[a]) for a in q], fill=255)
        a = np.array(m) > 0; e = a & ~(np.roll(a, 2, 0) & np.roll(a, -2, 0) & np.roll(a, 2, 1) & np.roll(a, -2, 1))
        px = np.array(im); px[a, :3] = (px[a, :3] * .62 + np.array([90, 140, 255]) * .38); px[e, :3] = [255, 0, 60]
        out.paste(Image.fromarray(px).convert("RGB"), ((0 if i == 0 else 350 * K), 0))
    ImageDraw.Draw(out).text((8, 4), label, fill="black", font_size=24)
    row = {"heads": round((v[:, 1].max() - low) / (v[:, 1].max() - ch[1]), 2), "top_px": round(SOLE - (v[:, 1].max() - low) * s, 1)}
    for y in (420, 450, 510, 560, 640):
        xs = width(v, f, low + (SOLE - y) / s, 0.005, 0.3)
        xs = xs[xs[:, 0] < 0.35]; row[f"leg{y}"] = [round(CX + xs[:, 0].min() * s), round(CX + xs[:, 0].max() * s)]
    left = v[v[:, 0] > 0]; tip = left[left[:, 0].argmax()]
    row["fingertip"] = [round(CX + tip[0] * s), round(SOLE - (tip[1] - low) * s)]
    ys = np.linspace(low + (SOLE - 420) / s, low + (SOLE - 340) / s, 60)
    for yy in ys:
        xs = width(v, f, yy, -0.02, 0.02)
        if len(xs) and abs(xs[:, 0]).min() < 0.004: row["crotch_px"] = round(SOLE - (yy - low) * s); break
    print(label, json.dumps(row))
    return out

if __name__ == "__main__":
    out, *items = sys.argv[1:]
    ps = [panel(i.split("=", 1)[1], i.split("=", 1)[0]) for i in items]
    r = Image.new("RGB", (sum(p.width for p in ps), ps[0].height))
    x = 0
    for p in ps: r.paste(p, (x, 0)); x += p.width
    r.save(out)
