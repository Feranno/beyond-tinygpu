"""One generation of Life on the GPU, checked cell by cell against Python.

  python3 programs/life/life.py          runs it on tiny-gpu and with each change added,
                                         writes programs/life/life.json (every clock of core 0)
"""
import json, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent.parent / "asm")]
import sim, beyond
from assembler import assemble

N, OUT = 32, 1200
CONFIGS = [("tiny-gpu", {}), ("+ instruction cache", dict(ICL=64)),
           ("+ pipelining", dict(ICL=64, PIPE=1)), ("+ 4 warps", dict(ICL=64, PIPE=1, WARPS=4))]


def start():
    """A glider, a blinker and an R-pentomino."""
    g = [[0] * N for _ in range(N)]
    for r, c in [(1, 2), (2, 3), (3, 1), (3, 2), (3, 3),  (10, 20), (10, 21), (10, 22),
                 (20, 15), (20, 16), (21, 14), (21, 15), (22, 15)]:
        g[r][c] = 1
    return g


def step(g):
    def at(r, c): return g[r][c] if 0 <= r < N and 0 <= c < N else 0
    return [[int((n := sum(at(r + dr, c + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1)) - g[r][c]) == 3 or (g[r][c] and n == 2))
             for c in range(N)] for r in range(N)]


def launch(g, d):
    mem = [0] * (OUT + N * N)
    for n in range(9): mem[n], mem[9 + n] = int(n == 3), int(n in (2, 3))
    mem[20] = OUT
    for r in range(N):
        for c in range(N): mem[32 + (r + 1) * (N + 2) + c + 1] = g[r][c]
    d.mkdir(parents=True, exist_ok=True)
    (d / "program.hex").write_text("\n".join(f"{w:04x}" for w in assemble((HERE / "life.asm").read_text())) + "\n")
    (d / "input.hex").write_text("\n".join(f"{v:x}" for v in mem) + "\n")
    (d / "run.json").write_text(json.dumps({"threads": N * N}))


def run(exe, d):
    """Returns (memory dump, RESULT fields, core 0's stage lines)."""
    import re, subprocess
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run([str(exe), f"+prog={d/'program.hex'}", f"+data={d/'input.hex'}", f"+out={t}/o", f"+threads={N*N}",
                            "+max=20000000", f"+stages={t}/s"], capture_output=True, text=True)
        if "RESULT done=1" not in r.stdout: raise RuntimeError("the GPU never finished: " + r.stdout[-300:])
        m = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", r.stdout.split("RESULT", 1)[1])}
        return sim.trim(Path(t, "o").read_text()), m, Path(t, "s").read_text().split()


def main():
    g = start(); want = step(g); rows = []
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); launch(g, t / "launch")
        for name, p in CONFIGS:
            exe = beyond.build(p, t / "gpu")
            out, m, lines = run(exe, t / "launch"); clocks = m["cycles"]
            words = [int(x, 16) for x in out.split()] + [0] * (OUT + N * N)
            got = [words[OUT + r * N:OUT + (r + 1) * N] for r in range(N)]
            bad = sum(a != b for ra, rb in zip(got, want) for a, b in zip(ra, rb))
            print(f"{name:22s} {clocks:8,d} clocks   {'grid identical' if not bad else f'{bad} cells WRONG'}")
            warps = len(lines[0]) - 1
            rows.append({"name": name, "switches": p, "clocks": clocks, "wrong": bad, "grid": got,
                         "mathops": m["mathops"], "fetches": m["fetches"], "instr": m["instr"],
                         "warps": ["".join(l[w] for l in lines) for w in range(warps)],
                         "alu": "".join(l[-1] for l in lines)})
    (HERE / "life.json").write_text(json.dumps({"n": N, "start": g, "want": want, "program": (HERE / "life.asm").read_text(),
                                                "configs": rows}, separators=(",", ":")))


if __name__ == "__main__":
    main()
