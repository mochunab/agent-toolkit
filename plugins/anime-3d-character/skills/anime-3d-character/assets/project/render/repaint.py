"""Puts the repainted pictures (refs/paint/NAME.jpg, made from plate.py renders) back onto the model.

For a surface point, every view that really sees it gives one colour. The view that looks straightest at the
surface wins almost completely, so lines stay sharp. Points no picture saw keep the paint of materials.py.
"""
from pathlib import Path
import numpy as np
from PIL import Image
import studio
from plate import VIEWS, camera
PAINT = Path(__file__).parent.parent / "refs/paint"

def grow(a, r, f=np.maximum):
    """Largest (or smallest) value within r pixels."""
    for ax in (0, 1):
        o = a.copy()
        for d in range(1, r + 1):
            o = f(o, np.roll(a, d, ax)); o = f(o, np.roll(a, -d, ax))
        a = o
    return a

NAMES = {i: n for n, i in studio.mt.INDEX.items()}
FACE = ("skin", "sclera", "iris", "pupil", "catch", "lash", "brow")   # one picture decides the face, so lines never double

def trust(c, kind):
    """0 where the painter let a neighbour's colour spill over (lashes on hair, collar lines on mint)."""
    r, g, b = c.T
    if kind == "hair": return np.clip(1.6 - (r - b) / .035, .001, 1) * np.clip(1.6 - (g - r) / .06, .001, 1) * np.clip((.64 - g) / .08, .001, 1)
    if kind == "mint": return np.clip((g - r) / .10 - .4, .001, 1)
    if kind == "sclera": return np.clip((c.min(1) - .74) / .08, 1e-6, 1)      # no iris outline on the eye white; the gaze uncovers it
    if kind == "top": return np.clip(1.6 - (r - b) / .05, .001, 1)
    return np.ones(len(c))

def heal(im, hair, mark):
    """Paint over marks on the hair (a brow showing through) with the strand colours just above and below them."""
    H = len(im); y = np.arange(H)[:, None]; good = hair & ~mark; up = np.maximum.accumulate(np.where(good, y, -1), 0); dn = np.minimum.accumulate(np.where(good, y, H)[::-1], 0)[::-1]
    j, i = np.where(hair & mark); a, b = up[j, i], dn[j, i]; ok = a >= 0; j, i, a, b = j[ok], i[ok], a[ok], b[ok]; far = (b >= H) | (b - a > 90); b = np.where(far, a, b); t = np.where(far, 0, (j - a) / np.maximum(b - a, 1))[:, None]
    out = im.copy(); out[j, i] = im[a, i] * (1 - t) + im[b, i] * t; return out

def blur(a, r):
    """Box blur, three passes (about a Gaussian)."""
    for _ in range(3):
        for ax in (0, 1):
            n = [(0, 0)] * a.ndim; n[ax] = (r + 1, r); c = np.cumsum(np.pad(a, n, mode="edge").astype(np.float64), ax); m = a.shape[ax]
            a = ((np.take(c, np.arange(2 * r + 1, 2 * r + 1 + m), ax) - np.take(c, np.arange(m), ax)) / (2 * r + 1)).astype(np.float32)
    return a

def calm(im, skin, hair, k, top, low):
    """Skin beside the hair without the ink and shadow painted along the hair edge. Returns the picture and where it is safe.

    The colour is carried in from the clean skin around it, so the blush stays. top and low are pixel rows.
    """
    near = grow(hair.astype(np.float32), int(.0065 * k)); clean = (skin & (near == 0)).astype(np.float32); clean = clean * (im.min(-1) > .72)
    n = blur(clean, int(.006 * k)); wide = blur(clean, int(.02 * k)); a, b = blur(im * clean[..., None], int(.006 * k)), blur(im * clean[..., None], int(.02 * k))
    s = np.clip(n / .15, 0, 1)[..., None]; tone = a / np.maximum(n, 1e-4)[..., None] * s + b / np.maximum(wide, 1e-4)[..., None] * (1 - s)
    y = np.arange(len(im)); rows = np.clip((y - top) / (.004 * k), 0, 1) * np.clip((low - y) / (.010 * k), 0, 1); w = np.clip(blur(near, int(.001 * k)) * 2, 0, 1) * rows[:, None]
    return im * (1 - w[..., None]) + tone * w[..., None], (w > .97) & (wide > 1e-3)

