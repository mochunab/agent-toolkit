"""Outfit check from 24 directions: skin that must stay under cloth may not be the front surface anywhere."""
import sys
import numpy as np
import scene, studio
from base import YS, JOINT, ARM
S, cal, _ = scene.load(); mt = studio.mt; v = S["v"]; ys = YS(v[:, 1]); x = v[:, 0]; ax = np.abs(x); t = (np.stack([ax, v[:, 1], v[:, 2]], 1) - JOINT) @ ARM; arm = (ax > .20) | ((t > .12) & (ax > .17))
zone = np.zeros(len(v), int)
for i, m in enumerate((~arm & (ys > 156) & (ys < 262), arm & (t < .30), (ys > 300) & (ys < 380) & ~arm & False, (x > .02) & (ys > 462) & (ys < 690), (x < -.02) & (ys > 610) & (ys < 690), v[:, 1] < .08)): zone[m] = i + 1
az = np.degrees(np.abs(np.arctan2(x, -(v[:, 2] - cal[3])))); hs = 99.4 + (cal[2] - v[:, 1]) * 2436 * .1518; z0, z1, y0, y1, _ = cal[4]; ear = (ax > .06) & (v[:, 2] > z0 - .003) & (v[:, 2] < z1 + .004) & (v[:, 1] > y0) & (v[:, 1] < y1 + .004)
zone[(hs < np.interp(az, [0, 50, 70, 80, 95, 110, 130, 150, 180], [118, 112, 98, 88, 86, 74, 69, 63, 60])) & ~ear] = 7
NAMES = ["torso (painted as the top)", "sleeve", "-", "long sock", "short sock", "shoe", "scalp"]; skin = mt.INDEX["skin"]; part, of = map(int, sys.argv[1].split("/")); bad = {}
for yaw, pitch in [(a, p) for p in (-20, 0, 35) for a in range(0, 360, 45)][part - 1::of]:
    R = studio.rot(yaw, pitch); q = (studio.widen(S, R[2], .0004) - [0, .87, 0]) @ R.T; k, W, H = 900, 1100, 1760; P = np.stack([q[:, 0] * k + W / 2, H / 2 - q[:, 1] * k, q[:, 2], np.ones(len(q))], 1); Z, T, B = studio.raster(P, S["f"], S["cull"], W, H); s = (T >= 0) & (S["mat"][T] == skin); z = zone[S["f"][T[s]]]; z = np.where((z > 0).all(1), z.max(1), 0)
    for i, n in enumerate(NAMES):
        c = int((z == i + 1).sum())
        if c: bad.setdefault(n, []).append((yaw, pitch, c))
for n, b in bad.items(): print(n, "views", len(b), "px", sum(c for *_, c in b), "worst", max(b, key=lambda e: e[2]))
print("part", part, "done, zones with exposed skin:", len(bad))
