"""Top, jacket, collar, sleeves and pleated skirt, measured from refs/sheet.jpg."""
import numpy as np
from base import *
TAU = 2 * np.pi

# ---- jacket shell: half width and depth for each sheet height
JW = curve([134, 144, 150, 154, 158, 163, 168, 175, 190, 205, 230, 250, 268, 281, 284, 292], np.array([20, 21, 25, 35, 47, 59, 65, 68, 67, 62, 58, 58, 60, 58, 57, 53]) / K)
JB = curve([134, 144, 152, 160, 170, 185, 200, 230, 262, 281, 292], [-.071, -.076, -.084, -.097, -.110, -.121, -.126, -.127, -.124, -.116, -.102])
JF = curve([134, 144, 152, 160, 170, 180, 190, 205, 230, 262, 281, 292], [.012, .018, .030, .046, .070, .097, .122, .137, .134, .126, .122, .110])
MID = -.012; EDGE = 24.5 / K                    # EDGE is half of the open front
def shell(ys, a, off=0.):
    ys, a = np.broadcast_arrays(np.asarray(ys, float), np.asarray(a, float)); c, s = np.cos(a), np.sin(a); p = 2 / 2.35
    x = JW(ys) * np.sign(s) * np.abs(s) ** p; d = np.where(c > 0, MID - JB(ys), JF(ys) - MID); z = MID - d * np.sign(c) * np.abs(c) ** p
    n = np.stack([s / np.maximum(JW(ys), 1e-3), 0 * s, -c / np.maximum(d, 1e-3)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return np.stack([x, Y(ys), z], -1) + n * np.asarray(off)[..., None]
def edge_angle(ys): return np.pi - np.arcsin(np.clip(EDGE / JW(ys), 0, .86) ** (2.35 / 2))
def bend(x, k): return np.sin(x + 1.3 * np.sin(x * .7 + k) + k)

def jacket():
    out = []; ys = np.concatenate([np.linspace(150, 176, 14), np.linspace(180, 278, 26), [280, 281.2, 282.4, 287, 291.5, 292.3, 291, 286]]); inn = np.r_[np.zeros(len(ys) - 2), -.004, -.006]
    u = np.linspace(-1, 1, 97); u = np.sign(u) * (1 - (1 - np.abs(u)) ** 1.15); YY, U = np.meshgrid(ys, u, indexing="ij"); A = U * edge_angle(YY)
    # loose cloth: slow billows, gathered folds above the hem band, a pull from the underarm
    puff = .0045 * bend(A * 2.1, .6) * sm(185, 225, YY) + (.0042 * np.abs(bend(A * 6.5, 2.)) + .003) * sm(236, 272, YY) * sm(281, 276, YY) + .004 * np.exp(-((np.abs(A) - 1.95) / .22) ** 2) * sm(196, 215, YY) * sm(262, 235, YY)
    P = shell(YY, A, puff + inn[:, None] - .0025 * np.exp(-((YY - 281.2) / 1.0) ** 2)); g = grid(P, out=lambda P: P - np.array([0, 0, MID]) * [0, 0, 1] - P * [0, 1, 0]); out.append(("jacket", g, 0))
    for s in (-1, 1):       # zip tape on both open edges
        y = np.linspace(152, 291.5, 60); out.append(("zip", tube(shell(y, s * edge_angle(y), .0012), .0017, 6), 1))
    return out

def collar():
    front = lambda y: np.pi - np.arcsin(np.clip(curve([139, 150, 160, 178], [17, 23, 25, 53])(y) / K / JW(y), 0, .86) ** (2.35 / 2))
    u = np.linspace(-1, 1, 97); stand = np.linspace(155, 140.5, 6); m = 11; rows = []
    for y in stand: rows.append(shell(y, u * front(y), .0015 + 0 * u))
    drop = 16 + 23.5 * np.clip((np.abs(u) - .52) / .48, 0, 1) ** 1.25; t = np.linspace(0, 1, m)
    for k in t:
        yy = 139.6 + drop * k; a = u * front(yy); off = .0065 + .010 * np.sin(np.pi * min(1, k * 1.15)) * (.55 + .45 * sm(.5, .9, np.abs(u))) + .003 * (1 - k); rows.append(shell(yy, a, off))
    rows.append(shell(139.6 + drop - 1.2, u * front(139.6 + drop - 1.2), .003 + 0 * u)); P = np.array(rows); UV = np.stack(np.meshgrid(u, np.r_[-np.linspace(1, .2, 6), t, 1.05]), -1); g = grid(P, out=lambda P: np.r_[-np.ones(6), np.ones(m + 1)][:, None, None] * (P - [0, 0, MID]) * [1, 0, 1], uv=UV); return [("collar", g, 2)]

# ---- sleeves around the lowered arm
SR = curve([-.075, -.045, -.015, .03, .08, .14, .19, .235, .268, .287, .292, .297, .315, .333], [.030, .056, .069, .068, .0605, .056, .055, .0565, .054, .0425, .0390, .0405, .0400, .0385])
def sleeve_point(t, a, s, off=0.):
    """t metres down the arm; a = 0 outside, 90 degrees front."""
    t, a = np.broadcast_arrays(np.asarray(t, float), np.asarray(a, float)); r = SR(t); fold = sm(.10, .20, t) * sm(.288, .272, t)
    r = r + fold * (.0042 * bend(t * 150 + 1.6 * np.sin(a + .6), 1. + s) + .0032 * bend(t * 80 - 2.2 * np.cos(a), 2.)) + .0030 * bend(a * 2 + t * 26, .4) * sm(.0, .06, t) * sm(.29, .25, t) + .006 * fold * np.exp(-((t - .245) / .02) ** 2) * (np.cos(a) > 0) * np.cos(a)
    r = r + off; e1 = np.cos(a) * r * 1.0; e2 = np.sin(a) * r * .97; c = JOINT + ARM * t[..., None]; c = c + np.array([.004, 0, 0]) * sm(0, .1, t)[..., None]
    P = c + ACROSS * e1[..., None] + np.array([0, 0, 1.]) * e2[..., None]; P = P * [s, 1, 1]; return P
def sleeves():
    out = []; t = np.concatenate([np.linspace(-.072, .28, 50), [.2845, .288, .2905, .2925, .295, .299, .315, .330, .3335, .3325, .325]]); a = np.linspace(0, TAU, 48, endpoint=False); T, A = np.meshgrid(t, a, indexing="ij"); off = np.zeros(len(t)); off[-2:] = -.003, -.0045
    for s in (-1, 1):
        P = sleeve_point(T, A, s, off[:, None]); c = ((JOINT + ARM * T[..., None]) * [s, 1, 1]); UV = np.stack([A / TAU, T], -1); out.append(("jacket", grid(P, True, lambda P: P - c, UV), 3 if s < 0 else 4))
    f = lambda u, v, o: sleeve_point(v, u, 1, o)      # zipped pocket on her left sleeve
    out.append(("pocket", slab(f, np.r_[.42, .44, np.linspace(.47, .93, 7), .96, .98], np.r_[.072, .0735, np.linspace(.076, .162, 14), .1645, .166], .0035), 5))
    v = np.linspace(.085, .152, 14); out.append(("mintpart", tube(sleeve_point(v, np.full(14, .70), 1, .0042), .0013, 6), 6)); v = np.linspace(.086, .112, 8); out.append(("mintpart", tube(sleeve_point(v, np.full(8, .72), 1, .0068), [.001, .0028, .003, .003, .003, .003, .0028, .001], 8), 7)); return out

def top(body):
    a = np.linspace(0, TAU, 72, endpoint=False); ys = np.r_[140.5, 141, 142, np.linspace(144, 152, 5), np.linspace(155, 262, 34), 265.5, 267, 267.5, 266]; R = []; cz = np.interp(ys, [141, 165, 200, 262], [-.028, -.020, .012, .030])
    for y, zc in zip(ys, cz):
        r = body.ray(float(Y(y)), a, 0, zc, lo=.008); lim = np.linalg.norm((shell(y, a, -.005) - [0, 0, zc])[:, [0, 2]], axis=1); r = np.where(np.isfinite(r), r, lim); R.append(np.minimum(r, lim) if y > 147 else r)
    R = np.array(R); raw = R.copy()
    for _ in range(5): R = np.maximum(raw, (np.roll(R, 1, 1) + np.roll(R, -1, 1) + 2 * R) / 4)
    for _ in range(3): R[8:-3] = np.maximum(raw[8:-3], (R[7:-4] + R[9:-2] + 2 * R[8:-3]) / 4)
    off = np.full(len(ys), .0035); off[0] = -.001; off[1] = .002; off[3:8] = .005; off[-4:] = .005, .005, .003, .001; R = R + off[:, None]; YY = np.repeat(Y(ys)[:, None], len(a), 1)
    P = np.stack([np.sin(a) * R, YY, -np.cos(a) * R + cz[:, None]], -1); return [("top", grid(P, True, lambda P: (P - [0, 0, -.022]) * [1, 0, 1]), 8)]

# ---- skirt
KW = curve([282, 290, 297, 310, 335, 365, 395, 410], np.array([39.5, 42, 45, 50, 58, 67, 75, 79]) / K); KD = curve([282, 290, 297, 310, 335, 365, 395, 410], np.array([34, 35.5, 37, 40, 45, 50, 55, 57]) / K); KC = curve([282, 300, 340, 410], [.014, .006, -.008, -.010]); PLEATS = 18
def skirt_point(ys, a, off=0., pleat=1.):
    ys, a = np.broadcast_arrays(np.asarray(ys, float), np.asarray(a, float)); ph = np.mod(a / TAU * PLEATS, 1); saw = np.interp(ph, [0, .80, .93, 1], [-.2, 1, 1, -.2]); amp = np.interp(ys, [296, 304, 410], [0, .0035, .0115]) * pleat
    r = 1.; x, z = np.sin(a) * KW(ys), -np.cos(a) * KD(ys); n = np.stack([np.sin(a) / KW(ys), 0 * a, -np.cos(a) / KD(ys)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return np.stack([x, Y(ys), z + KC(ys)], -1) + n * (off + amp * (saw - .3))[..., None]
def skirt():
    k = np.r_[np.linspace(0, .78, 6, endpoint=False), .80, .865, .93, .965]; a = ((np.arange(PLEATS)[:, None] + k) / PLEATS * TAU).ravel(); ys = np.r_[283.5, 283, 283.6, 290, 296.4, 297, 297.6, np.linspace(302, 404, 13), 405.6, 406, 404.5]; off = np.zeros(len(ys)); off[0] = -.003; off[-1] = -.003
    YY, A = np.meshgrid(ys, a, indexing="ij"); wave = 5.0 * (1 - np.sin(A) ** 2) * sm(300, 405, YY) + 1.6 * np.interp(np.mod(A / TAU * PLEATS, 1), [0, .93, 1], [-1, 1, -1]) * sm(380, 405, YY)
    P = skirt_point(YY, A, off[:, None]); P[..., 1] -= wave / K; UV = np.stack([A / TAU * PLEATS, YY], -1); return [("skirt", grid(P, True, lambda P: (P - [0, 0, 0]) * [1, 0, 1], UV), 9)]

def clear(P):
    """How far points lie outside the jacket shell (negative inside), and the way out. Hair uses it to rest on the cloth."""
    ys = YS(P[..., 1]); inside = (ys > 139) & (ys < 292); w = JW(ys); dz = P[..., 2] - MID; d = np.where(dz < 0, MID - JB(ys), JF(ys) - MID); rho = ((np.abs(P[..., 0]) / w) ** 2.35 + (np.abs(dz) / d) ** 2.35) ** (1 / 2.35) + 1e-6
    n = np.stack([P[..., 0] / w ** 2, 0 * w, dz / d ** 2], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; dist = np.hypot(P[..., 0], dz) * (1 - 1 / rho) - .003 - .017 * sm(182, 170, ys) * sm(140, 146, ys); return np.where(inside, dist, 1.), n
