"""Belt, socks, sneakers, watch and zip pulls."""
import numpy as np
from base import *
from clothes import TAU, shell, edge_angle, JW, skirt_point

# ---- slanted belt over the skirt
BELT = lambda a: 308 + .27 * 51 * np.sin(a)
def belt():
    a = np.linspace(0, TAU, 96, endpoint=False); d = np.r_[-4.2, -4.5, -3.8, 0, 3.8, 4.5, 4.2]; o = np.r_[-.004, .0055, .0070, .0074, .0070, .0055, -.004]; D, A = np.meshgrid(d, a, indexing="ij")
    P = skirt_point(BELT(A) + D, A, o[:, None], 0.); out = [("belt", grid(P, True, lambda P: P * [1, 0, 1]), 10)]
    def plate(ac, hw, hh, base, thick, name, pid):
        f = lambda u, v, off: skirt_point(BELT(ac + u) + v, ac + u, base + off, 0.); u = hw * np.r_[-1, -.93, np.linspace(-.8, .8, 5), .93, 1]; v = hh * np.r_[-1, -.9, np.linspace(-.7, .7, 4), .9, 1]; out.append((name, slab(f, u, v, thick), pid))
    plate(2.50, .115, 5.6, .0066, .0055, "hard", 11); plate(2.50 - .150, .030, 5.3, .0066, .0035, "belt", 12); plate(2.50 + .150, .030, 5.3, .0066, .0035, "belt", 13); plate(3.80, .030, 5.8, .0066, .0035, "hard", 14); plate(-.75, .030, 5.8, .0066, .0035, "hard", 15); return out

# ---- socks: long black one on her left leg, short white one on her right
def socks(body):
    out = []; a = np.linspace(0, TAU, 48, endpoint=False)
    for s, top, mat, n in ((1, 455, "sockb", 46), (-1, 604, "sockw", 26)):
        y0 = float(Y(top)); ys = np.r_[y0 - .002, y0, y0 - .0012, np.linspace(y0 - .012, .062, n)]; R, C = [], []
        for y in ys:
            q = body.v[(np.abs(body.v[:, 1] - y) < .012) & (body.v[:, 0] * s > .02) & (np.abs(body.v[:, 0]) < .2)]; c = (q.min(0) + q.max(0)) / 2; r = body.ray(y, a, c[0], c[2]); r = np.where(np.isfinite(r), r, np.nanmedian(r)); R.append(r); C.append(c)
        R = np.array(R); C = np.array(C); C = np.array([np.convolve(np.pad(C[:, k], 2, mode="edge"), np.ones(5) / 5, "valid") for k in range(3)]).T
        R = np.array([np.nan_to_num(body.ray(y, a, c[0], c[2]), nan=.04) for y, c in zip(ys, C)]); off = np.full(len(ys), .0036); off[:3] = -.001, .0034, .0046; off[3] = .0036; R = R + off[:, None]
        P = np.stack([C[:, :1] + np.sin(a) * R, np.repeat(ys[:, None], len(a), 1), C[:, 2:] - np.cos(a) * R], -1); out.append((mat, grid(P, True, lambda P: P - P.mean(1, keepdims=True)), 16 if s > 0 else 17))
    return out

