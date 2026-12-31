"""Skin that no camera can see, because clothes always lie over it. trim(M) takes those faces out of the skin.

The model in memory keeps the whole body: clothes are fitted to it, and the hair rests on it. Only what leaves for
out/NAME.glb is trimmed. For other clothes, empty "covered" in character.json ({}) or change its heights and run export.py again.
The heights come from counting visible skin points in 1,200 pictures: standing, walking, waving, from every side.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import character
ZONES = character.C["covered"]      # heights in metres at rest: a little inside the hem, the elbow and the sock tops
def points(v):
    x, y = v[:, 0], v[:, 1]; z = ZONES
    if not z: return np.zeros(len(v), bool)
    return ((y > z["torso"][0]) & (y < z["torso"][1]) & (np.abs(x) < .17)) | ((y > z["arm"]) & (y < z["torso"][1])) | ((x > .02) & (y < z["long_sock"])) | ((x < -.02) & (y < z["short_sock"]))
def trim(M):
    s = M["Connected_skin"]; c = points(s["v"]); before = len(s["faces"]) if "faces" in s else len(s["f"])
    for k in ("faces", "f"):
        if k in s: s[k] = np.asarray(s[k])[~c[np.asarray(s[k])].all(1)] if k == "f" else [q for q in s[k] if not c[list(q)].all()]
    return before - len(s.get("faces", s["f"]))
