"""Signed distance grids of head and torso, so the hair can rest on them. Positive is outside, in metres."""
import numpy as np

def samples(v, f, step):
    """Points on the triangles about `step` apart, with the face normal."""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; n = np.cross(b - a, c - a); area = np.linalg.norm(n, axis=1); ok = area > 1e-12; a, b, c, n, area = a[ok], b[ok], c[ok], n[ok], area[ok]; n = n / area[:, None]; e = np.maximum.reduce([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)]); k = np.maximum(1, np.ceil(e / step)).astype(int); P, N = [], []
    for m in np.unique(k):
        i = np.where(k == m)[0]
        for u in range(m + 1):
            for w in range(m + 1 - u): P.append((a[i] * (m - u - w) + b[i] * u + c[i] * w) / m); N.append(n[i])
    P, N = np.concatenate(P), np.concatenate(N); _, i = np.unique(np.round(P / (step * .6)).astype(int), axis=0, return_index=True); return P[i], N[i]

def near(a):
    """Cells of `a` and their neighbours at the same height."""
    g = a.copy(); g[1:] |= a[:-1]; g[:-1] |= a[1:]; g[:, :, 1:] |= a[:, :, :-1]; g[:, :, :-1] |= a[:, :, 1:]; return g

def grid(meshes, lo, hi, step, band=.030):
    """meshes: [(v, f)]. Outside is what can be reached from the side walls of the box, height by height,
    so the open hem of the jacket lets nothing in."""
    lo, hi = np.array(lo, float), np.array(hi, float); dim = np.ceil((hi - lo) / step).astype(int) + 1; P, N = zip(*[samples(v, f, step * .6) for v, f in meshes]); P, N = np.concatenate(P), np.concatenate(N); on = ((P > lo - band) & (P < hi + band)).all(1); P, N = P[on].astype(np.float32), N[on]
    q = np.round((P - lo) / step).astype(int); q = q[((q >= 0) & (q < dim)).all(1)]; wall = np.zeros(dim, bool); wall[tuple(q.T)] = True; shut = near(wall); out = np.zeros(dim, bool); out[[0, -1]] = out[:, :, [0, -1]] = True; out &= ~shut      # gaps of two cells (open jacket, eye rims) count as closed
    while True:
        g = near(out) & ~shut | out
        if (g == out).all(): break
        out = g
    out = near(out) & ~wall
    X = np.stack(np.meshgrid(*[np.arange(n) for n in dim], indexing="ij"), -1).reshape(-1, 3); C = (X * step + lo).astype(np.float32); D = np.full(len(C), band, np.float32); I = np.full(len(C), -1); key = np.floor((P - lo) / band).astype(int); cell = np.floor((C - lo) / band).astype(int); order = {}      # nearest sample through a coarse bucket grid
    for i, k in enumerate(map(tuple, key)): order.setdefault(k, []).append(i)
    byc = {}
    for i, k in enumerate(map(tuple, cell)): byc.setdefault(k, []).append(i)
    for k, ci in byc.items():
        pi = [i for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) for i in order.get((k[0] + a, k[1] + b, k[2] + c), ())]
        if not pi: continue
        ci, pi = np.array(ci), np.array(pi); d2 = (C[ci] ** 2).sum(1)[:, None] + (P[pi] ** 2).sum(1)[None] - 2 * C[ci] @ P[pi].T; j = d2.argmin(1); D[ci] = np.minimum(np.sqrt(np.maximum(d2[np.arange(len(ci)), j], 0)), band); I[ci] = pi[j]
    side = np.where(I >= 0, ((C - P[I]) * N[I]).sum(1), 1); sign = np.where(out.ravel(), 1, np.where(wall.ravel(), np.where(side >= 0, 1, -1), -1)); return dict(lo=lo, step=step, dim=dim, d=(D * sign).reshape(dim))

def look(g, P):
    """Trilinear distance at P; far away counts as `band`."""
    q = (np.asarray(P) - g["lo"]) / g["step"]; i = np.floor(q).astype(int); ok = ((i >= 0) & (i < g["dim"] - 1)).all(-1); i = np.clip(i, 0, g["dim"] - 2); t = q - i; r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + g["d"][i[..., 0] + a, i[..., 1] + b, i[..., 2] + c] * (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2])
    return np.where(ok, r, .03)
