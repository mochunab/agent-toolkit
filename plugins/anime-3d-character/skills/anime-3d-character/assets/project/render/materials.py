"""Paint for every material. Each function gets the visible points and returns their colour.

Context keys: P position, N normal, V normal seen from the camera, uv, pid, L light, sh cast shadow 0..1,
cal calibration from body/toon.py, back (True where the inside of a surface is seen).
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import character
PX = character.PX
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255
def mix(a, b, t): t = np.asarray(t)[..., None]; return np.asarray(a) * (1 - t) + np.asarray(b) * t
rnd = lambda i, k=0.: np.modf(np.abs(np.sin(np.floor(i) * 127.1 + k * 311.7) * 43758.5453))[0]
def noise(x, k=0.): i = np.floor(x); f = x - i; f = f * f * (3 - 2 * f); return rnd(i, k) * (1 - f) + rnd(i + 1, k) * f
tri = lambda x: np.abs(np.mod(x, 1) * 2 - 1)
CLOSE = 2436 * .1518                      # sheet pixels per metre
sheet = lambda c: 99.4 + (c["cal"][2] - c["P"][:, 1]) * CLOSE
dot = lambda c: c["N"] @ c["L"]

def seg(P, pts):
    d = np.full(len(P), 1e9); u = np.zeros(len(P)); N = len(pts) - 1
    for i in range(N):
        a, b = np.array(pts[i], float), np.array(pts[i + 1], float); t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        q = np.linalg.norm(P - (a + t[:, None] * (b - a)), axis=1); m = q < d; d[m] = q[m]; u[m] = (i + t[m]) / N
    return d, u

# ---------------------------------------------------------------- hair
def gloss(az, ys, yc, amp, keep, k):
    """Hand-cut highlights: loose clusters built from strands of uneven length, pointed at both ends."""
    x = az * 3.3 + .5 * np.sin(az * 2.3 + k); i = np.floor(x); t = x - i; size = .5 + .5 * rnd(i, k + 2); env = np.clip(1 - (np.abs(t - .5) / (.5 * size)) ** 2, 0, 1)
    y0 = yc + 5 * (rnd(i, k + 1) - .5) + 5 * (t - .5) * (rnd(i, k + 5) - .5); up = dn = 0.
    for f, a in ((9.5, 1.), (21., .7)):
        z = az * f + k * 3; n = np.floor(z); p = 1 - np.abs(2 * (z - n) - 1); up = np.maximum(up, a * rnd(n, k + 6) * p ** .8); dn = np.maximum(dn, a * rnd(n, k + 7) * p ** .8)
    up, dn = amp * env ** .7 * (.20 + .55 * up) - .4, amp * env ** .7 * (.10 + 1.5 * dn) - .4
    return sm(-.3, .3, ys - y0 + up) * sm(-.3, .3, y0 + dn - ys) * (up + dn > .2) * (rnd(i, k) < keep)
def curve(pts, n=8):
    p = np.array(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]; a, b, d, e = p[i - 1:i + 3]; out.append(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t ** 2 + (3 * b - a - 3 * d + e) * t ** 3))
    return np.vstack(out + [p[-2:-1]])
def hair(c):
    s, l = c["uv"].T; pid = c["pid"]; ys = sheet(c); az = np.arctan2(c["P"][:, 0], -(c["P"][:, 2] - c["cal"][3]))
    j = rnd(pid, 9.); fine = noise(s * 9 + pid * 17.3 + l * 1.5, 1.); wide = noise(s * 2.6 + pid * 5.1 + l * .8, 2.)
    lit = sm(-.12, .22, dot(c) + .16 * (wide - .5)) * (1 - .75 * c["sh"])
    col = mix(hexc("1c1b21"), hexc("34333b"), lit); col = mix(col, hexc("403f49"), .55 * lit * sm(.55, .95, wide) * sm(.0, .35, l)); col = mix(col, hexc("17161b"), .5 * sm(.70, .93, fine) * sm(.03, .2, l))
    col = mix(col, hexc("131217"), .55 * sm(.72, 1., np.abs(s)) * sm(.04, .25, l)); col = col * (1 + .06 * (j - .5))[:, None]
    g = gloss(az, ys, 63.5, 7.6, .95, 1.) + .5 * gloss(az * 1.2, ys, 176, 7, .5, 6.) * (np.abs(az) < 1.5)
    streak = .75 + .25 * sm(.25, .45, fine); return mix(col, hexc("74747f"), np.clip(g, 0, 1) * streak * sm(.15, .6, lit) * ~c["back"]) if not NAPE else nape(c, mix(col, hexc("74747f"), np.clip(g, 0, 1) * streak * sm(.15, .6, lit) * ~c["back"]), az, ys)
NAPE = True
def nape(c, col, az, ys): return mix(col, mint(dict(c, uv=np.stack([az * 6, ys * 0], 1))), (c["pid"] == 0) * sm(98, 106, ys) * (np.abs(az) < 1.1))
def mint(c):
    s, l = c["uv"].T; pid = c["pid"]; fine = noise(s * 7 + pid * 11.3 + l, 3.); wide = noise(s * 2 + pid * 3.7, 4.); ys = sheet(c)
    col = mix(hexc("8cc9b9"), hexc("6eae9e"), sm(.45, .75, wide)); col = mix(col, hexc("4d8c7f"), .8 * sm(.78, .93, fine)); col = mix(col, hexc("447c72"), .75 * sm(122, 108, ys)); return mix(col, hexc("4d8a7f"), .55 * c["sh"])

def strand(root, tip, sheen, glow, gain=1., ambient=.42):
    """Single hairs: a soft body light, a sharp pale reflection and a wide coloured one, for a key, a rim and a sky light."""
    root, tip, sheen, glow = map(hexc, (root, tip, sheen, glow))
    def fn(c):
        P, T, V, pid = c["P"], c["N"], c["view"], c["pid"]; dep, l = np.clip(c["uv"].T, 0, 1); ey, ax = c["cal"][2:4]; j, j2, j3 = rnd(pid, 3.), rnd(pid, 5.), rnd(pid, 8.)
        n = np.stack([P[:, 0], np.maximum(0, P[:, 1] - ey - .066) * 1.1, P[:, 2] - ax], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        T = np.where((T[:, 1] > 0)[:, None], -T, T); up = np.array([0, 1., 0]); right = np.cross(up, V); right /= np.linalg.norm(right); high = np.cross(V, right); open_ = 1 - .72 * c["sh"]; ao = (.30 + .70 * dep ** .8) ** (.42 / ambient)
        out = mix(root, tip, l ** 1.5)*(.75 + .5 * j)[:, None]; body = 0.; a = b = 0.
        def lobe(H, shift, p): t = T + n * shift[:, None]; t /= np.linalg.norm(t, axis=1, keepdims=True); return np.maximum(1 - (t @ H) ** 2, 0) ** (p / 2)
        for L, power, sh in ((c["L"], 1., open_), (.55 * high - .75 * V + .55 * right, .55, 1.), (high * .9 + .35 * V - .3 * right, .55, .5 + .5 * open_)):
            L = L / np.linalg.norm(L); H = L + V; H /= np.linalg.norm(H) + 1e-9; face = sm(-.25, .65, n @ L); body = body + power * sh * face * np.sqrt(np.maximum(1 - (T @ L) ** 2, 0))
            a = a + power * sh * face * lobe(H, -.10 + .16 * (j2 - .5), 190.); b = b + power * sh * face * lobe(H, .14 + .22 * (j3 - .5), 34.)
        out = out * (ambient + .95 * body)[:, None] + glow * (b * (.35 + .65 * j))[:, None] * .21 * gain + sheen * (a * (.15 + 1.1 * j3 ** 2))[:, None] * .62 * gain
        return np.clip(out * ao[:, None], 0, 1)
    return fn
def scalp(c):
    ys = sheet(c); az = np.arctan2(c["P"][:, 0], -(c["P"][:, 2] - c["cal"][3])); return mix(np.tile(hexc("0d0c10"), (len(ys), 1)), hexc("4d9382"), sm(70, 84, ys) * (np.abs(az) < 1.52))

# ---------------------------------------------------------------- skin and face
DOLL = False                               # True paints the body below the neck as a grey mannequin
RIM = curve(((406, 500), (408, 474), (420, 455), (438, 449), (453, 462), (459, 484), (455, 503))); BOWL = curve(((426, 482), (438, 474), (446, 490), (446, 510), (454, 530)))
LID = curve(((598, 513), (610, 520), (626, 523), (642, 521), (652, 516)))
def skin(c):
    P, cal = c["P"], c["cal"]; k, ey, ax = cal[1], cal[2], cal[3]; ys = sheet(c)
    q = np.stack([np.abs(P[:, 0]) * k + 518, 489 - (P[:, 1] - ey) * k], 1); face = sm(ax - .01, ax + .02, P[:, 2]) * sm(748, 728, q[:, 1]) * sm(-.62, -.35, c["N"][:, 1])
    ball = np.stack([P[:, 0] * .8, (P[:, 1] - ey + .02) * .45, P[:, 2] - ax + .02], 1); ball /= np.linalg.norm(ball, axis=1, keepdims=True); d = (ball @ c["L"]) * face + dot(c) * (1 - face)
    lit = sm(-.03, .05, d - .06 + .12 * face); neck = sm(690, 750, q[:, 1]) * sm(190, 178, ys)
    shade = mix(hexc("f1c2b2"), hexc("dfa093"), neck); col = mix(hexc("fdeadb"), hexc("fae0d0"), neck * .6)
    col = mix(col, hexc("f7cbb9"), .45 * sm(.55, .05, c["V"][:, 2])); col = mix(shade, col, lit * (1 - c["sh"] * (1 - .45 * face) * (1 - face * sm(500, 560, q[:, 1]))))
    front = face * sm(.0, .2, c["N"][:, 2]); g = lambda x, y, a, b: np.exp(-(((q[:, 0] - x) / a) ** 2 + ((q[:, 1] - y) / b) ** 2)) * front
    col = mix(col, hexc("f6b8a4"), .42 * g(628, 574, 40, 27)); col = mix(col, hexc("efb3a0"), .35 * g(612, 452, 52, 13)); col = mix(col, hexc("f0b29f"), .3 * g(690, 505, 16, 22)); col = mix(col, hexc("f3b9a7"), .30 * g(518, 662, 20, 7)); col = mix(col, hexc("fff6ee"), .7 * g(518, 652, 9, 3.2))
    x = P[:, 0] * k; nose = (x > -1.5) & (x < 8.5) & (q[:, 1] > 555) & (q[:, 1] < 586); tipx = np.clip((q[:, 1] - 555) / 14, 0, 1) * np.clip((586 - q[:, 1]) / 8, 0, 1) * 8; col = mix(col, hexc("eeb4a5"), .75 * nose * sm(.8, -.4, x - tipx) * front)
    d1, u = seg(np.stack([x, q[:, 1]], 1), ((-2.6, 573), (-3, 580), (-2, 586))); col = mix(col, hexc("6b3a35"), sm(1.5, .5, d1 / np.maximum(np.sin(np.pi * np.clip(u, .04, .96)), .2)) * front)
    d2, u = seg(q, ((519, 643.4), (526, 642.6), (534, 642.4), (542, 643.4), (549, 645.4))); w = 1.7 * np.interp(u, [0, .25, .8, 1], [.25, .75, 1, .35]); col = mix(col, hexc("4a1f1d"), sm(w + .5, w - .5, d2) * front)
    z0, z1, y0, y1, xe = cal[4]; e = np.stack([397 + (P[:, 2] - z0) / (z1 - z0) * 73, 434 + (y1 - P[:, 1]) / (y1 - y0) * 144], 1); on = (np.abs(P[:, 0]) > xe) * sm(.05, .25, c["N"][:, 0] * np.sign(P[:, 0])) * sm(470, 460, e[:, 0]) * sm(560, 545, e[:, 1])
    if on.any():
        for pts, w, h, a in ((BOWL, 9, "eeb0a0", .8), (RIM, 1.5, "a8604f", .8), (BOWL, 1.2, "b46c5c", .7)):
            dd, u = seg(e, pts); col = mix(col, hexc(h), a * on * sm(w + 1.2, w - .8, dd / (.35 + .65 * np.sin(np.pi * np.clip(u, .03, .97)))))
    d3, u = seg(q, LID); col = mix(col, hexc("6d4038"), .8 * sm(1.5, .4, d3 / (.3 + .7 * np.sin(np.pi * np.clip(u, .02, .98)))) * front)
    low = PX["chin_y"] + (cal[4][4] * 0 + character.BODY["chin_y"] - P[:, 1]) * PX["per_metre"]; col = mix(col, mix(hexc("17161b"), hexc("26252b"), lit * (1 - c["sh"])), (low > 296) * (low < 386) * (np.abs(P[:, 0]) < .2))      # plain shorts under the skirt
    col = mix(col, mix(hexc("211f2a"), hexc("343340"), lit * (1 - c["sh"])), (low > 152) * (low < 262) * (np.abs(P[:, 0]) < .14))      # the top continues under the open collar
    if DOLL: col = mix(col, mix(hexc("9a9aa4"), hexc("bdbdc6"), lit * (1 - c["sh"])), sm(159, 163, ys))
    return col
def sclera(c):
    q = (c["P"][:, 1] - c["cal"][2]) * c["cal"][1]; return mix(hexc("fffdfb"), hexc("bdb6c9"), .9 * sm(4, 17, q) + .12 * sm(6, -20, q))
def iris(c):
    x, y = c["uv"].T * 2 - 1; r = np.hypot(x, y); a = np.arctan2(y, x)
    if FLIP: y = -y
    col = mix(hexc("4c2f25"), hexc("8d6547"), sm(-.85, -.1, y)); col = mix(col, hexc("c79f6b"), sm(-.15, .4, y + .2 * np.abs(x))); col = mix(col, hexc("f0d9a6"), sm(.3, .85, y) * sm(1., .35, np.abs(x)))
    ray = noise(a * 9 + 40, 5.); col = mix(col, hexc("6a4630"), .35 * sm(.55, .8, ray) * sm(.35, .6, r)); col = mix(col, hexc("fbeabf"), .5 * sm(.7, .9, noise(a * 7 + 11, 6.)) * sm(.45, .6, r) * sm(.0, .4, y))
    col = mix(col, hexc("5b3a29"), .7 * np.exp(-((r - .46) / .055) ** 2) * sm(.6, -.2, y)); col = mix(col, hexc("2d1815"), sm(.83, .93, r)); col = mix(col, hexc("2a1613"), .75 * sm(-.35, -.8, y)); side = np.sign(c["P"][:, 0]); e = (c["P"][:, 0] - side * .0432) / .0122
    for ex, ey, w, h in ((-.36, -.36, .21, .25), (.36, .44, .11, .12)): col = mix(col, hexc("ffffff"), sm(1.08, .92, np.hypot((e - ex) / w, (y - ey) / h)))
    return col
FLIP = False
flat = lambda h: (lambda c: np.tile(hexc(h), (len(c["P"]), 1)))
def lash(c): q = np.abs(c["P"][:, 0]) * c["cal"][1]; return mix(hexc("1d0c0e"), hexc("5b2a22"), .8 * sm(150, 185, q))

# ---------------------------------------------------------------- cloth and small parts
def cloth(base, shade, light=None, streak=0., detail=None, cut=(-.02, .06), up=.0):
    """Two-tone fabric with a soft light plane. detail(c, colour, lit) may add prints and seams."""
    b, s, h = hexc(base), hexc(shade), hexc(light or base)
    def fn(c):
        d = dot(c) + up; lit = sm(*cut, d) * (1 - c["sh"]); col = mix(s, b, lit); col = mix(col, h, .8 * sm(.72, .84, d) * lit)
        if detail: col = detail(c, col, lit)
        return np.where(c["back"][:, None], col * .72, col)
    return fn
def metal(c): t = c["V"][:, 1] * .8 + c["V"][:, 0] * .3; col = mix(hexc("7d7e88"), hexc("d4d5dc"), sm(-.3, .2, t)); return mix(col, hexc("ffffff"), sm(.35, .5, t))

EYE = dict(line=0, casts=0)
MATS = {
    "skin": dict(fn=skin, cull=1, gap=.007, ink="5a2c28", unshadowed_by=("lash", "brow", "sclera", "iris")),
    "sclera": dict(fn=sclera, **EYE), "iris": dict(fn=iris, **EYE), "pupil": dict(fn=flat("25120f"), **EYE), "catch": dict(fn=flat("ffffff"), **EYE),
    "lash": dict(fn=lash, **EYE), "brow": dict(fn=flat("2a292e"), **EYE),
    "hair": dict(fn=hair, gap=.0022, ink="0e0d11", bias=.010), "mint": dict(fn=mint, gap=.003, ink="2f5f56", bias=.012), "clip": dict(fn=metal, ink="26252b", gap=.002),
    "fiber": dict(fn=strand("1a191d", "242328", "cfd0d8", "5a5760"), line=0, bias=.0035), "mintfiber": dict(fn=strand("5fae9d", "86cfbe", "eafff9", "9fe6d6", .6, .62), line=0, bias=.006), "scalp": dict(fn=scalp, line=0),
}
LIST = list(MATS.values()); INDEX = {k: i for i, k in enumerate(MATS)}
def add(name, **kw): MATS[name] = kw; LIST.append(kw); INDEX[name] = len(LIST) - 1
add("mouth", fn=lambda c: mix(hexc("4e1a22"), hexc("93404a"), sm(.045, .076, c["P"][:, 2])), **EYE); add("socket", fn=sclera, **EYE); add("lidline", fn=skin, **EYE); add("lipline", fn=flat("3b1a1b"), **EYE); add("teeth", fn=flat("fff9f5"), **EYE); add("tongue", fn=lambda c: mix(hexc("b9555c"), hexc("e58a88"), sm(.050, .066, c["P"][:, 2])), **EYE)
