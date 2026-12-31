"""Arms, hands, legs and the skirt: where their joints sit, how skin and clothes follow them, and what hair and skirt may not pass through.

Everything is written for her left side (x > 0); the right side is the mirror image.
"""
import numpy as np
from bones import ramp

SHOULDER, ELBOW, WRIST = np.array([.122, 1.365, -.015]), np.array([.226, 1.155, -.020]), np.array([.335, .950, .018])
HIP, KNEE, ANKLE, BALL = np.array([.074, .905, -.010]), np.array([.086, .475, -.018]), np.array([.086, .092, -.030]), np.array([.097, .022, .072])
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little"); FLIP = np.array([-1., 1, 1]); FLOOR = -.012
unit = lambda v: v / np.linalg.norm(v)

def across(v, mask, f, ring):
    """Distance over the skin from a ring of points, inside mask."""
    import heapq
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.unique(np.sort(e[mask[e].all(1)], 1), axis=0); near = {}; D = np.full(len(v), np.inf); D[ring] = 0; q = [(0., i) for i in ring]
    for a, b in e: d = np.linalg.norm(v[a] - v[b]); near.setdefault(a, []).append((b, d)); near.setdefault(b, []).append((a, d))
    while q:
        d, i = heapq.heappop(q)
        if d > D[i]: continue
        for j, l in near.get(i, ()):
            if d + l < D[j]: D[j] = d + l; heapq.heappush(q, (d + l, j))
    return D, e

def pieces(idx, e):
    lab = {i: i for i in idx}
    def top(i):
        while lab[i] != i: lab[i] = i = lab[lab[i]]
        return i
    for a, b in e:
        if a in lab and b in lab: lab[top(a)] = top(b)
    g = {}; [g.setdefault(top(i), []).append(i) for i in idx]; return [np.array(x) for x in g.values() if len(x) > 20]

class Hand:
    """The five fingers of the left hand, found as the pieces that come apart when the hand is cut further and further from the wrist."""
    def __init__(s, v, f):
        h = (v[:, 0] > .2) & (v[:, 1] < .975); D, e = across(v, h, f, np.where(h & (np.abs(v[:, 1] - .962) < .006))[0]); D[~np.isfinite(D)] = -1; s.D = D
        thumb = min(pieces(np.where(h & (D > .064))[0], e), key=lambda i: -v[i, 2].mean()); rest = sorted((i for i in pieces(np.where(h & (D > .092))[0], e) if not np.isin(i, thumb).any()), key=lambda i: -v[i, 2].mean()); s.parts = [thumb, *rest]
        if len(s.parts) != 5: raise SystemExit(f"found {len(s.parts)} fingers instead of 5")
        s.first = [.046] + [.080] * 4; s.joints, s.knots, s.frames = [], [], []; mid = v[s.parts[2]].mean(0)
        for n, i in enumerate(s.parts):
            end = D[i].max(); k = np.array([s.first[n], s.first[n] + (end - s.first[n]) * (.42 if n else .45), s.first[n] + (end - s.first[n]) * (.71 if n else .74), end]); lo = D[i].min(); c = lambda d: v[i][np.abs(D[i] - d) < .006].mean(0); tip = v[i][D[i] > end - .004].mean(0); a, b = c(lo + .008), c(k[2]); q = np.stack([a + (b - a) * (k[0] - lo - .008) / (k[2] - lo - .008), c(k[1]) if k[1] > lo + .004 else a + (b - a) * (k[1] - lo - .008) / (k[2] - lo - .008), b, tip]); s.joints.append(q); s.knots.append(k)
        way = unit(v[s.parts[2]][D[s.parts[2]] > .14].mean(0) - WRIST); over = unit(v[s.parts[1]].mean(0) - v[s.parts[4]].mean(0)); s.palm = unit(np.cross(over, way)); s.palm *= -np.sign(s.palm[0]); s.way = way
        for n, q in enumerate(s.joints): d = unit(q[3] - q[0]); z = s.palm if n else unit(mid + .02 * s.palm - q[2]); s.frames.append(facing(d, z))
        s.side = [v[i][D[i] < D[i].min() + .012].mean(0) for i in s.parts]

    def weights(s, v):
        """(n, 15) share of each finger bone; what is left belongs to the hand."""
        W = np.zeros((len(v), 15)); D = s.D; own = np.full(len(v), -1)
        for n, i in enumerate(s.parts): own[i] = n
        web = np.where((D > .070) & (own < 0))[0]; own[web] = 1 + np.argmin([np.linalg.norm(v[web] - s.side[n], axis=1) for n in range(1, 5)], 0)      # the skin between the fingers
        low = np.where((D > .034) & (D <= .064) & (v[:, 2] > .050))[0]; own[low] = 0
        for n in range(5):
            i = np.where(own == n)[0]; k, d = s.knots[n], D[i]; r = .012 if n else .014; a = ramp(k[0] - r, k[0] + r, d) * (ramp(.046, .058, v[i, 2]) if n == 0 else 1); b, c = ramp(k[1] - .007, k[1] + .007, d), ramp(k[2] - .006, k[2] + .006, d); W[i, 3 * n:3 * n + 3] = np.stack([a * (1 - b), a * b * (1 - c), a * b * c], 1)
        l, r = np.where((v[:, 0] > .2) & (v[:, 1] < .98))[0], np.where((v[:, 0] < -.2) & (v[:, 1] < .98))[0]
        for c in np.array_split(r, 8): W[c] = W[l[np.linalg.norm(v[c][:, None] * FLIP - v[l][None], axis=-1).argmin(1)]]      # the right hand is the mirror image
        return W

