"""Reopen out/NAME.glb and draw it with its own texture under a plain light: reopen.py OUT.png"""
import io, json, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import character, studio
b = character.GLB.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; assert struct.unpack("<I", b[8:12])[0] == len(b)
def acc(i, t, c): a = j["accessors"][i]; return np.frombuffer(B, t, a["count"] * c, j["bufferViews"][a["bufferView"]]["byteOffset"]).reshape(-1, c)
w = j["bufferViews"][j["images"][0]["bufferView"]]; tex = np.asarray(Image.open(io.BytesIO(B[w["byteOffset"]:w["byteOffset"] + w["byteLength"]]))) / 255.
V, N, T, F, o = [], [], [], [], 0
for m in j["meshes"]:
    p = m["primitives"][0]; a = p["attributes"]; v = acc(a["POSITION"], "<f4", 3); f = acc(p["indices"], "<u4", 1).reshape(-1, 3); assert f.max() < len(v) and np.isfinite(v).all(); V.append(v); N.append(acc(a["NORMAL"], "<f4", 3)); T.append(acc(a["TEXCOORD_0"], "<f4", 2)); F.append(f.astype(int) + o); o += len(v)
V, N, T, F = map(np.concatenate, (V, N, T, F)); ims = []
for yaw, c, k in ((0, (0, .87, 0), 760), (-35, (0, .87, 0), 760), (180, (0, .87, 0), 760), (0, (0, 1.50, 0), 2300), (-35, (0, 1.50, 0), 2300)):
    W, H, s = 700, 1420, 2; R = studio.rot(yaw, 3); q = (V - c) @ R.T * k * s; Z, t, u = studio.raster(np.stack([q[:, 0] + W * s / 2, H * s / 2 - q[:, 1], q[:, 2], np.ones(len(q))], 1), F, np.zeros(len(F)), W * s, H * s); h = t >= 0; g = lambda a: (a[F[t[h]]] * np.stack([1 - u[h].sum(1), u[h][:, 0], u[h][:, 1]], 1)[..., None]).sum(1)
    x = np.clip(g(T) * tex.shape[0], 0, tex.shape[0] - 1).astype(int); nn = np.abs(g(N) @ R.T @ np.array([-.3, .5, .81])); im = np.ones((H * s, W * s, 3)); im[h] = tex[x[:, 1], x[:, 0]] * (.82 + .18 * np.clip(nn * 1.6, 0, 1))[:, None]; ims.append(im.reshape(H, s, W, s, 3).mean((1, 3)))
studio.save(np.concatenate(ims, 1), sys.argv[1]); print("vertices", len(V), "triangles", len(F), "height %.3f" % np.ptp(V[:, 1]))
