"""Hair: closed thick locks laid on an envelope measured from the character sheet.

Units: sheet pixels of refs/sheet.jpg are converted to metres. The envelope gives the outer
hair surface for a sheet height y and an azimuth a (0 = back, +-90 = sides, 180 = front, + = her left).
"""
import numpy as np

FINE = False                        # True adds thin strands to the solid locks
SHEET = 1 / (2436 * .1518)          # metres per sheet pixel
CLOSE = .1518                       # sheet pixels per close-up pixel (refs/face/front_hair.jpg)
EYE = 99.4                          # sheet y of eye level
ZC = 658                            # sheet x (side view) of the envelope axis
CHIN_X = 690
prof = lambda pts: (np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float))
HW = prof([(36, 0), (38, 13.6), (42, 21.6), (50, 29.6), (60, 35.6), (70, 39), (80, 41), (92, 42), (104, 42.6), (116, 43), (128, 44.5), (140, 47), (150, 49.5), (165, 52), (200, 56), (250, 60), (290, 56)])
ZB = prof([(36, 0), (38, 14), (42, 23.2), (50, 32), (60, 38), (80, 43), (100, 44), (140, 49), (180, 56), (220, 65), (250, 71), (290, 74)])
ZF = prof([(36, 0), (38, 13.8), (42, 22.6), (50, 31), (60, 39.5), (70, 43), (80, 45), (95, 45), (130, 37), (170, 43), (200, 48), (240, 50), (290, 50)])
def at(p, y):
    """Smooth profile lookup: cubic Hermite in sqrt(y), so the crown stays round."""
    x = np.sqrt(np.maximum(p[0] - 36, 0)); q = np.sqrt(np.clip(np.asarray(y, float), 36, p[0][-1]) - 36); m = np.gradient(p[1], x)
    i = np.clip(np.searchsorted(x, q, side="right") - 1, 0, len(x) - 2); h = x[i + 1] - x[i]; t = (q - x[i]) / h
    return (2 * t ** 3 - 3 * t ** 2 + 1) * p[1][i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (3 * t ** 2 - 2 * t ** 3) * p[1][i + 1] + (t ** 3 - t ** 2) * h * m[i + 1]

class Envelope:
    def __init__(s, chin, eye_y, skin_dist=None, clear=.022):
        """clear is the room kept between the chest and the hanging front locks, for the jacket."""
        s.chin, s.eye, s.zf, s.clear = chin, eye_y, ZF, None
        if skin_dist is not None:
            ys = np.arange(36, 291, 6.); d = np.max([np.nan_to_num(skin_dist(s.y(ys), np.full(len(ys), np.radians(a)))) * np.cos(np.radians(180 - a)) for a in (140, 150, 160)], 0)
            need = np.where((ys > 165) & (ys < 262), (d + clear) / SHEET, 0); b = np.maximum(at(ZF, ys), need)
            i = np.arange(len(ys)); b = np.where(ys > 130, np.max([b - 5 * 0] + [np.interp(i, i, b)], 0), b)
            for k in range(3): b[16:-1] = np.maximum(b[16:-1], (b[15:-2] + b[17:]) / 2)
            s.zf = (ys, b)
    def y(s, ys): return s.eye - (ys - EYE) * SHEET
    def point(s, ys, a, off=0.):
        """ys sheet height, a azimuth in radians, off metres outward."""
        ys, a = np.broadcast_arrays(np.asarray(ys, float), np.asarray(a, float))
        def raw(ys, a):
            c = np.cos(a); x = at(HW, ys) * np.sin(a); z = np.where(c > 0, -at(ZB, ys) * c, -at(s.zf, ys) * c)
            return np.stack([x * SHEET, s.y(ys), (ZC - CHIN_X + z) * SHEET + s.chin[2]], -1)
        P = raw(ys, a); e = 1e-3
        n = np.cross(raw(ys, a + e) - raw(ys, a - e), raw(ys + .05, a) - raw(ys - .05, a)); l = np.linalg.norm(n, axis=-1, keepdims=True)
        n = np.where(l > 1e-12, n / np.maximum(l, 1e-12), [0, 1, 0])
        axis = np.array([0, s.y(75), (ZC - CHIN_X) * SHEET + s.chin[2]])
        rad = P - axis; rad[..., 1] = np.where(ys < 75, rad[..., 1], 0)
        n = np.where((n * rad).sum(-1, keepdims=True) < 0, -n, n)
        n = np.where((ys < 36.7)[..., None], [0, 1, 0], n)
        return P + n * np.asarray(off)[..., None], n
    def azimuth(s, P):
        ys = EYE + (s.eye - P[..., 1]) / SHEET; x = P[..., 0] / SHEET; z = (P[..., 2] - s.chin[2]) / SHEET - (ZC - CHIN_X)
        ys = np.maximum(ys, 36.05)
        return ys, np.arctan2(x / np.maximum(at(HW, ys), 1), -z / np.maximum(np.where(z < 0, at(ZB, ys), at(s.zf, ys)), 1))

def smooth(ctrl, n, env):
    """Catmull-Rom through control rows, resampled evenly by length on the envelope."""
    c = np.asarray(ctrl, float); p = np.vstack([2 * c[0] - c[1], c, 2 * c[-1] - c[-2]]); out = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]; a, b, d, e = p[i - 1:i + 3]
        out.append(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t ** 2 + (3 * b - a - 3 * d + e) * t ** 3))
    q = np.vstack(out + [c[-1:]]); q[:, 0] = np.maximum(q[:, 0], 36.05); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(env.point(q[:, 0], np.radians(q[:, 1]))[0], axis=0), axis=1))]
    s = L[-1] * np.linspace(0, 1, n) ** (1.6 if q[0, 0] < 45 else 1); return np.stack([np.interp(s, L, q[:, i]) for i in range(q.shape[1])], 1)

