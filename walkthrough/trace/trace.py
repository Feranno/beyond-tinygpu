"""Records every clock of the ball on one design: each warp's stage, program counter, active threads,
fetch-ahead, and block. Writes ../page/assets/run.json (two warps) or run_tiny.json (tiny-gpu's design).
Run with `make` in this folder (both designs), or `make -C walkthrough/trace` from the repo root."""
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

TWO = os.environ.get("DESIGN") == "two-warps"
OUT = Path(os.environ.get("OUT", HERE / ("ball_two_warps.json" if TWO else "ball_tiny.json")))
MATH = {2, 3, 4, 5, 6}                     # CMP ADD SUB MUL DIV: clocks when the ALUs compute


def val(h, d=0):
    v = h.value
    return int(v) if v.is_resolvable else d


def warps(dut):
    """[(stage, pc, active, fetch-ahead state, fetch-ahead pc, block)] for each warp this clock."""
    core = dut.gpu_inst.cores[0].u.core_inst
    if not TWO:                            # tiny-gpu's core: every lane of the block runs
        return [(val(core.core_state), val(core.current_pc), (1 << val(core.thread_count)) - 1, 0, 0, val(core.block_id))]
    out = []
    for w in range(2):
        h = core.warp[w]
        act = val(h.active)
        out.append((val(h.core_state), val(h.current_pc), act, val(h.pf_state), val(h.pf_pc), (val(core.block_id) >> (8 * w)) & 0xFF))
    return out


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
    rows = []
    while True:
        await RisingEdge(dut.clk)
        await ReadOnly()
        c = val(dut.cycles)
        if c and (not rows or rows[-1][0] != c):
            rows.append([c, warps(dut)])
        if val(dut.done):
            break
    await FallingEdge(dut.clk)
    out = [val(dut.mem.dmem[i], -1) for i in range(256)]
    clocks = val(dut.cycles)
    OUT.write_text(json.dumps({"design": "two-warps" if TWO else "tiny-gpu", "clocks": clocks, "program": program,
                               "out": out, "want": want, "trace": rows}))
    wrong = sum(o != w for o, w in zip(out[:255], want[:255]))
    dut._log.info(f"ball on {'two warps' if TWO else "tiny-gpu's design"}: {clocks:,} clocks, {wrong} wrong pixels")