def facing(down, front):
    """Axes of a limb: -y runs along it, z is the side it bends towards."""
    y = -unit(down); z = unit(front - y * (front @ y)); return np.stack([np.cross(y, z), y, z], 1)

def skeleton(hand):
    """[(name, parent, place, axes)]; axes None: the world's. For an upper arm the angles count from an arm that hangs straight down."""
    arm = facing(unit(ELBOW - SHOULDER) * [1, 1, 0], np.array([0, 0, 1.])); fore = facing(unit(WRIST - ELBOW), np.array([0, 0, 1.])); palm = facing(hand.way, hand.palm)
    out = [("Shoulder", "Chest", np.array([.030, 1.395, -.010]), None), ("UpperArm", "Shoulder", SHOULDER, arm), *((f"UpperTwist{i + 1}", f"UpperTwist{i}" if i else "UpperArm", SHOULDER, arm) for i in range(3)), ("LowerArm", "UpperTwist3", ELBOW, fore), ("Hand", "LowerArm", WRIST, palm)]
    for n, q, F in zip(FINGERS, hand.joints, hand.frames): out += [(f"{n}{i + 1}", "Hand" if i == 0 else f"{n}{i}", q[i], F) for i in range(3)]
    return out + [("UpperLeg", "Hips", HIP, None), ("LowerLeg", "UpperLeg", KNEE, None), ("Foot", "LowerLeg", ANKLE, None), ("Toes", "Foot", BALL, None)]

def bend(v, at, a, b, r):
    """0 before a joint, 1 behind it."""
    return ramp(-r, r, (v - at) @ unit(unit(at - a) + unit(b - at)))

def kind(name, p):
    if name == "Connected_skin": return "skin"
    if name == "pocket" or (name, p) in {("jacket", 3), ("jacket", 4), ("mintpart", 8), ("mintpart", 9)}: return "sleeve"
    if p in (57, 58, 59) and name in ("belt", "hard", "glass"): return "watch"
    if name in ("shoe", "sole", "pad", "lace") or (name == "mintpart" and p in (23, 24, 42, 43)): return "shoe"
    if name in ("sockb", "sockw"): return "sock"
    if name in ("belt", "hard"): return "belt"
    return "torso"

