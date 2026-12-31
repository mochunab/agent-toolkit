"""Realistic hair: tens of thousands of single strands on the same envelope as hair.py.

Every clump follows one guide path. Its strands spread over the clump width at the root, gather into a few
finer clumps towards the tip and end at different lengths. A strand is a centre line; the studio turns it
into a ribbon that faces the camera. uv holds (depth in the hair 0 inner .. 1 outer, position along the strand).
"""
import numpy as np
import hair
from hair import back, path
NODES = 30
ease = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

def clump(env, guide, half, count, rng, depth=(-.006, .003), gather=.75, tail=.22, subs=5, start=.16, wave=.0022, width=.0002, narrow=.45, sink=.007, root=1., hold=.18):
    """Strands around one guide. Returns centre points (count, NODES, 3), depth 0..1 and half widths."""
    g = hair.smooth(guide, 64, env); a = np.radians(g[:, 1]); C, N = env.point(g[:, 0], a, 0.)
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; B = np.cross(N, T); B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-12
    for i in range(1, len(B)):
        if B[i] @ B[i - 1] < 0: B[i] = -B[i]
    s = rng.uniform(-1, 1, count); d = rng.uniform(0, 1, count); k = rng.integers(0, subs, count); sc = np.linspace(-1, 1, subs + 2)[1:-1] + rng.uniform(-.25, .25, subs); send = 1 - tail * rng.random(subs)
    t0 = start * rng.random(count) ** 1.5; t1 = np.clip(send[k] * (1 - .16 * rng.random(count) ** 1.6), t0 + .2, 1); u = np.linspace(0, 1, NODES)
    t = t0[:, None] + (t1 - t0)[:, None] * u; pull = gather * ease(hold, 1, t) ** 1.2 * rng.uniform(.65, 1.1, count)[:, None]
    lat = s[:, None] * (1 - pull) + sc[k][:, None] * pull; W = half * (root + (1 - root) * ease(0, .3, t)) * (1 - narrow * ease(max(.5, hold), 1, t)); ph, fr = rng.uniform(0, 6.28, subs), rng.uniform(3, 6.5, subs)
    off = lat * W + wave * ease(.1, .7, t) * np.sin(ph[k][:, None] + fr[k][:, None] * t) + .00055 * ease(.1, .6, t) * np.sin(rng.uniform(0, 6.28, count)[:, None] + rng.uniform(6, 15, count)[:, None] * t)
    fly = rng.random(count) < .025; off = off + (fly * rng.normal(0, .0065, count))[:, None] * ease(.25, 1, t) ** 1.5
    x = t * 63; i = np.clip(x.astype(int), 0, 62); f = (x - i)[..., None]; Q = C[i] * (1 - f) + C[i + 1] * f + (B[i] * (1 - f) + B[i + 1] * f) * off[..., None]
    lay = depth[0] + (depth[1] - depth[0]) * d + 0; lay = lay[:, None] + (fly * rng.uniform(0, .006, count))[:, None] * ease(.15, .5, t) - sink * (1 - ease(0, .16, u))[None] * (t0 > .004)[:, None] + .0012 * np.sin(ph[k][:, None] * 2 + 5 * t) * ease(.2, .6, t)
    ys, az = env.azimuth(Q); P, nn = env.point(ys, az, lay); top = ys < 36.9; P = np.where(top[..., None], Q + [0, 1, 0] * lay[..., None], P)
    if env.clear is not None:       # rest on the jacket and keep the order of the layers
        dist, out = env.clear(P); need = np.maximum(0, .0015 + .35 * np.maximum(0, .021 + depth[0] + (depth[1] - depth[0]) * d[:, None]) - dist)
        for _ in range(10): need = np.maximum(need, (np.pad(need, ((0, 0), (1, 1)), mode="edge")[:, :-2] + need + np.pad(need, ((0, 0), (1, 1)), mode="edge")[:, 2:]) / 3)
        P = P + out * need[..., None]
    w = width * rng.uniform(.75, 1.25, count)[:, None] * (1 - .75 * ease(.8, 1, u))[None] * np.ones_like(t); return P, d, w

