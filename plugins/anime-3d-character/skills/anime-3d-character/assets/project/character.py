"""Values that differ per character, read from character.json. Shapes (hair, outfit) are code: see README.md."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
C = json.loads((ROOT / "character.json").read_text(encoding="utf-8"))
NAME, PX, BODY, PAINT = C["name"], C["sheet_px"], C["body"], C["paint"]
SHEET, FACE_FRONT, BODY_DIR, OUT = ROOT / C["sheet"], ROOT / C["face_front"], ROOT / BODY["dir"], ROOT / "out"
GLB, COLOR, VIEWER = OUT / f"{NAME}.glb", OUT / f"{NAME}_color.png", OUT / f"{NAME}_viewer.html"