def lock(env, path, half, thick, off=0., n=26, ridge=.25, tip=.55, root=.45, m=7, bow=0.):
    """Closed lock. path rows are (sheet y, azimuth in degrees). half and thick in metres."""
    n = int(n * 1.35); c = smooth(path, n, env); u = np.linspace(0, 1, n) ** (1.6 if path[0][0] < 45 else 1); a = np.radians(c[:, 1])
    seat = np.interp(c[:, 0], [36, 40], [off - .002, off]); C, N = env.point(c[:, 0], a, seat)   # roots sit under the cap
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    B = np.cross(N, T); B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-12
    w = half * np.interp(u, [0, .25, tip, 1], [root, 1, 1, 0]); taper = np.where(u > tip, np.clip(1 - np.clip((u - tip) / (1 - tip), 0, 1) ** 1.35, 0, 1) ** .8, 1)
    w = half * np.interp(u, [0, .22], [root, 1]) * taper; w = np.maximum(w, .0004); h = np.maximum(thick * np.interp(c[:, 0], [36, 46], [.55, 1]) * taper ** .8, .0003)
    lat = np.linspace(-1, 1, m); rows = []
    for i in range(n):
        q = C[i] + B[i] * (lat * w[i])[:, None]; ys, az = env.azimuth(q)
        if c[i, 0] < 36.8: base, nn = q, np.tile(N[i], (m, 1))
        else: base, nn = env.point(ys, az, seat[i])
        prof_ = np.interp(lat, [-1, ridge, 1], [0, 1, 0]); prof_ = .5 * prof_ + .5 * (1 - lat ** 2)
        lift = bow * np.sin(np.pi * u[i]) if bow else 0
        top = base + nn * (h[i] * prof_ + lift)[:, None]; bot = base[1:-1] - nn[1:-1] * (h[i] * .55 * (1 - lat[1:-1] ** 2) - lift)[:, None]
        rows.append(np.vstack([top, bot[::-1]]))
    return close(env, rows, m, off, u)

