"""Coverage check for the solid locks: scalp that must stay hidden may not show from any tested angle."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent.parent))
import build
T = build.toon; M, cal, quads = build.assemble(outfit=False, strands=False)
def frag(name, P, N, uv, cal, LIGHT=None):
    c = np.zeros((len(P), 3))
    if name == "Connected_skin":
        az = np.degrees(np.abs(np.arctan2(P[:, 0], -(P[:, 2] - cal[3])))); ys = 99.4 + (cal[2] - P[:, 1]) * 2436 * .1518
        c[ys < np.interp(az, [0, 50, 70, 80, 95, 110, 130, 150, 180], [118, 112, 98, 88, 86, 74, 69, 63, 60])] = [1, 0, 0]
        z0, z1, y0, y1, _ = cal[4]; c[(np.abs(P[:, 0]) > .06) & (P[:, 2] > z0 - .003) & (P[:, 2] < z1 + .004) & (P[:, 1] > y0) & (P[:, 1] < y1 + .004)] = 0      # the ear itself may show
    return c
T.frag = frag; T.hexc = lambda h: np.zeros(3)
part, of = (int(x) for x in sys.argv[1].split("/")) if len(sys.argv) > 1 else (1, 1)
ang = [(y, p) for p in (-25, 0, 30, 60) for y in range(0, 360, 30)][part - 1::of]
bad = 0
for (y, p), im in zip(ang, T.views(M, cal, [(y, p, (0, cal[2] + .02, -.01), 900) for y, p in ang], 260, 260)):
    n = int(((im[..., 0] > .5) & (im[..., 1] < .3)).sum()); bad += n
    if n: print("exposed", (y, p), n, "px")
print("part", part, "views", len(ang), "exposed px", bad, quads)
