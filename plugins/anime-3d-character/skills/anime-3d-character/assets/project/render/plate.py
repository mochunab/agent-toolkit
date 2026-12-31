"""plate.py OUT_DIR NAME... : plain pictures of the model for repainting. VIEWS is shared with repaint.py."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
#            yaw, pitch, centre (x, height above the eyes, z), pixels per metre, size
VIEWS = {n: (a, 0, (0, -.045, z), 2200, 1024) for n, a, z in (("front", 0, 0), ("left", -90, -.03), ("right", 90, -.03), ("back", 180, 0), ("q_left", -42, -.01), ("q_right", 42, -.01))}
VIEWS |= {"body_" + n: (a, 0, (0, -.60, 0), 1000, 1024) for n, a in (("front", 0), ("left", -90), ("right", 90), ("back", 180))}
VIEWS |= {"leg_" + n: (a, 0, (0, -1.30, 0), 1550, 1024) for n, a in (("front", 0), ("left", -90), ("right", 90), ("back", 180))}
def camera(name, eye): yaw, pitch, c, k, n = VIEWS[name]; return dict(yaw=yaw, pitch=pitch, center=(c[0], eye + c[1], c[2]), scale=k, w=n, h=n)
if __name__ == "__main__":
    import multiprocessing as mp
    import scene, studio
    studio.mt.gloss = lambda az, *a: np.zeros_like(az)      # the painter places the highlights
    S, cal, _ = scene.load(strands=False); S["v"] = S["at"]; out = Path(sys.argv[1]); out.mkdir(exist_ok=True)
    def one(n): studio.save(studio.render(S, cal, **camera(n, cal[2]), see=False), out / f"{n}.png")
    with mp.get_context("fork").Pool(3) as p: p.map(one, sys.argv[2:] or list(VIEWS), chunksize=1)
