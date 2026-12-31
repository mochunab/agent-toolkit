"""Small CPU toon renderer for checking fitted GLB files without Blender.

toon.py BODY.glb OUT.png  -> face from the front, three-quarter, side and from below
"""
import json, struct, sys
import numpy as np
from PIL import Image

def load(path):
    b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n]); bin_ = b[28 + n:]
    ty = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}; nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; c = nc[a["type"]]; t = np.dtype(ty[a["componentType"]])
        off = v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride", c * t.itemsize)
        raw = np.frombuffer(bin_, np.uint8, count=st * (a["count"] - 1) + c * t.itemsize, offset=off)
        return np.stack([np.frombuffer(raw[k * st:k * st + c * t.itemsize].tobytes(), t) for k in range(a["count"])]) if st != c * t.itemsize else raw.view(t).reshape(-1, c)
    out = {}
    for m in j["meshes"]:
        p = m["primitives"][0]; at = p["attributes"]
        out[m["name"]] = dict(v=acc(at["POSITION"]).astype(float), n=acc(at["NORMAL"]).astype(float), f=acc(p["indices"]).reshape(-1, 3).astype(int),
                              uv=acc(at["TEXCOORD_0"]).astype(float) if "TEXCOORD_0" in at else None)
    return out

sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, t: np.asarray(a) * (1 - t[..., None]) + np.asarray(b) * t[..., None]
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255

def seg_dist(P, pts):
    """Distance from points to a polyline, plus the 0..1 position along it."""
    d = np.full(len(P), 1e9); u = np.zeros(len(P)); N = len(pts) - 1
    for i in range(N):
        a, b = np.array(pts[i], float), np.array(pts[i + 1], float); t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        q = np.linalg.norm(P - (a + t[:, None] * (b - a)), axis=1); m = q < d; d[m] = q[m]; u[m] = (i + t[m]) / N
    return d, u

def iris(uv):
    """Amber iris painted after refs/face/front_bare.jpg."""
    x = uv[:, 0] * 2 - 1; y = uv[:, 1] * 2 - 1; r = np.hypot(x, y)
    if IRIS_FLIP: y = -y
    c = mix(hexc("5a3a2e"), hexc("a07352"), sm(-.75, .05, y)); c = mix(c, hexc("d8b586"), sm(.0, .42, y + .25 * abs(x)))
    c = mix(c, hexc("eed6b0"), sm(.35, .75, y) * sm(.95, .35, abs(x))); c = mix(c, hexc("8a6844"), .55 * np.exp(-((r - .47) / .07) ** 2) * sm(.5, -.1, y))
    return mix(c, hexc("38201b"), sm(.84, .95, r))

EAR = ((410, 478), (420, 458), (433, 450), (447, 460), (457, 475), (461, 487), (455, 500), (463, 503), (459, 518), (470, 540), (468, 550), (450, 541), (430, 525), (421, 505), (410, 478))
IRIS_FLIP = False
LIGHT = np.array([.28, .5, .82]); LIGHT /= np.linalg.norm(LIGHT)

