"""Put bones into out/NAME.glb: body bones, one chain per hair lock and skirt strip, thin wisps, and what they rest on.

export.py calls main(). Alone it takes a few seconds, because the painted texture is kept:
uv run --no-project --with pillow --with numpy python rig/rig.py
"""
import json, struct, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; sys.path[:0] = [str(HERE.parent), str(HERE)]
import build, bones, face, limbs, solid
ROOM = dict(face=.016, back=.009, side=.009, under=.006, wisp=.006, skirt=.012)      # how far a joint keeps from cloth and skin, about half the lock
GLB = build.character.GLB; HEADPARTS = ("Sclera", "Iris", "Pupil", "Catchlight", "Lashes", "Brows", "clip", "Mouth", "Teeth", "Tongue", "Lipline", "Socket", "Lidline"); WISP = dict(back=3, side=2, face=2)

class File:
    """The GLB without an earlier rig, ready to take new arrays."""
    def __init__(s, path):
        b = path.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; s.j = j = json.loads(b[20:20 + n]); s.blob = b[28 + n:]; old = j["asset"].setdefault("extras", {}).get("plain")
        if old:
            s.blob = s.blob[:old["bytes"]]; j["bufferViews"] = j["bufferViews"][:old["views"]]; j["accessors"] = j["accessors"][:old["accessors"]]; j["meshes"] = j["meshes"][:old["meshes"]]; j["nodes"] = j["nodes"][:old["meshes"]]; j["scenes"] = [dict(nodes=list(range(old["meshes"])))]; j.pop("skins", None)
            for m in j["meshes"]: [m["primitives"][0]["attributes"].pop(k, None) for k in ("JOINTS_0", "WEIGHTS_0")]; m["primitives"][0].pop("targets", None); m.pop("extras", None); m.pop("weights", None)
            for x in j["nodes"]: x.pop("skin", None)
        else: j["asset"]["extras"]["plain"] = dict(bytes=len(s.blob), views=len(j["bufferViews"]), accessors=len(j["accessors"]), meshes=len(j["meshes"]))
    def read(s, i): a = s.j["accessors"][i]; w = dict(SCALAR=1, VEC2=2, VEC3=3)[a["type"]]; return np.frombuffer(s.blob, {5126: "<f4", 5125: "<u4"}[a["componentType"]], a["count"] * w, s.j["bufferViews"][a["bufferView"]]["byteOffset"]).reshape(-1, w)
    def view(s, a): raw = a.tobytes(); s.j["bufferViews"].append(dict(buffer=0, byteOffset=len(s.blob), byteLength=len(raw))); s.blob += raw + b"\0" * (-len(raw) % 4); return len(s.j["bufferViews"]) - 1
    def put(s, a, typ, ct, box=False): x = dict(bufferView=s.view(a), componentType=ct, count=a.size if typ == "SCALAR" else len(a), type=typ); x.update(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if box else {}); s.j["accessors"].append(x); return len(s.j["accessors"]) - 1
    def sparse(s, D):
        """A morph target: only the points that move are stored."""
        i = np.where(D.any(1))[0]; s.j["accessors"].append(dict(componentType=5126, count=len(D), type="VEC3", min=D.min(0).tolist(), max=D.max(0).tolist(), sparse=dict(count=len(i), indices=dict(bufferView=s.view(i.astype("<u4")), componentType=5125), values=dict(bufferView=s.view(D[i]))))); return len(s.j["accessors"]) - 1
    def write(s, path): s.j["buffers"] = [dict(byteLength=len(s.blob))]; t = json.dumps(s.j).encode(); t += b" " * (-len(t) % 4); path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(s.blob)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(s.blob), b"BIN\0") + s.blob)

class Rig:
    def __init__(s, limb):
        s.pos = [np.array(p, float) for _, p in bones.BODY.values()]; s.up = [None if a is None else bones.NAMES.index(a) for a, _ in bones.BODY.values()]; s.name = list(bones.NAMES); s.chains = []; s.axes = {}
        for side, f in (("L_", np.ones(3)), ("R_", limbs.FLIP)):
            for n, up, p, F in limb:
                if F is not None: s.axes[len(s.pos)] = (np.diag(f) @ F @ np.diag(f)).round(6).ravel().tolist()
                s.pos.append(p * f); s.up.append(s.name.index(up if up in bones.NAMES else side + up)); s.name.append(side + n)
        s.body = len(s.pos)
    def chain(s, name, c, g, seg=bones.SEG, least=3):
        arc, knots = bones.chain(c, g["free"], seg, least); q = np.stack([np.interp(knots, arc, c[:, i]) for i in range(3)], 1); first = len(s.pos)
        for i in range(len(q) - 1): s.pos.append(q[i]); s.up.append(g.get("root", bones.HEAD) if i == 0 else first + i - 1); s.name.append(f"{name}_{i}")
        s.chains.append(dict(first=first, q=q, wind=g["wind"], stiff=g["stiff"], kind=g["kind"], root=g.get("root", bones.HEAD), wide=None)); return arc, knots, first

