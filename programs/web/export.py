"""Copy what the static page needs: the page, the saved runs, the pictures, and the text."""
import json, shutil, sys
from pathlib import Path
WEB = Path(__file__).resolve().parent; PROG = WEB.parent
sys.path.insert(0, str(PROG))
from show_text import T

out, tool = Path(sys.argv[1]), sys.argv[2]
progs = []
for k, v in T.items():
    launches = []
    for d in sorted((PROG / "runs" / k).glob("launch*")):
        dst = out / "runs" / k / d.name; dst.mkdir(parents=True, exist_ok=True)
        for f in ("program.hex", "input.hex", "output.hex", "program.txt", "run.json"): shutil.copy(d / f, dst / f)
        launches.append(f"runs/{k}/{d.name}")
    progs.append({"id": k, **v, "launches": launches})
    if (PROG / "figures" / f"{k}.png").exists():
        (out / "fig").mkdir(exist_ok=True); shutil.copy(PROG / "figures" / f"{k}.png", out / "fig" / f"{k}.png")
rtl = f"solutions/rtl, compiled to WebAssembly by {tool} and Emscripten, simulating every clock in this tab"
(out / "info.json").write_text(json.dumps({"rtl": rtl, "programs": progs}))
page = (PROG / "show.html").read_text().replace("<script>", '<script src="shim.js"></script>\n<script>', 1)
(out / "index.html").write_text(page)
for f in ("shim.js", "worker.js", "beyond.html"): shutil.copy(WEB / f, out / f)
# the before/after measurements (programs/beyond.py) and the branching mandelbrot they include
shutil.copy(PROG / "beyond.json", out / "beyond.json")
d = PROG / "divergent" / "mandelbrot" / "launch01"; dst = out / "runs" / "mandelbrot-if" / "launch01"; dst.mkdir(parents=True, exist_ok=True)
for f in ("program.hex", "input.hex", "output.hex", "program.txt", "run.json"): shutil.copy(d / f, dst / f)