def frag(name, P, N, uv, cal, LIGHT=LIGHT):
    """Colour for the visible points of one mesh. P and N are in model space."""
    lit = sm(-.06, .02, N @ LIGHT - .12)
    if name == "hair":
        c = mix(hexc("1f1e24"), hexc("37363d"), lit); ys = 99.4 + (cal[2] - P[:, 1]) * 2436 * .1518; s, L = uv[:, 0], uv[:, 1]
        c = mix(c, hexc("17161b"), .8 * sm(.80, .93, np.abs(s)) * sm(.02, .10, L))
        az = np.arctan2(P[:, 0], P[:, 2] - cal[3]); tri = lambda x: np.abs((x % 1) * 2 - 1); gap = sm(-.45, .35, np.sin(az * 4.3 + 1)); wob = (tri(az * 3.1) * 5 + tri(az * 7.3 + .3) * 3) * gap
        band = sm(0, .7, ys - (57 + wob * .55)) * sm(0, .7, 57 + 3.2 * gap + wob - ys + 2.4 * gap * tri(az * 19))
        return mix(c, hexc("66646e"), band * lit * .8)
    if name == "mint": return mix(hexc("4f8f82"), hexc("7fc1b0"), sm(-.5, .3, N @ LIGHT))
    if name == "clip": return mix(hexc("8f9099"), hexc("e6e7ec"), lit)
    if name == "Connected_skin":
        c = mix(hexc("eebfae"), hexc("fdebdc"), lit)
        if len(cal) > 4:      # inner ear painted after refs/face/side_bare.jpg
            z0, z1, y0_, y1_, xe = cal[4]; e = np.stack([397 + (P[:, 2] - z0) / (z1 - z0) * 73, 434 + (y1_ - P[:, 1]) / (y1_ - y0_) * 144], 1)
            on = (np.abs(P[:, 0]) > xe) & (e[:, 1] > 430) & (e[:, 1] < 582) & (N[:, 0] * np.sign(P[:, 0]) > -.1)
            d, _ = seg_dist(e, EAR); inside = np.zeros(len(e), bool)
            for (xa, ya), (xb, yb) in zip(EAR[:-1], EAR[1:]): inside ^= ((ya > e[:, 1]) != (yb > e[:, 1])) & (e[:, 0] < (xb - xa) * (e[:, 1] - ya) / (yb - ya + 1e-9) + xa)
            c = np.where((on & inside)[:, None], hexc("dda698"), c); c = mix(c, hexc("4a2422"), on * sm(2.2, 1.2, d))
        doll = sm(.158, .168, cal[2] - P[:, 1]); c = mix(c, mix(hexc("9a9aa4"), hexc("bdbdc6"), lit), doll)
        cx, k, y0 = cal[:3]
        q = np.stack([np.abs(P[:, 0]) * k + 518, 489 - (P[:, 1] - y0) * k], 1); face = (N[:, 2] > .05) & (q[:, 1] < 735) & (q[:, 1] > 380)
        blush = np.exp(-(((q[:, 0] - 625) / 42) ** 2 + ((q[:, 1] - 572) / 30) ** 2)); c = np.where(face[:, None], mix(c, hexc("f7c3ae"), .5 * blush), c)
        for pts, w, col, a in ((((524, 643), (532, 642.6), (540, 643.2), (548, 645)), 1.5, "4a1f1d", 1),):
            d, u = seg_dist(q, pts); s = a * sm(w + .8, w - .4, d / (.35 + .65 * np.sin(np.pi * np.clip(u * .9 + .08, 0, 1)))) * face; c = mix(c, hexc(col), s)
        nose = np.exp(-(((q[:, 0] - 518) / 5) ** 2 + ((q[:, 1] - 574) / 11) ** 2)) * face; return mix(c, hexc("e2a596"), .55 * nose)
    if name.startswith("Sclera"): return mix(hexc("fffefd"), hexc("c6c2d2"), sm(cal[2] + 6 / cal[1], cal[2] + 10 / cal[1], P[:, 1]))
    if name.startswith("Iris"): return iris(uv)
    if name.startswith("Pupil"): return np.tile(hexc("3b2622"), (len(P), 1))
    if name.startswith("Catch"): return np.ones((len(P), 3))
    if name.startswith("Lashes"): return np.tile(hexc("2c1213"), (len(P), 1))
    return np.tile(hexc("2f2f33"), (len(P), 1))