# ---- sneakers
def shoe(body, s):
    v = body.v[(body.v[:, 1] < .045) & (body.v[:, 0] * s > 0)]; zh, zt = v[:, 2].min() - .016, v[:, 2].max() + .013; L = zt - zh; lin = np.polyfit(v[:, 2], v[:, 0], 1); cx = lambda z: np.polyval(lin, z); base = 18 if s > 0 else 26; out = []
    F = lambda z: (z - zh) / L; W = curve([0, .12, .35, .52, .72, .88, 1], [.038, .043, .041, .046, .0525, .049, .040]); soletop = curve([0, .2, .5, .8, 1], [.040, .037, .029, .024, .027])
    th = np.linspace(0, TAU, 72, endpoint=False); c, d = np.cos(th), np.sin(th); f = .5 - .5 * np.sign(c) * np.abs(c) ** .90; wd = np.sign(d) * np.abs(d) ** .70; rows = []
    for k, (h, w) in enumerate(((0, .0), (0, .55), (0, .90), (.05, .955), (.16, .985), (.30, .985), (.34, 1.02), (.55, 1.05), (.80, 1.035), (.95, .985), (1, .92), (.98, .80))):
        fz = .5 + (f - .5) * (.74 + .26 * min(w, 1.02) if w else 0); toe = (.009 * sm(.74, 1, fz) ** 1.5 + .006 * sm(.10, 0, fz)) * (1 - h); lug = .0022 * np.sin(f * 34) * (1 if .1 < h < .32 else 0) + .0025 * np.sin(f * 15 + 1) * (.5 < h < .9); y = -.0125 + toe + (soletop(f) + .0125 - toe) * h + lug; z = zh + L * fz; rows.append(np.stack([cx(z) + W(f) * wd * w, y, z], -1))
    P = np.array(rows); g = grid(P, True, lambda P: P - np.array([0, .012, 0]) * [0, 1, 0] - np.stack([cx(P[..., 2]), 0 * P[..., 0], 0 * P[..., 0] + zh + L / 2], -1)); g["uv"] = np.stack([F(P[..., 2]), P[..., 1]], -1).reshape(-1, 2); out.append(("sole", g, base))
    a = np.linspace(0, TAU, 36, endpoint=False); yc = .103; leg = body.v[(np.abs(body.v[:, 1] - yc) < .01) & (body.v[:, 0] * s > .02) & (np.abs(body.v[:, 0]) < .2)]; m = (leg.min(0) + leg.max(0)) / 2; r = np.nan_to_num(body.ray(yc, a, m[0], m[2]), nan=.035)
    H = curve([0, .05, .14, .30, .40, .47, .56, .68, .80, .92, 1], [.060, .088, .099, .097, .106, .114, .094, .071, .060, .049, .034]); wu = lambda q: W(q) * .93 * np.clip(1 - np.abs(2 * q - 1) ** 7, 0, 1) ** .5
    def U(q, ph, off=0.):
        q, ph = np.broadcast_arrays(np.asarray(q, float), np.asarray(ph, float)); z = zh + .004 + (L - .010) * q; cs, sn = np.cos(ph), np.sin(ph); y0 = soletop(q) - .006; top = np.clip(sn, 0, 1) ** 1.6; nar = 1 - .06 * top; back = sm(.62, .42, q) * sm(.05, .55, sn)
        x = cx(z) * (1 - back) + m[0] * back + s * (np.maximum(wu(q), .043 * back * np.clip(1 - np.abs(2 * q - 1) ** 7, 0, 1) ** .5) + off) * np.sign(cs) * np.abs(cs) ** .72 * nar; y = y0 + (H(q) - y0 + off) * np.clip(sn, 0, 1) ** .82; return np.stack([x, y, z + off * sm(.8, 1, q)], -1)
    q = np.r_[.0, .008, .02, .04, np.linspace(.07, .93, 34), .96, .98, .992, 1]; ph = np.linspace(0, np.pi, 33); Q, PH = np.meshgrid(q, ph, indexing="ij"); P = U(Q, PH); g = grid(P, out=lambda P: P - np.stack([cx(P[..., 2]), 0 * P[..., 0] + .03, 0 * P[..., 0] + zh + L * .5], -1)); g["uv"] = np.stack([Q, PH], -1).reshape(-1, 2); out.append(("shoe", g, base + 1))
    # padded collar
    ring = np.stack([m[0] + np.sin(a) * (r + .008), yc - .004 - .010 * np.cos(a) ** 2 + .012 * np.clip(-np.cos(a), 0, 1), m[2] - np.cos(a) * (r + .008)], -1); out.append(("pad", tube(ring, .0085, 10, True), base + 2))
    front = m[2] + r[18]                                   # tongue, tabs and laces
    tz = lambda y: front + .012 - .20 * (y - .10); f = lambda u, v, o: np.stack([m[0] + u * (1 - .30 * np.clip((v - .118) / .0175, 0, 1) ** 3), v, tz(v) - 14 * u ** 2 + o], -1); out.append(("pad", slab(f, .023 * np.r_[-1, -.93, np.linspace(-.8, .8, 7), .93, 1], np.r_[.098, .1, np.linspace(.105, .131, 6), .134, .1355], .007), base + 3))
    f2 = lambda u, v, o: f(u, v, o + .0068); out.append(("mintpart", slab(f2, .0062 * np.r_[-1, -.8, 0, .8, 1], np.r_[.119, .1205, .127, .134, .1425, .144], .004), base + 4))
    y = np.linspace(0, 1, 14); loop = np.stack([m[0] + 0 * y + lin[0] * 0, .082 + .036 * np.sin(np.pi * y * .93) ** .8, zh + .008 - .012 * np.sin(np.pi * y) - .004 * y + .008 * y], -1); out.append(("mintpart", tube(loop, .0042, 8), base + 5))
    for i, qz in enumerate(np.linspace(.535, .715, 5)):
        e = np.linspace(1.02, np.pi - 1.02, 13); w = np.interp(qz, [.53, .72], [1, .86]); e = np.pi / 2 + (e - np.pi / 2) * w; P = U(qz + .006 * np.sin((e - 1) * 3 + i), e, .0032); out.append(("lace", tube(P, .0023, 6), base + 6))
        if i < 4:
            for z in (-1, 1): out.append(("lace", tube(U(np.linspace(qz, qz + .045, 13), e if z > 0 else e[::-1], .0050 if z > 0 else .0042), .0021, 6), base + 7))
    return out

