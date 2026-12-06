# Step 7 module · The device control register: where the host writes how many threads to run

**File:** `rtl/dcr.sv` · **Test:** `make test-dcr` · The smallest module in the GPU.

## Where you are

The module guides are for the parts that come already written. You read them,
answer the questions, and break them on purpose to see which test notices.

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter.
3. Steps 2–3: four lanes. Four ALUs share one decoder, and each lane has its own registers.
4. Steps 4–5: waiting for memory. The LSU and the scheduler.
5. Step 6: one complete core, `rtl/core.sv`.
6. **Step 7: handing out work across two cores.** ← this module: the number the dispatcher (exercise 4) reads.
7. Steps 8–9: shared memory, then your own program draws the ball.

## The problem this module solves

The GPU doesn't decide on its own how much work to do. The **host** (the
computer that launches the job; in the tests, Python) says "run this program on
256 threads". The GPU needs somewhere to keep that number for the whole launch,
so the dispatcher can cut it into blocks. That's the DCR. One per GPU.

![Where it fits](../img/where-dcr.svg)

## You already built most of this

| Lesson task | What it taught | Where it is in `rtl/dcr.sv` |
|---|---|---|
| `register.sv` (Step 1) | load on a clock edge when `load` is 1, hold otherwise, 0 on reset | the whole file, with different names |

---

## The code, wire by wire

![dcr.sv, wire by wire](../img/map-dcr.svg)

Open `rtl/dcr.sv` beside this. Each box is an `always` block, `assign` or instance in the file, each wire is a port or signal with its real name, and the black tags are the values in one example.

---

## 1. The picture

On your breadboard, you loaded a program with DIP switches and pressed a button
to start. A GPU is started by a CPU (the **host**) instead: the host writes
some settings into the GPU, then says "go". The DCR is where the setting lives: the single `thread_count` register in the
map above.

It's exactly your A register from Step 1 (`register.sv`): load when `write_enable` is 1,
hold otherwise.

## 2. Every name in the file

| Name | Kind | Plain meaning |
|---|---|---|
| `DATA_BITS` | parameter | width of the stored number (8 → up to 255 threads) |
| `clk`, `reset` | input | clock; back to 0 |
| `write_enable` | input | host says "store write_data now" |
| `write_data` | input | the number of threads to launch |
| `thread_count` | output | the stored number, read by the dispatcher |

**Host:** the CPU that controls the GPU. Here, the Python testbench plays it.
**Launch:** one run of a kernel (program) on the GPU, with a chosen number of threads.
**Grid:** CUDA's name for all the threads of one launch.

## 3. When it acts

Before a launch, not during one. The host writes it, then raises `start`; the
six core stages don't touch it.

## 4. Questions

> **Q1.** The host writes 10, then sets `write_data = 99` but leaves `write_enable = 0`. What's `thread_count`?
> <details><summary>Answer</summary>Still 10. Without write_enable, the flip-flops hold.</details>

> **Q2.** Why not wire the host's number straight to the dispatcher, without a register?
> <details><summary>Answer</summary>The host might change its wires while the GPU is running. The register freezes the launch size for the whole run, the way your breadboard's program stayed in RAM after you moved the DIP switches.</details>

## 5. Check yourself

<details>
<summary>Compare `rtl/dcr.sv` with your `lessons/01-sv-basics/register.sv`. What's different besides the names?</summary>

Nothing. `write_enable` is `load`, `write_data` is `d`, `thread_count` is `q`, and
`DATA_BITS` is `WIDTH`. The same three cases in the same order: reset, load,
hold. A large part of a GPU is registers like this one, with jobs written in
their names.
</details>

## What comes next

The dispatcher reads this number and cuts it into blocks: [exercise 4](../exercises/04-dispatcher.md). After that, the two cores have to share one memory: the [memory controller](mem_controller.md).
