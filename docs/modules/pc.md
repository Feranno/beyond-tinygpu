# Step 6 module · The program counter: which instruction runs next, and when to jump

**File:** `rtl/pc.sv` · **Test:** `make test-pc`

## Where you are

The module guides are for the parts that come already written. You read them,
answer the questions, and break them on purpose to see which test notices.

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter.
3. Steps 2–3: four lanes. Four ALUs share one decoder, and each lane has its own registers.
4. Steps 4–5: waiting for memory. The LSU and the scheduler.
5. **Step 6: one complete core, `rtl/core.sv`.** ← this module: one of the parts `rtl/core.sv` wires together, one per lane.
6. Step 7: handing out work across two cores.
7. Steps 8–9: shared memory, then your own program draws the ball.

## The problem this module solves

A program is a list of instructions. Most of the time the next one is simply the
one after this, but loops and `if`s need **jumps**. The box picture is the first
one that needs this: "if the column is less than 4, skip the part that makes the
pixel white". In the ball kernel's instructions that's a `CMP` (compare) and
then a `BR` (branch): jump to another instruction if the compare came out a
certain way.

So something has to remember the last compare's result, and use it to decide
where to go next. That's the program counter (PC).

![Where it fits](../img/where-pc.svg)

## You already built most of this

| Lesson task | What it taught | Where it is in `rtl/pc.sv` |
|---|---|---|
| `counter.sv` (Step 1) | count up by 1, or jump to `jump_addr`; 15 + 1 wraps to 0 | `next_pc` is `current_pc + 1`, or `target` when the branch is taken |
| `register.sv` (Step 1) | load on a clock edge, hold otherwise | `nzp_flags`, loaded only after a `CMP` |

New here: the jump depends on flags saved from an earlier instruction, and
each lane has its own PC, even though today only lane 0's is used.

---

## The code, wire by wire

![pc.sv, wire by wire](../img/map-pc.svg)

Open `rtl/pc.sv` beside this. Each box is an `always` block, `assign` or instance in the file, each wire is a port or signal with its real name, and the black tags are the values in one example.

---

## 1. The picture

Your breadboard PC was a 74LS161 counter: CE made it count up by one, J loaded
a new address from the bus (a jump). Your JC/JZ instructions jumped only if the
carry or zero flag was set.

Ours is the same idea, and the flags live here too: `nzp_flags` in the map
above, next to the `next_pc` register.

**Flags.** Your computer had a carry flag and a zero flag. Ours has three:
**N** (rs was less than rt), **Z** (equal), **P** (greater). `CMP R1, R2`
sets exactly one of them. Then `BRnzp` jumps if *any* flag it names is set:
`BRz 5` jumps if equal, `BRnp 5` jumps if not equal, `BRnzp 5` always jumps.

## 2. Every name in the file

| Name | Kind | Plain meaning |
|---|---|---|
| `PROGRAM_ADDR_BITS` | parameter | width of an instruction address (8 → 256 instructions) |
| `DATA_BITS` | parameter | width of data (for `alu_out`) |
| `clk`, `reset`, `enable` | input | clock; back to start; this thread in use |
| `execute` | input | 1 in the EXECUTE stage: work out `next_pc` now |
| `update` | input | 1 in the UPDATE stage: save new flags now (if CMP) |
| `branch` | input | from the decoder: this is a BRnzp |
| `nzp` | input | from the decoder: which flags this branch tests |
| `target` | input | from the decoder: where to jump (the instruction's imm8) |
| `nzp_write_enable` | input | from the decoder: this is a CMP, so save its flags |
| `alu_out` | input | from this thread's ALU; after CMP its low 3 bits are the flags |
| `current_pc` | input | address of the instruction running now (from the core) |
| `next_pc` | output | address of the next instruction to run |
| `nzp_flags` | internal | the saved flags from the last CMP |
| `taken` | internal | 1 = this branch jumps |

## 3. When it acts

| Stage | PC |
|---|---|
| **EXECUTE** | compute `next_pc` (jump or +1) |
| **UPDATE** | if the instruction was CMP, save `alu_out[2:0]` into `nzp_flags` |

So in `CMP R1, R2` followed by `BRz 5`: CMP's UPDATE saves the flags, and the
branch's EXECUTE (one instruction later) already sees them.

## 4. Read the code, with questions

> **Q1.** `nzp_flags = 010` (equal). The instruction is `BRnp 7` (nzp = `101`). Is `taken` 1 or 0? What's `next_pc` if `current_pc = 3`?
> <details><summary>Answer</summary>`010 & 101 = 000`, so not taken. `next_pc = 4`.</details>

> **Q2.** Same flags, but the instruction is `ADD`. The decoder copied bits 11 to 9 into `nzp` anyway, and they happen to be `111`. Does the PC jump?
> <details><summary>Answer</summary>No. `taken` also needs `branch = 1`, which only BRnzp sets. This is why the decoder can copy fields blindly (decoder Q1).</details>

> **Q3.** Why does `taken` use `assign` instead of being inside `always_ff`?
> <details><summary>Answer</summary>It's a few gates (AND, OR-reduce) that should react immediately, like your breadboard's flag logic feeding the J line. Only `next_pc` and `nzp_flags` need to remember anything, so only they are flip-flops.</details>

> **Q4.** `current_pc = 255` with 8-bit addresses, no branch. What's `next_pc`?
> <details><summary>Answer</summary>0. It wraps, like your 4-bit counter going from 15 to 0.</details>

## 5. Try it

1. Change `&` to `|` in the `taken` line and run the tests. Which test fails,
   and why does OR make every branch (almost) always jump? Undo.
2. Write a 3-instruction program in your head that loops forever. (Answer:
   `CONST R0, 0` / `CMP R0, R0` / `BRz 1`. CMP of equal values always sets Z.)

## 6. Check yourself

<details>
<summary>1. Your breadboard had JC (jump if carry) and JZ (jump if zero). Which BRnzp would act like JZ after a CMP?</summary>

`BRz`. CMP sets Z when the two numbers are equal, which is when their difference
is zero, so `BRz` jumps exactly when JZ would have after a subtraction.
</details>

<details>
<summary>2. Why does the ALU produce the flags but the PC store them?</summary>

Comparing is a subtraction, and the ALU already subtracts. But the flags are
needed one instruction **later**, by the branch, and by then the ALU has
calculated something new. The PC is the part that uses them, and it saves them
only when the decoder says the instruction was a CMP.
</details>

## What comes next

The PC says which instruction comes next. Something has to bring it in from program memory: the [fetcher](fetcher.md).