def watch(body):
    t0 = .415; e = body.v[body.v[:, 0] > .2]; q = e[np.abs((e - JOINT) @ ARM - t0) < .012]; ax = (q - JOINT) @ ACROSS; c = JOINT + ARM * t0 + ACROSS * (ax.min() + ax.max()) / 2; c[2] = (q[:, 2].min() + q[:, 2].max()) / 2; ra, rz = np.ptp(ax) / 2 + .0035, np.ptp(q[:, 2]) / 2 + .0035
    def f(u, v, o): u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); n = np.cos(u)[..., None] * ACROSS / ra + np.sin(u)[..., None] * np.array([0, 0, 1.]) / rz; n /= np.linalg.norm(n, axis=-1, keepdims=True); return c + v[..., None] * ARM + (ra * np.cos(u))[..., None] * ACROSS + (rz * np.sin(u))[..., None] * np.array([0, 0, 1.]) + n * np.asarray(o)[..., None]
    a = np.linspace(0, TAU, 40, endpoint=False); v = np.r_[-.0105, -.0115, -.0095, 0, .0095, .0115, .0105]; o = np.r_[-.002, .0005, .002, .0024, .002, .0005, -.002]; V, A = np.meshgrid(v, a, indexing="ij"); P = f(A, V, np.repeat(o[:, None], 40, 1)); out = [("belt", grid(P, True, lambda P: P - c), 40)]
    out.append(("hard", slab(f, .30 + .62 * np.r_[-1, -.93, np.linspace(-.8, .8, 7), .93, 1], .0165 * np.r_[-1, -.92, -.7, 0, .7, .92, 1], .0085), 41)); g = lambda u, v, o: f(u, v, o + .0083); out.append(("glass", slab(g, .30 + .47 * np.linspace(-1, 1, 7), .0122 * np.linspace(-1, 1, 6), .0008), 42)); return out

def pulls():
    out = []; at = lambda X, ys: np.pi - np.arcsin(np.clip(np.asarray(X) / 396.6 / JW(ys), 0, 1) ** (2.35 / 2))
    for s in (-1, 1):
        ys = np.linspace(239, 266, 16); X = np.linspace(43.5, 53.5, 16); out.append(("dark", tube(shell(ys, s * at(X, ys), .0052), [.0008] + [.0034] * 14 + [.0008], 8), 43)); ys = np.linspace(238, 257, 10); out.append(("mintpart", tube(shell(ys, s * at(44.2 + 0 * ys, ys), .0095), [.001, .0036, .0036, .0026, .0034, .0036, .0036, .0036, .003, .001], 8), 44))
    y = Y(np.linspace(287, 306, 10)); p = shell(289., edge_angle(289.), .004); out.append(("mintpart", tube(np.stack([p[0] + 0 * y + .004, y, p[2] + 0 * y + .004], -1), [.001, .0036, .0036, .0026, .0034, .0036, .0036, .0036, .003, .001], 8), 45)); return out
