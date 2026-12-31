"""Front hair traced from the drawing: fringe, the two face locks and the clips.

Every clump is a sheet between a left and a right edge. Edges are points on refs/face/front_hair.jpg
enlarged to 1600 px, so the outline from the front is the drawing's own outline. Depth comes from the head
envelope; the long locks leave it at the temple and hang just in front of the ear, as in the side drawing.
"""
import numpy as np
import hair as H

def curve(pts, n):
    """Smooth line through the points; row i of both edges belongs to the same control level."""
    c = np.asarray(pts, float); p = np.vstack([2 * c[0] - c[1], c, 2 * c[-1] - c[-2]]); t = np.linspace(0, len(c) - 1, n); i = np.minimum(t.astype(int), len(c) - 2); f = (t - i)[:, None]; a, b, d, e = p[i], p[i + 1], p[i + 2], p[i + 3]
    return .5 * (2 * b + (d - a) * f + (2 * a - 5 * b + 4 * d - e) * f ** 2 + (3 * b - a - 3 * d + e) * f ** 3)

def sheet_xy(q): return (q[..., 0] - 808) * .64 * H.CLOSE, H.EYE + (q[..., 1] * .64 - 489) * H.CLOSE      # x and height in sheet pixels

class Hang:
    """Depth of a hanging lock: rows of (sheet y, depth of the middle, depth gained towards the face per pixel)."""
    def __init__(s, *rows, start=52, full=84): s.r = np.array(rows, float); s.a, s.b = start, full
    def __call__(s, x, ys, xc, z):
        t = np.clip((ys - s.a) / (s.b - s.a), 0, 1); t = t * t * (3 - 2 * t); c, k = (np.interp(ys, s.r[:, 0], s.r[:, i]) for i in (1, 2)); return z * (1 - t) + (c - k * (np.abs(x) - np.abs(xc))) * t

def place(env, q, off, hang=None, xc=None):
    """Drawing points to 3D points."""
    x, ys = sheet_xy(q); ys = np.maximum(ys, 36.1); r = np.clip(x / np.maximum(H.at(H.HW, ys), 1e-3), -.97, .97); z = H.at(env.zf, ys) * np.sqrt(1 - r * r)
    if hang: z = hang(x, ys, xc, z)
    P = np.stack([x * H.SHEET, env.y(ys), (H.ZC - H.CHIN_X + z) * H.SHEET + env.chin[2]], -1); axis = np.array([0, env.y(82), (H.ZC - H.CHIN_X) * H.SHEET + env.chin[2]]); d = P - axis; d[..., 1] = np.where(ys < 82, d[..., 1], 0); d /= np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9
    return P + d * off, d

def sheet(env, left, right, off, thick=.006, hang=None, n=44, m=9, skin=None):
    """Closed clump between two edges. Its section is a flat arch, so neighbours meet in a groove."""
    L, R = curve(left, n), curve(right, n); s = np.linspace(-1, 1, m); q = L[:, None] * (1 - s[None, :, None]) / 2 + R[:, None] * (1 + s[None, :, None]) / 2; xc, _ = sheet_xy((L + R) / 2)
    B, D = place(env, q, off, hang, xc[:, None])
    if skin is not None:       # keep the lock in front of the face: slide it forward, never sideways
        ax = (H.ZC - H.CHIN_X) * H.SHEET + env.chin[2]; go = np.zeros(n); on = (B[:, 0, 1] > env.y(122)) & (B[:, 0, 1] < env.y(52))
        for _ in range(4):
            q = B[on] + np.array([0, 0, 1.]) * go[on, None, None]; w = q[..., 2] - ax; r = np.hypot(q[..., 0], w); d = skin(q[..., 1].ravel(), np.arctan2(q[..., 0], -w).ravel()).reshape(r.shape); go[on] += np.maximum(np.nan_to_num(d) + .003 - r, 0).max(1)
        for _ in range(60): go = np.maximum(go, np.convolve(np.pad(go, 1, mode="edge"), [.33, .34, .33], "valid"))
        B = B + go[:, None, None] * [0, 0, 1.]
    T = np.gradient(B, axis=0); W = np.gradient(B, axis=1); N = np.cross(W, T); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12; N *= np.sign((N * D).sum(-1, keepdims=True)) + 1e-9
    N = np.where(np.linalg.norm(W, axis=-1, keepdims=True) < 2e-5, D, N); w = np.linalg.norm(B[:, -1] - B[:, 0], axis=1); h = thick * np.clip(w / .013, .06, 1) ** .8
    top = B + N * (h[:, None] * (1 - s ** 2) ** .8)[..., None]; bot = (B - N * (h[:, None] * .45 * (1 - s ** 2))[..., None])[:, 1:-1][:, ::-1]
    return H.close(env, list(np.concatenate([top, bot], 1)), m, off, np.linspace(0, 1, n), hang is not None)

def widen(e, d): return [(x + d * (y < 560), y) for x, y in e]

