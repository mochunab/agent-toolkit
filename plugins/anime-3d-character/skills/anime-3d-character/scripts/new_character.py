#!/usr/bin/env python3
"""Start a character project: new_character.py FOLDER [--name NAME] | --check

Copies the example code, then downloads toyxyz's Anime-Character-AI-Guide at a fixed commit into FOLDER/guide.
Needs only the Python standard library.
"""
import argparse, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, urllib.request
from pathlib import Path
COMMIT = "22ed72c23f65a1c6ffe12110f6e3625a2ecdfd8e"
URL = "https://codeload.github.com/toyxyz/Anime-Character-AI-Guide/tar.gz/{}"
PROJECT = Path(__file__).resolve().parent.parent / "assets/project"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

def check():
    """Print what is missing. Returns False when something required is absent."""
    ok = True
    def row(name, found, need, why):
        nonlocal ok; ok &= bool(found) or not need; print(f"{'ok     ' if found else 'MISSING' if need else 'absent '} {name}: {why}")
    node = shutil.which("node"); v = 0
    if node: m = re.match(r"v(\d+)", subprocess.run([node, "--version"], capture_output=True, text=True).stdout); v = int(m[1]) if m else 0
    row("uv", shutil.which("uv"), True, "runs the Python code with numpy and pillow")
    row("Node.js 20+", v >= 20, True, f"fits the face and body (found {v or 'none'})")
    row("C compiler", os.environ.get("CC") or shutil.which("clang") or shutil.which("cc"), True, "builds the small rasteriser")
    row("Chrome", os.environ.get("CHROME") or Path(CHROME).exists() or any(map(shutil.which, ("google-chrome", "chromium", "chrome"))), False, "only for filming; set CHROME to its path if it is elsewhere")
    row("ffmpeg", shutil.which("ffmpeg"), False, "only for filming")
    row("macOS", sys.platform == "darwin", False, "the only system this was tested on")
    return ok

def guide(target):
    print("downloading the guide ...", flush=True)
    with urllib.request.urlopen(URL.format(COMMIT), timeout=120) as r: data = r.read()
    with tempfile.TemporaryDirectory(dir=target.parent) as t:
        with tarfile.open(fileobj=io.BytesIO(data)) as f: f.extractall(t, filter="data")
        shutil.move(str(next(Path(t).iterdir())), str(target))

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("folder", nargs="?"); a.add_argument("--name"); a.add_argument("--check", action="store_true"); a = a.parse_args()
    if a.check: sys.exit(0 if check() else 1)
    if not a.folder: sys.exit(__doc__)
    to = Path(a.folder).expanduser().resolve(); name = a.name or to.name
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name): sys.exit("the name may use only letters, digits, - and _ (pass --name)")
    if to.exists() and any(to.iterdir()): sys.exit(f"{to} is not empty; nothing was written")
    if not check(): sys.exit("install what is MISSING first; nothing was written")
    shutil.copytree(PROJECT, to, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", ".raster.dylib", ".DS_Store"))
    c = to / "character.json"; d = json.loads(c.read_text(encoding="utf-8")); d["name"] = name; c.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for x in ("refs/face", "refs/paint", "out", "preview"): (to / x).mkdir(parents=True, exist_ok=True)
    guide(to / "guide"); print("ready:", to)
if __name__ == "__main__": main()
