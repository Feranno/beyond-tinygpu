"""A BCI decoder on the GPU: raw voltage in, hand velocity out, every 20 ms, checked against Python.

  python3 programs/bci/bci.py        writes programs/bci/bci.json

Per 20 ms bin: detect.asm (96 threads, 600 samples each) counts spikes on every electrode, then
decode.asm (2 threads) turns the 96 counts into a hand velocity. The data is a simulated monkey
(monkey.py). The decoder's weights are fit in Python on separate simulated reaches.
"""
import json, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent.parent / "asm")]
import beyond, monkey as mk
from assembler import assemble

CONFIGS = [("tiny-gpu", {}), ("+ instruction cache", dict(ICL=64)),
           ("+ pipelining", dict(ICL=64, PIPE=1)), ("+ 4 warps", dict(ICL=64, PIPE=1, WARPS=4))]
VB, CB, WB, BB, OB = 1024, 60000, 60200, 60400, 60410
M32, WSCALE = (1 << 32) - 1, 64
ANGLES = np.arange(8) * np.pi / 4


def hexprog(name): return "\n".join(f"{x:04x}" for x in assemble((HERE / name).read_text())) + "\n"


def image(v=None, cnt=None, W=None, b=None):
    mem = [0] * 60420
    mem[:10] = [VB, 256 - mk.THRESH, 256, CB, mk.BIN, mk.BIN + 1, WB, BB, OB, mk.CH]
    if v is not None:
        for c in range(mk.CH): mem[VB + c * (mk.BIN + 1):VB + (c + 1) * (mk.BIN + 1)] = [int(x) & M32 for x in v[c]]
    if cnt is not None: mem[CB:CB + mk.CH] = [int(x) for x in cnt]
    if W is not None:
        mem[WB:WB + 2 * mk.CH] = [int(x) & M32 for x in W.ravel()]; mem[BB:BB + 2] = [int(x) & M32 for x in b]
    return "\n".join(f"{x:x}" for x in mem) + "\n"


def launch(exe, prog, data, threads, stages=False):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); (t / "p").write_text(prog); (t / "d").write_text(data)
        r = subprocess.run([str(exe), f"+prog={t/'p'}", f"+data={t/'d'}", f"+out={t/'o'}", f"+threads={threads}", "+max=50000000"]
                           + ([f"+stages={t/'s'}"] if stages else []), capture_output=True, text=True)
        if "RESULT done=1" not in r.stdout: raise RuntimeError(r.stdout[-300:])
        m = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", r.stdout.split("RESULT", 1)[1])}
        w = [int(x, 16) for l in (t / "o").read_text().splitlines() if not l.startswith("//") for x in l.split()]
        return [x - (1 << 32) if x >> 31 else x for x in w], m, (t / "s").read_text().split() if stages else []


def stage_rows(lines, start=2000, n=400):
    """Where the clocks went (counts per stage, all warps) and a window of n clocks to look at."""
    from collections import Counter
    warps = len(lines[0]) - 1; c = Counter("".join(l[:warps] for l in lines))
    return {"clocks": len(lines), "stages": dict(c), "alu": sum(l[-1] == "1" for l in lines), "start": start,
            "window": ["".join(l[w] for l in lines[start:start + n]) for w in range(warps)],
            "alu_window": "".join(l[-1] for l in lines[start:start + n])}


def trials(nrn, angles, seed):
    rng = np.random.default_rng(seed); out = []
    for a in angles:
        vel = mk.reach(a); v, fire = mk.record(vel, nrn, rng)
        out.append({"angle": float(a), "v": v, "vel": vel.reshape(mk.TRIAL_BINS, mk.BIN, 2).mean(1), "spikes": int(fire.sum())})
    return out


