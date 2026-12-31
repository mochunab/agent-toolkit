"""Repaint the plain plates in the style of the drawing, with any image model that accepts two pictures.

paint.py PLATE_DIR JOB_DIR [NAME...]          by hand: writes JOB_DIR/NAME/{1_plate.png, 2_style.jpg, prompt.txt} to upload
paint.py --collect JOB_DIR PAINT_DIR          by hand: takes JOB_DIR/NAME/result.* and writes PAINT_DIR/NAME.jpg
paint.py --command 'CMD' PLATE_DIR PAINT_DIR [NAME...]   automatic: CMD may use {plate} {style} {prompt_file} {out}
CMD must write a picture to {out}. It is split like a shell line but runs without a shell.
"""
import shlex, shutil, subprocess, sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import character, plate
T = character.PAINT
KEEP = "Keep the first image's camera, framing, scale, pose, position and silhouette of every shape pixel for pixel; "
INK = " Clean confident dark ink outlines, slightly thicker on the outer silhouette and between large hair clumps. Pure white background."

def prompt(name):
    if name.startswith(("body_", "leg_")):
        return ("The FIRST image is a plain 3D model render, a crop of the character's body. The SECOND image is the finished character sheet. Repaint the first image as a finished high-end anime illustration in exactly the art style, colours and level of detail of the second image. "
                + KEEP + "do not move, resize, add or remove anything and do not extend the crop. Improve only the painting. " + T["clothes"] + f" Hair: {T['hair_body']}, completely opaque. In the back view {T['hair_back']}. Skin: smooth, delicate shading, one soft clean shadow under the clothes." + INK)
    face = f" Face: exactly the second image's face, {T['face']}, delicate skin shading."
    side = " This is the side view; draw one natural anime ear and a clean profile."
    view = dict(front=face, q_left=face, q_right=face, left=side, right=side, back=" This is the back view: no face is visible.")[name]
    return ("The FIRST image is a plain 3D model render. The SECOND image is the finished character artwork. Repaint the first image as a finished high-end anime illustration in exactly the art style of the second image. "
            + KEEP + f"do not move, resize, add or remove any lock of hair, eye, accessory, collar or seam. Improve only the painting. Hair: {T['hair']}. Clothes: soft two-step cel shading with natural cloth folds. Hair is completely opaque. In the back view {T['hair_back']}. Never show an eye, eyebrow or skin through the hair, and draw no horizontal line across the fringe where an eyebrow lies behind it." + INK + view)

def style(name): return character.SHEET if name.startswith(("body_", "leg_")) else character.FACE_FRONT

def save(src, dst):
    im = Image.open(src).convert("RGB")
    if abs(im.width / im.height - 1) > .02: raise SystemExit(f"{src}: {im.width}x{im.height} is not square. Ask the model for a 1:1 picture")
    dst.parent.mkdir(parents=True, exist_ok=True); im.resize((1024, 1024), Image.LANCZOS).save(dst, quality=95, subsampling=0)

def job(plates, folder, name):
    d = folder / name; d.mkdir(parents=True, exist_ok=True); shutil.copy(plates / f"{name}.png", d / "1_plate.png"); shutil.copy(style(name), d / f"2_style{style(name).suffix}"); (d / "prompt.txt").write_text(prompt(name), encoding="utf-8"); return d

def main(a):
    if a[:1] == ["--collect"] and len(a) == 3:
        got = []
        for d in sorted(Path(a[1]).iterdir()):
            r = sorted(d.glob("result.*")) if d.is_dir() else []
            if r: save(r[0], Path(a[2]) / f"{d.name}.jpg"); got.append(d.name)
        print("collected", len(got), *got); return
    cmd = None
    if a[:1] == ["--command"] and len(a) >= 4: cmd, a = a[1], a[2:]
    if len(a) < 2 or a[0].startswith("--"): raise SystemExit(__doc__)
    plates, out, names = Path(a[0]), Path(a[1]), a[2:] or [n for n in plate.VIEWS if (Path(a[0]) / f"{n}.png").exists()]
    if bad := [n for n in names if n not in plate.VIEWS or not (plates / f"{n}.png").exists()]: raise SystemExit(f"no plate for: {' '.join(bad)}")
    if not cmd:
        for n in names: job(plates, out, n)
        print(f"{len(names)} folders in {out}. Upload 1_plate, then 2_style, with prompt.txt. Save the answer beside them as result.png or result.jpg"); return
    import tempfile
    failed = []
    for n in names:
        with tempfile.TemporaryDirectory() as t:
            d = job(plates, Path(t), n); res = d / "result.png"; v = dict(plate=d / "1_plate.png", style=next(d.glob("2_style.*")), prompt_file=d / "prompt.txt", out=res)
            r = subprocess.run([w.format(**v) for w in shlex.split(cmd)])
            if r.returncode or not res.exists(): failed.append(n)
            else: save(res, out / f"{n}.jpg")
        print(n, "FAILED" if n in failed else "ok", flush=True)
    if failed: raise SystemExit("failed: " + " ".join(failed))
if __name__ == "__main__": main(sys.argv[1:])