def close(env, rows, m, off, u, ahead=False):
    """Rows of a tube (m points on top, m - 2 below) to a closed mesh that rests on the jacket.
    ahead=True slides it forward only, so its outline from the front stays."""
    n = len(rows); lat = np.linspace(-1, 1, m)
    if ahead and env.clear is not None:
        Q = np.array(rows); go = np.zeros(n)
        for _ in range(12):
            need = np.maximum(.003 + .4 * max(0, off) - env.clear(Q + go[:, None, None] * [0, 0, 1.])[0].min(1), 0); go += 1.2 * need
        z = Q[..., 2].mean(1); low = z + go; p = low.copy()
        for _ in range(60): p = np.maximum(np.convolve(np.pad(p, 1, mode="edge"), [.33, .34, .33], "valid"), low)
        for _ in range(25): p = np.convolve(np.pad(p, 1, mode="edge"), [.33, .34, .33], "valid")
        go = np.where(Q[..., 1].mean(1) < env.y(112), np.maximum(p, low - .002) - z, 0); go = np.convolve(np.pad(go, 3, mode="edge"), np.ones(7) / 7, "valid")
        rows = list(Q + go[:, None, None] * [0, 0, 1.])
    elif env is not None and env.clear is not None:       # rest on the jacket: move whole sections out, evenly along the lock
        Q = np.array(rows); d, nn = env.clear(Q); need = np.maximum(0, .002 + .4 * max(0, off + .018) - d.min(1)); j = d.argmin(1); go = nn[np.arange(n), j]
        for _ in range(70): need = np.maximum(need, np.convolve(np.pad(need, 1, mode="edge"), [.33, .34, .33], "valid")); go = (np.pad(go, ((1, 0), (0, 0)), mode="edge")[:-1] + go + np.pad(go, ((0, 1), (0, 0)), mode="edge")[1:]) / 3
        if need.max() > 0: rows = list(Q + (go * need[:, None])[:, None])
    k = 2 * m - 2; V = np.vstack(rows); F = []
    for i in range(n - 1):
        for j in range(k): F.append([i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j])
    for r, flip in ((0, False), (n - 1, True)):      # quad caps
        b = r * k
        for j in range(m - 1):
            q = [b + j, b + j + 1, b + (k - j - 1) % k if j + 1 < m - 1 else b + j + 1, b + (k - j) % k]
            q = [x for i, x in enumerate(q) if x not in q[:i]]
            if len(q) >= 3: F.append(q[::-1] if not flip else q)
    side = np.r_[lat, lat[1:-1][::-1]]
    UV = np.stack([np.tile(side, n), np.repeat(u, k)], 1)
    return V, F, UV

def back(*pts):
    """Path for back hair: the azimuth narrows below the neck so the hair falls behind the shoulders."""
    return [(y, a * np.interp(y, [108, 135, 155, 235, 290], [1, .80, .66, .62, .52])) for y, a in pts]

def front(px, py):
    """Close-up drawing pixel to (sheet y, azimuth) on the front of the envelope."""
    ys = EYE + (py - 489) * CLOSE; x = (px - 518) * CLOSE
    return ys, np.degrees(np.pi - np.arcsin(np.clip(x / max(at(HW, ys), 1e-3), -1, 1)))
def path(*pts):
    r = [front(*p) for p in pts]; out = [r[0]]
    for y, a in r[1:]:
        while a - out[-1][1] > 180: a -= 360
        while a - out[-1][1] < -180: a += 360
        out.append((y, a))
    return out

def cap(env, skin_dist, n=120, m=26, lift=(.0078, .005, -.004), rim=(120, 119, 124, 123, 112, 96, 98, 97, 90, 76, 70, 66)):
    """Closed scalp shell. It follows the envelope on top and meets the skull at the hairline."""
    a = np.linspace(-180, 180, n, endpoint=False); edge = np.interp(np.abs(a), [0, 45, 60, 72, 82, 89, 95, 104, 114, 130, 150, 180], rim)
    V, F = [], []
    for i in range(m):
        t = i / (m - 1); ys = 36.1 + (edge - 36.1) * t ** 2
        P, N = env.point(ys, np.radians(a), np.interp(ys, [39, 47, 58], lift)); ax = np.array([0, 0, (ZC - CHIN_X) * SHEET + env.chin[2]])
        if t > .55:
            d = skin_dist(P[:, 1], np.radians(a)); r = np.hypot(P[:, 0], P[:, 2] - ax[2]); ok = np.isfinite(d); pull = np.interp(np.abs(a), [42, 58], [0, 1])
            want = np.maximum(r + ((t - .55) / .45) ** 1.5 * (d + .002 - r), d + .002)
            s = np.where(ok, pull * (want - r) / np.maximum(r, 1e-6), 0)
            P = P + np.stack([P[:, 0] * s, 0 * s, (P[:, 2] - ax[2]) * s], 1)
        V.append(P)
    for i in range(m - 1):
        for j in range(n): F.append([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j])
    V = np.vstack(V); c = len(V); V = np.vstack([V, V[:n].mean(0) + [0, .0006, 0]])
    F += [[c, (j + 1) % n, j] for j in range(n)]; return V, F, np.stack([np.zeros(c + 1), np.r_[np.repeat(np.linspace(0, .4, m), n), 0]], 1)

