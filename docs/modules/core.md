# Guide: the core

**File:** `rtl/core.sv` · **Test:** `make test-core` (needs exercises 1 to 3 finished)

This file has almost no logic of its own. It's **wiring**: it places the
modules you've met and connects them. Reading it is practice at the skill you
asked for: finding your way around a bigger codebase.

## 1. The picture

Your breadboard was one control unit (step counter + EEPROM) driving one set of
registers and one ALU. A core is one control unit driving **four** sets:

```
  ┌──────────────────────────────── core ─────────────────────────────────┐
  │  scheduler ──core_state──▶ fetch/decode/request/execute/update strobes │
  │      ▲ next_pc[0]                                                      │
  │  fetcher ──instruction──▶ decoder ──control word (rd, rs, alu_op...)─┐ │
  │                                                                      │ │
  │   ┌─ thread 0 ─────────┐ ┌─ thread 1 ─┐ ┌─ thread 2 ─┐ ┌─ thread 3 ─┐│ │
  │   │ registers ⇄ ALU    │ │    ...     │ │    ...     │ │    ...     │◀┘ │
  │   │     ⇅      PC      │ │            │ │            │ │            │   │
  │   │    LSU ⇄ data mem  │ │            │ │            │ │            │   │
  │   └────────────────────┘ └────────────┘ └────────────┘ └────────────┘   │
  └────────────────────────────────────────────────────────────────────────┘
```

In NVIDIA terms a core is a tiny **SM** (streaming multiprocessor), and the 4
threads moving together are a tiny **warp**.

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
| `DATA_BITS'(immediate)` | width cast (lesson 1) |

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

1. Which modules are shared by all threads, and which are copied per thread? Why that split?
2. What would you change to give each core 8 threads? (One number.)
