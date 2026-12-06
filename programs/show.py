"""Run the nine programs live on a GPU and step through them in your browser.

  python3 programs/show.py           uses solutions/rtl, opens http://127.0.0.1:8792
  python3 programs/show.py --mine    uses your GPU in rtl/ (once exercises 1-4 pass)
  PORT=9000 python3 programs/show.py

Each Run compiles nothing new: the GPU is built once at start-up. A run simulates
every clock of the program, records the first instructions for stepping through,
and compares every output word and the clock count with the saved run in runs/.
"""
import json, os, sys, tempfile, threading, webbrowser
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sim

STEPS = 120   # instructions recorded for stepping through
from show_text import T as INFO
ORDER = list(INFO)
REPO = sim.HERE.parent if (sim.HERE.parent / "solutions").exists() else sim.HERE.parent / "beyond-tinygpu"
RTL = REPO / ("rtl" if "--mine" in sys.argv else "solutions/rtl")
JOBS, LOCK, POOL = {}, threading.Lock(), ThreadPoolExecutor(3)
EXE = None


def num(h):
    v = int(h, 16)
    return v - (1 << 32) if v >> 31 else v


def rows(lines):
    out = []
    for l in lines:
        clk, pc, word, *lanes = l.split()
        w = int(word, 16); op = w >> 12; vals = []
        for lane in lanes[:4]:
            rs, rt, alu, lsu = map(num, lane.split(","))
            vals.append({7: f"loaded {lsu}", 8: f"mem[{rs}] = {rt}", 9: str(w & 255),
                         2: "<" if alu == 4 else "=" if alu == 2 else ">"}.get(op, str(alu) if 3 <= op <= 6 else ""))
        out.append({"clock": int(clk), "pc": int(pc), "text": sim.disasm(w), "lanes": vals})
    return out


def job(name):
    def set_(**kw):
        with LOCK: JOBS[name].update(kw)
    try:
        launches = sorted((sim.HERE / "runs" / name).glob("launch*"))
        ok, clocks, want, trace = True, 0, 0, []
        for i, k in enumerate(launches):
            set_(status=f"running launch {i + 1} of {len(launches)}")
            out, c, lines = sim.run(EXE, k, STEPS if i == 0 else 0)
            ok &= out == (k / "output.hex").read_text()
            clocks += c; want += json.loads((k / "run.json").read_text())["clocks"]
            if i == 0: trace = rows(lines)
        threads = json.loads((launches[0] / "run.json").read_text())["threads"]
        set_(status="done", match=ok, clocks=clocks, recorded=want, trace=trace, threads=threads,
             launches=len(launches), program=(launches[0] / "program.txt").read_text())
    except Exception as e:
        set_(status="error", error=str(e))


def start(name):
    with LOCK:
        if JOBS.get(name, {}).get("status", "done") not in ("done", "error"): return
        JOBS[name] = {"status": "queued"}
    POOL.submit(job, name)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, body, ctype="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(200); self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        path, _, q = self.path.partition("?")
        if path == "/": return self.send(PAGE.encode(), "text/html; charset=utf-8")
        if path == "/api/info":
            return self.send({"rtl": str(RTL), "programs": [{"id": k, **v} for k, v in INFO.items()]})
        if path == "/api/jobs":
            with LOCK: return self.send(JOBS)
        if path.startswith("/fig/") and path[5:-4] in INFO:
            f = sim.HERE / "figures" / f"{path[5:-4]}.png"
            if f.exists():
                body = f.read_bytes(); self.send_response(200); self.send_header("Content-Type", "image/png")
                self.send_header("Cache-Control", "max-age=3600"); self.send_header("Content-Length", str(len(body)))
                self.end_headers(); self.wfile.write(body); return
        self.send_response(404); self.end_headers()

    def do_POST(self):
        name = self.path.rsplit("/", 1)[-1]
        for n in (ORDER if name == "all" else [name] if name in INFO else []): start(n)
        self.send({"ok": True})


PAGE = (sim.HERE / "show.html").read_text()


def main():
    global EXE
    todo = sim.unfinished(RTL)
    if todo: sys.exit("This GPU can't run programs yet:\n  " + "\n  ".join(todo))
    tmp = tempfile.mkdtemp()
    print(f"Building the GPU from {RTL} ...", flush=True)
    EXE = sim.build(RTL, Path(tmp) / "gpu.vvp", DW=32, AW=16)
    port = int(os.environ.get("PORT", 8792))
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    url = f"http://127.0.0.1:{port}"
    print(f"Open {url}  (Ctrl+C to stop)", flush=True)
    if os.environ.get("NO_BROWSER") != "1": threading.Timer(.5, lambda: webbrowser.open(url)).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