def rows(m, p):
    """Vertex numbers of lock p as (rows, columns)."""
    i = np.where(m["pid"] == p)[0]; t = m["uv"][i, 1]; k = int((np.abs(t - t[0]) < 1e-9).sum()); return i.reshape(-1, k)

def wisps(rig, m, p, g, tex, rng):
    """Thin strands lying just under the surface of a lock, with the lock's own paint. The wind pulls them out."""
    I = rows(m, p); n, k = I.shape; w = k // 2 + 1; top = m["v"][I[:, :w]]; low = m["v"][I[:, w:]].mean(1); T = tex[I[:, :w]]; out = []; free = np.argmax(top.mean(1)[:, 1] < g["free"])
    for a in range(WISP[g["kind"]]):
        r0 = int(free + (n - free) * rng.uniform(.12, .40)); lat = 1 + (w - 3) * (a + rng.uniform(.2, .8)) / WISP[g["kind"]]; drift = rng.uniform(-.5, .5); R = np.arange(r0, n - 1); u = np.linspace(0, 1, len(R)); wide = rng.uniform(.0032, .0058) * np.clip(u / .15, .05, 1) * np.clip((1 - u) / .6, .22, 1); L = np.clip(lat + drift * u, 1, w - 2); j = np.minimum(L.astype(int), w - 3); f = (L - j)[:, None]; at = lambda A: A[R, j] * (1 - f) + A[R, j + 1] * f
        c = at(top); inn = low[R] - c; c = c + inn * np.minimum(.45, .0022 / (np.linalg.norm(inn, axis=1) + 1e-6))[:, None]; side = top[R, -1] - top[R, 0]; side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9; N = -inn / (np.linalg.norm(inn, axis=1, keepdims=True) + 1e-9)
        V = np.stack([c - side * wide[:, None] / 2, c + N * wide[:, None] * .22, c + side * wide[:, None] / 2], 1); q = np.arange(len(R) * 3).reshape(-1, 3); F = np.concatenate([np.stack([q[:-1, i], q[:-1, i + 1], q[1:, i + 1], q[1:, i]], 1) for i in (0, 1)]); arc, knots, first = rig.chain(f"wisp{len(rig.chains)}", c, dict(free=9., wind=g["wind"] * rng.uniform(1.5, 2.1), stiff=.02, kind="wisp"), .06)
        out.append(dict(v=V.reshape(-1, 3), n=np.repeat(N, 3, 0), t=np.repeat(at(T), 3, 0), f=np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]), w=[np.repeat(x, 3, 0) for x in bones.spread(arc, knots, first)]))
    return out

def pairs(chains, reach=.05, most=4):
    """Neighbouring joints of different locks; they pull on each other, so the hair moves as one head of hair."""
    Q = np.concatenate([c["q"][1:] for c in chains]); own = np.concatenate([np.full(len(c["q"]) - 1, i) for i, c in enumerate(chains)]); d = np.linalg.norm(Q[:, None] - Q[None], axis=-1); d[own[:, None] == own[None]] = 9; cloth = np.concatenate([np.full(len(c["q"]) - 1, c["kind"] == "skirt") for c in chains]); d[cloth[:, None] != cloth[None]] = 9; out = set()
    for i in range(len(Q)):
        for j in np.argsort(d[i])[:most]:
            if d[i, j] < (.09 if cloth[i] else reach): out.add((min(i, j), max(i, j)))
    return np.array(sorted(out))

