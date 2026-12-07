"""A language model on the GPU: generate words letter by letter, every score checked against Python.

  python3 programs/lm/model.py     (once: trains the model, writes model.json)
  python3 programs/lm/lm.py        writes programs/lm/lm.json

Each letter is two launches: hidden.asm (64 threads) then scores.asm (27 threads). Python picks the
next letter from the 27 scores (a seeded random draw), as a host program does on a real GPU.
"""
import json, math, random, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent.parent / "asm")]
import beyond, model
from assembler import assemble

CONFIGS = [("tiny-gpu", {}), ("+ instruction cache", dict(ICL=64)),
           ("+ pipelining", dict(ICL=64, PIPE=1)), ("+ 4 warps", dict(ICL=64, PIPE=1, WARPS=4))]
BASE = dict(tanh=256, E=512, W1=1024, b1=2560, W2=3072, b2=4800, a=4864, scores=4992)
M32 = (1 << 32) - 1
WORDS, SEED = 12, 7


def image(q, ctx, a=None):
    mem = [0] * 5120
    mem[0], mem[1] = q["off"], q["step"]
    mem[2:5] = ctx
    for n, k in enumerate(BASE): mem[8 + n] = BASE[k]
    def put(at, vals):
        for i, v in enumerate(vals): mem[at + i] = v & M32
    put(BASE["tanh"], q["tanh"]); put(BASE["E"], sum(q["E"], [])); put(BASE["W1"], sum(q["W1"], []))
    put(BASE["b1"], q["b1"]); put(BASE["W2"], sum(q["W2"], [])); put(BASE["b2"], q["b2"])
    if a: put(BASE["a"], a)
    return "\n".join(f"{v:x}" for v in mem) + "\n"


def launch(exe, prog, data, threads, stages=False):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); (t / "p").write_text(prog); (t / "d").write_text(data)
        r = subprocess.run([str(exe), f"+prog={t/'p'}", f"+data={t/'d'}", f"+out={t/'o'}", f"+threads={threads}", "+max=5000000"]
                           + ([f"+stages={t/'s'}"] if stages else []), capture_output=True, text=True)
        if "RESULT done=1" not in r.stdout: raise RuntimeError(r.stdout[-300:])
        m = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", r.stdout.split("RESULT", 1)[1])}
        words = [int(x, 16) for l in (t / "o").read_text().splitlines() if not l.startswith("//") for x in l.split()]
        signed = [w - (1 << 32) if w >> 31 else w for w in words]
        return signed, m, (t / "s").read_text().split() if stages else []


def stage_rows(lines, start=2000, n=400):
    """Where the clocks went (counts per stage, all warps) and a window of n clocks to look at."""
    from collections import Counter
    warps = len(lines[0]) - 1; c = Counter("".join(l[:warps] for l in lines))
    return {"clocks": len(lines), "stages": dict(c), "alu": sum(l[-1] == "1" for l in lines), "start": start,
            "window": ["".join(l[w] for l in lines[start:start + n]) for w in range(warps)],
            "alu_window": "".join(l[-1] for l in lines[start:start + n])}


def generate(exe, q, prog_h, prog_s, record):
    """Generate WORDS words on one GPU. Returns words, per-letter clocks, mismatches, one recorded letter."""
    rng = random.Random(SEED); out, clocks, wrong, rec, ops = [], [], 0, None, 0
    for _ in range(WORDS):
        ctx, w = [0] * 3, ""
        while True:
            mem, m1, s1 = launch(exe, prog_h, image(q, ctx), 64, record and rec is None)
            a = mem[BASE["a"]:BASE["a"] + 64]
            mem, m2, s2 = launch(exe, prog_s, image(q, ctx, a), 27, record and rec is None)
            sc = mem[BASE["scores"]:BASE["scores"] + 27]
            want_sc, want_a = model.int_scores(q, ctx)
            wrong += (a != want_a) + (sc != want_sc)
            clocks.append([m1["cycles"], m2["cycles"]]); ops += m1["mathops"] + m2["mathops"]
            if record and rec is None: rec = {"hidden": stage_rows(s1), "scores": stage_rows(s2), "clocks": clocks[-1]}
            z = [s / q["score_scale"] for s in sc]; mx = max(z); p = [math.exp(v - mx) for v in z]
            c = rng.choices(range(27), weights=p)[0]
            if c == 0 or len(w) >= 12: break
            w += q["abc"][c]; ctx = ctx[1:] + [c]
        out.append(w)
    return out, clocks, wrong, rec, ops


def extras(q):
    """An example letter for the page (Python's integer model, which every GPU matched) and the kernel sizes."""
    ctx = [q["abc"].index(c) for c in "far"]
    sc, a = model.int_scores(q, ctx)
    z = [v / q["score_scale"] for v in sc]; mx = max(z); p = [math.exp(v - mx) for v in z]; t = sum(p)
    return {"example": {"context": "far", "emb": [q["E"][c] for c in ctx], "hidden": a, "probs": [v / t for v in p],
                        "chosen": q["abc"].index("a")},
            "n_hidden": len(assemble((HERE / "hidden.asm").read_text())), "n_scores": len(assemble((HERE / "scores.asm").read_text()))}


def main():
    q = json.loads((HERE / "model.json").read_text())
    ph = "\n".join(f"{x:04x}" for x in assemble((HERE / "hidden.asm").read_text())) + "\n"
    ps = "\n".join(f"{x:04x}" for x in assemble((HERE / "scores.asm").read_text())) + "\n"
    tmp = Path(tempfile.mkdtemp())
    exes = [beyond.build(p, tmp / f"gpu{i}") for i, (_, p) in enumerate(CONFIGS)]
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda e: generate(e, q, ph, ps, True), exes))
    rows = []
    for (name, p), (ws, cl, wrong, rec, ops) in zip(CONFIGS, res):
        per = sum(a + b for a, b in cl) / len(cl)
        print(f"{name:22s} {per:9,.0f} clocks per letter   {'all scores identical' if not wrong else f'{wrong} launches WRONG'}   {' '.join(ws)}")
        rows.append({"name": name, "switches": p, "words": ws, "letters": len(cl), "clocks_per_letter": per,
                     "hidden": sum(a for a, _ in cl) / len(cl), "scores": sum(b for _, b in cl) / len(cl),
                     "mathops": ops, "clocks": sum(a + b for a, b in cl), "wrong": wrong, "record": rec})
    real = set(model.words())
    out = {k: q[k] for k in ("abc", "K", "D", "H", "V", "words", "train_words", "loss_float", "loss_int", "loss_uniform", "off", "step")}
    out |= {"configs": rows, "seed": SEED, "in_dictionary": [w in real for w in rows[0]["words"]],
            "hidden_asm": (HERE / "hidden.asm").read_text(), "scores_asm": (HERE / "scores.asm").read_text(),
            "macs": model.H * model.K * model.D + model.V * model.H} | extras(q)
    (HERE / "lm.json").write_text(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main()
