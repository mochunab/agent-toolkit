"""Bake the studio paint into one texture and write out/NAME.glb. Every part keeps its own mesh.
rig/rig.py then adds the bones and the hair physics data.

uv run --no-project --with pillow --with numpy python export.py [MATERIAL ...]      with names (skin, jacket ...) only those are painted again; the shape must be unchanged
"""
import io, json, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).parent; sys.path[:0] = [str(HERE / "render"), str(HERE), str(HERE / "rig")]
import character, scene, studio, build, cloth, repaint, viewer, rig, covered
mt = studio.mt; SIZE = 8192; PAD = 8
TILE = dict(lidline=[(560, 260)] * 9, jacket=[(1900, 1200)] * 3 + [(1100, 1100)] * 2, skirt=[(2600, 640)] * 99, top=[(900, 800)] * 99, collar=[(1000, 420)] * 99, shoe=[(1000, 700)] * 99, sole=[(1000, 220)] * 99, sockb=[(520, 1000)] * 99, sockw=[(520, 520)] * 99, belt=[(900, 90)] * 99, hair=[(130, 1300)] * 999, mint=[(90, 900)] * 99)

def corner_uv(m, mat, name):
    """Per-corner tile coordinates for every face: list of (pid, faces, uv 0..1)."""
    F = m["faces"]; v = m["v"]
    if mat == "skin":
        ax = CAL[3]; az = np.arctan2(v[:, 0], v[:, 2] - ax); y0, y1 = CAL[2] - .135, v[:, 1].max(); U = np.stack([az / (2 * np.pi) + .5, (y1 - v[:, 1]) / (y1 - y0)], 1); uv = [U[list(q)] for q in F]; head = np.array([v[list(q), 1].min() > y0 and np.ptp(u[:, 0]) < .5 for q, u in zip(F, uv)]); under = head & np.array([m["n"][list(q), 1].mean() < -.40 and v[list(q), 1].mean() < CAL[2] - .06 for q in F]); head = head & ~under      # chin underside and neck lie at the same height, so the underside gets its own flat tile
        w = v[:, [0, 2]]; idx = np.unique(np.concatenate([np.asarray(F[i]) for i in np.where(under)[0]])); lo, hi = w[idx].min(0), w[idx].max(0); BODY[90] = tuple(int(i) for i in np.ceil((hi - lo) * 3600)); below = (90, [F[i] for i in np.where(under)[0]], [(w[list(F[i])] - lo) / (hi - lo) for i in np.where(under)[0]])
        return [(0, [F[i] for i in np.where(head)[0]], [uv[i] for i in np.where(head)[0]]), below, *sides([F[i] for i in np.where(~(head | under))[0]], v, m["n"])]
    if m.get("pid") is None:
        lo, hi = v[:, :2].min(0), v[:, :2].max(0); U = m["uv"] if m["uv"] is not None else (v[:, :2] - lo) / (hi - lo); return [(0, list(F), [U[list(q)] for q in F])]
    out = []; pid = m["pid"]
    for p in np.unique(pid):
        idx = np.where(pid == p)[0]; o = idx[0]; n = len(idx); c = m["cols"][p]; rows = max(1, (n - 1) // c); fs, us = [], []
        for q in m["byp"][p]:
            k = np.array(q) - o; col = (k % c).astype(float); row = k // c
            if n % c and (k == n - 1).any(): row = np.where(k == n - 1, 0, row); col = np.where(k == n - 1, col[k != n - 1].mean(), col)
            if np.ptp(col) > c / 2: col = np.where(col < c / 2, col + c, col)
            fs.append(q); us.append(np.stack([col / c, row / rows], 1))
        out.append((p, fs, us))
    return out

BODY = {}
def sides(F, v, n):
    """Body below the head: flat maps from four directions. Arms and body halves get their own maps, or they would share texels in the side views."""
    d = np.array([n[list(q)].mean(0) for q in F]); x = np.array([v[list(q), 0].mean() for q in F]); out = []
    k = np.where(np.abs(d[:, 2]) >= np.abs(d[:, 0]), np.where(d[:, 2] > 0, 0, 1), np.where(d[:, 0] > 0, 2, 3)); part = np.where(np.abs(x) > .20, 2, 0) + (x > 0)
    for p in np.unique(k * 4 + part):
        f = [F[i] for i in np.where(k * 4 + part == p)[0]]; w = v[:, [0, 1]] if p < 8 else v[:, [2, 1]]; idx = np.unique(np.concatenate([np.asarray(q) for q in f])); lo, hi = w[idx].min(0), w[idx].max(0)
        U = (w - lo) / (hi - lo); U[:, 1] = 1 - U[:, 1]; BODY[p + 1] = tuple(int(i) for i in np.ceil((hi - lo) * 1800)); out.append((p + 1, f, [U[list(q)] for q in f]))
    return out

def pack(sizes):
    """Shelf packing, tallest first. Returns the corner of every tile."""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0])); pos = [None] * len(sizes); x = y = h = 0
    for i in order:
        w, t = sizes[i][0] + 2 * PAD, sizes[i][1] + 2 * PAD
        if x + w > SIZE: x = 0; y += h; h = 0
        h = max(h, t); pos[i] = (x + PAD, y + PAD); x += w
        if y + t > SIZE: raise SystemExit("atlas full")
    return pos

