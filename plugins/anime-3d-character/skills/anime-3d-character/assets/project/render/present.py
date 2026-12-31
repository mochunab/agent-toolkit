"""Presentation pictures: present.py turn|face|hero OUT.png"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
import scene, studio, repaint, character
S, cal, _ = scene.load(strands=False); y = cal[2]; X = character.PX; B = character.BODY; PT = repaint.Painter(S, cal)
def one(v): return studio.render(S, cal, **{"painter": PT, **v})
def run(specs):
    import multiprocessing as mp
    with mp.get_context("fork").Pool(3) as p: return p.map(one, specs, chunksize=1)
kind, out = sys.argv[1:3]
if kind == "turn":       # same layout and scale as the sheet, drawing above, model below
    k = 2; W, H = X["size"][0] * k, X["size"][1] * k; ref = Image.open(character.SHEET).convert("RGB").resize((W, H), Image.LANCZOS); im = np.ones((H, W, 3)); m = X["per_metre"]; s = m * k; mid = X["size"][1] / 2; w = 400 * k
    for a, cx, r in zip((0, 90, 180), (X["front_x"], X["side_axis_x"], X["back_x"]), run([dict(yaw=a, center=(0, B["chin_y"] - (mid - X["chin_y"]) / m, 0 if a != 90 else (X["side_axis_x"] - X["side_chin_x"]) / m + B["chin_z"]), scale=s, w=w, h=H) for a in (0, 90, 180)])): x = cx * k - w // 2; im[:, x:x + w] = np.minimum(im[:, x:x + w], r)
    studio.save(np.concatenate([np.asarray(ref) / 255., im]), out)
if kind == "face":
    r = run([dict(yaw=a, pitch=p, center=(0, y - .024 if a == 0 else y - .045, 0), scale=2380 if a == 0 else 2150, w=900, h=1000) for a, p in ((0, 0), (-33, 4), (90, 0))]); ref = np.asarray(Image.open(character.FACE_FRONT).convert("RGB").resize((1000, 1000), Image.LANCZOS).crop((50, 0, 950, 1000))) / 255.; studio.save(np.concatenate([ref] + r, 1), out)
if kind == "hero":
    a, b, c = run([dict(yaw=-28, pitch=5, center=(0, .87, 0), scale=1010, w=1100, h=1900, dist=5.5, bg="e6ecec"), dict(yaw=24, pitch=3, center=(0, 1.47, 0), scale=1900, w=1000, h=950, dist=4, bg="d3e4df"), dict(yaw=152, pitch=6, center=(0, 1.30, 0), scale=1150, w=1000, h=950, dist=4.5, bg="dcdde4")]); studio.save(np.concatenate([a, np.concatenate([b, c])], 1), out)