TWIST = (.10, .36, .60, .82)      # where along the upper arm its turn about itself is 0, 1/3, 2/3 and all: the shoulder seam stays, the elbow turns
def share(v, what, names):
    """Shares {bone: weight} of the points v (already mirrored to the left side) for the limbs; 1 - sum is left for the trunk."""
    x, y, z = v.T; one, no = np.ones(len(v)), np.zeros(len(v)); W = {}
    if what in ("skin", "sleeve", "torso", "watch"):
        t = ramp(.080, .158, x)
        if what == "skin": low = ramp(-.010, .012, x - (.118 + .5 * np.minimum(1.30 - y, .19))); k = ramp(1.33, 1.27, y); a = t * (1 - k) + low * k
        elif what == "sleeve": a = np.maximum(t, ramp(1.34, 1.27, y))
        elif what == "watch": a = one
        else: a = .85 * t * ramp(1.24, 1.35, y)
        s = ramp(.040, .100, x) * ramp(1.26, 1.36, y) * (1 - a); e = bend(v, ELBOW, SHOULDER, WRIST, .045); h = bend(v, WRIST, ELBOW, WRIST + (WRIST - ELBOW), .016) if what != "watch" else no
        if what == "watch": e = one
        d = ELBOW - SHOULDER; t = np.clip(np.interp((v - SHOULDER) @ d / (d @ d), TWIST, range(4)), 0, 3)
        W.update(Shoulder=s, **{b: a * (1 - e) * np.maximum(1 - np.abs(t - i), 0) for i, b in enumerate(("UpperArm", "UpperTwist1", "UpperTwist2", "UpperTwist3"))}, LowerArm=a * e * (1 - h), Hand=a * e * h)
    if what in ("skin", "sock", "shoe"):
        leg = one if what != "skin" else ramp(.985, .860, y) * (1 - sum(W.values())); k = bend(v, KNEE, HIP, ANKLE, .070); f = one if what == "shoe" else ramp(.118, .072, y); toe = ramp(-.016, .016, z - BALL[2]) * f; k = np.maximum(k, f)
        W.update(UpperLeg=leg * (1 - k), LowerLeg=leg * k * (1 - f), Foot=leg * f * (1 - toe), Toes=leg * toe)
    return W

def follow(v, name, pid, names, trunk, hand=None):
    """Weights (n, bones) of a mesh. trunk: weights of the five trunk bones."""
    out = np.zeros((len(v), len(names)))
    for p in np.unique(pid):
        i = np.where(pid == p)[0]; what = kind(name, p); left = v[i, 0] >= 0; q = np.abs(v[i] * [1, 0, 0]) + v[i] * [0, 1, 1]; W = {b: x * (1 - ramp(1.40, 1.44, v[i, 1])) if what == "skin" else x for b, x in share(q, what, names).items()}; w = np.zeros((len(i), len(names))); mid = ramp(-.022, .022, v[i, 0]) if what == "skin" else left.astype(float)
        for b, x in W.items():
            l = np.where(v[i, 1] > .80, mid, left) if "Leg" in b else left.astype(float); w[:, names.index("L_" + b)] += x * l; w[:, names.index("R_" + b)] += x * (1 - l)
        if hand is not None:
            F = hand[i]
            for s, on in (("L_", left), ("R_", ~left)):
                h = w[:, names.index(s + "Hand")].copy() * on
                for k in range(15): w[:, names.index(f"{s}{FINGERS[k // 3]}{k % 3 + 1}")] = h * F[:, k]
                w[on, names.index(s + "Hand")] = (h * (1 - F.sum(1)))[on]
        rest = np.clip(1 - w.sum(1), 0, 1)[:, None]; w[:, :5] = rest * (trunk[i] if what != "belt" else np.eye(5)[[0] * len(i)]); out[i] = w
    return out

