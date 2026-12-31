"""dress(M): lowers the arms and adds every garment to the model dict used by build.py and the studio."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import base, clothes, gear
HAND = base.character.C["hand_scale"]      # the fitted base hand is about a quarter smaller than the drawing's
def hands(s):
    """Enlarge both hands from just below the watch. s["at"] keeps the old place, where the paintings still fit."""
    v = s["at"] = s["v"]; s["v"] = v.copy(); t = np.clip((.966 - v[:, 1]) / .035, 0, 1); k = (HAND - 1) * t * t * (3 - 2 * t)
    for d in (1, -1):
        on = (v[:, 0] * d > .24) & (v[:, 1] > .70) & (v[:, 1] < .966); c = np.array([d * .331, .966, .010]); s["v"][on] = c + (v[on] - c) * (1 + k[on, None])

def dress(M):
    s = M["Connected_skin"]; old = s["v"]; s["v"] = base.lower_arms(old); f = s["f"]; n = np.zeros_like(old); p = s["v"][f]; w = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    for k in range(3): np.add.at(n, f[:, k], w)
    s["n"] = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12); body = base.Body(s["v"], f)
    L = clothes.top(body) + clothes.jacket() + clothes.collar() + clothes.sleeves() + clothes.skirt() + gear.belt() + gear.socks(body) + gear.shoe(body, 1) + gear.shoe(body, -1) + gear.watch(body) + gear.pulls(); quads = {}
    for mat in dict.fromkeys(m for m, _, _ in L):
        g = [(x, i if mat == "jacket" else k) for k, (m, x, i) in enumerate(L) if m == mat];      # one id per piece; the jacket paint relies on its own ids
        o = np.cumsum([0] + [len(x["v"]) for x, _ in g]); q = np.concatenate([x["q"] + o[i] for i, (x, _) in enumerate(g)])
        M[mat] = dict(v=np.concatenate([x["v"] for x, _ in g]), n=np.concatenate([x["n"] for x, _ in g]), uv=np.concatenate([x["uv"] for x, _ in g]), pid=np.concatenate([np.full(len(x["v"]), i) for x, i in g]), f=np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), faces=q, mat=mat, cols={i: x["cols"] for x, i in g}); quads[mat] = len(q)
    hands(s); return body, quads
