# Step 6 module · The fetcher: bring the next instruction in from slow program memory

**File:** `rtl/fetcher.sv` · **Test:** `make test-fetcher`

## Where you are

The module guides are for the parts that come already written. You read them,
answer the questions, and break them on purpose to see which test notices.

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter.
3. Steps 2–3: four lanes. Four ALUs share one decoder, and each lane has its own registers.
4. Steps 4–5: waiting for memory. The LSU and the scheduler.
5. **Step 6: one complete core, `rtl/core.sv`.** ← this module: one of the parts `rtl/core.sv` wires together, one per core.
6. Step 7: handing out work across two cores.
7. Steps 8–9: shared memory, then your own program draws the ball.

## The problem this module solves

The program lives in **program memory**, which is outside the core and, like
data memory, slow and unpredictable. Before the decoder can do anything, someone
has to ask program memory for the instruction at `current_pc`, wait, and keep
the answer. That's exactly the LSU's job, for instructions instead of data.

All four lanes run the same instruction, so one fetch serves the whole core.
But two cores share one path into program memory, so they queue for
instructions as well as data. The Map's cache step exists to fix that.

![Where it fits](../img/where-fetcher.svg)

## You already built most of this

| Lesson task or exercise | What it taught | Where it is in `rtl/fetcher.sv` |
|---|---|---|
| `ask.sv`, `load.sv` (Steps 4–5) | raise `valid`, hold it until `ready`, catch the data in that clock | FETCH_IDLE → FETCH_FETCHING → FETCH_FETCHED |
| exercise 2, `rtl/lsu.sv` | the same, with four states and a store path | the fetcher is the LSU without REQUESTING and without stores |

Read it after exercise 2. New here: almost nothing, which is the point. The
handshake you learned once works for every slow thing on the chip.

---

## The code, wire by wire

![fetcher.sv, wire by wire](../img/map-fetcher.svg)

Open `rtl/fetcher.sv` beside this. Each box is an `always` block, `assign` or instance in the file, each wire is a port or signal with its real name, and the black tags are the values in one example.

---

## 1. The picture

On your breadboard, fetching was two microcode steps: CO MI (put the PC into
the memory address register), then RO II (put RAM's output into the instruction
register). RAM answered instantly.

Here, program memory can be slow, so fetching uses the valid/ready handshake
from the LSU, and the core waits in its FETCH stage until it's done:

![The fetcher's states](../img/fetcher-states.svg)

## 2. Every name in the file

| Name | Kind | Plain meaning |
|---|---|---|
| `PROGRAM_ADDR_BITS` | parameter | width of an instruction address (8 → 256 instructions) |
| `PROGRAM_BITS` | parameter | width of an instruction (16) |
| `clk`, `reset` | input | clock; back to IDLE |
| `fetch` | input | 1 while the core is in the FETCH stage |
| `decode` | input | 1 while the core is in the DECODE stage |
| `current_pc` | input | which instruction to read |
| `mem_read_valid` | output | "please read this address"; held until ready |
| `mem_read_address` | output | the address being read (= current_pc) |
| `mem_read_ready` | input | memory's "done", for one clock |
| `mem_read_data` | input | the instruction, valid in the ready clock |
| `fetcher_state` | output | `FETCH_IDLE`, `FETCH_FETCHING` or `FETCH_FETCHED` (from `gpu_pkg.sv`) |
| `instruction` | output | the fetched instruction, held for the decoder |

## 3. When it acts

| Stage | Fetcher |
|---|---|
| **FETCH** | IDLE → send request → wait → FETCHED. The stage lasts as long as memory takes |
| **DECODE** | the decoder reads `instruction`; the fetcher goes back to IDLE |
| others | IDLE, waiting for the next FETCH |

## 4. Questions

> **Q1.** Compare with your LSU from exercise 2. Which LSU state has no equivalent here, and why can the fetcher skip it?
> <details><summary>Answer</summary>REQUESTING. The fetcher raises valid in the same clock it leaves IDLE, using `current_pc` directly. The PC register is already stable, so there's no half-set-up address to worry about. The LSU's address comes from `rs_data`, which is only captured in REQUEST, so it needs the extra clock.</details>

> **Q2.** While in FETCH_FETCHED, `fetch` is still 1. Why doesn't the fetcher send a second request?
> <details><summary>Answer</summary>The `fetch` input is only checked in FETCH_IDLE. In FETCHED, it only waits for `decode`.</details>

> **Q3.** In the unit test, a Python memory is wired straight to the fetcher. With latency 0 it raises ready on the clock right after it sees valid. How many rising clock edges from `fetch` going high to `fetcher_state = FETCHED`?
> <details><summary>Answer</summary>Two. Edge 1: IDLE → FETCHING, valid goes high. Memory sees it and raises ready. Edge 2: the fetcher sees ready → FETCHED. In the full GPU the memory controller sits in between and adds a clock to pick the request and a clock to pass the answer back, so FETCH takes at least four. Every hop is a flip-flop. That's why real GPUs cache instructions.</details>

## 5. Try it

Open Waves after a run of `test_any_latency` and find one fetch with latency 6.
Count the clocks between `mem_read_valid` rising and `fetcher_state` becoming 2 (FETCHED).

## 6. Check yourself

<details>
<summary>Why is there one fetcher per core, but one LSU per thread?</summary>

All four threads run the same instruction, so one fetch serves them all. Each
thread loads and stores **its own** data, at its own address, so each needs its
own LSU. Same rule as the decoder and the register file: share what's the same,
copy what differs.
</details>

## What comes next

You've now met every part of a core. The [core](core.md) guide shows them wired together.
