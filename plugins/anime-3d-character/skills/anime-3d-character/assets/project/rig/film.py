"""Film the moving hair with a hidden Chrome.

uv run --no-project --with pillow --with numpy python rig/film.py OUT.mp4            the whole shot
uv run --no-project --with pillow --with numpy python rig/film.py OUT.png 60 120     only these frames, on one sheet
CHARACTER_SHOT='{"wind": 0}' changes parts of SHOT for one run. CHARACTER_SHOT=face films the moods.
"""
import http.server, json, os, shutil, subprocess, sys, tempfile, threading
from pathlib import Path
HERE = Path(__file__).parent; sys.path[:0] = [str(HERE.parent / "render")]
import viewer
CHROME = os.environ.get("CHROME") or next((c for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", *map(shutil.which, ("google-chrome", "chromium", "chrome"))) if c and Path(c).exists()), None)
FACE = dict(on=dict(look=.6), wind=.5, face=dict(on=dict(blink=1, gaze=1)), views=[dict(yaw=[0, 0], pitch=0, at=[0, 1.53, 0], size=.36), dict(yaw=[.62, .45], pitch=.02, at=[.02, 1.53, 0], size=.36)])
SHOT = dict(width=1920, height=1080, fps=30, seconds=10, wind=1, views=[dict(yaw=[.05, .70], pitch=.02, at=[0, .88, 0], size=1.98), dict(yaw=[1.75, 3.60], pitch=.04, at=[0, .88, 0], size=1.98)]) | (FACE if os.environ.get("CHARACTER_SHOT") == "face" else json.loads(os.environ.get("CHARACTER_SHOT", "{}")))

def shoot(shot, folder, limit=600):
    if not CHROME: raise SystemExit("Chrome not found. Set CHROME to its path")
    page = viewer.page(f"\nwindow.SHOT={json.dumps(shot)};\n" + (HERE / "film.js").read_text()).encode(); done = threading.Event()
    class Take(http.server.BaseHTTPRequestHandler):
        def do_GET(s): s.send_response(200); s.send_header("Content-Type", "text/html; charset=utf-8"); s.end_headers(); s.wfile.write(page if s.path == "/" else b"")
        def do_POST(s):
            b = s.rfile.read(int(s.headers.get("Content-Length") or 0)); n = s.path.rsplit("/", 1)[-1]; done.set() if n == "done" else (folder / f"{int(n):04d}.jpg").write_bytes(b); s.send_response(204); s.end_headers()
        def log_message(s, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Take); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        c = subprocess.Popen([CHROME, "--headless=new", f"--user-data-dir={home}", "--no-first-run", "--window-size=1920,1080", "--enable-logging=stderr", f"http://127.0.0.1:{srv.server_port}/"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True); log = []; threading.Thread(target=lambda: [log.append(x) for x in c.stderr if "CONSOLE" in x], daemon=True).start(); ok = any(done.wait(1) or any("Uncaught" in x for x in log) for _ in range(limit)) and done.is_set(); c.terminate(); c.wait(20)
    srv.shutdown()
    if not ok: raise SystemExit("the page did not finish\n" + "".join(log[-8:]))

def main():
    out = Path(sys.argv[1]).resolve(); only = [int(x) for x in sys.argv[2:]]
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); shoot({**SHOT, "only": only or None}, d); shots = sorted(d.glob("*.jpg"))
        if only:
            from PIL import Image
            im = [Image.open(p).resize((1440, 810), Image.LANCZOS) for p in shots]; s = Image.new("RGB", (2880, 810 * -(-len(im) // 2))); [s.paste(x, (1440 * (i % 2), 810 * (i // 2))) for i, x in enumerate(im)]; s.save(out)
        else: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(SHOT["fps"]), "-i", str(d / "%04d.jpg"), "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], check=True)
    print(out, len(shots), "frames")
if __name__ == "__main__": main()
