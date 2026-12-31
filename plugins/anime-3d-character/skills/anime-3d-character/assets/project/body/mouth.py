"""The inside of the mouth. The fitted skin already has a slit with a pocket behind it; here the pocket becomes its own part, with teeth and a tongue in it.

Closed lips hide all of it. rig/face.py opens the lips.
"""
import numpy as np
HALF = .0119                     # the corners of the mouth, metres from the middle

class Lips:
    """The slit: its line, the vertices of both lips and the pocket behind them."""
    def __init__(s, v, n, f, eye):
        s.eye = eye; y = v[:, 1] - eye; i = np.where((np.abs(v[:, 0]) < .02) & (y < -.05) & (y > -.08) & (v[:, 2] > .06))[0]; both = i[(np.linalg.norm(v[i][:, None] - v[i][None], axis=-1) < 1e-5).sum(1) > 1].tolist(); near = {}
        for t in f:
            for a in t: near.setdefault(int(a), set()).update(map(int, t))
        s.upper = [i for i in both if n[i, 1] < 0]; s.lower = [i for i in both if n[i, 1] >= 0]
        ends = [e for x in (1, -1) for e in set.intersection(*(near[max(q, key=lambda i: x * v[i, 0])] for q in (s.upper, s.lower)))]
        o = sorted(s.upper + ends, key=lambda i: v[i, 0]); s.x, s.y, s.z = v[o, 0], y[o], v[o, 2]; stop = set(both + ends); back = int(np.argmin(np.where((np.abs(v[:, 0]) < .001) & (np.abs(y + .065) < .005) & (v[:, 2] > .03), v[:, 2], 9))); s.pocket = {back}; todo = [back]
        while todo:
            new = near[todo.pop()] - stop - s.pocket; s.pocket |= new; todo += new
        if len(s.pocket) > 400: raise SystemExit("the pocket of the mouth is not closed")
    def line(s, x): return np.interp(x, s.x, s.y)

def add(M, eye):
    """Split the pocket off the skin and put teeth and a tongue into it."""
    s = M["Connected_skin"]; lips = Lips(s["v"], s["n"], s["f"], eye); inside = np.isin(s["f"], list(lips.pocket)).any(1); used, f = np.unique(s["f"][inside], return_inverse=True)
    M["Mouth"] = dict(v=s["v"][used], n=s["n"][used], f=f.reshape(-1, 3), uv=above(s["v"][used]), own=used, lips=lips); s["f"] = s["f"][~inside]
    a = np.linspace(-1, 1, 15); x = a * .0106; z = np.interp(x, lips.x, lips.z) - .0050 - .0045 * a ** 4; row = lambda y, dz: np.stack([x, np.full(15, eye + y), z + dz], 1)
    v = np.concatenate([row(-.0594, -.0006), row(-.0622, 0), row(-.0638, -.0004)]); q = np.arange(45).reshape(3, 15); M["Teeth"] = part(v, q)
    x = np.linspace(-.0117, .0117, 33); r = np.stack([x, eye + lips.line(x), np.interp(x, lips.x, lips.z) + .0004], 1); M["Lipline"] = part(np.concatenate([r, r + [0, 2e-5, 0]]), np.arange(66).reshape(2, 33)); M["Lipline"]["n"][:] = 0, 0, 1; M["Lipline"]["uv"] = np.stack([np.tile(np.linspace(0, 1, 33), 2), np.repeat([0., 1], 33)], 1)      # the drawn edge of the upper lip; it has no height until the mouth opens
    a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 33)[:-1], np.linspace(0, 1, 6)); r = np.sin(b * np.pi / 2); v = np.stack([.0082 * r * np.cos(a), eye - .0674 + .0028 * np.cos(b * np.pi / 2) - .0003 * np.exp(-(r * np.cos(a) / .18) ** 2), .0590 + .0108 * r * np.sin(a)], -1).reshape(-1, 3); q = np.arange(192).reshape(6, 32); M["Tongue"] = part(v, np.concatenate([q, q[:, :1]], 1))

def above(v):
    """Texture coordinates seen from above: the colours change with the depth."""
    a = v[:, [0, 2]]; return (a - a.min(0)) / np.maximum(np.ptp(a, axis=0), 1e-6)

def part(v, q):
    F = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4); f = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); n = np.zeros_like(v); m = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], m)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; return dict(v=v, n=n, f=f, uv=above(v))