def strands(env, out, path, w, rng, count=2, start=.45, spread=3.2, off=-.0015, thick=.0035):
    """Thin locks that leave a parent near its tip. Each starts buried under the parent and drifts to one side."""
    if not FINE: return
    P = np.array(path, float); y0, y1 = P[0, 0], P[-1, 0]
    for i in range(count):
        side = (-1) ** i; b = y0 + (y1 - y0) * (start + .2 * rng.random()); e = y1 + (y1 - b) * rng.uniform(-.22, .0); ys = np.linspace(b, e, 5); az = np.interp(ys, P[:, 0], P[:, 1]); t = np.linspace(0, 1, 5)
        az = az + side * spread * (.35 + .9 * t ** 1.7) * rng.uniform(.7, 1.25); out.append(lock(env, list(zip(ys, az)), w * rng.uniform(.55, .85), thick, off + .002 * rng.random(), n=20, tip=.22, root=.12, m=5, ridge=.3 * side))

def build(env, skin_dist):
    """Returns {part: [(V, F, UV), ...]} with parts hair, mint and clip."""
    import front as front_hair
    H, M, K = [], [], []; rng = np.random.default_rng(7); r2 = np.random.default_rng(3)
    H.append(cap(env, skin_dist, rim=(100, 100, 100, 100, 100, 94, 96, 96, 90, 76, 70, 66)))
    # back: a wide under layer, then the visible layer, then a few thin breaks in the outline
    for i, a in enumerate(np.linspace(-78, 78, 9)):
        H.append(lock(env, back((36.15, a), (60, a * .95), (90, a * .84), (118, a * .86), (165, a * 1.02), (190, a), (240, a * .93), (274 + 6 * np.cos(i * 2.1), a * .88)), .030, .007, -.007, n=30, tip=.78, ridge=.1))
    for i, a in enumerate(np.linspace(-72, 72, 11)):
        end = 290 - 20 * (abs(a) / 72) ** 2 + rng.uniform(-6, 3); d = rng.uniform(-5, 5)
        q = back((36.1, a), (55, a), (100, a + d * .3), (170, a + d), (230, a * .96 + d), (end, a * .84 + d * 1.6)); H.append(lock(env, q, .024 if i % 2 else .020, .010, .001 + .002 * (i % 2), n=36, tip=.70, ridge=(-1) ** i * .35))
        strands(env, H, q, .021, r2, 2, .42, 4.2, .003)
    for a, e, w in ((-60, 283, .010), (-24, 294, .011), (30, 292, .011), (64, 281, .010)):
        H.append(lock(env, back((90, a), (150, a + 2), (220, a), (e, a - np.sign(a) * 5)), w, .006, .003, n=28, tip=.62, root=.06))
    # sides: combed over the top of the ear, then hanging behind it
    for s in (-1, 1):
        for q, w, o in (
            (((36.1, 100), (55, 99), (75, 90), (92, 80), (107, 78), (121, 79), (131, 75), (142, 63), (155, 52), (185, 45), (225, 42), (272, 38)), .0190, .0012),
            (((36.1, 116), (52, 116), (68, 109), (82, 97), (96, 85), (107, 84), (120, 86), (130, 83), (141, 70), (153, 57), (180, 51), (215, 49), (260, 44)), .0165, .0024),
            (((36.1, 126), (50, 127), (64, 122), (76, 111), (87, 98), (97, 90), (108, 86)), .0140, .0006),
        ): H.append(lock(env, [(y, s * a) for y, a in q], w, .007, o, n=34, tip=.62, ridge=.3 * s))
        H.append(lock(env, [(y, s * a) for y, a in ((92, 76), (110, 78), (126, 78), (142, 75), (156, 66), (166, 56))], .0028, .003, .002, n=26, tip=.35, root=.1, bow=.019))      # loose strand
    # mint under layer
    for i, a in enumerate(np.linspace(-84, 84, 14)):
        M.append(lock(env, back((70 + 24 * (abs(a) > 45), a * .90), (98, a * .84), (125, a * .84), (165, a * .98), (190, a), (235, a * .96), (270 + 5 * np.cos(i * 1.7), a * .92)), .020, .005, -.018, n=26, tip=.75))
    f, K = front_hair.build(env, skin_dist); H += f
    return {"hair": H, "mint": M, "clip": K}