def main():
    nrn = mk.neurons()
    # Fit the decoder on 5 reaches to each target (Python; detection is exact, so these counts are the GPU's too)
    train = trials(nrn, np.repeat(ANGLES, 5), 1)
    X = np.concatenate([mk.counts(t["v"]) for t in train]); Y = np.concatenate([t["vel"] for t in train])
    Xa = np.hstack([X, np.ones((len(X), 1))]); lam = 10.0
    sol = np.linalg.solve(Xa.T @ Xa + lam * np.eye(Xa.shape[1]), Xa.T @ Y)
    W = np.round(sol[:-1].T * WSCALE).astype(int); b = np.round(sol[-1] * WSCALE).astype(int)
    test = trials(nrn, ANGLES, 2)                            # one new reach to each target

    pd, pk = hexprog("detect.asm"), hexprog("decode.asm")
    tmp = Path(tempfile.mkdtemp())
    exes = [beyond.build(p, tmp / f"gpu{i}") for i, (_, p) in enumerate(CONFIGS)]

    # 1. Timing: one bin (mid-reach) on every GPU, with the stage of every clock
    t0 = test[0]["v"]; s0 = 12 * mk.BIN
    def one(exe):
        mem, m1, st1 = launch(exe, pd, image(v=t0[:, s0:s0 + mk.BIN + 1]), mk.CH, True)
        cnt = mem[CB:CB + mk.CH]
        mem, m2, st2 = launch(exe, pk, image(cnt=cnt, W=W, b=b), 2, True)
        return cnt, m1, m2, st1, st2, mem[OB:OB + 2]
    with ThreadPoolExecutor(4) as ex: timing = list(ex.map(one, exes))
    want = mk.counts(t0[:, s0:s0 + mk.BIN + 1])[0].tolist()

    # 2. Every bin of all 8 test reaches on the fastest GPU, then 1 reach on tiny-gpu, checked against Python
    def bins(exe, t):
        out, bad = [], 0
        for k in range(mk.TRIAL_BINS):
            seg = t["v"][:, k * mk.BIN:(k + 1) * mk.BIN + 1]
            mem, _, _ = launch(exe, pd, image(v=seg), mk.CH); cnt = mem[CB:CB + mk.CH]
            bad += cnt != mk.counts(seg)[0].tolist()
            mem, _, _ = launch(exe, pk, image(cnt=cnt, W=W, b=b), 2); vel = mem[OB:OB + 2]
            bad += vel != (W @ np.array(cnt) + b).tolist()
            out.append([x / WSCALE for x in vel])
        return out, bad
    with ThreadPoolExecutor(8) as ex:
        fast = list(ex.map(lambda t: bins(exes[-1], t), test)); slow = ex.submit(bins, exes[0], test[0]).result()

    dec = np.array([v for f in fast for v in f[0]]); true = np.concatenate([t["vel"] for t in test])
    r2 = [float(1 - ((dec[:, i] - true[:, i]) ** 2).sum() / ((true[:, i] - true[:, i].mean()) ** 2).sum()) for i in (0, 1)]
    rows = []
    for (name, p), (cnt, m1, m2, st1, st2, _) in zip(CONFIGS, timing):
        rows.append({"name": name, "switches": p, "detect": m1["cycles"], "decode": m2["cycles"], "ok": cnt == want,
                     "mathops": m1["mathops"] + m2["mathops"], "record": {"detect": stage_rows(st1), "decode": stage_rows(st2)}})
        print(f"{name:22s} detect {m1['cycles']:9,d}  decode {m2['cycles']:6,d} clocks per 20 ms bin "
              f"-> needs {(m1['cycles'] + m2['cycles']) / .02 / 1e6:6.1f} MHz   counts {'identical' if cnt == want else 'WRONG'}")
    print(f"all 400 bins on '+ 4 warps': {sum(f[1] for f in fast)} mismatches; one reach on tiny-gpu: {slow[1]} mismatches; R^2 x {r2[0]:.2f} y {r2[1]:.2f}")
    out = {"configs": rows, "r2": r2, "mismatch_fast": sum(f[1] for f in fast), "mismatch_slow": slow[1],
           "slow_same": slow[0] == fast[0][0],
           "reaches": [{"angle": t["angle"], "true": t["vel"].round(3).tolist(), "decoded": f[0], "spikes": t["spikes"]} for t, f in zip(test, fast)],
           "example": {"voltage": t0[:8, s0:s0 + mk.BIN + 1].tolist(), "counts": want},
           "fs": mk.FS, "bin": mk.BIN, "ch": mk.CH, "thresh": mk.THRESH, "noise": mk.NOISE, "train_reaches": len(train),
           "detect_asm": (HERE / "detect.asm").read_text(), "decode_asm": (HERE / "decode.asm").read_text(), "wscale": WSCALE}
    (HERE / "bci.json").write_text(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main()
