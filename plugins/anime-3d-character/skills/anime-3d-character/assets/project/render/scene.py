"""Turn the fitted model into studio parts: smoother skin, layered eyes, one pid per hair lock."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]
import build, studio, cloth, covered

def refine(v, f, n):
    """Split every triangle in four. New points sit on the curve implied by the corner normals, so corners stay put."""
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.ravel()
    a, b = v[u[:, 0]], v[u[:, 1]]; na, nb = n[u[:, 0]], n[u[:, 1]]; m = (a + b) / 2; pa = ((a - m) * na).sum(1)[:, None] * na; pb = ((b - m) * nb).sum(1)[:, None] * nb
    soft = np.clip(((na * nb).sum(1)[:, None] - .3) / .4, 0, 1); m = m + .5 * (pa + pb) * soft; nm = na + nb; nm /= np.linalg.norm(nm, axis=1, keepdims=True) + 1e-9
    t, k = len(f), len(v); x, y, z = inv[:t] + k, inv[t:2 * t] + k, inv[2 * t:] + k; i, j, l = f.T
    return np.vstack([v, m]), np.vstack([np.stack(q, 1) for q in ((i, x, z), (x, j, y), (z, y, l), (x, y, z))]), np.vstack([n, nm])

MAT = dict(Connected_skin="skin", Sclera="sclera", Iris="iris", Pupil="pupil", Catchlight="catch", Lashes="lash", Brows="brow", Mouth="mouth", Teeth="teeth", Tongue="tongue", Lipline="lipline", Socket="socket", Lidline="lidline")
def parts(M):
    out = []
    for name, m in M.items():
        mat = MAT.get(name, MAT.get(name.split("_")[0], name)); v, f, n, uv, pid = m["v"], m["f"], m["n"], m["uv"], m.get("pid")
        at = m.get("at")      # where the paintings see the vertex, if it has moved since
        if mat == "skin": at = None if at is None else refine(at, f, n)[0]; v, f, n = refine(v, f, n)
        elif mat not in ("hair", "mint", "clip", "scalp") and m.get("lift", 1): v = v + [0, 0, .0004]
        out.append(dict(name=name, mat=m.get("mat", mat), v=v, f=f, n=n, uv=uv, pid=pid, side=m.get("side"), at=at))
    return out
def load(**kw):
    M, cal, quads = build.assemble(**kw); covered.trim(M); return studio.merge(parts(M)), cal, quads