def build(env, skin):
    """Fringe and face locks, and the clips lying on her left lock."""
    out = []
    # boundaries on the dome, from the part to the notch between two tips
    b0 = [(792, 124), (740, 190), (650, 262), (590, 350), (552, 450), (533, 545)]
    b1 = [(800, 126), (766, 200), (706, 280), (662, 370), (633, 450), (613, 520)]
    b2 = [(807, 128), (786, 205), (752, 280), (718, 360), (697, 440), (684, 508)]
    b3 = [(813, 129), (808, 205), (797, 285), (786, 360), (776, 430), (767, 498)]
    b4 = [(819, 129), (833, 205), (850, 285), (862, 360), (869, 430), (872, 505)]
    b5 = [(826, 127), (862, 200), (896, 270), (914, 345), (924, 420), (918, 520)]
    for l, r, tl, tr, o in (
        (b0, b1, [(527, 625), (522, 682), (521, 714)], [(583, 590), (545, 662), (522, 715)], .0010),
        (b1, b2, [(600, 590), (586, 652), (573, 704)], [(668, 585), (622, 660), (574, 706)], .0028),
        (b2, b3, [(673, 580), (659, 645), (650, 700)], [(746, 580), (712, 652), (652, 703)], .0012),
        (b3, b4, [(757, 575), (741, 650), (733, 716)], [(851, 588), (802, 664), (735, 719)], .0032),
        (b4, b5, [(863, 580), (842, 650), (808, 712)], [(899, 596), (864, 664), (810, 716)], .0014),
        ([(772, 480), (766, 520), (750, 570)], [(800, 480), (792, 530), (778, 580)], [(735, 625), (722, 670), (703, 706)], [(757, 630), (733, 676), (705, 708)], .0006),     # thin inner tips
        ([(612, 470), (614, 520), (622, 570)], [(640, 470), (648, 520), (648, 570)], [(632, 620), (640, 660), (640, 694)], [(655, 620), (652, 662), (642, 695)], .0002),
    ): out.append(sheet(env, widen(l, -5) + tl, widen(r, 5) + tr, o, .0062))
    # her right lock (left in the picture)
    fall = ((105, 13), (125, 14.5), (142, 20), (160, 28), (180, 36), (240, 39))      # one gentle bend from the temple to the chest
    zl = Hang((56, 17, 1.1), (85, 14.5, 1.1), *((y, z, np.interp(y, [105, 142, 240], [1.1, 1.0, .5])) for y, z in fall))
    zr = Hang((56, 22, 1.5), (85, 16.5, 1.6), *((y, z, np.interp(y, [105, 142, 240], [1.6, 1.4, .6])) for y, z in fall))
    out.append(sheet(env, [(786, 122), (655, 180), (535, 300), (468, 430), (434, 580), (424, 760), (432, 920), (441, 1080), (446, 1250), (430, 1450), (396, 1650), (380, 1850), (398, 2060)],
                     [(796, 124), (742, 190), (652, 262), (592, 352), (540, 545), (521, 720), (524, 880), (536, 1050), (549, 1240), (538, 1440), (505, 1640), (460, 1860), (401, 2065)], .0022, .0075, zl, n=64, skin=skin))
    out.append(sheet(env, [(560, 440), (528, 500), (500, 580), (490, 760), (498, 920), (508, 1080), (512, 1250), (508, 1450), (495, 1620), (488, 1780), (497, 1930)],
                     [(561, 440), (550, 500), (538, 580), (527, 760), (530, 920), (543, 1080), (556, 1250), (552, 1450), (538, 1620), (518, 1780), (500, 1933)], -.0015, .005, zl, n=50, skin=skin))
    # her left lock: from the part over the temple, under the clips and down
    out.append(sheet(env, [(826, 124), (868, 200), (906, 280), (926, 400), (985, 505), (1062, 615), (1092, 760), (1090, 920), (1078, 1080), (1064, 1240), (1074, 1420), (1106, 1620), (1150, 1840), (1190, 2040)],
                     [(836, 122), (935, 170), (1020, 260), (1080, 380), (1118, 500), (1142, 630), (1151, 760), (1150, 920), (1148, 1080), (1150, 1240), (1178, 1420), (1218, 1620), (1228, 1840), (1193, 2045)], .0022, .0075, zr, n=64, skin=skin))
    out.append(sheet(env, [(842, 122), (980, 172), (1068, 270), (1118, 400), (1134, 520), (1138, 640), (1135, 760), (1132, 920), (1128, 1080), (1128, 1240), (1150, 1420), (1190, 1600), (1240, 1760)],
                     [(850, 122), (1020, 172), (1110, 270), (1160, 400), (1180, 520), (1180, 640), (1168, 760), (1162, 920), (1160, 1080), (1164, 1240), (1192, 1420), (1228, 1600), (1243, 1764)], .0008, .006, zr, n=56, skin=skin))
    out.append(sheet(env, [(940, 418), (985, 495), (1035, 565), (1072, 640), (1088, 690)], [(941, 418), (1015, 495), (1062, 565), (1088, 630), (1092, 695)], .0030, .0035, zr, n=20, m=7))
    top = np.vstack([c[0] for c in out]); clips = []; mid = lambda y: np.interp(y, [380, 500, 630, 760], [1005, 1051, 1100, 1121])
    for a, b in (((1066, 552), (1152, 494)), ((1083, 617), (1163, 561))):
        t = np.linspace(0, 1, 8)[:, None]; q = np.array(a) * (1 - t) + np.array(b) * t; w = np.array([4.5, 8.]); L, R = q - w * [.6, .85], q + w * [.6, .85]; s = np.linspace(-1, 1, 5); g = L[:, None] * (1 - s[None, :, None]) / 2 + R[:, None] * (1 + s[None, :, None]) / 2
        xc = sheet_xy(np.stack([mid(g[..., 1]), g[..., 1]], -1))[0]; B, D = place(env, g, 0, zr, xc)
        lie = [top[np.hypot(*(top[:, :2] - p[:2]).T) < .0042, 2].max() for p in B[:, 2]]; B[..., 2] = (np.polyval(np.polyfit(t[:, 0], lie, 2), t[:, 0]) + .0002)[:, None]; D = np.broadcast_to([.0, 0, 1.], B.shape); arch = (1 - s ** 2) ** .5
        clips.append(H.close(None, list(np.concatenate([B + D * (.0014 * arch)[None, :, None], (B - D * (.0010 * arch)[None, :, None])[:, 1:-1][:, ::-1]], 1)), 5, 0, np.linspace(0, 1, 8)))
    return out, clips
