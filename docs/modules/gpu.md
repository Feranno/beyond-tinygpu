# Step 8 module · The whole GPU: every part wired together, and one launch from start to finish

**File:** `rtl/gpu.sv` · **Test:** `make test-gpu` (needs all four exercises finished)

## Where you are

The module guides are for the parts that come already written. You read them,
answer the questions, and break them on purpose to see which test notices.

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter.
3. Steps 2–3: four lanes. Four ALUs share one decoder, and each lane has its own registers.
4. Steps 4–5: waiting for memory. The LSU and the scheduler.
5. Step 6: one complete core, `rtl/core.sv`.
6. Step 7: handing out work across two cores.
7. **Steps 8–9: shared memory, then your own program draws the ball.** ← this module: everything wired together (Step 8).

## The problem this module solves

You have a core that runs one block, a dispatcher that hands out blocks, a DCR
that holds the launch size and a controller that shares memory. This file
connects them into one chip that the host can load, start and read back. It's
the GPU Start here measures: two cores draw the ball in 5,526 clocks.

When `make test-gpu` passes, every module you wrote works with every module you
didn't, on real programs.

![Where it fits](../img/where-gpu.svg)

## You already built most of this

| Lesson task or exercise | Where it is in `rtl/gpu.sv` |
|---|---|
| `four.sv`'s `genvar` loop (Steps 2–3) | the `cores` loop that places 2 copies of `core.sv` |
| exercise 4, the dispatcher | instantiated here, driving each core's `start`, `reset` and `block_id` |
| `register.sv` (Step 1) | the DCR |

New here: numbering. Each LSU in the chip needs one number for the memory
controller: core × 4 + lane.

---

## The code, wire by wire

![gpu.sv, wire by wire](../img/map-gpu.svg)

Open `rtl/gpu.sv` beside this. Each box is an `always` block, `assign` or instance in the file, each wire is a port or signal with its real name, and the black tags are the values in one example.

---

## 1. The picture

![A launch from the outside](../img/gpu-host.svg)

Everything on the left of your breadboard (clock, program loading by DIP
switches) is now the host: a Python testbench that loads both memories, writes
the thread count, and raises `start`.

**Harvard architecture:** program and data live in separate memories with
separate paths. Your breadboard kept both in one RAM (von Neumann). Separating
them means fetching an instruction never waits behind a load.

## 2. Every name in the file

| Name | Plain meaning |
|---|---|
| `NUM_CORES`, `THREADS_PER_BLOCK` | 2 cores × 4 threads |
| `DATA_CHANNELS`, `PROGRAM_CHANNELS` | 4 and 1 paths into the memories |
| `NUM_LSUS` | 8: every thread of every core has an LSU |
| `dcr_write_enable/data` | host writes the thread count |
| `program_mem_*[ch]`, `data_mem_*[ch]` | the memory channels, served by the testbench |
| `core_*[c]` | dispatcher ↔ core c |
| `fetch_*[c]` | core c's fetcher ↔ program memory controller |
| `lsu_*[L]` | LSU number L ↔ data memory controller. L = core × 4 + thread |
| `cores[c].core_inst` | the generated copy of core c |

## 3. A whole launch, start to finish

1. Host resets the GPU and loads both memories.
2. Host writes the thread count to the DCR, raises `start`.
3. The dispatcher starts block 0 on core 0, then block 1 on core 1.
4. Each core runs its block: FETCH, DECODE, REQUEST, WAIT, EXECUTE, UPDATE per
   instruction, until RET. Their memory requests queue in the controllers.
5. A finished core is reset and given the next block, until none are left.
6. `done` goes high; the host reads the results out of data memory.

## 4. Questions

> **Q1.** Core 1, thread 2's LSU is which consumer of the data memory controller?
> <details><summary>Answer</summary>L = 1 × 4 + 2 = 6.</details>

> **Q2.** Both cores fetch at the same moment. What happens, given 1 program channel?
> <details><summary>Answer</summary>The program memory controller serves core 0 first (lower number wins), core 1 waits a few clocks in FETCH. Real GPUs avoid this with instruction caches.</details>

> **Q3.** Why does `core_inst`'s reset input say `reset || core_reset[c]`?
> <details><summary>Answer</summary>Two reasons to wipe a core: the whole GPU is reset, or the dispatcher is holding that core idle between blocks.</details>

## 5. Try it

Run `make test-gpu` and read the log lines like
`8 threads finished in 186 cycles (26 instruction fetches, 16 loads, 8 stores)`.
Predict first: if you set `max_latency` to 0 in `test_gpu.py`, will the cycle
count drop a little or a lot? Then try it.

<details>
<summary>Answer</summary>

A little. With delays up to 3 clocks, `test_matadd` takes 186 cycles; with 0 it
takes 149, about 20 % fewer. Most of the time is the fixed cost of every hop
through a flip-flop (fetcher to controller to memory and back) and the six
stages, not memory's own delay. With Start here's 10-clock memory, the delay is
a much bigger share.
</details>

## 6. Check yourself

<details>
<summary>Draw this page's picture from memory, then check it against the code. What should be on it?</summary>

The host on the outside. Inside: the DCR (thread count) feeding the dispatcher;
the dispatcher starting and resetting two cores; each core's fetcher going to the
program memory controller (1 channel); each core's 4 LSUs going to the data
memory controller (8 consumers, 4 channels); both controllers going out to the
memories the testbench plays.
</details>

## What comes next

The chip works. Step 9 is the payoff: write the ball as a program, assemble it with the [assembler](assembler.md), and run it on your GPU.
