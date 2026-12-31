"""Where the bones sit and how every point follows them.

Trunk: Hips, Spine, Chest, Neck, Head. Arms, legs and skirt are in limbs.py. Hair: one chain per lock, starting where the lock leaves the scalp.
All bones are unrotated at rest, so a bone is just its rest position.
"""
import numpy as np
BODY = dict(Hips=(None, (0, .95, 0)), Spine=("Hips", (0, 1.07, -.005)), Chest=("Spine", (0, 1.21, -.012)), Neck=("Chest", (0, 1.425, -.034)), Head=("Neck", (0, 1.505, -.022)))
NAMES = list(BODY); HIPS, SPINE, CHEST, NECK, HEAD = range(5); EYE = 1.5639; SEG = .055

def ramp(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def body(v, neck):
    """Weights (n, 5) of cloth and skin. neck=True lets the points above the shoulders follow neck and head."""
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; W = np.zeros((len(v), 5)); up = ramp(1.07, 1.16, y); top = ramp(1.14, 1.28, y);      # below that everything goes with the skirt's waistband
    W[:, HIPS] = 1 - up; W[:, SPINE] = up - top * up; W[:, CHEST] = top * up
    if neck:
        r = y - EYE; jaw = ramp(-.008, .014, z - np.interp(r, [-.106, -.100, -.04], [.032, .014, -.007])) * ramp(-.135, -.125, r) * (y > 1.40); a = np.maximum(ramp(-.150, -.085, r), jaw); b = np.maximum(ramp(-.105, -.035, r), jaw)
        W[:, CHEST] *= 1 - a; W[:, NECK] = a * (1 - b); W[:, HEAD] = a * b
    return W

# lock groups of hair.py/front.py in build order: height where the lock comes free, share of the wind it feels, stiffness at the root
def group(part, p):
    if part == "mint": return dict(free=1.545, wind=.42, stiff=.05, kind="mint")
    if p == 0 or p in (27, 31, 44): return None      # scalp and the short locks behind the ear stay on the head
    if p <= 9: return dict(free=1.555, wind=.55, stiff=.05, kind="under")
    if p <= 24: return dict(free=1.575, wind=1., stiff=.035, kind="back")
    if p in (28, 32): return dict(free=1.560, wind=1.5, stiff=.03, kind="loose")
    if p <= 32: return dict(free=1.520, wind=1., stiff=.04, kind="side")
    if p <= 39: return dict(free=1.640, wind=.50, stiff=.10, kind="fringe")
    return dict(free=1.560, wind=.85, stiff=.10, kind="face")

def along(c):
    """Arc length of the rows of a centre line."""
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]

def chain(c, free, seg=SEG, least=3):
    """Arc lengths of the joints of a lock with centre line c: from the height `free` down to the tip."""
    s = along(c); i = np.argmax(c[:, 1] < free); a = s[i]; n = max(least, int(round((s[-1] - a) / seg))); return s, np.linspace(a, s[-1], n + 1)

def spread(s, knots, first, root=4):
    """(joints, weights) of points at arc length s: each bone is strongest in the middle of its segment."""
    mid = (knots[1:] + knots[:-1]) / 2; stops = np.r_[knots[0] - .02, mid]; k = np.clip(np.searchsorted(stops, s, side="right") - 1, 0, len(stops) - 1); n = np.minimum(k + 1, len(stops) - 1); t = np.where(n > k, np.clip((s - stops[k]) / np.maximum(stops[n] - stops[k], 1e-9), 0, 1), 0); t = t * t * (3 - 2 * t); ids = np.r_[root, first + np.arange(len(mid))]
    return np.stack([ids[k], ids[n]], 1), np.stack([1 - t, t], 1)