def main(*only):
    global CAL
    M, CAL, quads = build.assemble(strands=False); jobs = []; PT = (lambda q, n, k: (np.zeros((len(q), 3)), np.zeros(len(q)))) if only and set(only) <= {"mouth", "teeth", "tongue", "lipline", "socket"} else repaint.Painter(studio.merge(scene.parts(M)), CAL); old = np.asarray(Image.open(character.COLOR), np.float32) / 255 if only else None; print("covered skin faces left out", covered.trim(M))
    for name, m in M.items():
        mat = m.get("mat") or scene.MAT.get(name, scene.MAT.get(name.split("_")[0], name))
        if "faces" not in m: m["faces"] = m["f"]
        if m.get("pid") is not None:
            m["byp"] = {p: [] for p in np.unique(m["pid"])}; [m["byp"][m["pid"][q[0]]].append(list(map(int, q))) for q in m["faces"]]
        if "cols" not in m and m.get("pid") is not None: m["cols"] = {p: (120 if mat == "hair" and p == 0 else width(m, p)) for p in m["byp"]}
        for p, f, u in corner_uv(m, mat, name):
            s = (2600, 1500) if mat == "skin" and p == 0 else BODY[p] if mat == "skin" else (8, 8) if u is None else (1800, 500) if mat == "hair" and p == 0 else (400, 400) if mat == "iris" else TILE.get(mat, [(72, 72)] * 9999)[int(p) if mat == "jacket" else 0]; jobs.append(dict(name=name, mat=mat, p=p, f=f, u=u, s=s, m=m))
    pos = pack([j["s"] for j in jobs]); tex = np.zeros((SIZE, SIZE, 3), np.float32); used = np.zeros((SIZE, SIZE), bool); mt.dot = cloth.dot = lambda c: np.full(len(c["P"]), .60); out = {}
    for j, (x, y) in zip(jobs, pos):
        m, (w, h) = j["m"], j["s"]; n = np.array([len(q) for q in j["f"]]); idx = np.concatenate([np.asarray(q) for q in j["f"]]).astype(int); st = np.r_[0, np.cumsum(n)[:-1]]; tris = np.array([(s, s + a, s + a + 1) for s, k in zip(st, n) for a in range(1, k - 1)]); ctx = lambda P, N, uv: dict(P=P, N=N, V=np.stack([0 * N[:, 0], 0 * N[:, 0], np.ones(len(N))], 1), uv=uv, pid=np.full(len(P), j["p"]), L=np.array([0, .45, .89]), sh=np.zeros(len(P)), cal=CAL, back=np.zeros(len(P), bool))
        fn = mt.MATS[j["mat"]]["fn"]; src = m["uv"] if m["uv"] is not None else np.zeros((len(m["v"]), 2)); V, N, UV = m["v"][idx], m["n"][idx], src[idx].astype(float)
        u = np.concatenate(j["u"]); px = u * [w, h]
        T = (px + [x, y]) / SIZE; o = out.setdefault(j["name"], dict(v=[], n=[], t=[], f=[], k=0, mat=j["mat"], q=0)); o["v"].append(V); o["n"].append(N); o["t"].append(T); o["f"].append(tris + o["k"]); o["k"] += len(V); o["q"] += len(j["f"])
        if only and j["mat"] not in only: r = np.s_[y - PAD:y + h + PAD, x - PAD:x + w + PAD]; tex[r] = old[r]; used[r] = True; continue
        Z, tid, B = studio.raster(np.stack([px[:, 0], px[:, 1], np.zeros(len(px)), np.ones(len(px))], 1), tris, np.zeros(len(tris)), w, h); hit = tid >= 0
        if j["mat"] in ("jacket", "skirt", "sockw"):      # closed tubes: repair the source uv where the last column meets the first
            per = {"jacket": 1., "sockw": 1.}.get(j["mat"], 18.); tu = UV[tris][..., 0]
            if m["cols"][j["p"]] and j["p"] != 0: wrap = np.ptp(tu, axis=1) > per / 2; tu[wrap] = np.where(tu[wrap] < per / 2, tu[wrap] + per, tu[wrap])
        else: tu = UV[tris][..., 0]
        q = tris[tid[hit]]; b = np.stack([1 - B[hit].sum(1), B[hit][:, 0], B[hit][:, 1]], 1)[..., None]; g = lambda a: (a[q] * b).sum(1); nn = g(N); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; uu = np.stack([(tu[tid[hit]] * b[..., 0]).sum(1), g(UV)[:, 1]], 1); t = tex[y:y + h, x:x + w]; base = fn(ctx(g(V), nn, uu)); col, sure = PT(g(m["at"][idx] if m.get("at") is not None else V), nn, mt.INDEX[j["mat"]]); t[hit] = base * (1 - sure[:, None]) + col * sure[:, None]; t[~hit] = t[hit].mean(0) if hit.any() else 0; used[y:y + h, x:x + w] |= hit
    for _ in range(PAD + 2):       # bleed colours into the gutters
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): s = np.roll(used, (dy, dx), (0, 1)) & ~used; tex[s] = np.roll(tex, (dy, dx), (0, 1))[s]; used |= s
    img = Image.fromarray((np.clip(tex, 0, 1) * 255 + .5).astype(np.uint8)); character.OUT.mkdir(exist_ok=True); img.save(character.COLOR); write(out, img, character.GLB); rig.main(); viewer.main()
    print("faces", sum(o["q"] for o in out.values()), "triangles", sum(len(f) for o in out.values() for f in o["f"]), "parts", len(out), "atlas used %.0f%%" % (100 * used.mean()))

