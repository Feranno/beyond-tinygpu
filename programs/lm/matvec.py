"""Step 1 toward a language model on this GPU: y = W x, checked against Python.

  python3 programs/lm/matvec.py
"""
import json, random, re, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent.parent / "asm")]
import sim, beyond
from assembler import assemble

N, YB = 16, 512
CONFIGS = [("tiny-gpu", {}), ("+ instruction cache", dict(ICL=64)),
           ("+ pipelining", dict(ICL=64, PIPE=1)), ("+ 4 warps", dict(ICL=64, PIPE=1, WARPS=4))]
M32 = (1 << 32) - 1


def launch(W, x, d):
    mem = [0] * (YB + N)
    mem[0], mem[2] = N, YB
    for k in range(N): mem[16 + k] = x[k] & M32
    for i in range(N):
        for k in range(N): mem[64 + i * N + k] = W[i][k] & M32
    d.mkdir(parents=True, exist_ok=True)
    (d / "program.hex").write_text("\n".join(f"{w:04x}" for w in assemble((HERE / "matvec.asm").read_text())) + "\n")
    (d / "input.hex").write_text("\n".join(f"{v:x}" for v in mem) + "\n")


def run(exe, d):
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run([str(exe), f"+prog={d/'program.hex'}", f"+data={d/'input.hex'}", f"+out={t}/o", f"+threads={N}", "+max=2000000"],
                           capture_output=True, text=True)
        if "RESULT done=1" not in r.stdout: raise RuntimeError("the GPU never finished: " + r.stdout[-300:])
        m = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", r.stdout.split("RESULT", 1)[1])}
        words = [int(x, 16) for x in sim.trim(Path(t, "o").read_text()).split()] + [0] * (YB + N)
        return [w - (1 << 32) if w >> 31 else w for w in words[YB:YB + N]], m


def main():
    random.seed(1)
    W = [[random.randint(-128, 127) for _ in range(N)] for _ in range(N)]   # 8-bit weights, as a quantized model's
    x = [random.randint(-128, 127) for _ in range(N)]
    want = [sum(W[i][k] * x[k] for k in range(N)) for i in range(N)]
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); launch(W, x, t / "launch")
        for name, p in CONFIGS:
            y, m = run(beyond.build(p, t / "gpu"), t / "launch")
            bad = sum(a != b for a, b in zip(y, want))
            print(f"{name:22s} {m['cycles']:6,d} clocks  {m['mathops']:5,d} ALU ops  {'y identical' if not bad else f'{bad} of {N} WRONG'}")
    print("python y[:4] =", want[:4])


if __name__ == "__main__":
    main()
