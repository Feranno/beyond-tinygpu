# Step 6 module · The core: one scheduler, fetcher and decoder driving four lanes

**File:** `rtl/core.sv` · **Test:** `make test-core` (needs exercises 1 to 3 finished)

## Where you are

The module guides are for the parts that come already written. You read them,
answer the questions, and break them on purpose to see which test notices.

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter.
3. Steps 2–3: four lanes. Four ALUs share one decoder, and each lane has its own registers.
4. Steps 4–5: waiting for memory. The LSU and the scheduler.
5. **Step 6: one complete core, `rtl/core.sv`.** ← this module.
6. Step 7: handing out work across two cores.
7. Steps 8–9: shared memory, then your own program draws the ball.

## The problem this module solves

By Step 5 you have every part: register files, ALUs, PCs and LSUs for each lane,
and a scheduler, fetcher and decoder to share. On their own they do nothing. The
core **wires them together** so that a real program runs on four lanes: the
scheduler names the stage, the shared parts send the same orders to every lane,
and each lane works on its own numbers.

This is the first time your exercises run a real program. Its tests run a kernel
end to end, so if they pass, your register file, LSU and scheduler work with
each other, not just with their own tests.

In NVIDIA's words, a core is a tiny **SM** (streaming multiprocessor) and its
four lanes are a tiny **warp**.

![Where it fits](../img/where-core.svg)

## You already built most of this

| Lesson task or exercise | What it taught | Where it is in `rtl/core.sv` |
|---|---|---|
| `four.sv` (Steps 2–3) | `for (genvar i …)` places four copies, each told its own `i` | the `thread` loop that places 4 register files, ALUs, PCs and LSUs |
| exercises 1 to 3 | the register file, LSU and scheduler | instantiated here, unchanged |
| `steps.sv` (Steps 4–5) | the six stages, waiting for the slowest | `fetch_stage` … `update_stage`, and `lsu_busy` |

New here: almost no logic. Reading it is practice at finding your way round a
bigger file by following one signal at a time.

---

## The code, wire by wire

![core.sv, wire by wire](../img/map-core.svg)

Open `rtl/core.sv` beside this. Each box is an `always` block, `assign` or instance in the file, each wire is a port or signal with its real name, and the black tags are the values in one example.

---

## 1. The picture

Your breadboard was one control unit (step counter + EEPROM) driving one set of
registers and one ALU. A core is one control unit driving **four** sets: the
right half of the picture above. Everything in that frame is `rtl/core.sv`.

## 2. Every name in the file

**Ports:** the core's own ports are the ones the GPU top level connects.

| Name | Plain meaning |
|---|---|
| `start`, `done` | from/to the dispatcher: run the block; block finished |
| `reset` | wipes the core. The GPU holds idle cores in reset between blocks |
| `block_id` | this block's number; goes to every register file's R13 |
| `thread_count` | how many of the 4 lanes are in use for this block |
| `program_mem_*` | the fetcher's port to the program memory controller |
| `data_mem_*[i]` | thread i's LSU port to the data memory controller |

**Inside:**

| Name | Plain meaning |
|---|---|
| `core_state` | the scheduler's current stage |
| `fetch_stage` ... `update_stage` | 1 while `core_state` is that stage: the strobes each module's `fetch`, `request`, `execute`, `update` inputs expect |
| `lsu_busy[i]` | thread i's LSU is REQUESTING or WAITING, so the scheduler must stay in WAIT |
| `next_pc[i]` | thread i's next address. Only thread 0's is used (no divergence) |
| `thread[i].enable` | lane i is in use: `i < thread_count` |

**New syntax:**

| Syntax | Meaning |
|---|---|
| `.clk, .reset` in a port list | shorthand for `.clk(clk), .reset(reset)`: same name on both sides |
| `for (genvar i = 0; ...) begin : thread` | a **generate loop**: makes 4 copies of everything inside when the chip is built. Not a loop in time. Each copy is named `thread[0]`, `thread[1]`... |
| `.THREAD_ID(i)` | each copy of the register file gets a different `THREAD_ID`, which is how R15 differs per thread |
| `DATA_BITS'(immediate)` | width cast: make `immediate` `DATA_BITS` wide (exercise 1 used it for R14 and R15) |

## 3. When it acts

The core is all six stages: the scheduler picks the stage, the strobes switch
on the modules for that stage. The [scheduler exercise](../exercises/03-scheduler.md)
has the clock-by-clock table.

## 4. Read the code, with questions

Open `rtl/core.sv`. Follow one signal at a time.

> **Q1.** Trace `rs_addr`: where is it produced, and how many modules receive it?
> <details><summary>Answer</summary>Produced by the decoder (one wire). Received by all 4 register files. Same address to every thread, different data back: that's SIMD.</details>

> **Q2.** Trace `rs_data` for thread 2. Where does it come from and go?
> <details><summary>Answer</summary>`thread[2].rs_data` is declared inside the generate loop, so each thread has its own. It comes out of thread 2's register file and goes into thread 2's ALU (as `rs`) and LSU (as the address).</details>

> **Q3.** A block has 3 threads. What stops lane 3 from storing to memory?
> <details><summary>Answer</summary>`thread[3].enable = (3 < 3) = 0`. Its LSU, ALU, PC and register file all ignore their strobes when enable is 0, so its LSU never raises a valid.</details>

> **Q4.** Why does `lsu_busy` check two states instead of "not IDLE"?
> <details><summary>Answer</summary>DONE isn't busy: the load finished and the value is waiting for UPDATE. If DONE counted as busy, WAIT would never end, because the LSU only leaves DONE in UPDATE, which comes after WAIT.</details>

## 5. Try it

In the playground, run `core.sv`'s tests (with your exercises done) and open
Waves. Find `scheduler_inst.core_state` and watch one instruction go
1 (FETCH) → 2 → 3 → 4 (WAIT, longer for LDR) → 5 → 6 → back to 1.

## 6. Check yourself

<details>
<summary>1. Which modules are shared by all threads, and which are copied per thread? Why that split?</summary>

Shared, one per core: scheduler, fetcher and decoder. They work out **what to do
and when**, which is the same for every thread. Copied, one per thread: register
file, ALU, PC and LSU. They hold or work on **this thread's numbers**. Copy the
parts that touch data, share the parts that control.
</details>

<details>
<summary>2. What would you change to give each core 8 threads? (One number.)</summary>

`THREADS_PER_BLOCK`, from 4 to 8, in `rtl/gpu.sv`. The generate loop then
places 8 lanes, `lsu_busy` becomes 8 bits, R14 holds 8, and the data memory
controller gets 16 consumers, because every width is worked out from that
parameter.
</details>

## What comes next

One core runs one block of 4 threads. To use two cores, the host has to say how many threads there are, which is the [DCR](dcr.md), and something has to hand out the blocks, which is exercise 4, the [dispatcher](../exercises/04-dispatcher.md).
