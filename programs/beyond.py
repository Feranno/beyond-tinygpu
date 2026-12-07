"""Before and after: the nine programs on tiny-gpu's design and with each beyond-tiny-gpu change.

  python3 programs/beyond.py            writes programs/beyond.json, prints a table

Each configuration is the same solutions/rtl, built with Verilator (fast) with different switches.
Every run must produce the saved output word for word, or it counts as a failure.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sim

REPO = sim.HERE.parent; RTL = REPO / "solutions" / "rtl"
CONFIGS = [   # name, switches; each adds one change to the one before
    ("tiny-gpu",              {}),
    ("+ instruction cache",   {"ICL": 64}),
    ("+ divergence",          {"ICL": 64, "DIV": 1}),
    ("+ 2 warps",             {"ICL": 64, "DIV": 1, "WARPS": 2}),
    ("+ 4 warps",             {"ICL": 64, "DIV": 1, "WARPS": 4}),
]
SIDE = [("32-line cache", {"ICL": 32})]   # a cache smaller than some loops
LATS = [0, 10]                             # clocks memory takes beyond the fastest possible (saved runs: 0)
EXTRA = {"mandelbrot, with if": sim.HERE / "divergent" / "mandelbrot"}   # needs DIVERGE
FIELDS = "cycles instr loads stores fetch wait execute mathops fetches".split()


def build(params, out):
    obj = Path(tempfile.mkdtemp())
    ext = params.get("WARPS", 1) > 1 or params.get("ICL", 0) or params.get("DIV", 0) or params.get("PIPE", 0)
    r_ = subprocess.run(["verilator", "--binary", "--timing", "-O3", "-Wno-fatal", "-Wno-lint", "-Wno-style", "--top-module", "tb",
                    "-DBEYOND"] + (["-DEXTENDED"] if ext else []) + ["-GDW=32", "-GAW=16"] + [f"-G{k}={v}" for k, v in params.items()]
                   + ["-Mdir", str(obj), "-j", "8"] + [str(RTL / f"{m}.sv") for m in sim.MODS] + [str(sim.HERE / "tb.sv")],
                   capture_output=True, text=True)
    if not (obj / "Vtb").exists(): sys.exit("Verilator failed:\n" + "\n".join(l for l in (r_.stderr + r_.stdout).splitlines() if "%Error" in l)[:3000])
    shutil.copy(obj / "Vtb", out); shutil.rmtree(obj)
    return out


def run(exe, launch):
    n = json.loads((launch / "run.json").read_text())["threads"]
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run([str(exe), f"+prog={launch/'program.hex'}", f"+data={launch/'input.hex'}", f"+out={t}/o", f"+threads={n}", "+max=20000000"],
                           capture_output=True, text=True)
        m = dict(re.findall(r"(\w+)=(\d+)", r.stdout.split("RESULT", 1)[1])) if "RESULT done=1" in r.stdout else None
        if not m: return None
        got, want = sim.trim(Path(t, "o").read_text()).split(), (launch / "output.hex").read_text().split()
        wrong = sum(a != b for a, b in zip(got, want)) + abs(len(got) - len(want))
        return {k: int(m[k]) for k in FIELDS} | {"ok": wrong == 0, "wrong": wrong, "words": len(want)}


def main():
    tmp = Path(tempfile.mkdtemp()); allc = CONFIGS + SIDE
    out = {"configs": [c for c, _ in CONFIGS], "side": [c for c, _ in SIDE], "switches": {c: p for c, p in allc}, "lats": LATS, "programs": {}}
    exes = {}
    for lat in LATS:
        for name, p in allc:
            t0 = time.time(); exes[name, lat] = build(p | {"LAT": lat}, tmp / f"v{len(exes)}")
            print(f"built {name}, memory +{lat} ({time.time()-t0:.0f}s)", flush=True)
    dirs = {d.name: d for d in sorted((sim.HERE / "runs").iterdir()) if d.is_dir()} | EXTRA
    for name, d in dirs.items():
        out["programs"][name] = {"threads": json.loads((d / "launch01" / "run.json").read_text())["threads"],
                                 "instructions": len((d / "launch01" / "program.hex").read_text().split()), "launches": len(list(d.glob("launch*"))), "runs": {}}
    def one(job):
        prog, name, lat = job; tot = None
        for k in sorted(dirs[prog].glob("launch*")):
            r = run(exes[name, lat], k)
            if r is None: return job, None
            tot = r if tot is None else {f: tot[f] + r[f] for f in FIELDS + ["wrong", "words"]} | {"ok": tot["ok"] and r["ok"]}
        return job, tot
    jobs = [(p, c, l) for p in dirs for c, _ in allc for l in LATS]
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        for (prog, name, lat), r in ex.map(one, jobs):
            out["programs"][prog]["runs"][f"{name}|{lat}"] = r
    (sim.HERE / "beyond.json").write_text(json.dumps(out, indent=1))
    for lat in LATS:
        print(f"\nmemory +{lat} clocks" + "".join(f"{c:>21s}" for c, _ in allc))
        for prog in dirs:
            row = out["programs"][prog]["runs"]
            print(f"{prog:20s}" + "".join(f"{(r['cycles'] if r else 0):>12,} {'ok ' if r and r['ok'] else 'BAD'} {(r['mathops']/(r['cycles']*8)*100 if r else 0):4.1f}%" for c, _ in allc for r in [row[f"{c}|{lat}"]]))


if __name__ == "__main__":
    main()
