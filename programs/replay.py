"""Rerun the nine saved programs and check every output word and clock count. Needs only Python and Icarus Verilog.

  python3 programs/replay.py                 on the worked solutions (solutions/rtl)
  python3 programs/replay.py --mine          on your GPU (rtl/), once exercises 1-4 pass
  python3 programs/replay.py cancer spikes   only these programs
"""
import json, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sim

args = sys.argv[1:]
names = [a for a in args if a[0] != "-"] or sorted(p.name for p in (sim.HERE / "runs").iterdir() if p.is_dir())
rtl = sim.HERE.parent / ("rtl" if "--mine" in args else "solutions/rtl")
if (todo := sim.unfinished(rtl)):
    sys.exit("This GPU can't run programs yet:\n  " + "\n  ".join(todo))
with tempfile.TemporaryDirectory() as t:
    exe = sim.build(rtl, Path(t) / "gpu.vvp", DW=32, AW=16)

    def check(name):
        ok, clocks, want = True, 0, 0
        for k in sorted((sim.HERE / "runs" / name).glob("launch*")):
            out, c, _ = sim.run(exe, k)
            ok &= out == (k / "output.hex").read_text()
            clocks += c; want += json.loads((k / "run.json").read_text())["clocks"]
        print(f"{name:11s} output {'identical' if ok else 'DIFFERENT':10s} clocks {clocks:>8} {'identical' if clocks == want else f'(saved run: {want})'}", flush=True)
        return ok
    with ThreadPoolExecutor(5) as ex: res = list(ex.map(check, names))
print("All match the saved runs." if all(res) else "MISMATCH")
sys.exit(not all(res))
