# Guide: the fetcher

**File:** `rtl/fetcher.sv` · **Test:** `make test-fetcher` · Read this after exercise 2 (LSU): it's the same handshake.

## The vision

![Where it fits](../img/where-fetcher.svg)

The fetcher reads the next instruction from [program memory](../concepts.md#two-memories).
One per core: all threads share the instruction, so one fetch serves all 4.
It speaks the same [handshake](../concepts.md#the-validready-handshake) as the LSU, so
read it after exercise 2.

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
