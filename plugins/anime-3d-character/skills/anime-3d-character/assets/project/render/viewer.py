"""Pack out/NAME.glb and the hair physics into one page that opens with a double click: out/NAME_viewer.html. No server or library needed."""
import base64, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; RIG = HERE.parent / "rig"; sys.path.insert(0, str(HERE.parent))
import character
def page(extra=""):
    code = "\n".join((RIG / n).read_text() for n in ("hair.js", "moves.js", "act.js", "pose.js", "face.js")); return (HERE / "viewer.html").read_text(encoding="utf-8").replace("@@NAME@@", character.NAME).replace("@@RIG@@", code + extra).replace("@@GLB@@", base64.b64encode(character.GLB.read_bytes()).decode())
def main(): character.VIEWER.write_text(page())
if __name__ == "__main__": main()