def between(paths, f):
    """Guide between neighbouring drawn paths (each a list of drawing pixels with equal length)."""
    p = np.array(paths, float); i = int(np.clip(np.floor(f), 0, len(p) - 2)); t = f - i; return p[i] * (1 - t) + p[i + 1] * t

FRINGE = (((560, 84), (592, 150), (585, 270), (560, 380), (527, 456)), ((545, 84), (552, 160), (535, 290), (512, 390), (494, 460)), ((530, 84), (512, 160), (490, 290), (468, 390), (446, 466)),
          ((510, 84), (470, 160), (438, 290), (420, 380), (405, 456)), ((495, 84), (430, 160), (388, 290), (372, 390), (366, 466)), ((480, 84), (390, 170), (345, 290), (332, 400), (338, 480)))
SWOOP = (((566, 84), (602, 150), (608, 245), (652, 335), (714, 425), (738, 580)), ((580, 84), (650, 150), (700, 260), (742, 370), (752, 500), (748, 660)))
FRONT = ((((470, 90), (352, 200), (306, 330), (292, 480), (292, 700), (290, 950), (308, 1180), (334, 1370)), ((480, 90), (384, 200), (346, 340), (338, 480), (338, 700), (336, 900), (344, 1090), (352, 1250))),
         (((590, 90), (676, 200), (716, 330), (722, 480), (720, 700), (718, 950), (706, 1180), (692, 1350)), ((600, 90), (704, 210), (756, 340), (766, 480), (762, 700), (756, 900), (742, 1090), (724, 1240))))

