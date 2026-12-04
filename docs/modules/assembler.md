# Guide: the assembler

**File:** `asm/assembler.py` · **Test:** `python3 -m pytest test/test_assembler.py`

## The vision

The assembler turns kernels you can read (`ADD R1, R2, R3`) into the 16-bit
numbers program memory holds. It's Python, not hardware, and runs before the
GPU does: the step you did by hand with DIP switches on your breadboard.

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
