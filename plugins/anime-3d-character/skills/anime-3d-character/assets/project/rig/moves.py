"""Turn a recorded walk and a few hand-set arm poses into joint angles: writes rig/moves.js.

The walk is the average of seven young women (Van Criekinge et al. 2023, CC0), read from walk_women.npz beside this file.
uv run --no-project --with pillow --with numpy python rig/moves.py
"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; sys.path[:0] = [str(HERE.parent), str(HERE)]
import build, limbs
from limbs import unit, facing, SHOULDER, ELBOW, WRIST, HIP, KNEE, ANKLE
WALK = HERE / "walk_women.npz"; WAVES = 8
STRAIGHTER, WIDER = 12., .016      # her elbows are this many degrees straighter than the women's, her feet this much further apart (metres; thick soles)

def euler(M): return np.array([np.arcsin(np.clip(-M[1, 2], -1, 1)), np.arctan2(M[0, 2], M[2, 2]), np.arctan2(M[1, 0], M[1, 1])])      # the order hair.js uses: turn, nod, tilt
def matrix(x, y, z): a, b, c, d, e, f = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z); return np.array([[c, 0, d], [0, 1, 0], [-d, 0, c]]) @ np.array([[1, 0, 0], [0, a, -b], [0, b, a]]) @ np.array([[e, -f, 0], [f, e, 0], [0, 0, 1]])
def about(axis, a): x, y, z = unit(axis); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K

class Arm:
    """Angles of a left arm from directions: upper arm, forearm, fingers, and where the palm looks."""
    def __init__(s, axes): s.F = axes
    def __call__(s, chest, up, fore, along, palm, back=None):
        up, fore = unit(up), unit(fore); back = unit(np.asarray(back, float)) if back is not None else unit(up - unit(up + fore) * (up @ unit(up + fore))); Fu, Fl, Fh = (s.F[k] for k in ("UpperArm", "LowerArm", "Hand")); U = facing(up, -back) @ Fu.T; L = facing(fore, -back) @ Fl.T; H = facing(unit(along), palm) @ Fh.T
        e = Fl.T @ L.T @ H @ Fl; twist = np.arctan2(e[0, 2] - e[2, 0], e[0, 0] + e[2, 2]); L = L @ Fl @ matrix(0, twist * .5, 0) @ Fl.T      # the forearm takes half of the hand's turn
        return dict(Shoulder=np.zeros(3), UpperArm=euler(chest.T @ U @ Fu), LowerArm=euler(Fl.T @ U.T @ L @ Fl), Hand=euler(Fh.T @ L.T @ H @ Fh))

def mirrored(d): return {k: v * [1, -1, -1] for k, v in d.items()}

def leg(pelvis, hip, ankle, front, foot, tip):
    a, b = np.linalg.norm(KNEE - HIP), np.linalg.norm(ANKLE - KNEE); d = ankle - hip; L = min(np.linalg.norm(d), (a + b) * .9995); d = unit(d); c = (a * a + L * L - b * b) / (2 * a * L); f = unit(front - d * (front @ d)); up = d * c + f * np.sqrt(1 - c * c); low = unit(d * L - up * a); z = np.array([0, 0, 1.])
    T = facing(up, f) @ facing(unit(KNEE - HIP), z).T; S = facing(low, f) @ facing(unit(ANKLE - KNEE), z).T; return dict(UpperLeg=euler(pelvis.T @ T), LowerLeg=euler(T.T @ S), Foot=euler(S.T @ foot), Toes=np.array([tip, 0, 0]))

def walk(arm):
    w = {k: v.astype(float) for k, v in np.load(WALK).items()}; n = len(w["pel"]) - 1; s = (np.linalg.norm(KNEE - HIP) + np.linalg.norm(ANKLE - KNEE)) / .827; go = (w["pel"][-1, 2] - w["pel"][0, 2]) * s; F = np.array([-1., 1, 1]); rows = []
    for t in range(n):
        R, C, H = w["hip"][t], w["chest"][t], w["head"][t]; pel = w["pel"][t] * s; trunk = R.T @ C; neck = C.T @ H; row = dict(Hips=euler(R), Spine=euler(trunk) * .45, Chest=euler(trunk) * .55, Neck=euler(neck) * .5, Head=euler(neck) * .5, move=np.array([pel[0], 0, pel[2] - go * t / n]))
        for S, f, m in (("Left", np.ones(3), lambda d: d), ("Right", F, mirrored)):
            mir = np.diag(f); up, fore, al, pa = (w[S + k][t] * f for k in ("up", "fore", "along", "palm")); b = about(np.cross(up, fore), -np.radians(STRAIGHTER)); q = m(arm(mir @ C @ mir, up, b @ fore, b @ al, b @ pa, w[S + "elbow"][t] * f)); row.update({S[0] + "_" + k: v for k, v in q.items()})
            foot = mir @ w[S + "foot"][t] @ mir; ball, tip = w[S + "ball"][t], w[S + "tip"][t]; pitch = np.arcsin(np.clip(-foot[1, 2], -1, 1)); toe = np.arcsin(np.clip((ball - tip)[1] / np.linalg.norm(ball - tip), -1, 1)) - pitch
            q = m(leg(mir @ R @ mir, pel * f + mir @ R @ mir @ [HIP[0], 0, 0], w[S + "ankle"][t] * s * f + [WIDER, 0, 0], w[S + "front"][t] * f, foot, toe)); row.update({S[0] + "_" + k: v for k, v in q.items()})
        rows.append(row)
    out = {}
    for k in rows[0]:
        A = np.unwrap(np.array([r[k] for r in rows]), axis=0) if k != "move" else np.array([r[k] for r in rows]); c = np.fft.rfft(A, axis=0)[:WAVES + 1] / n; c[1:] *= 2; left = max(np.abs(A - sum((c[h] * np.exp(2j * np.pi * h * np.arange(n) / n)[:, None]).real for h in range(WAVES + 1))).max(0)); out[k] = np.stack([c.real, -c.imag], 1).transpose(2, 0, 1).reshape(3, -1).round(4).tolist()      # per angle: mean, 0, cos 1, sin 1, ...
        if left > .06: print(f"{k}: {np.degrees(left):.1f} degrees lost by keeping {WAVES} waves")
    return dict(seconds=float(w["seconds"]), speed=go / float(w["seconds"]), waves=out)

STAND = dict(up=(.255, -.965, -.030), fore=(.150, -.960, .235), along=(.060, -.985, .160), palm=(-.93, -.05, -.36))
HELLO = [dict(up=(.36, -.90, .22), fore=(.24, -.42, .87), along=(.24, -.40, .88), palm=(-.95, -.10, .20)), dict(up=(.50, -.80, .33), fore=(.24, .42, .87), along=(.22, .50, .84), palm=(-.70, -.30, .64)), dict(up=(.56, -.75, .35), fore=(.30, .90, .32), along=(.28, .95, .14), palm=(-.10, -.14, .98))]
SWING = [dict(up=(.56, -.75, .35), fore=(.55, .79, .28), along=(.62, .77, .12), palm=(-.10, -.10, .98)), dict(up=(.55, -.76, .35), fore=(.06, .94, .34), along=(-.08, .98, .16), palm=(-.10, -.14, .98))]

def main():
    M, _, _ = build.assemble(strands=False); s = M["Connected_skin"]; hand = limbs.Hand(s["v"], s["f"]); arm = Arm({n: F for n, _, _, F in limbs.skeleton(hand)}); I = np.eye(3); pose = lambda d: {k: v for k, v in arm(I, *(np.array(d[k], float) for k in ("up", "fore", "along", "palm"))).items()}
    keys = [pose(d) for d in (STAND, *HELLO)]; ends = [pose(d) for d in SWING]; flat = lambda d: {k: v.round(4).tolist() for k, v in d.items()}
    for a, b in zip([*keys, keys[-1], keys[-1]], [*keys[1:], None, *ends]):
        if b: [b.update({k: b[k] + 2 * np.pi * np.round((a[k] - b[k]) / (2 * np.pi))}) for k in b]
    for n, k in zip(("stand", "forward", "bent", "up", "out", "in"), [*keys, *ends]): print(n, {b: np.degrees(v).round().astype(int).tolist() for b, v in k.items()})
    w = walk(arm); print("walk %.2f s, %.2f m/s" % (w["seconds"], w["speed"])); (HERE / "moves.js").write_text("/* Written by moves.py. Angles of a left arm; the walk as sums of waves. */\nconst MOVES = " + json.dumps(dict(stand=flat(keys[0]), raise_=[flat(k) for k in keys], swing=[flat(k) for k in ends], walk=w), separators=(",", ":")) + ";\nif (typeof module !== \"undefined\") module.exports = MOVES;\n")
if __name__ == "__main__": main()
