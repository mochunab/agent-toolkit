"""Toon studio: draws the character with cast shadows, ink lines and per-material shading, without Blender.

A scene is a list of parts: dict(name, mat, v, f, n, uv, pid). pid numbers the panel or hair lock of each
vertex; ink is drawn where two pids meet. Colours come from render/materials.py.
"""
import ctypes, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import materials as mt
_lib = HERE / ".raster.dylib"
if not _lib.exists() or _lib.stat().st_mtime < (HERE / "raster.c").stat().st_mtime:
    subprocess.run([os.environ.get("CC") or shutil.which("clang") or shutil.which("cc") or "cc", "-fPIC", "-O3", "-ffast-math", "-shared", "-o", str(_lib), str(HERE / "raster.c")], check=True)
_c = ctypes.CDLL(str(_lib)); THREADS = 4
ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)

def raster(P, F, cull, W, H):
    Z = np.full((H, W), -1e9, np.float32); T = np.full((H, W), -1, np.int32); B = np.zeros((H, W, 2), np.float32)
    P = np.ascontiguousarray(P, np.float32); F = np.ascontiguousarray(F, np.int32); cull = np.ascontiguousarray(cull, np.uint8)
    _c.raster(ptr(P), ptr(F), ptr(cull), len(F), W, H, ptr(Z), ptr(T), ptr(B), THREADS); return Z, T, B

def merge(parts):
    """One vertex buffer for the whole scene."""
    o = 0; out = {k: [] for k in ("v", "n", "uv", "f", "pid", "mat", "cull", "side", "at")}
    for i, p in enumerate(parts):
        n = len(p["v"]); out["v"].append(p["v"]); out["at"].append(p["v"] if p.get("at") is None else p["at"]); out["n"].append(p["n"]); out["uv"].append(p["uv"] if p.get("uv") is not None else np.zeros((n, 2)))
        out["side"].append(p["side"] if p.get("side") is not None else np.zeros(n)); out["f"].append(p["f"] + o); out["pid"].append(np.asarray(p["pid"]) if p.get("pid") is not None else np.zeros(n)); m = mt.INDEX[p["mat"]]
        out["mat"].append(np.full(len(p["f"]), m)); out["cull"].append(np.full(len(p["f"]), mt.MATS[p["mat"]].get("cull", 0))); o += n
    S = {k: np.concatenate(a) for k, a in out.items()}; S["v"] = S["v"].astype(np.float32); S["at"] = S["at"].astype(np.float32); S["n"] = S["n"].astype(np.float32); S["pid"] = S["pid"].astype(np.int32); return S

def rot(yaw, pitch):
    a, b = np.radians(yaw), np.radians(pitch)
    return np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]]) @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])

def widen(S, view, least=0.):
    """Vertices with every hair strand opened into a ribbon that faces the view direction. least is the smallest half width."""
    k = S["side"] != 0; v = S["v"].copy()
    if k.any(): b = np.cross(S["n"][k], np.asarray(view, np.float32)); b /= np.linalg.norm(b, axis=1, keepdims=True) + 1e-9; w = S["side"][k]; v[k] += b * (np.sign(w) * np.maximum(np.abs(w), least))[:, None].astype(np.float32)
    return v

def shadow(S, L, size=3000):
    """Depth map from the light. Returns a function giving 0 (lit) to 1 (in cast shadow)."""
    z = L / np.linalg.norm(L); x = np.cross([0, 1, 0], z); x /= np.linalg.norm(x); y = np.cross(z, x); A = np.stack([x, y, z])
    keep = np.array([mt.LIST[m].get("casts", 1) for m in range(len(mt.LIST))])[S["mat"]] > 0
    q = widen(S, z, .0003) @ A.T; lo, hi = q[:, :2].min(0) - .01, q[:, :2].max(0) + .01; k = size / (hi - lo).max(); W, H = (np.ceil((hi - lo) * k)).astype(int)
    P = np.stack([(q[:, 0] - lo[0]) * k, (q[:, 1] - lo[1]) * k, q[:, 2], np.ones(len(q))], 1); Z, T, _ = raster(P, S["f"][keep], np.zeros(keep.sum()), int(W), int(H))
    owner = np.where(T >= 0, S["mat"][keep][T], -1)
    def look(pts, bias, ignore=()):
        r = pts @ A.T; s = np.zeros(len(pts), np.float32); g = 2.0; taps = [(0, 0), (g, 0), (-g, 0), (0, g), (0, -g), (g, g), (-g, g), (g, -g), (-g, -g)]
        for dx, dy in taps:
            i = np.clip((r[:, 0] - lo[0]) * k + dx, 0, W - 1).astype(int); j = np.clip((r[:, 1] - lo[1]) * k + dy, 0, H - 1).astype(int)
            hit = Z[j, i] - r[:, 2] > bias
            if len(ignore): hit &= ~np.isin(owner[j, i], ignore)
            s += hit
        return s / len(taps)
    return look

