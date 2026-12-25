"""Records every clock of the ball on one design: each warp's stage, program counter, active threads,
fetch-ahead, and block, and which warp program memory is reading an instruction for. Run with `make` and
`make sweep` in this folder, then run ../prep_run.py."""
import json
import os
import sys
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadOnly, RisingEdge

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "asm"))
from assembler import assemble  # noqa: E402
import isa  # noqa: E402

DESIGN = os.environ.get("DESIGN", "tiny")
TINY = DESIGN == "tiny"
SWEEP = DESIGN == "warps"            # clocks only: no per-clock rows, for the builds G1, G2 and G6 compare
WARPS = 2 if DESIGN == "two-warps" else int(os.environ.get("WARPS", "1")) if SWEEP else 1
LINES = int(os.environ.get("LINES", "0"))   # instruction cache lines of a sweep build
CORES = int(os.environ.get("CORES", "1"))   # cores of a sweep build
DIV = os.environ.get("DIV", "1") == "1"     # a sweep build keeps a PC per thread; DIV=0 is tiny-gpu's follow-thread-0 branches
LAT = int(os.environ.get("LAT", "10"))   # clocks the memory takes to answer
NAME = f"warps_w{WARPS}_c{LINES}{f'_x{CORES}' if CORES > 1 else ''}{'' if DIV else '_tiny'}" if SWEEP else DESIGN.replace("-", "_")
OUT = Path(os.environ.get("OUT", HERE / f"ball_{NAME}{'' if LAT == 10 else f'_lat{LAT}'}.json"))
MATH = {2, 3, 4, 5, 6}                     # CMP ADD SUB MUL DIV: clocks when the ALUs compute


def val(h, d=0):
    v = h.value
    return int(v) if v.is_resolvable else d


def warps(dut):
    """[(stage, pc, active, fetch-ahead state, fetch-ahead pc, block)] for each warp this clock."""
    core = dut.gpu_inst.cores[0].u.core_inst
    if TINY:                            # tiny-gpu's core: every lane of the block runs
        return [(val(core.core_state), val(core.current_pc), (1 << val(core.thread_count)) - 1, 0, 0, val(core.block_id))]
    out = []
    for w in range(WARPS):
        h = core.warp[w]
        act = val(h.active)
        out.append((val(h.core_state), val(h.current_pc), act, val(h.pf_state), val(h.pf_pc), (val(core.block_id) >> (8 * w)) & 0xFF))
    return out


def reading(dut):
    """For each warp, 1 when program memory is reading an instruction for it this clock."""
    if not val(dut.pv):
        return [0] * WARPS
    # The instruction cache serves one miss at a time and keeps its owner until memory answers.
    owner = val(dut.gpu_inst.cores[0].u.core_inst.icache_inst.arbiter.owner) if WARPS > 1 else 0
    return [int(w == owner) for w in range(WARPS)]


@cocotb.test()
async def ball(dut):
    program = assemble((ROOT / "kernels" / "ball.asm").read_text())
    want = isa.run(program, [], 255)
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.reset.value, dut.start.value, dut.dcr_write_enable.value, dut.dcr_write_data.value = 1, 0, 0, 0
    for i in range(256):
        dut.mem.pmem[i].value = program[i] if i < len(program) else 0
        dut.mem.dmem[i].value = 0
    for _ in range(3):
        await FallingEdge(dut.clk)
    dut.reset.value = 0
    await FallingEdge(dut.clk)
    dut.dcr_write_enable.value, dut.dcr_write_data.value = 1, 255
    await FallingEdge(dut.clk)
    dut.dcr_write_enable.value = 0
    dut.start.value = 1
    rows, prog = [], []
    held = reads = 0                     # clocks program memory is asked for an instruction; instructions it answered
    while True:
        await RisingEdge(dut.clk)
        await ReadOnly()
        c = val(dut.cycles)
        if SWEEP:
            held += val(dut.pv)
            reads += val(dut.pr)
        elif c and (not rows or rows[-1][0] != c):
            rows.append([c, warps(dut)])
            prog.append(reading(dut))
        if val(dut.done):
            break
    await FallingEdge(dut.clk)
    out = [val(dut.mem.dmem[i], -1) for i in range(256)]
    clocks = val(dut.cycles)
    if SWEEP:
        wrong = sum(o != w for o, w in zip(out[:255], want[:255]))
        OUT.write_text(json.dumps({"warps": WARPS, "lines": LINES, "lat": LAT, "cores": CORES, "div": int(DIV), "clocks": clocks,
                                   "wrong": wrong, "reads": reads, "held": held}))
        dut._log.info(f"ball on {WARPS} warps, {LINES} cache lines, {CORES} cores, memory at {LAT}: {clocks:,} clocks, {wrong} wrong pixels")
        assert wrong == 0 or not DIV     # only tiny-gpu's branches may get pixels wrong
        return
    OUT.write_text(json.dumps({"design": "tiny-gpu" if TINY else DESIGN, "clocks": clocks, "program": program,
                               "out": out, "want": want, "trace": rows, "prog": prog}))
    wrong = sum(o != w for o, w in zip(out[:255], want[:255]))
    dut._log.info(f"ball on {DESIGN}: {clocks:,} clocks, {wrong} wrong pixels")
    # These counts apply to the reference builds with 32 cache lines and memory at 10 clocks.
    expected = {"tiny": (30849, 46), "divergence": (31809, 0), "cache": (15238, 0),
                "pipeline": (9416, 0), "fetchahead": (25457, 0), "two-warps": (4907, 0)}
    default_two = "-Ptrace_top.WARPS=2 -Ptrace_top.ICL=32 -Ptrace_top.DIV=1 -Ptrace_top.PIPE=1"
    if LAT == 10 and os.environ.get("ICL", "32") == "32" and (DESIGN != "two-warps" or os.environ.get("TWO_WARPS", default_two) == default_two):
        assert (clocks, wrong) == expected[DESIGN]
        # prep_run.py marks a fetch as a cache miss from these reads, so check them against what each
        # build must do. Without a cache every FETCH reads program memory once; with 32 lines the
        # ball's 25 instructions all fit, so each is read once. A read is credited only to a warp
        # waiting on an instruction: in FETCH, or with a fetch-ahead out.
        if DESIGN == "fetchahead":
            return                      # no cache: a fetch-ahead out at memory is read again, so reads exceed the program's lines
        fetches = sum(ws[w][0] == 1 and (k == 0 or rows[k - 1][1][w][0] != 1)
                      for k, (_, ws) in enumerate(rows) for w in range(WARPS))
        reads = sum(any(p) and (k == 0 or not any(prog[k - 1])) for k, p in enumerate(prog))
        assert reads == (fetches if DESIGN in ("tiny", "divergence") else len(program))
        assert all(ws[w][0] == 1 or ws[w][3] == 1 for (_, ws), p in zip(rows, prog) for w in range(WARPS) if p[w])
