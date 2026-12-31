"""shots.py OUT.png SET [small] : draw one of the standard sets (head, bust, full)."""
import sys, time
import numpy as np
import scene, studio
S, cal, quads = scene.load(); y = cal[2]; t = time.time(); small = "small" in sys.argv; f = .5 if small else 1
SETS = dict(
    head=[(a, p, (0, y - .035, 0), 1900, 760, 900) for a, p in ((0, 0), (-32, 4), (90, 0), (150, 5))],
    bust=[(a, p, (0, y - .16, -.02), 1050, 700, 820) for a, p in ((0, 0), (35, 0), (180, 0), (-90, 0))],
    torso=[(a, p, (0, 1.24, -.02), 1500, 800, 900) for a, p in ((0, 0), (-90, 0), (180, 0), (-38, 5))],
    skirt=[(a, p, (0, .93, -.02), 1700, 760, 760) for a, p in ((0, 0), (-90, 0), (180, 0), (-35, 5))],
    shoes=[(a, p, (0, .09, .01), 2600, 800, 640) for a, p in ((0, 0), (-90, 0), (180, 0), (-40, 18))],
    full=[(a, p, (0, .87, -.02), 760, 900, 1420) for a, p in ((0, 0), (-90, 0), (180, 0), (-35, 6))])
def one(v): a, p, c, k, w, h = v; return studio.render(S, cal, a, p, c, k * f, int(w * f), int(h * f), ss=3)
if __name__ == "__main__":
    import multiprocessing as mp
    with mp.get_context("fork").Pool(4) as pool: ims = pool.map(one, SETS[sys.argv[2]])
    studio.save(np.concatenate(ims, 1), sys.argv[1]); print(quads, "tris", len(S["f"]), "seconds", round(time.time() - t, 1))
