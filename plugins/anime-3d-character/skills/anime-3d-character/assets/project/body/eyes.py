"""The eye openings of the fitted skin, and what lies around them.

Socket: a wall behind each opening. Without it a look from the side goes past the eye white into the hollow head.
Lidline: a copy of the lower lid just in front of the skin. It carries the drawn lower lash line and hides when the eye shuts.
"""
import numpy as np

def opening(v, f):
    """The left eye opening of a skin whose heights count from the eyes: vertex numbers of the lower and the upper edge, from the nose outwards."""
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, k = np.unique(e, axis=0, return_counts=True); b = u[k == 1]; p = v[b[:, 0]]; b = b[(p[:, 0] > .02) & (p[:, 0] < .075) & (np.abs(p[:, 1]) < .02) & (p[:, 2] > .04)]; near = {}
    for i, j in b: near.setdefault(i, []).append(j); near.setdefault(j, []).append(i)
    start = min(near, key=lambda i: v[i, 0]); far = max(near, key=lambda i: v[i, 0]); runs = []
    for go in near[start]:
        r = [start, go]
        while r[-1] != far: r.append(next(j for j in near[r[-1]] if j != r[-2]))
        runs.append(r)
    return sorted(runs, key=lambda r: v[r, 1].mean())

def only(m, keep):
    """The part with just the faces whose first point is kept."""
    f = m["f"][keep[m["f"][:, 0]]]; own = np.unique(f); to = np.zeros(len(m["v"]), int); to[own] = np.arange(len(own)); return dict(v=m["v"][own], n=m["n"][own], f=to[f], uv=None if m["uv"] is None else m["uv"][own]), own

def lidline(s, v, lo, k, eye):
    e = v[lo][:, :2]; d = np.linalg.norm(v[:, None, :2] - e[None], axis=-1); i = d.argmin(1); d = d.min(1); low = (d < .0100) & ((v[:, 1] < e[i, 1] + .0002) | ((v[:, 0] < .0300) & (v[:, 1] < .0070))) & (v[:, 2] > .04) & (e[i, 1] < .0035); m, own = only(dict(s, f=s["f"][low[s["f"]].all(1)], uv=None), np.ones(len(v), bool))
    m["v"] = m["v"] + m["n"] * .00025; return dict(m, own=own)

def add(M, eye):
    """The wall is made of rings behind the edge of the opening, closed at the back."""
    s = M["Connected_skin"]
    for side in "LR":      # the lid fold is painted on the skin; the separate piece for it drew it a second time
        b = M["Brows_" + side]; c = np.arange(len(b["v"]))
        while True:
            d = c.copy(); m = c[b["f"]].min(1); [np.minimum.at(d, b["f"][:, a], m) for a in range(3)]
            if (d == c).all(): break
            c = d
        M["Brows_" + side] = only(b, np.array([b["v"][c == a, 1].max() for a in c]) - eye > .026)[0]
    for side, k in (("L", np.ones(3)), ("R", np.array([-1., 1, 1]))):
        v = (s["v"] - [0, eye, 0]) * k; lo, hi = opening(v, s["f"]); M["Lidline_" + side] = lidline(s, v, lo, k, eye); ring = v[lo + hi[::-1][1:-1]]; mid = ring.mean(0); n = len(ring); rows = []
        for wide, back in ((1, .0002), (1.10, .0022), (1.06, .0130), (.55, .0200), (.02, .0220)): r = mid + (ring - mid) * [wide, wide, 1]; r[:, 2] = (ring[:, 2] - back) * (wide > .9) + (mid[2] - back) * (wide <= .9); rows.append(r)
        q = np.arange(5 * n).reshape(5, n); q = np.concatenate([q, q[:, :1]], 1); F = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4); f = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
        w = np.concatenate(rows); m = (mid - [0, 0, .008]) - w; M["Socket_" + side] = dict(v=w * k + [0, eye, 0], n=m / np.linalg.norm(m, axis=1, keepdims=True) * k, f=f, uv=None)
