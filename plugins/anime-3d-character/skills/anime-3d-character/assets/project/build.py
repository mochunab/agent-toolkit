"""Assemble the character: fitted body, posture fix, hair and outfit. export.py writes the GLB."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE / "body"), str(HERE / "hair"), str(HERE / "outfit")]
import character, toon, eyes, mouth, hair, fiber, overlay, dress

def lean(v):
    """Bring the lower legs and feet back under the hips, as the side drawing has them."""
    t = np.clip((.86 - v[:, 1]) / .5, 0, 1); v = v.copy(); v[:, 2] -= .022 * t * t * (3 - 2 * t); return v

def normals(v, f):
    n = np.zeros_like(v)
    for q in f:
        p = v[list(q)]; m = np.zeros(3)
        for i in range(1, len(q) - 1): m += np.cross(p[i] - p[0], p[i + 1] - p[0])
        n[list(q)] += m
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)

def join(parts):
    V, F, U, N, I, o = [], [], [], [], [], 0
    for i, (v, f, u) in enumerate(parts):
        n = normals(v, f)
        if ((v - v.mean(0)) * n).sum() < 0: f = [list(q)[::-1] for q in f]; n = -n
        V.append(v); U.append(u); N.append(n); I.append(np.full(len(v), i)); F += [[i + o for i in q] for q in f]; o += len(v)
    return dict(v=np.vstack(V), n=np.vstack(N), uv=np.vstack(U), pid=np.concatenate(I), faces=F, f=np.array([(q[0], q[i], q[i + 1]) for q in F for i in range(1, len(q) - 1)]))

def skin_ray(v, f, axis_z):
    """Distance from the vertical head axis to the skin along horizontal rays."""
    A, B, C = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    def dist(y, a):
        out = np.full(len(y), np.nan)
        for i, (yy, aa) in enumerate(zip(y, a)):
            lo = np.minimum(np.minimum(A[:, 1], B[:, 1]), C[:, 1]) <= yy; hi = np.maximum(np.maximum(A[:, 1], B[:, 1]), C[:, 1]) >= yy; k = lo & hi
            if not k.any(): continue
            d = np.array([np.sin(aa), 0, -np.cos(aa)]); o = np.array([0, yy, axis_z]); e1, e2 = B[k] - A[k], C[k] - A[k]
            p = np.cross(d, e2); det = (e1 * p).sum(1); ok = abs(det) > 1e-14; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = o - A[k]
            u = (s * p).sum(1) * inv; q = np.cross(s, e1); w = (q @ d) * inv; t = (e2 * q).sum(1) * inv
            h = t[ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > .04)]
            if len(h): out[i] = h.min()
        return out
    return dist

def tuck(M):
    """Bend the outer lash tips back so they end behind the face locks, as in the drawing, instead of poking through."""
    for k, m in M.items():
        if not k.startswith("Lashes"): continue
        x = m["v"][:, 0]; a = np.where(x < 0, .0708, .0732); t = np.clip((np.abs(x) - a) / .0030, 0, 1); m["v"] = m["v"] - (t * t * (3 - 2 * t) * .0075)[:, None] * np.array([0, 0, 1.])

def assemble(body=character.BODY_DIR, outfit=True, strands=True, density=1.):
    """strands=True grows single hairs; False keeps the solid locks of hair.py."""
    M = toon.load(body / "Body_Fitted.glb")
    for m in M.values(): m["v"] = lean(m["v"])
    cal = toon.calibrate(M); ov, _ = overlay.load(body / "Body_Fitted.obj"); chin = overlay.chin_y(ov)
    s = M["Connected_skin"]; ray = skin_ray(s["v"], s["f"], (hair.ZC - hair.CHIN_X) * hair.SHEET + chin[2])
    env = hair.Envelope(chin, cal[2], ray); env.clear = dress.clothes.clear if outfit else None; P = None
    if strands:
        fib, P = fiber.build(env, ray, density)
        for k, x in fib.items(): M[k] = fiber.ribbon(*x)
    else: P = hair.build(env, ray)
    quads = {"body": 15376}
    tuck(M); eyes.add(M, cal[2]); mouth.add(M, cal[2])
    for k, parts in P.items(): M[k] = join(parts); quads[k] = len(M[k]["faces"])
    if outfit: quads.update(dress.dress(M)[1])
    return M, cal, quads