def main():
    M, _, _ = build.assemble(strands=False); mimic = face.shapes(M); g = File(GLB); j = g.j; skin = M["Connected_skin"]; hand = limbs.Hand(skin["v"], skin["f"]); rig = Rig(limbs.skeleton(hand)); fingers = hand.weights(skin["v"]); rng = np.random.default_rng(5); extra = []; skinned = {}
    for i, mesh in enumerate(j["meshes"]):
        name = mesh["name"]; m = M[name]; a = mesh["primitives"][0]["attributes"]; v = g.read(a["POSITION"]); key = {}; [(key.__setitem__(x.tobytes(), k), key.__setitem__((x.tobytes(), y < 0), k)) for k, (x, y) in enumerate(zip(np.round(m["v"], 7).astype("<f4"), m["n"][:, 1]))]; idx = np.array([key.get((x.tobytes(), y < 0), key.get(x.tobytes(), -1)) for x, y in zip(v, g.read(a["NORMAL"])[:, 1])])      # the two lips touch, so the normal tells them apart
        if (idx < 0).any(): raise SystemExit(f"{name}: {(idx < 0).sum()} points of the GLB are not in the model. Run export.py first.")
        J = np.zeros((len(m["v"]), 4), int); W = np.zeros((len(m["v"]), 4))
        if name.split("_")[0] in HEADPARTS: J[:, 0] = bones.HEAD; W[:, 0] = 1
        elif name in ("hair", "mint"):
            J[:, 0] = bones.HEAD; W[:, 0] = 1; tex = np.zeros((len(m["v"]), 2)); tex[idx] = g.read(a["TEXCOORD_0"])
            for p in np.unique(m["pid"]):
                k = bones.group(name, p)
                if not k: continue
                I = rows(m, p); arc, knots, first = rig.chain(f"{name}{p}", m["v"][I].mean(1), k, least=2 if k["kind"] == "fringe" else 3, seg=.03 if k["kind"] in ("fringe", "loose") else bones.SEG); q, w = bones.spread(arc, knots, first); J[I, :2] = q[:, None]; W[I] = 0; W[I, :2] = w[:, None]
                if k["kind"] in ("face", "side"): e = (m["v"][I[:, I.shape[1] // 2]] - m["v"][I[:, 0]]) * .40; rig.chains[-1]["wide"] = np.stack([np.interp(knots, arc, e[:, a]) for a in range(3)], 1)      # from the middle towards one edge
                if k["kind"] in WISP: extra += wisps(rig, m, p, k, tex, rng)
        elif name == "skirt":
            lines, a, b, t = limbs.skirt(m["v"]); got = []
            for k, c in enumerate(lines): arc, knots, first = rig.chain(f"skirt{k}", c, dict(free=9., wind=.55, stiff=.10, kind="skirt", root=bones.HIPS), least=4, seg=.052); got.append((c, arc, knots, first))
            for h, (own, part) in enumerate(((a, 1 - t), (b, t))):
                for k, (c, arc, knots, first) in enumerate(got): r = np.where(own == k)[0]; q, w = bones.spread(np.interp(-m["v"][r, 1], -c[:, 1], arc) - np.maximum(m["v"][r, 1] - c[0, 1], 0), knots, first, bones.HIPS); J[r, 2 * h:2 * h + 2] = q; W[r, 2 * h:2 * h + 2] = w * part[r, None]
        else:
            w = limbs.follow(m["v"], name, m["pid"] if m.get("pid") is not None else np.zeros(len(m["v"]), int), rig.name[:rig.body], bones.body(m["v"], name in ("Connected_skin", "top")), fingers if name == "Connected_skin" else None); o = np.argsort(-w, 1)[:, :4]; J, W = o, np.take_along_axis(w, o, 1)
        J = np.where(W > 0, J, 0); skinned[i] = (J[idx], W[idx] / W[idx].sum(1, keepdims=True))
        if name in mimic: D = {k: x[idx].astype("<f4") for k, x in mimic[name].items() if x[idx].any()}; mesh["primitives"][0]["targets"] = [dict(POSITION=g.sparse(x)) for x in D.values()]; mesh["extras"] = dict(targetNames=list(D)); mesh["weights"] = [0] * len(D)
    for i, (J, W) in skinned.items(): j["meshes"][i]["primitives"][0]["attributes"].update(JOINTS_0=g.put(J.astype("<u2"), "VEC4", 5123), WEIGHTS_0=g.put(W.astype("<f4"), "VEC4", 5126))
    o = np.cumsum([0] + [len(e["v"]) for e in extra]); cat = lambda k: np.concatenate([e[k] for e in extra]); J, W = (np.pad(np.concatenate([e["w"][i] for e in extra]), ((0, 0), (0, 2))) for i in (0, 1)); hair = [x["name"] for x in j["meshes"]].index("hair")
    j["meshes"].append(dict(name="wisps", primitives=[dict(material=j["meshes"][hair]["primitives"][0]["material"], indices=g.put(np.concatenate([e["f"] + k for e, k in zip(extra, o)]).astype("<u4").ravel(), "SCALAR", 5125), attributes=dict(POSITION=g.put(cat("v").astype("<f4"), "VEC3", 5126, True), NORMAL=g.put(cat("n").astype("<f4"), "VEC3", 5126), TEXCOORD_0=g.put(cat("t").astype("<f4"), "VEC2", 5126), JOINTS_0=g.put(J.astype("<u2"), "VEC4", 5123), WEIGHTS_0=g.put(W.astype("<f4"), "VEC4", 5126)))])); j["nodes"].append(dict(name="wisps", mesh=len(j["meshes"]) - 1))
    n0 = len(j["nodes"]); [x.update(skin=0) for x in j["nodes"]]; P = np.array(rig.pos)
    for i, (nm, up) in enumerate(zip(rig.name, rig.up)): j["nodes"].append(dict(name=nm, translation=(P[i] - (P[up] if up is not None else 0)).round(6).tolist()))
    for i, up in enumerate(rig.up):
        if up is not None: j["nodes"][n0 + up].setdefault("children", []).append(n0 + i)
    j["scenes"][0]["nodes"] = list(range(n0 + 1)); inv = np.tile(np.eye(4), (len(P), 1, 1)); inv[:, 3, :3] = -P; j["skins"] = [dict(name=build.character.NAME, skeleton=n0, joints=[n0 + i for i in range(len(P))], inverseBindMatrices=g.put(inv.astype("<f4").reshape(-1, 16), "MAT4", 5126))]
    s, h, jk = skin, M["hair"], M["jacket"]; cap = h["f"][h["pid"][h["f"][:, 0]] == 0]; cloth = [(M[k]["v"], M[k]["f"]) for k in ("collar", "top")] + [(m["v"], limbs.trunk_only(m["v"], m["f"])) for m in (jk, s)] + limbs.lids()
    grids = [("Chest", solid.grid(cloth, (-.26, 1.00, -.20), (.26, 1.46, .20), .008)), ("Head", solid.grid([(s["v"], s["f"]), (h["v"], cap)] + [(M[k]["v"], M[k]["f"]) for k in ("Sclera_L", "Sclera_R")], (-.115, 1.42, -.150), (.115, 1.76, .140), .006))]; out = []
    for c in rig.chains: c["room"] = np.stack([np.minimum(solid.look(x, c["q"][1:]) - .0005, ROOM.get(c["kind"], .004)) for _, x in grids], 1)      # a joint may lie as deep as it does at rest, not deeper
    for c in rig.chains:
        if c["wide"] is not None: c["edge"] = np.stack([np.minimum(solid.look(x, c["q"][1:] + s * c["wide"][1:]) - .0005, .008) for s in (1, -1) for _, x in grids], 1)
    for nm, x in grids: out.append(dict(bone=bones.NAMES.index(nm), lo=x["lo"].tolist(), step=x["step"], dim=x["dim"].tolist(), unit=.00025, view=g.view(np.clip(np.round(x["d"] / .00025), -127, 127).astype(np.int8))))
    pr = pairs(rig.chains); j["scenes"][0]["extras"] = dict(body=dict(names=rig.name[:rig.body], axes=rig.axes, hang=[rig.name.index(x + "UpperArm") for x in ("L_", "R_")], floor=limbs.FLOOR, soles=[[rig.name.index(s + b), x * f, limbs.FLOOR, z] for s, f in (("L_", 1), ("R_", -1)) for b, x, z in (("Foot", .090, -.066), ("Foot", .100, .072), ("Toes", .100, .072), ("Toes", .100, .118))], capsules=limbs.capsules(M, rig.name)), hair=dict(chains=[dict(first=c["first"], tip=c["q"][-1].round(5).tolist(), wind=round(float(c["wind"]), 3), stiff=c["stiff"], kind=c["kind"], root=c["root"], room=c["room"].round(4).tolist(), **({} if c["wide"] is None else dict(wide=c["wide"][1:].round(5).tolist(), edge=c["edge"].round(4).tolist()))) for c in rig.chains], pairs=pr.ravel().tolist(), solids=out)); g.write(GLB)
    print("bones", len(P), "chains", len(rig.chains), "wisps", len(extra), "wisp faces", sum(len(e["f"]) // 2 for e in extra), "pairs", len(pr), "deepest rest", [round(float(min(c["room"][:, i].min() for c in rig.chains)), 4) for i in (0, 1)])
if __name__ == "__main__": main()