def width(m, p):
    """Columns of a hair lock: its first face joins vertices one row apart."""
    q = np.array(m["byp"][p][0]); q = q - q.min(); return int(q.max() - 1) if len(q) == 4 else 1

def write(parts, img, path):
    b = io.BytesIO(); img.save(b, "JPEG", quality=93, subsampling=0); blob = b""; j = dict(asset=dict(version="2.0", generator=character.NAME, copyright="Base mesh and fitting: toyxyz, Anime-Character-AI-Guide, CC BY 4.0"), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[], buffers=[], textures=[dict(source=0, sampler=0)], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], images=[])
    def view(raw): nonlocal blob; j["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(raw))); blob += raw + b"\0" * (-len(raw) % 4); return len(j["bufferViews"]) - 1
    def acc(a, typ, ct, mm=False): x = dict(bufferView=view(a.tobytes()), componentType=ct, count=a.size if typ == "SCALAR" else len(a), type=typ); x.update(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if mm else {}); j["accessors"].append(x); return len(j["accessors"]) - 1
    for i, (n, o) in enumerate(parts.items()):
        v, nn, t, f = (np.concatenate(o[k]) for k in "vntf"); key = np.concatenate([np.round(v, 7), np.round(nn, 4), np.round(t, 6)], 1).astype("<f4"); u, inv = np.unique(key, axis=0, return_inverse=True); f = inv.ravel()[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; nn = u[:, 3:6] / (np.linalg.norm(u[:, 3:6], axis=1, keepdims=True) + 1e-9)
        fn = np.cross(u[f[:, 1], :3] - u[f[:, 0], :3], u[f[:, 2], :3] - u[f[:, 0], :3]); bad = (fn * nn[f].sum(1)).sum(1) < 0; f[bad] = f[bad][:, ::-1]
        at = dict(POSITION=acc(np.ascontiguousarray(u[:, :3]), "VEC3", 5126, True), NORMAL=acc(nn.astype("<f4"), "VEC3", 5126), TEXCOORD_0=acc(np.ascontiguousarray(u[:, 6:]), "VEC2", 5126)); j["meshes"].append(dict(name=n, primitives=[dict(attributes=at, indices=acc(f.astype("<u4").ravel(), "SCALAR", 5125), material=i)])); j["materials"].append(dict(name=n, doubleSided=o["mat"] != "skin", pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.9))); j["nodes"].append(dict(name=n, mesh=i)); j["scenes"][0]["nodes"].append(i)
    j["images"].append(dict(mimeType="image/jpeg", bufferView=view(b.getvalue()))); j["buffers"] = [dict(byteLength=len(blob))]; s = json.dumps(j).encode(); s += b" " * (-len(s) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(s) + len(blob)) + struct.pack("<I4s", len(s), b"JSON") + s + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
if __name__ == "__main__": main(*sys.argv[1:])
