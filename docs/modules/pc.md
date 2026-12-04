# Guide: the program counter (PC)

**File:** `rtl/pc.sv` · **Test:** `make test-pc` · You built a simple one in lesson 1 (`counter.sv`).

## 1. The picture

Your breadboard PC was a 74LS161 counter: CE made it count up by one, J loaded
a new address from the bus (a jump). Your JC/JZ instructions jumped only if the
carry or zero flag was set.

Ours is the same idea, split in two: the flags live here too.

```
                     current_pc
                         │
         ┌───────────────▼────────────────────────────┐
         │   taken? ── yes ──▶ next_pc = target       │
         │     │                                      │──▶ next_pc
         │     no ──────────▶ next_pc = current_pc+1  │
         │     ▲                                      │
         │  branch AND (nzp_flags AND nzp) ≠ 0        │
         │              ▲                             │
         │     nzp_flags register ◀── alu_out[2:0]    │
         │     (saved by CMP)         when CMP's UPDATE│
         └────────────────────────────────────────────┘
```

**Flags.** Your computer had a carry flag and a zero flag. Ours has three:
**N** (rs was less than rt), **Z** (equal), **P** (greater). `CMP R1, R2`
sets exactly one of them. Then `BRnzp` jumps if *any* flag it names is set:
`BRz 5` jumps if equal, `BRnp 5` jumps if not equal, `BRnzp 5` always jumps.

**One per thread.** Right now all threads follow the same path, so the core
uses thread 0's `next_pc`. Keeping a PC per thread is what later allows
*divergence* (threads taking different branches), a stretch goal.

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

1. Your breadboard had JC (jump if carry) and JZ (jump if zero). Which BRnzp
   would act like JZ after a CMP?
2. Why does the ALU produce the flags but the PC store them?
