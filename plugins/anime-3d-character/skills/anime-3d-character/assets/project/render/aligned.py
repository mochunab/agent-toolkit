"""aligned.py PLATE_DIR PAINT_DIR [NAME...] : how well each repainted picture keeps the plate's outline and inner shapes.

Prints outline overlap (1 is perfect) and colour correlation at low resolution. Names that fail go to the last line.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
def load(p, n=512): return np.asarray(Image.open(p).convert("RGB").resize((n, n), Image.LANCZOS), float) / 255
def score(plate, paint):
    a, b = load(plate), load(paint); ma, mb = a.min(2) < .93, b.min(2) < .93; ga, gb = (np.asarray(Image.fromarray((x.mean(2) * 255).astype(np.uint8)).resize((128, 128), Image.BOX), float) for x in (a, b))
    m = np.asarray(Image.fromarray((ma * 255).astype(np.uint8)).resize((128, 128), Image.BOX)) > 200
    return (ma & mb).sum() / (ma | mb).sum(), np.corrcoef(ga[m], gb[m])[0, 1]
if __name__ == "__main__":
    A, B = Path(sys.argv[1]), Path(sys.argv[2]); bad = []
    for f in sorted(B.glob("*.jpg")):
        if sys.argv[3:] and f.stem not in sys.argv[3:]: continue
        o, c = score(A / f"{f.stem}.png", f); ok = o > .955 and c > .93; bad += [] if ok else [f.stem]; print(f"{f.stem:11s} outline {o:.3f} colour {c:.3f}", "" if ok else "FAIL")
    print("failed:", *bad)