def render(S, cal, yaw=0, pitch=0, center=(0, .9, 0), scale=400, w=600, h=800, ss=3, dist=0, light=(-.32, .62, .72), ink=1., bg="ffffff", painter=None, see=False):
    """light is given relative to the camera. dist is the camera distance in metres; 0 keeps the view parallel."""
    R = rot(yaw, pitch); W, H = w * ss, h * ss; k = scale * ss; q = (widen(S, R.T @ np.array([0, 0, 1.]), .7 / k) - np.asarray(center)) @ R.T; pw = np.ones(len(q)) if not dist else np.maximum((dist - q[:, 2]) / dist, .05)
    P = np.stack([q[:, 0] * k / pw + W / 2, H / 2 - q[:, 1] * k / pw, q[:, 2], pw], 1); Z, T, B = raster(P, S["f"], S["cull"], W, H)
    L = np.asarray(light, float); L /= np.linalg.norm(L); Lm = R.T @ L; look = shadow(S, Lm); hit = T >= 0
    img = np.ones((H, W, 3), np.float32) * mt.hexc(bg); mat = np.where(hit, S["mat"][T], -1); pid = np.full((H, W), -1, np.int32); NV = np.zeros((H, W, 3), np.float32); NV[..., 2] = 1
    for m in np.unique(mat[hit]):
        s = mat == m; F = S["f"][T[s]]; b = np.stack([1 - B[s].sum(1), B[s][:, 0], B[s][:, 1]], 1)[..., None].astype(np.float32); g = lambda a: (a[F] * b).sum(1)
        n = g(S["n"]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; nv = n @ R.T
        flip = nv[:, 2] < 0; spec = mt.LIST[m]
        if not spec.get("cull"): n = np.where(flip[:, None], -n, n); nv = np.where(flip[:, None], -nv, nv)
        pid[s] = S["pid"][F[:, 0]]; NV[s] = nv; pos = g(S["v"]); sh = look(pos + n * .0015, spec.get("bias", .004), [mt.INDEX[i] for i in spec.get("unshadowed_by", ())])
        img[s] = spec["fn"](dict(P=pos, N=n, V=nv, uv=g(S["uv"]), pid=pid[s], L=Lm, sh=sh, cal=cal, back=flip, view=R.T @ np.array([0, 0, 1.])))
        if painter: col, sure = painter(g(S["at"]), n, m); img[s] = img[s] * (1 - sure[:, None]) + col * sure[:, None]
    if see: ghost(img, S, P, Z, mat, W, H)
    if ink: lines(img, Z, mat, pid, NV, k, ss, ink * max(.75, min(1.7, scale / 1100)))
    return img.reshape(h, ss, w, ss, 3).mean((1, 3))

def ghost(img, S, P, Z, mat, W, H, strength=.42):
    """Brows stay faintly visible through the fringe."""
    see = (S["mat"] == mt.INDEX["brow"]) & (np.abs(S["v"][S["f"][:, 0], 0]) < .05); z, t, _ = raster(P, S["f"][see], S["cull"][see], W, H); s = (t >= 0) & np.isin(mat, [mt.INDEX["hair"], mt.INDEX["fiber"]]) & (Z - z < .035)
    img[s] = img[s] * (1 - strength) + strength * (.35 * img[s] + .65 * mt.hexc("8a6a62"))

def lines(img, Z, mat, pid, NV, k, ss, ink):
    """Ink on the far side of every depth step, plus thin lines between touching panels."""
    ZZ = np.where(mat < 0, -3., Z); H, W = Z.shape; g = -NV[..., :2] / np.maximum(NV[..., 2:], .12); cls = np.array([m.get("line", 1) for m in mt.LIST] + [0]); gap = np.array([m.get("gap", .006) for m in mt.LIST] + [9.]); col = np.array([mt.hexc(m.get("ink", "1d1a20")) for m in mt.LIST] + [[1, 1, 1]])
    done = np.zeros((H, W), np.float32); paint = np.zeros((H, W, 3), np.float32)
    def pull(a, dx, dy, fill):
        o = np.full_like(a, fill); o[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)] = a[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)]; return o
    for part, r in ((1, .95 * ink * ss), (0, .55 * ink * ss)):       # part 1 against the background or another material, part 0 inside one material
        for a in np.arange(0, 2 * np.pi, np.pi / 8 if r > 2 else np.pi / 4):
            dx, dy = int(round(r * np.cos(a))), int(round(r * np.sin(a)))
            if not (dx or dy): continue
            z2 = pull(ZZ, dx, dy, -3.); m2 = pull(mat, dx, dy, -1); p2 = pull(pid, dx, dy, -1)
            slope = np.where(mat < 0, 0, np.maximum(0, g[..., 0] * dx / k - g[..., 1] * dy / k)); jump = z2 - ZZ - 1.3 * slope
            same = m2 == mat; e = (m2 >= 0) & (jump > gap[m2]) & (same if part == 0 else ~same)
            if part == 0: e |= same & (mat >= 0) & (cls[mat] == 2) & (p2 != pid) & (jump > -.0004)
            else: e |= ~same & (m2 >= 0) & (mat >= 0) & (cls[m2] == 2) & (jump > -.0004)
            e &= (cls[m2] > 0) & (done == 0) & ~((m2 == mt.INDEX['hair']) & (mat == mt.INDEX['mint']) & (p2 == 0)) & ~((m2 == mt.INDEX['mint']) & (mat == mt.INDEX['hair']) & (pid == 0)); done[e] = 1; paint[e] = col[m2[e]]
    img[done > 0] = paint[done > 0]

def save(im, path): Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(path)
