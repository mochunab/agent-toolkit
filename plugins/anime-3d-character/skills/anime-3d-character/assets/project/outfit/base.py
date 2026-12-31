"""Shared tools for the outfit: sheet coordinates on the body scale, grids, body sections and the arm pose."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import character
PX = character.PX
K = PX["per_metre"]; CHIN = (character.BODY["chin_y"], character.BODY["chin_z"])                       # sheet pixels per metre of body; chin height and depth
Y = lambda ys: CHIN[0] - (np.asarray(ys, float) - PX["chin_y"]) / K
YS = lambda y: PX["chin_y"] + (CHIN[0] - np.asarray(y, float)) * K
Zs = lambda px: (np.asarray(px, float) - PX["side_chin_x"]) / K + CHIN[1]      # side drawing x to depth
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

def curve(xs, ys):
    """Monotone cubic lookup through (xs, ys): no overshoot between the measured points."""
    x, y = np.array(xs, float), np.array(ys, float); h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])
    def f(q):
        q = np.clip(np.asarray(q, float), x[0], x[-1]); i = np.clip(np.searchsorted(x, q, side="right") - 1, 0, len(x) - 2); t = (q - x[i]) / h[i]
        return (2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i] + (3 * t ** 2 - 2 * t ** 3) * y[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1]
    return f

def grid(P, closed=False, out=None, uv=None):
    """Mesh from an array of rows (rows, columns, 3). closed joins the last column to the first. out(P) points outward."""
    r, c = P.shape[:2]; du = np.roll(P, -1, 1) - np.roll(P, 1, 1) if closed else np.gradient(P, axis=1); n = np.cross(du, np.gradient(P, axis=0)); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-12
    i, j = np.meshgrid(np.arange(r - 1), np.arange(c if closed else c - 1), indexing="ij"); k = (j + 1) % c; q = np.stack([i * c + j, i * c + k, (i + 1) * c + k, (i + 1) * c + j], -1).reshape(-1, 4)
    flip = out is not None and (n * out(P)).sum() < 0
    if flip: n = -n
    else: q = q[:, ::-1]
    if uv is None: uv = np.stack(np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, r)), -1)
    return dict(v=P.reshape(-1, 3), n=n.reshape(-1, 3), uv=np.asarray(uv, float).reshape(-1, 2), q=q, cols=c)

def tube(path, r, m=8, closed=False):
    """Round cord along a path. r may vary along it."""
    p = np.asarray(path, float); t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12; r = np.broadcast_to(np.asarray(r, float), len(p))
    u = np.cross(t[0], [.3, .2, .9]); u /= np.linalg.norm(u); R = []; a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    for i in range(len(p)): u = u - (u @ t[i]) * t[i]; u /= np.linalg.norm(u); w = np.cross(t[i], u); R.append(p[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    if closed: R.append(R[0])
    R = np.array(R); return grid(R, True, lambda P: P - P.mean(1, keepdims=True))

def slab(fn, us, vs, thick, bevel=.25):
    """Rounded plate on a surface. fn(u, v, off) gives the point; thick is its height."""
    U, V = np.meshgrid(us, vs); e = np.minimum(np.minimum(np.arange(len(us)), np.arange(len(us))[::-1])[None, :], np.minimum(np.arange(len(vs)), np.arange(len(vs))[::-1])[:, None])
    return grid(fn(U, V, np.where(e == 0, -.001, np.where(e == 1, thick * (1 - bevel), thick))), out=lambda P: fn(U, V, thick + .01) - fn(U, V, thick))

class Body:
    """Skin of the posed body, with sections measured by rays."""
    def __init__(s, v, f): s.v, s.A, s.B, s.C = v, v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; s.f = f
    def ray(s, y, a, cx=0., cz=0., far=False, lo=0.):
        """Skin distance from the vertical axis (cx, cz) at height y for azimuths a (0 back, + her left)."""
        k = (np.minimum(np.minimum(s.A[:, 1], s.B[:, 1]), s.C[:, 1]) <= y) & (np.maximum(np.maximum(s.A[:, 1], s.B[:, 1]), s.C[:, 1]) >= y); A, e1, e2 = s.A[k], s.B[k] - s.A[k], s.C[k] - s.A[k]; out = np.full(len(a), np.nan); o = np.array([cx, y, cz]); w = o - A; q = np.cross(w, e1)
        for i, t in enumerate(a):
            d = np.array([np.sin(t), 0, -np.cos(t)]); p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-14; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); u = (w * p).sum(1) * inv; v = (q @ d) * inv; h = (e2 * q).sum(1) * inv; h = h[ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (h > lo)]
            if len(h): out[i] = h.max() if far else h.min()
        return out

JOINT = np.array([.145, 1.345, -.018]); DROP = np.radians(21); REST = np.radians(44)
def lower_arms(v):
    """Swing both arms down to the angle of the drawing. The blend stays around the shoulder."""
    v = v.copy(); s = np.sign(v[:, 0]); x, y = np.abs(v[:, 0]) - JOINT[0], v[:, 1] - JOINT[1]; c, d = np.cos(REST), np.sin(REST)
    t = x * c - y * d; below = -(x * d + y * c); w = sm(-.045, .075, t) * sm(.095, .055, below) * (np.abs(v[:, 0]) > .06); a = -DROP * w
    X, Yy = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a); v[:, 0] = np.where(w > 0, s * (X + JOINT[0]), v[:, 0]); v[:, 1] = np.where(w > 0, Yy + JOINT[1], v[:, 1]); return v
ARM = np.array([np.cos(REST + DROP), -np.sin(REST + DROP), 0]); ACROSS = np.array([np.sin(REST + DROP), np.cos(REST + DROP), 0])