def radius(v, a, b, lo, hi, part=80):
    """Radius of a limb near both ends."""
    d = b - a; L = np.linalg.norm(d); t = (v - a) @ d / L ** 2; r = np.linalg.norm(v - a - t[:, None] * d, axis=1); return [float(np.percentile(r[(t > x) & (t < y)], part)) for x, y in (lo, hi)]

def capsules(M, names):
    """[bone, end, end, radius, radius, for whom] in the modelled pose, both sides."""
    skin, jacket, sleeve = M["Connected_skin"]["v"], M["jacket"]["v"], M["jacket"]["pid"]; left = jacket[(sleeve == 4)]; arm = skin[(skin[:, 0] > .2)]; leg = skin[(skin[:, 0] > 0) & (skin[:, 1] < .9) & (skin[:, 0] < .2)]; palm = WRIST + unit(WRIST - ELBOW) * .10
    rows = [("UpperArm", SHOULDER, ELBOW, *radius(left, SHOULDER, ELBOW, (.35, .6), (.8, 1.05)), "hair"), ("LowerArm", ELBOW, WRIST, *radius(left, ELBOW, WRIST, (-.05, .2), (.4, .6)), "hair"), ("Hand", WRIST, palm, .026, .034, "hair"), ("UpperLeg", HIP, KNEE, *radius(leg, HIP, KNEE, (.1, .35), (.8, 1.0)), "skirt")]
    return [dict(bone=names.index(s + b), a=(p * f).round(4).tolist(), b=(q * f).round(4).tolist(), r=[round(r0, 4), round(r1, 4)], who=w) for b, p, q, r0, r1, w in rows for s, f in (("L_", 1), ("R_", FLIP))]

def lids():
    """Discs that close the armholes of the torso, so it can be told apart from the air without the arms."""
    d = unit(ELBOW - SHOULDER); c = SHOULDER + d * .055; u = unit(np.cross(d, [0, 0, 1.])); w = np.cross(d, u); a = np.linspace(0, 2 * np.pi, 25)[:-1]; ring = c + .064 * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w); V = np.vstack([c, ring]); F = np.array([(0, 1 + i, 1 + (i + 1) % 24) for i in range(24)])
    n = np.cross(V[F[0, 1]] - V[0], V[F[0, 2]] - V[0]); F = F if n @ d > 0 else F[:, ::-1]; return [(V, F), (V * FLIP, F[:, ::-1])]

def trunk_only(v, f):
    """Faces of v that are not on the arms beyond the lids."""
    d = unit(ELBOW - SHOULDER); q = np.abs(v * [1, 0, 0]) + v * [0, 1, 1]; x, y = q[:, 0], q[:, 1]; far = ((q - SHOULDER) @ d > .055) & (x > .118 + .5 * np.maximum(1.30 - y, 0)); return f[~far[f].any(1)]

def skirt(v, chains=24, top=.985, parts=4):
    """Centre lines of the skirt's chains, and for every point its two chains and its place along them."""
    c = v[:, [0, 2]].mean(0); a = np.arctan2(v[:, 0] - c[0], v[:, 2] - c[1]) % (2 * np.pi); step = 2 * np.pi / chains; lines = []
    for k in range(chains):
        near = np.abs((a - k * step + np.pi) % (2 * np.pi) - np.pi) < step * .75; q = v[near]; low = q[:, 1].min(); ys = np.linspace(top, low, parts * 3 + 1); r = np.array([np.linalg.norm(q[np.argsort(np.abs(q[:, 1] - y))[:24]][:, [0, 2]] - c, axis=1).mean() for y in ys]); r = np.convolve(np.pad(r, 1, mode="edge"), [.25, .5, .25], "valid"); lines.append(np.stack([c[0] + r * np.sin(k * step), ys, c[1] + r * np.cos(k * step)], 1))
    u = a / step; k = np.floor(u).astype(int) % chains; t = u - np.floor(u); return lines, k, (k + 1) % chains, t * t * (3 - 2 * t)