def render(M, yaw, pitch, center, scale, w, h, ss=2):
    W, H = w * ss, h * ss; a, b = np.radians(yaw), np.radians(pitch)
    R = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]]) @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    Z = np.full((H, W), -1e9); ID = np.zeros((H, W), int); img = np.ones((H, W, 3)); buf = {}
    names = list(M)
    for mi, name in enumerate(names):
        m = M[name]; p = (m["v"] - center) @ R.T; X = p[:, 0] * scale * ss + W / 2; Y = H / 2 - p[:, 1] * scale * ss
        T = np.zeros((H, W), int) - 1; B = np.zeros((H, W, 3)); lift = 0 if name == "Connected_skin" else .0004
        for t, (i, j, k) in enumerate(m["f"]):
            x0, x1 = min(X[i], X[j], X[k]), max(X[i], X[j], X[k]); y0, y1 = min(Y[i], Y[j], Y[k]), max(Y[i], Y[j], Y[k])
            if x1 < 0 or y1 < 0 or x0 >= W or y0 >= H: continue
            D = (X[j] - X[i]) * (Y[k] - Y[i]) - (X[k] - X[i]) * (Y[j] - Y[i])
            if abs(D) < 1e-9: continue
            if name == "Connected_skin" and D > 0: continue
            xa, xb, ya, yb = max(int(x0), 0), min(int(x1) + 1, W - 1), max(int(y0), 0), min(int(y1) + 1, H - 1)
            gx, gy = np.meshgrid(np.arange(xa, xb + 1) + .5, np.arange(ya, yb + 1) + .5)
            u = ((gx - X[i]) * (Y[k] - Y[i]) - (X[k] - X[i]) * (gy - Y[i])) / D; v = ((X[j] - X[i]) * (gy - Y[i]) - (gx - X[i]) * (Y[j] - Y[i])) / D
            z = p[i, 2] * (1 - u - v) + p[j, 2] * u + p[k, 2] * v + lift; S = np.s_[ya:yb + 1, xa:xb + 1]
            ok = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (z > Z[S])
            Z[S][ok] = z[ok]; ID[S][ok] = mi + 1; T[S][ok] = t; B[S][ok] = np.stack([1 - u - v, u, v], -1)[ok]
        buf[name] = (T, B)
    for mi, name in enumerate(names):
        s = ID == mi + 1
        if not s.any(): continue
        m = M[name]; F = m["f"][buf[name][0][s]]; bc = buf[name][1][s][..., None]
        g = lambda q: (q[F] * bc).sum(1)
        N = g(m["n"]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        img[s] = frag(name, g(m["v"]), N, g(m["uv"]) if m["uv"] is not None else None, CAL, LIGHT @ R)
    # ink outline from depth steps
    zz = np.where(Z < -1e8, -.5, Z); e = np.zeros((H, W), bool); r = ss
    edge = np.zeros((H, W), bool); edge[r:-r, r:-r] = True
    for dy, dx in ((r, 0), (-r, 0), (0, r), (0, -r)): e |= (np.roll(zz, (dy, dx), (0, 1)) - zz > .012)
    img[e & edge] = hexc("4a2422")
    return img.reshape(h, ss, w, ss, 3).mean((1, 3))

def calibrate(M):
    v = M["Iris_R"]["v"]; c = (v.max(0) + v.min(0)) / 2; v2 = M["Iris_L"]["v"]; c2 = (v2.max(0) + v2.min(0)) / 2
    k = 210 / abs(c[0] - c2[0]); s = M["Connected_skin"]["v"]; axis = c[2] - .055
    e = s[(np.abs(s[:, 0]) > .086) & (np.abs(s[:, 1] - c[1] + .017) < .034) & (np.abs(s[:, 2] - c[2] + .085) < .035)]   # free part of the ears
    z0 = e[:, 2].min()      # the tracing shares the close-up scale, so only the rear edge is taken from the mesh
    return (0, k, c[1], axis, (z0, z0 + 73 / 2436, c[1] - 89 / 2436, c[1] + 55 / 2436, .06))

def views(M, cal, specs, w, h):
    """Render several (yaw, pitch, center, scale) views in parallel."""
    global CAL
    CAL = cal
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex:
        return list(ex.map(render, *zip(*[(M, y, p, np.array(c, float), k, w, h) for y, p, c, k in specs])))

def save(ims, cols, path):
    rows = [np.concatenate(ims[i:i + cols], 1) for i in range(0, len(ims), cols)]
    Image.fromarray((np.concatenate(rows, 0).clip(0, 1) * 255).astype(np.uint8)).save(path)

if __name__ == "__main__":
    src, out = sys.argv[1:3]; M = load(src); cal = calibrate(M); c = (0, cal[2] + .012, .03)
    save(views(M, cal, [(0, 0, c, 1950), (40, 0, c, 1950), (90, 0, c, 1950), (25, -22, c, 1950)], 640, 640), 2, out)
