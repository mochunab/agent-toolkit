"""Face shapes: how far every point of the face moves for a blink, a brow, a gaze, a vowel. rig.py stores them in the GLB as morph targets; face.js mixes them.

All numbers are metres. Heights count from the middle of the eyes. Her left is +x; the right side is computed mirrored.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.append(str(Path(__file__).parent.parent / "body"))
import eyes, mouth
EYE = 1.5639; ramp = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
# cx, cy: the corners outward and up. up, down: how far the lips part. mid: the middle of both lips. out: lips forward. round: 1 gives an ellipse, 0 a flat arc
LIPS = dict(aa=dict(cx=-.0006, cy=-.0006, up=.0016, down=.0112, round=.8), ih=dict(cx=.0026, cy=.0004, up=.0010, down=.0040, round=.5), ou=dict(cx=-.0066, cy=0, up=.0014, down=.0040, out=.0016, round=1), ee=dict(cx=.0014, cy=.0002, up=.0014, down=.0066, round=.6), oh=dict(cx=-.0054, cy=-.0010, up=.0030, down=.0092, out=.0010, round=1),
            smile=dict(cx=.0030, cy=.0034, mid=-.0007), frown=dict(cx=-.0004, cy=-.0030, mid=.0010), pout=dict(cx=-.0042, cy=-.0010, mid=.0006, out=.0012))
FLIP = np.array([-1., 1, 1])

class Lids:
    """The left eye opening and the skin around it, which follows evenly."""
    def __init__(s, v, f):
        s.v = v; lo, hi = eyes.opening(v, f); s.lo, s.hi = v[lo], v[hi]; s.x0, s.x1 = v[lo[0], 0], v[lo[-1], 0]; u = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
        ring = np.concatenate([s.lo, s.hi]); d = np.linalg.norm(v[:, None, :2] - ring[None, :, :2], axis=-1); s.rim = np.where((d.min(1) < 3e-5) & (v[:, 2] > .04))[0]; s.top = d[s.rim].argmin(1) >= len(s.lo)
        free = (v[:, 0] > .004) & (v[:, 0] < .092) & (v[:, 1] > -.050) & (v[:, 1] < .036) & (v[:, 2] > .0); free[s.rim] = False; s.free = np.where(free)[0]; at = -np.ones(len(v), int); at[s.free] = np.arange(len(s.free)); A = np.zeros((len(s.free),) * 2); s.B = np.zeros((len(s.free), len(s.rim))); rim = {i: k for k, i in enumerate(s.rim)}
        for i, j in u:
            w = 1 / max(np.linalg.norm(v[i] - v[j]), 1e-4)
            for a, c in ((i, j), (j, i)):
                if at[a] < 0: continue
                A[at[a], at[a]] += w
                if at[c] >= 0: A[at[a], at[c]] -= w
                elif c in rim: s.B[at[a], rim[c]] += w
        s.B = np.linalg.solve(A, s.B)
    def edge(s, run, x, k): return np.interp(np.clip(x, s.x0, s.x1), run[:, 0], run[:, k])
    def skin(s, move):
        """move(x, upper) gives the shift of the lid edges."""
        D = np.zeros_like(s.v); x = s.v[s.rim, 0]; D[s.rim] = np.where(s.top[:, None], move(x, True), move(x, False)); D[s.free] = s.B @ D[s.rim]; return D
    def lash(s, p, move, flat=0.):
        """flat > 0 for a shut eye: the lashes close up. Towards the outer corner they turn as one piece instead of following the steep edge."""
        x = p[:, 0]; hi, lo = s.edge(s.hi, x, 1), s.edge(s.lo, x, 1); w = ramp(.3, .7, (p[:, 1] - lo) / np.maximum(hi - lo, .003))[:, None]; D = w * move(x, True) + (1 - w) * move(x, False)
        if not flat: return D
        g = np.linspace(s.x0 - .010, s.x1 + .025, 200); q = np.exp(-((g[:, None] - g[None]) / .0062) ** 2); soft = (q / q.sum(1, keepdims=True)) @ move(g, True); soft = np.stack([np.interp(x, g, soft[:, i]) for i in range(3)], 1); o = ramp(s.x1 - .013, s.x1 - .004, x)[:, None]; D = D * (1 - o) + (w * soft + (1 - w) * move(x, False)) * o
        D[:, 1] -= flat * w[:, 0] * np.minimum(p[:, 1] - hi, 0) * ((x > s.x0) & (x < s.x1)); D[:, 2] += .0030 * np.exp(-((x - s.x1) / .006) ** 2); return D
    def tuck(s, p):
        """Shut: the lower lashes hide behind the lid, and those at the outer corner fold up into the tip."""
        D = ramp(-.0032, -.0052, p[:, 1] - s.edge(s.hi, p[:, 0], 1))[:, None] * [0, 0, -.0085]; D[:, 1] -= .92 * np.minimum(p[:, 1] - s.lo[-1, 1] + .0002, 0) * ramp(s.x1 - .0055, s.x1 - .0015, p[:, 0]); return D
    def bow(s, x): t = np.clip((x - s.x0) / (s.x1 - s.x0), 0, 1); return 1 - (2 * t - 1) ** 2
    def shut(s, line, over=.0009):
        """Both edges meet on line(x)."""
        def move(x, upper):
            y, z = (s.edge(s.hi if upper else s.lo, x, k) for k in (1, 2)); zh, zl, yh, yl = s.edge(s.hi, x, 2), s.edge(s.lo, x, 2), s.edge(s.hi, x, 1), s.edge(s.lo, x, 1); c = line(x); t = np.clip((c - yl) / np.maximum(yh - yl, .002), 0, 1); b = s.bow(x); return np.stack([0 * x, c - y - (.0004 * b if upper else 0), zl + (zh - zl) * t - z + (over * b if upper else 0)], 1)
        return move
    def part(s, up, down): return lambda x, upper: np.stack([0 * x, (up if upper else down) * s.bow(x) ** .7, 0 * x], 1)

def lips(p, L, inner, cx=0, cy=0, up=0, down=0, mid=0, out=0, round=.6, low=None):
    """Shift of points p for one mouth shape. low 0..1 says how much a point belongs to the lower lip."""
    x, y = p[:, 0], p[:, 1]; H = mouth.HALF; u = np.clip(x / H, -1, 1); a = np.abs(u); d = np.hypot(np.maximum(np.abs(x) - H, 0), 0 if inner else y - L.line(x)); arc = (1 - round) * (1 - a ** 2.4) + round * np.sqrt(1 - a ** 2); w = 1 - ramp(.0035, .021, d); cor = 1 - ramp(.003, .022, d)
    bend = cy * a ** 1.7 + mid * (1 - a * a); jaw = 0 if inner else .42 * (1 - ramp(.018, .062, np.abs(x))) * ramp(-.150, -.105, y) * ramp(.010, .045, p[:, 2]) * ramp(-.063, -.085, y)
    dy = bend * cor + up * arc * w * (1 - low) - down * low * np.where(inner, arc, arc * w + (1 - w) * jaw); dx = cx * u * cor; far = np.maximum(np.abs(x) - H, 0); dx = dx - (0 if inner or not down else round) * .9 * np.sign(x) * np.where(far < .0028, far, .0028 * (1 - ramp(.0028, .014, far))) * (1 - ramp(.002, .010, np.abs(y - L.line(x)))); dz = -.45 * cx * a ** 2 * cor - .30 * down * low * (arc if inner else np.maximum(arc * w, jaw)) + out * (1 - a * a) * w; return np.stack([dx, dy, dz], 1)

def pieces(n, f):
    """Number of the connected piece every point belongs to."""
    c = np.arange(n)
    while True:
        m = c[f].min(1); d = c.copy(); [np.minimum.at(d, f[:, i], m) for i in range(3)]
        if (d == c).all(): return c
        c = d

def ride(p, v, D):
    """Points lying on the skin move as the skin under them."""
    d = ((p[:, None] - v[None]) ** 2).sum(-1); i = np.argpartition(d, 6, 1)[:, :6]; w = 1 / (np.take_along_axis(d, i, 1) + 1e-7); return (D[i] * w[..., None]).sum(1) / w.sum(1)[:, None]

def shapes(M):
    """{part: {shape: shift of every point}}"""
    eye = np.array([0, EYE, 0]); P = {k: m["v"] - eye for k, m in M.items()}; S = M["Connected_skin"]; v = P["Connected_skin"]; out = {}
    def add(part, name, D): out.setdefault(part, {}); out[part][name] = out[part].get(name, 0) + D
    front = v[(v[:, 2] > .02) & (v[:, 1] > .0) & (v[:, 1] < .075)]
    def lie(q): d = ((q[:, None, :2] - front[None, :, :2]) ** 2).sum(-1); i = np.argsort(d, 1)[:, :6]; w = 1 / (np.take_along_axis(d, i, 1) + 1e-6); return (front[i, 2] * w).sum(1) / w.sum(1)      # depth of the brow skin
    for side, k in (("L", np.ones(3)), ("R", FLIP)):
        g = Lids(v * k, S["f"]); lash, brow = "Lashes_" + side, "Brows_" + side; ql, qb = P[lash] * k, P[brow] * k; wide = g.x1 - g.x0
        arc = lambda drop, h: lambda x: g.lo[0, 1] + (g.lo[-1, 1] - g.lo[0, 1]) * np.clip((x - g.x0) / wide, 0, 1) + drop + h * g.bow(x)
        own = pieces(len(qb), M[brow]["f"]); high = np.array([qb[own == c, 1].max() for c in own])[:, None] > .026      # the lid fold belongs to the same part and stays with the lid
        for name, move, flat in (("blink" + side, g.shut(arc(-.0022, -.0118)), .45), ("joy" + side, g.shut(arc(-.0030, .0095)), .45), ("wide", g.part(.0026, 0), 0), ("squint", g.part(-.0022, .0036), 0)):
            D = g.skin(move); add("Connected_skin", name, D * k); R = ride(qb, v * k, D); add("Socket_" + side, name, ride(P["Socket_" + side] * k, v * k, D) * k); add(brow, name, np.where(high, .4 * R[high[:, 0]].mean(0), R) * k); add(lash, name, g.lash(ql, move, flat) * k)
        add(lash, "tuck" + side, g.tuck(ql) * k)
        for n in ("Sclera", "Iris", "Pupil", "Catchlight"):
            if n + "_" + side in M:
                for name in ("blink", "joy"): add(n + "_" + side, name + side, np.tile([0, 0, -.0015], (len(P[n + "_" + side]), 1)))
        q = P["Iris_" + side]; slope = np.linalg.lstsq(np.c_[q[:, :2], np.ones(len(q))], q[:, 2], rcond=None)[0]
        for n in ("Iris", "Pupil", "Catchlight"):
            if n + "_" + side in M: add(n + "_" + side, "gazeX", np.tile([.0036, 0, .0036 * slope[0]], (len(P[n + "_" + side]), 1))); add(n + "_" + side, "gazeY", np.tile([0, .0030, .0030 * slope[1]], (len(P[n + "_" + side]), 1)))
        for n in ("Iris", "Pupil"): c = q.mean(0); r = P[n + "_" + side]; add(n + "_" + side, "wide", (c - r) * [.12, .12, 0])      # surprise makes the iris a little smaller
        t = np.clip((qb[:, 0] - .020) / .053, 0, 1);
        for name, dx, dy in (("browUp", 0 * t, .0050 + .0012 * g.bow(qb[:, 0])), ("browAngry", -.0022 * (1 - t), -.0062 * (1 - t) ** 1.2 + .0016 * t), ("browSad", -.0008 * (1 - t), .0050 * (1 - t) ** 1.2 - .0040 * t)): z = lie(qb); add(brow, name, np.stack([dx, dy, lie(qb + np.stack([dx, dy, 0 * dy], 1)) - z], 1) * k * high)
    B = M["Mouth"]; L, m = B["lips"], P["Mouth"]; zone = (v[:, 1] < -.040) & (v[:, 1] > -.150) & (v[:, 2] > .010) & (np.abs(v[:, 0]) < .065)
    low = (v[:, 1] < L.line(v[:, 0])).astype(float); low[L.upper] = 0; low[L.lower] = 1; deep = np.clip(.5 + .6 * B["n"][:, 1], 0, 1); deep[np.isin(B["own"], L.upper)] = 0; deep[np.isin(B["own"], L.lower)] = 1
    for name, a in LIPS.items():
        add("Connected_skin", name, lips(v, L, False, low=low, **a) * zone[:, None]); add("Mouth", name, lips(m, L, True, low=deep, **a))
        for n, k, side in (("Teeth", .60, 0), ("Tongue", .58, 1)): add(n, name, k * lips(P[n], L, True, low=np.full(len(P[n]), side), **a) + [0, .0045 if n == "Teeth" and a.get("round") == 1 else 0, 0])      # round lips hide the teeth
        D = lips(P["Lipline"], L, True, low=np.zeros(len(P["Lipline"])), **a); D[len(D) // 2:, 1] += .0007 * min(1, a.get("down", 0) / .004) * (1 - np.abs(np.linspace(-1, 1, len(D) // 2)) ** 5); add("Lipline", name, D)
    for side in "LR":
        m = M["Lidline_" + side]; [add("Lidline_" + side, n, D[m["own"]]) for n, D in out["Connected_skin"].items()]; add("Lidline_" + side, "tuck" + side, m["n"] * -.0030)      # behind the skin when the eye is shut
    return {p: {n: np.where(np.abs(D) < 2e-6, 0, D) for n, D in q.items()} for p, q in out.items()}
