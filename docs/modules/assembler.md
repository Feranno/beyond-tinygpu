# Step 9 tool · The assembler: turn the program you write into the numbers the GPU runs

**File:** `asm/assembler.py` · **Test:** `python3 -m pytest test/test_assembler.py`

## Where you are

The module guides are for the parts that come already written. You read them,
answer the questions, and break them on purpose to see which test notices.

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter.
3. Steps 2–3: four lanes. Four ALUs share one decoder, and each lane has its own registers.
4. Steps 4–5: waiting for memory. The LSU and the scheduler.
5. Step 6: one complete core, `rtl/core.sv`.
6. Step 7: handing out work across two cores.
7. **Steps 8–9: shared memory, then your own program draws the ball.** ← this tool: you need it to write the ball program (Step 9).

## The problem this tool solves

Step 9's payoff is your own program drawing the ball on your GPU. Program memory
holds 16-bit numbers, but you want to write `ADD R1, R2, R3`, not `0x3123`. On
your breadboard you did that lookup by hand and set DIP switches. The assembler
does it for you. It's Python, not hardware, and it runs before the GPU does.

If you did the Steps 2–3 Map extra, you've used it once already: it asks you to
write `SUB R4, R4, R5` in bits by hand, then check it with the assembler.

## You already built most of this

Nothing in SystemVerilog. But the [decoder guide](decoder.md) is the same table
read the other way: the decoder turns bits into fields, and the assembler turns
fields into bits. If you can decode `0x3123` by hand, you can assemble it.

---

## 1. The picture

On your breadboard you programmed by hand: look up LDA's opcode (0001), add the
address, set 8 DIP switches. The assembler does that lookup for you:

![The assembler](../img/assembler.svg)

It runs in two passes. Pass 1 finds labels (`loop:`) and notes which
instruction number each one is. Pass 2 encodes each line, replacing labels
with those numbers, so a branch can jump to a label written further down.

## 2. Every name in the file

| Name | Plain meaning |
|---|---|
| `OPCODES` | mnemonic → 4-bit opcode, same table as `gpu_pkg.sv` |
| `ALIASES` | `%blockIdx`, `%blockDim`, `%threadIdx` → R13, R14, R15 |
| `FORMATS` | which operands each instruction takes, in order |
| `assemble(text)` | text in, list of 16-bit numbers out |
| `AsmError` | raised with a line number for anything it can't encode |

**Syntax:** one instruction per line; `;` or `#` start a comment; `name:`
defines a label; `BRn`, `BRz`, `BRp` and any combination (`BRnp`) branch on
those flags; plain `BR` always jumps.

## 3. Questions

> **Q1.** Encode `SUB R3, R1, R2` by hand.
> <details><summary>Answer</summary>Opcode 4, rd 3, rs 1, rt 2 → `0x4312`. Check: `python3 -c "import sys; sys.path.insert(0,'asm'); from assembler import assemble; print(hex(assemble('SUB R3, R1, R2')[0]))"`</details>

> **Q2.** In `kernels/times3_loop.asm`, which instruction number is `loop:`, and what does `BRn loop` encode to?
> <details><summary>Answer</summary>Seven instructions come before it, so `loop` = 7. BRn: opcode 1, nzp = 100 in bits 11..9, target 7 → `0x1807`.</details>

## 4. Try it

Write your own kernel: `C[i] = A[i] - B[i]`. Copy `kernels/matadd.asm`, change
one line, and add a test to `test/test_gpu.py` modelled on `test_matadd`.

## 5. Check yourself

<details>
<summary>Why does the assembler need two passes over the program?</summary>

A branch can jump **forward**, to a label written further down. On the first
pass the assembler hasn't seen that label yet, so it can't know its number. Pass
1 only records where every label is; pass 2 encodes, and by then every label
has a number.
</details>

## What comes next

Write the Step 9 kernels in `kernels/`: fade, stripes, the box (which needs a branch) and the ball. When the ball comes out with a few wrong pixels, the Map's next step, divergence, explains why.
