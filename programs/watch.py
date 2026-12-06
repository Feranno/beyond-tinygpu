"""Watch a program run, one instruction at a time, on the first four threads.

  python3 watch.py cancer           first 40 instructions
  python3 watch.py cancer 200       first 200
"""
import sys
import sim

name, n = (sys.argv[1:2] or ["cancer"])[0], int((sys.argv[2:3] or [40])[0])
launch = sim.HERE / "runs" / name / "launch01"
if not launch.exists(): sys.exit(f"No program called {name}. Choose from: " + ", ".join(sorted(p.name for p in (sim.HERE / 'runs').iterdir())))
num = lambda h: int(h, 16) - (1 << 32) * (int(h, 16) >> 31)          # show big values as negative numbers
import tempfile
with tempfile.TemporaryDirectory() as t:
    exe = sim.build(sim.HERE.parent / "solutions/rtl", sim.Path(t) / "gpu.vvp", DW=32, AW=16)
    _, clocks, lines = sim.run(exe, launch, n)
print(f"{'clock':>6} {'line':>4}  {'instruction':30}" + "".join(f"{'thread ' + str(i):>13}" for i in range(4)))
for l in lines:
    clk, pc, word, *lanes = l.split(); w = int(word, 16); op = w >> 12; vals = []
    for lane in lanes:
        rs, rt, alu, lsu = map(num, lane.split(","))
        vals.append({7: lsu, 8: f"[{rs}]={rt}", 9: w & 255, 2: "<" if alu == 4 else "=" if alu == 2 else ">"}.get(op, alu if 3 <= op <= 6 else ""))
    print(f"{clk:>6} {pc:>4}  {sim.disasm(w):30}" + "".join(f"{str(v):>13}" for v in vals))
print(f"\n... the whole program takes {clocks:,} clocks.")
