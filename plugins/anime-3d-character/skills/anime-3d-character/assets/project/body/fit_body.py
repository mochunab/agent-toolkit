"""fit_body.py OUT_DIR [final|low] ['{"arm": 1.1}'] : fit face/Fit.json to the base body with the proportions in character.json.

build.py needs "final"; "low" is a quick look with a quarter of the faces. The third argument overrides single proportions for a trial. The result only counts once character.json has the same values.
"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import character
out = Path(sys.argv[1]).resolve(); stage = sys.argv[2] if len(sys.argv) > 2 else "final"; extra = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
f = json.loads((character.ROOT / "face/Fit.json").read_text()); f["body"] = character.BODY["fit"] | extra
out.parent.mkdir(parents=True, exist_ok=True); src = out.with_name(out.name + ".json"); src.write_text(json.dumps(f, indent=1))
sys.exit(subprocess.run(["node", "Wrap/fit.cjs", str(src), str(out), stage], cwd=character.ROOT / "guide/Face_Lab").returncode)
