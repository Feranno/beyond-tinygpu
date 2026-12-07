"""Run a program on the GPU using nothing but Python's standard library and Icarus Verilog."""
import hashlib, os, re, subprocess, tempfile, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODS = "gpu_pkg dcr dispatcher mem_controller scheduler fetcher decoder registers alu lsu pc core icache sm gpu".split()
OPS = {0: "NOP", 1: "BR", 2: "CMP", 3: "ADD", 4: "SUB", 5: "MUL", 6: "DIV", 7: "LDR", 8: "STR", 9: "CONST", 10: "XOR", 15: "RET"}
SPECIAL = {13: "%blockIdx", 14: "%blockDim", 15: "%threadIdx"}


def reg(n): return SPECIAL.get(n, f"R{n}")


def disasm(w):
    op, d, s, t, imm = OPS.get(w >> 12, "NOP"), w >> 8 & 15, w >> 4 & 15, w & 15, w & 255
    if op in ("ADD", "SUB", "MUL", "DIV", "XOR"): return f"{op} {reg(d)}, {reg(s)}, {reg(t)}"
    if op == "CONST": return f"CONST {reg(d)}, {imm}"
    if op == "LDR": return f"LDR {reg(d)}, {reg(s)}"
    if op in ("STR", "CMP"): return f"{op} {reg(s)}, {reg(t)}"
    if op == "BR": return "BR" + "".join(c for c, b in zip("nzp", (8, 4, 2)) if d & b) + f" {imm}"
    return op


def listing(words): return "\n".join(f"{i:3d}  {disasm(w)}" for i, w in enumerate(words))


def trim(text):
    """Memory dump -> one word per line, without comments, leading zeros or the unused tail."""
    v = [x.lstrip("0") or "0" for l in text.splitlines() if not l.startswith("//") for x in l.split()]
    while v and v[-1] == "0": v.pop()
    return "\n".join(v) + "\n"


def sha(text): return hashlib.sha256(text.encode()).hexdigest()


def unfinished(rtl):
    """Plain reasons a GPU can't run yet (empty list = ready)."""
    out = []
    for m, n in (("registers", 1), ("lsu", 2), ("scheduler", 3), ("dispatcher", 4)):
        f = Path(rtl) / f"{m}.sv"
        if "always" not in re.sub(r"//.*", "", f.read_text()):
            out.append(f"exercise {n}: {m}.sv isn't written yet")
        elif subprocess.run(["iverilog", "-g2012", "-t", "null", str(Path(rtl) / "gpu_pkg.sv"), str(f)], capture_output=True).returncode:
            out.append(f"exercise {n}: {m}.sv doesn't compile yet")
    return out


def build(rtl, out, **params):
    """Compile the bench. WARPS, ICL (instruction cache lines) and DIV switch on the
    beyond-tiny-gpu changes, which only solutions/rtl has (sm.sv)."""
    rtl = Path(rtl); beyond = (rtl / "sm.sv").exists()
    ext = beyond and (params.get("WARPS", 1) > 1 or params.get("ICL", 0) > 0 or params.get("DIV", 0) or params.get("PIPE", 0))
    mods = [m for m in MODS if beyond or m not in ("icache", "sm")]
    subprocess.run(["iverilog", "-g2012", "-s", "tb", "-o", str(out)] + (["-DBEYOND"] if beyond else []) + (["-DEXTENDED"] if ext else [])
                   + [f"-Ptb.{k}={v}" for k, v in params.items()]
                   + [str(rtl / f"{m}.sv") for m in mods] + [str(HERE / "tb.sv")], check=True, capture_output=True, text=True)
    return out


def run(exe, launch, trace=0):
    """Run one frozen launch. Returns (output text, clocks, trace lines)."""
    import json
    launch = Path(launch); n = json.loads((launch / "run.json").read_text())["threads"]
    with tempfile.TemporaryDirectory() as t:
        cmd = ["vvp", "-n", str(exe), f"+prog={launch/'program.hex'}", f"+data={launch/'input.hex'}", f"+out={t}/o", f"+threads={n}", "+max=20000000"]
        if trace: cmd += [f"+trace={t}/t", f"+steps={trace}"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        m = re.search(r"RESULT done=1 cycles=(\d+)", r.stdout)
        if not m: raise RuntimeError("the GPU never finished: " + r.stdout[-300:])
        return trim(Path(t, "o").read_text()), int(m[1]), Path(t, "t").read_text().splitlines() if trace else []