def build(env, skin_dist, density=1.):
    """Returns (fibers, solids): fibers maps material to (points, depth, width); solids go through build.join."""
    rng = np.random.default_rng(11); H, M = [], []; n = lambda k: max(8, int(k * density)); solid = hair.build(env, skin_dist)
    def wide(pts): return [(y, a * np.interp(y, [118, 175, 235, 290], [1, .72, .74, .64])) for y, a in pts]
    # back: an inner coat, then clumps of uneven width with a rounded lower edge
    for layer, (num, dep, cnt) in enumerate(((26, (-.012, -.004), 150), (46, (-.005, .002), 190), (22, (-.001, .005), 110))):
        for i in range(num):
            a = -82 + 164 * (i + rng.uniform(.1, .9)) / num; end = 289 - 22 * (abs(a) / 82) ** 2 - (8 if layer == 0 else 0) - (rng.uniform(0, 26) if layer == 2 else rng.uniform(0, 9)); d = rng.uniform(-5, 5); e = rng.uniform(-5, 5)
            H.append(clump(env, wide([(36.1, a), (55, a), (100, a + d * .3), (170, a + d), (210, a * 1.02 + d + e * .5), (250, a * 1.03 + d + e), (end, a * .93 + d * 1.3 - e)]), rng.uniform(.010, .017), n(cnt), rng, dep, subs=int(rng.integers(1, 4)), tail=.12, start=.3, gather=.88, narrow=.62))
    for s in (-1, 1):
        # over the ear and behind it
        for a0, a1, h, c in ((92, 66, .017, 330), (102, 71, .015, 330), (112, 74, .013, 260)):
            H.append(clump(env, wide([(36.1, s * a0), (55, s * a0), (78, s * (a0 * .6 + a1 * .4)), (100, s * a1), (122, s * (a1 + 2)), (165, s * (a1 + 13)), (225, s * (a1 + 12)), (272, s * (a1 + 8))]), h, n(c), rng, (-.004, .004), start=.2, tail=.2))
        # temple, between the ear and the face-framing lock
        H.append(clump(env, [(36.3, s * 131), (50, s * 131), (75, s * 131), (100, s * 133), (125, s * 139), (150, s * 146), (175, s * 149), (205, s * 150)], .013, n(260), rng, (-.007, .0), start=.2))
        for a, c in ((110, 260), (120, 260)): H.append(clump(env, [(36.3, s * a), (50, s * a), (75, s * a), (100, s * (a + 2)), (125, s * (a + 9)), (150, s * (a + 18)), (175, s * (a + 24)), (205, s * (a + 26))], .016, n(c), rng, (-.007, .001), start=.2))
        # loose wisps beside the jaw
        for j in range(3): H.append(clump(env, wide([(70, s * 84), (112, s * (82 + 3 * j)), (140, s * (92 + 3 * j)), (178 + 8 * j, s * (98 + 2 * j))]), .004, n(26), rng, (.002, .008), subs=2, start=.1))
    for i in range(30):
        a = -86 + 172 * (i + rng.uniform(.1, .9)) / 30; M.append(clump(env, wide([(66, a * .90), (90, a * .86), (125, a * .86), (165, a), (190, a * 1.02), (235, a), (277 - 14 * (a / 86) ** 2 + rng.uniform(-6, 2), a * .95)]), .012, n(130), rng, (-.021, -.012), subs=3, start=.10, sink=.002))
    # fringe: many small pointed clumps swept to her right
    for f, h, c, cut, hold in [(5 * (i + .5 + rng.uniform(-.2, .2)) / 8, .0135, 520, rng.uniform(-16, 12), .50) for i in range(8)] + [(5 * (i + .5) / 9, .0125, 330, rng.uniform(-75, -45), .62) for i in range(9)] + [(5 * rng.random(), .0062, 90, rng.uniform(-70, -4), .3) for _ in range(9)]:
        p = between(FRINGE, f); p[-1, 1] += cut; p[-1, 0] -= 16 + cut * .5; p[-2, 0] -= 3; H.append(clump(env, path(*p), h, n(c), rng, (-.002, .0045), gather=.97, subs=1, tail=.03, hold=hold, start=.12, wave=.0008, narrow=.80))
    for i in range(6): H.append(clump(env, path(*between(SWOOP, (i + .5) / 6)), .0085, n(170), rng, (-.001, .005), gather=.7, subs=3, start=.12, wave=.0008))
    for side in FRONT:
        for i in range(8):
            p = between(side, (i + rng.uniform(.2, .8)) / 8); p[-1, 1] += rng.uniform(-150, 20); H.append(clump(env, path(*p), .0072, n(170), rng, (-.003, .005), gather=.8, subs=3, tail=.14, start=.08, wave=.0016, narrow=.6))
    pack = lambda L: tuple(np.concatenate([x[i] for x in L]) for i in range(3))
    return {"fiber": pack(H), "mintfiber": pack(M)}, {"scalp": [hair.cap(env, skin_dist, lift=(-.0075, -.0075, -.0085), rim=(100, 100, 100, 100, 100, 94, 96, 96, 89, 72, 62, 57))], "clip": solid["clip"]}

def ribbon(P, d, w):
    """Two vertices per node at the same point. side tells the studio how far to push each one across the view."""
    k, m = P.shape[:2]; T = np.gradient(P, axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True) + 1e-12; two = lambda a: np.repeat(a.reshape(k * m, -1), 2, 0)
    i = (np.arange(k)[:, None] * m + np.arange(m - 1)).ravel() * 2; f = np.concatenate([np.stack([i, i + 1, i + 3], 1), np.stack([i, i + 3, i + 2], 1)])
    uv = np.stack([np.repeat(d[:, None], m, 1), np.tile(np.linspace(0, 1, m), (k, 1))], -1); side = two(w[..., None])[:, 0] * np.tile([-1., 1.], k * m)
    return dict(v=two(P), n=two(T), uv=two(uv), pid=np.repeat(np.arange(k), 2 * m), f=f, side=side, faces=np.arange(k * (m - 1)), lift=0)