def ramp(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

LIT, DIM = np.array([.996, .918, .862]), np.array([.930, .735, .670])
def jaw(C, A, P, N, eye, mid):
    """Underside of the chin: one smooth turn from face to neck colour. No painting looks there, so scraps of both met."""
    w = ramp(-.42, -.66, N[:, 1]) * (P[:, 2] > mid) * ramp(.085, .070, np.abs(P[:, 0])) * ramp(-.150, -.135, P[:, 1] - eye) * ramp(-.050, -.065, P[:, 1] - eye); t = (ramp(.058, .034, P[:, 2] - mid) * np.maximum(ramp(-.55, -.88, N[:, 1]), ramp(.040, .024, P[:, 2] - mid) * ramp(.055, .035, np.abs(P[:, 0]))))[:, None] * .55
    w = np.where(A > 1e-6, w, w > 0); return C * (1 - w[:, None]) + (np.array([.995, .905, .845]) * (1 - t) + np.array([.890, .665, .610]) * t) * w[:, None], w

def neck(C, A, P, N, eye):
    """Neck and the side of the jaw: a soft shade along the jaw line, deepest under the chin, fading to the nape.

    The paintings put a hard-edged pink shadow here, a different one in each view, so it broke up when turned.
    """
    x, y, z = np.abs(P[:, 0]), P[:, 1] - eye, P[:, 2]; edge = np.interp(y, [-.106, -.100, -.04], [.032, .014, -.007]); back = edge - z      # jaw line from the chin's root up to the ear lobe
    side = .0605 + .42 * (y + .038) + .28 * np.minimum(z + .025, 0); ear = ramp(side, side + .004, x) * ramp(-.047, -.042, y) * (z > -.036); low = ramp(-.55, -1., N[:, 1])
    on = ramp(-.300, -.280, y) * (x < .10) * np.maximum(ramp(-.004, .004, back) * ramp(-.005, -.020, y) * (1 - ear), np.maximum(ramp(-.056, -.070, y) * ramp(.022, .036, x), ramp(-.082, -.090, y) * ramp(.040, .028, z)))      # the last one: the crook between chin and neck
    t = np.where(back > 0, .62 * ramp(.050, .0, back) * ramp(-.02, -.075, y), .62 * ramp(-.028, .0, back) * ramp(-.05, -.085, y)); t = np.maximum(t, .62 * low * ramp(-.05, -.085, y) * ramp(.060, .020, z))[:, None]
    w = np.where(A > 1e-6, on, on > 0)[:, None]; return C * (1 - w) + (LIT * (1 - t) + np.array([.900, .690, .632]) * t) * w, on

LOW = np.array([(.0263, .0009), (.0279, -.0054), (.0314, -.0110), (.0342, -.0122), (.0405, -.0122), (.0467, -.0118), (.0527, -.0114), (.0583, -.0094), (.0629, -.0051), (.0658, .0009), (.0665, .0041)])      # edges of the left eye opening, heights from the eye
TOP = np.array([(.0263, .0009), (.0296, .0052), (.0341, .0082), (.0392, .0101), (.0443, .0117), (.0493, .0118), (.0541, .0108), (.0584, .0092), (.0626, .0068), (.0665, .0041)])
def lids(s, C, P, N, eye, mat):
    """Skin around the eye that only shows when the lids move.

    The front picture has a white rim and the lower lash line right below the opening. The lidline part shows
    them; on the skin they would turn into a white band when a laugh lifts the lower lid. So the lower lid gets the
    skin tone from just below. The fold over her left eye has white specks: it is taken from her right eye.
    """
    x, y = np.abs(P[:, 0]), P[:, 1] - eye; on = (P[:, 2] > s.mid + .012) * (x > .010) * (x < .092) * (np.abs(y) < .035); done = np.zeros(len(P)); i = np.where(on > 0)[0]
    if not len(i): return C, done
    q = np.stack([x[i], y[i]], 1); a, b = LOW[:-1], LOW[1:] - LOW[:-1]; t = np.clip(((q[:, None] - a) * b).sum(-1) / (b * b).sum(-1), 0, 1); near = a + t[..., None] * b; k = np.linalg.norm(q[:, None] - near, axis=-1).argmin(1); near = near[np.arange(len(q)), k]; d = np.linalg.norm(q - near, axis=1)
    below = q[:, 1] < near[:, 1] + .0004; w = below * ramp(.0064, .0038, d) * ramp(.0040, .0005, near[:, 1]); out = near - [.0465, 0]; out /= np.linalg.norm(out, axis=1, keepdims=True); v = next((v for v in s.views if v["name"] == "front"), None)
    if v is not None:
        tone = np.zeros((len(i), 3))
        for far in (.0066, .0074, .0082):
            e = near + out * far; X = np.stack([e[:, 0] * np.sign(P[i, 0]), e[:, 1] + eye, P[i, 2]], 1); X = (X - v["c"]) @ v["R"].T; tone += v["plain"][np.round(v["H"] / 2 - X[:, 1] * v["k"] - .5).astype(int), np.round(X[:, 0] * v["k"] + v["W"] / 2 - .5).astype(int)] / 3
        C[i] = C[i] * (1 - w[:, None]) + tone * w[:, None]; done[i] = w
    up = y[i] - np.interp(x[i], TOP[:, 0], TOP[:, 1]); m = (P[i, 0] > 0) * np.maximum(ramp(.0022, .0030, up) * ramp(.024, .018, up) * ramp(.062, .054, x[i]) * ramp(.014, .020, x[i]), (np.abs(up) < .0004) & (y[i] > .001)); j = i[m > 0]
    if len(j): c, sure = s(P[j] * [-1, 1, 1], N[j] * [-1, 1, 1], mat); m = (m[m > 0] * sure)[:, None]; C[j] = C[j] * (1 - m) + c * m; done[j] = np.maximum(done[j], m[:, 0])
    return C, done

def limbs(C, A, P, N):
    """Legs, forearms and waist in one even tone with soft shading.

    The paintings carry hard shadow edges of the hem and cuffs, and streaks where two views meet. Those read as
    stains as soon as the model is turned. The painted knee (ink lines, a pink patch) did too: it is now a faint
    warm tone on the kneecap, slightly deeper just below it.
    """
    x, y = np.abs(P[:, 0]), P[:, 1]; leg = (y < .86) & (x < .24); arm = (x > .24) & (y < 1.12); waist = (x < .20) & (y > 1.0) & (y < 1.20); inner = ramp(.1, 1., -N[:, 0] * np.sign(P[:, 0]))
    dim = np.where(leg, np.maximum(.72 * ramp(.69, .80, y), .14 * inner), np.where(arm, .55 * ramp(1.005, 1.06, y), np.where(waist, .50 * ramp(1.112, 1.140, y), 0))); cap = ramp(.2, .9, N[:, 2]) * leg; dim = dim + cap * (.27 * np.exp(-(((x - .086) / .026) ** 2 + ((y - .474) / .017) ** 2)) + .13 * np.exp(-(((x - .086) / .030) ** 2 + ((y - .510) / .034) ** 2))); T = LIT * (1 - dim[:, None]) + DIM * dim[:, None]
    navel = np.exp(-((x / .007) ** 4 + ((y - 1.107) / .008) ** 4)) * (N[:, 2] > .5) * (A > 0); w = np.where(leg, 1, np.where(arm, ramp(.922, .948, y), np.where(waist, 1 - navel, 0)))[:, None]
    spill = arm * np.maximum(ramp(.115, .085, C[:, 0] - C[:, 2]) * ramp(.90, .85, C[:, 1]), ramp(.80, .70, C[:, 0])); w = np.maximum(w, spill[:, None])      # grey of the skirt behind the hand
    return C * (1 - w) + T * w, w[:, 0]

def on_arm(v):
    """Points of the modelled pose that belong to an arm, sleeve included."""
    x, y = np.abs(v[..., 0]), v[..., 1]; return x > .118 + .5 * np.clip(1.30 - y, 0, .19)

class Painter:
    def __init__(s, S, cal, names=None, up=2):
        own = S["mat"] != studio.mt.INDEX["lidline"]; S = {**S, "v": S["at"], "f": S["f"][own], "mat": S["mat"][own], "cull": S["cull"][own]}; s.views = []; s.chin = cal[2] - .20; s.mid = cal[3]; s.face = [studio.mt.INDEX[n] for n in FACE]
        for n in names or VIEWS:
            f = next((PAINT / (n + e) for e in (".png", ".jpg") if (PAINT / (n + e)).exists()), None)
            if f is None: continue
            c = camera(n, cal[2]); W, H, k = c["w"] * up, c["h"] * up, c["scale"] * up; R = studio.rot(c["yaw"], c["pitch"]); q = (studio.widen(S, R[2]) - np.asarray(c["center"])) @ R.T
            Z, T, _ = studio.raster(np.stack([q[:, 0] * k + W / 2, H / 2 - q[:, 1] * k, q[:, 2], np.ones(len(q))], 1), S["f"], S["cull"], W, H)
            mat = np.where(T >= 0, S["mat"][T], -1); near = grow(Z, 11); far = grow(np.where(T >= 0, Z, -9.), 5, np.minimum)
            im = np.asarray(Image.open(f).convert("RGB").resize((W, H), Image.LANCZOS), np.float32) / 255
            for part in ("brow", "lash"):
                own = S["mat"] == studio.mt.INDEX[part]; t = studio.raster(np.stack([q[:, 0] * k + W / 2, H / 2 - q[:, 1] * k, q[:, 2], np.ones(len(q))], 1), S["f"][own], S["cull"][own], W, H)[1]
                im = heal(im, mat == studio.mt.INDEX["hair"], grow((t >= 0).astype(np.float32), 9 * up) > 0)
            hid = near - Z > .007; plain = im; arm = (T >= 0) & on_arm(S["v"][S["f"]].mean(1))[T]; r = max(1, int(.036 * k / 4)); shade = np.repeat(np.repeat(grow(np.where(arm, Z, -9.)[::4, ::4], r), 4, 0), 4, 1)[:H, :W] - Z > .030      # next to an arm that hangs in front: its outline and shadow are painted there
            if n in ("front", "q_left", "q_right"):      # forehead: one even skin tone, without the outlines and shadows painted along the fringe
                rows = (cal[2] + .021 - c["center"][1]) * k; ramp = np.clip((rows * -1 + H / 2 - np.arange(H)) / (.003 * k) + 1, 0, 1)[:, None] * (np.abs(np.arange(W) - W / 2) < .16 * k); skin = mat == studio.mt.INDEX["skin"]
                m = skin & (ramp > 0) & ~hid; tone = np.percentile(im[m & (ramp > .9)], 65, axis=0); a = np.where(hid | ~skin, ramp > 0, ramp)[..., None]; plain = im * (1 - a) + tone * a; hid = hid & ~(skin & (ramp > 0))
            safe = np.zeros((H, W), bool); fold = np.zeros((H, W), bool); lash = im
            if n in ("front", "q_left", "q_right"):
                row = lambda up: H / 2 - (cal[2] + up - c["center"][1]) * k
                deep = c["center"][2] + ((np.arange(W) + .5 - W / 2) / k * R[0, 2])[None] + ((H / 2 - np.arange(H) - .5) / k * R[1, 2])[:, None] + Z * R[2, 2]; ear = (mat == studio.mt.INDEX["skin"]) & (deep < s.mid + .012); was = plain
                plain, safe = calm(plain, mat == studio.mt.INDEX["skin"], np.isin(mat, [studio.mt.INDEX[i] for i in ("hair", "clip")]), k, row(.09), row(-.036)); plain = np.where(ear[..., None], was, plain); safe = (safe | (ramp > 0)) & ~ear
                if n == "front":      # the lid fold under the fringe is broken up by the tips: take it from her other eye
                    x = (np.arange(W) + .5 - W / 2) / k; y = np.arange(H); m = np.clip((-.010 - x) / .004, 0, 1)[None] * np.clip((x + .085) / .004, 0, 1)[None] * np.clip((y - row(.026)) / (.003 * k), 0, 1)[:, None] * np.clip((row(-.002) - y) / (.004 * k), 0, 1)[:, None]
                    plain = plain * (1 - m[..., None]) + plain[:, ::-1] * m[..., None]; safe |= m > .5; fold = m > .5; lash = np.where(fold[..., None], im[:, ::-1], im); lash = np.where((y < row(.0165))[:, None, None] & (fold | fold[:, ::-1])[..., None], plain, lash)      # the fold strip and the lid share one picture
                hid = hid & ~(safe & (mat == studio.mt.INDEX["skin"]))
            eye = im
            if n == "front":      # eye white: carried on behind iris and lashes, so its edge never shows a ring
                white = mat == studio.mt.INDEX["sclera"]; inner = (grow((~white).astype(np.float32), int(.0010 * k)) == 0).astype(np.float32); eye = np.zeros_like(im); left = np.ones((H, W, 1), np.float32)
                for r in (.0008, .003, .012, .05): q1 = blur(inner, max(1, int(r * k))); c1 = blur(im * inner[..., None], max(1, int(r * k))) / np.maximum(q1, 1e-4)[..., None]; a = np.clip(q1 / .2, 0, 1)[..., None] * left; eye += c1 * a; left = left - a
                eye = eye / np.maximum(1 - left, 1e-4); lid = (left[..., 0] < .5)
                eye = np.where(inner[..., None] > 0, im, eye)
            else: lid = np.zeros((H, W), bool)
            out = grow((T < 0).astype(np.float32), 4) > 0; rim = Z - far > .012
            s.views.append(dict(R=R, c=np.asarray(c["center"]), k=k, W=W, H=H, Z=Z, mat=mat, im=im, plain=plain, hid=hid, rim=rim, out=out, safe=safe, fold=fold, lash=lash, eye=eye, lid=lid, shade=shade, name=n))
    def __call__(s, P, N, mat):
        """Colour and confidence (0..1) for points P with normals N of material number mat."""
        C = np.zeros((len(P), 3)); A = np.zeros(len(P)); best = np.zeros(len(P)); kind = NAMES[int(mat)]; copy = kind == "lidline"      # the lid line keeps the drawing as it is
        if copy: kind, mat = "skin", studio.mt.INDEX["skin"]
        if kind in ("mouth", "teeth", "tongue", "lipline", "socket"): return C, A      # no picture shows them
        for v in s.views:
            q = (P - v["c"]) @ v["R"].T; x = q[:, 0] * v["k"] + v["W"] / 2 - .5; y = v["H"] / 2 - q[:, 1] * v["k"] - .5; i, j = np.round(x).astype(int), np.round(y).astype(int)
            ok = (i > 2) & (j > 2) & (i < v["W"] - 3) & (j < v["H"] - 3); i, j = np.clip(i, 0, v["W"] - 1), np.clip(j, 0, v["H"] - 1)
            face = np.abs(N @ v["R"][2]); deep = v["Z"][j, i] - q[:, 2]; same = (deep < .0025 + .004 * (1 - face)) & (v["mat"][j, i] == mat) & (face > .12)
            if v["name"] == "front" and kind in FACE:      # eyes, lashes and lids are one drawing: thin edges take its colour even where parts overlap
                same |= (deep < (.0015 if kind == "skin" else .006 if kind == "lash" else .02)) & np.isin(v["mat"][j, i], s.face) & (P[:, 1] > s.chin) & (face > .12 if kind == "skin" else True); face = face if kind == "skin" else np.maximum(face, .85)
                if kind == "skin": lies = v["safe"][j, i] & (deep < .06) & (P[:, 1] > s.chin) & (P[:, 2] > s.mid + .012); same |= lies; face = np.where(lies, np.maximum(face, .5), face)      # cleaned skin also colours what the fringe and the lid fold hide
                if kind == "sclera": same = v["lid"][j, i]
                if kind in ("lash", "brow"): same |= (v["fold"] | v["fold"][:, ::-1])[j, i] & (deep < .06) & (P[:, 1] > s.chin)
            ok &= same; one = v["name"] == "front" and kind in FACE and kind != "skin"      # the eye is one drawing: nothing in front of it makes it less sure
            edge = np.minimum(np.minimum(i, v["W"] - i), np.minimum(j, v["H"] - j)) / (.06 * v["W"]); w = ok * face ** 7 * np.clip(edge, 0, 1) * (1 if one else np.where(v["hid"][j, i] & ~(v["safe"][j, i] & (kind == "skin")), .02, 1) * np.where(v["rim"][j, i], .15, 1))
            if not w.any(): continue
            x0, y0 = np.clip(np.floor(x).astype(int), 0, v["W"] - 2), np.clip(np.floor(y).astype(int), 0, v["H"] - 2); a, b = np.clip(x - x0, 0, 1)[:, None], np.clip(y - y0, 0, 1)[:, None]; im = v[{"skin": "plain", "sclera": "eye", "lash": "lash", "brow": "lash"}.get(kind, "im")]
            col = (im[y0, x0] * (1 - a) + im[y0, x0 + 1] * a) * (1 - b) + (im[y0 + 1, x0] * (1 - a) + im[y0 + 1, x0 + 1] * a) * b
            w = w ** 1.6 * (v["k"] / 4400) ** 2 * trust(col, kind) * np.where(v["out"][j, i], .0003, 1)
            if kind == "hair": w = w * np.where((np.abs(P[:, 1] - s.chin - .215) < .03) & (np.abs(P[:, 0]) < .075) & (P[:, 2] > s.mid), np.clip((.34 - col[:, 1]) / .06, .0002, 1), 1)      # skin showing between the fringe tips
            if kind in ("skirt", "jacket", "belt"): w = w * np.where(v["shade"][j, i] & ~on_arm(P), 1e-5, 1)
            if kind == "brow": w = w * np.where((P[:, 0] < 0) & (P[:, 1] > s.chin + .227), np.clip((.45 - col[:, 1]) / .1, 1e-7, 1), 1)      # pink shadow between the fringe tips
            if kind == "skin": w = w * np.where(v["hid"][j, i] & ~v["safe"][j, i], .001, 1)      # outlines of the fringe must not land on the forehead
            if v["name"] == "front" and kind in FACE: w = w * np.where(P[:, 1] > s.chin, np.where(v["hid"][j, i] & ~v["safe"][j, i] & (not one), 1, 60), 1)
            C += col * w[:, None]; A += w; best = np.maximum(best, w)
        C = C / np.maximum(A, 1e-9)[:, None]
        if kind == "skin":      # the skirt's shadow painted across the fingertips reads as dirt: lift it to the lit tone, keep the nails
            C, even = limbs(C, A, P, N); C, turn = jaw(C, A, P, N, s.chin + .20, s.mid); C, side = neck(C, A + turn, P, N, s.chin + .20); C, lid = (C, 0) if copy else lids(s, C, P, N, s.chin + .20, mat); even = np.maximum(np.maximum(np.maximum(even, side), turn), lid); on = (np.abs(P[:, 0]) > .30) & (P[:, 1] < s.chin - .40); d = np.clip((.80 - C[:, 1]) / .10, 0, 1) * np.clip((C[:, 1] - .40) / .12, 0, 1) * on; C = np.clip(C * (1 + d[:, None] * [.16, .29, .34]), 0, 1)
            return C, np.maximum(np.clip(best / .0008, 0, 1), even)
        if kind == "sole":      # the tread is plain rubber; the side stripes must not run on underneath
            under = np.maximum(ramp(-.45, -.70, N[:, 1]), ramp(-.005, -.009, P[:, 1]))[:, None]; return C * (1 - under) + np.array([.205, .200, .220]) * under, np.maximum(np.clip(best / .0008, 0, 1), under[:, 0])
        if kind == "jacket":      # the side picture shows the sleeve pocket a second time, further back: take that cloth from the other sleeve
            m = ramp(.160, .175, P[:, 0]) * ramp(1.170, 1.185, P[:, 1]) * ramp(1.335, 1.325, P[:, 1]) * ramp(.006, -.002, P[:, 2])
            if (m > 0).any(): i = np.where(m > 0)[0]; c, a = s(P[i] * [-1, 1, 1], N[i] * [-1, 1, 1], mat); a = a * m[i]; b = np.clip(best[i] / .0008, 0, 1) * (1 - m[i]); C[i] = (C[i] * b[:, None] + c * a[:, None]) / np.maximum(a + b, 1e-6)[:, None]; best[i] = (a + b) * .0008
        if kind == "skirt":      # the sides lie behind the hands in every picture: plain pleats there
            best = np.minimum(best, .0008) * ramp(.93, .82, np.abs(P[:, 0]) / np.hypot(P[:, 0], P[:, 2] + .010))
        if kind == "jacket":      # cream cloth: half as much painted shadow, so its edges stay quiet from every side
            cream = ramp(.50, .62, C[:, 1]) * ramp(.02, .05, C[:, 0] - C[:, 2]); C = C + .55 * (cream * (C[:, 0] < .955))[:, None] * np.maximum(np.array([.955, .930, .880]) - C, 0)
        if kind == "sockb":      # the painted knee folds read as stains: plain cloth there, lighter where it faces front
            t = (.9 * ramp(.36, .42, P[:, 1]) * ramp(.64, .57, P[:, 1]))[:, None]; z = ramp(.1, 1., N[:, 2])[:, None]; C = C * (1 - t) + (np.array([.205, .200, .195]) * (1 - z) + np.array([.275, .260, .250]) * z) * t
        return C, np.clip(best / .0008, 0, 1) * (.45 if kind == "mint" else 1)      # mint: the views disagree in tone, so the plain paint evens them out
