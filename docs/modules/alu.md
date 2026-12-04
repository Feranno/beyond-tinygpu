# Guide: the ALU

**File:** `rtl/alu.sv` · **Test:** `make test-alu` · You built its little brother in lesson 1 (`adder.sv`).

## 1. The picture

Your breadboard ALU was two 74LS283 adders plus XOR gates: it could add or
subtract, chosen by the SU line, and the result went onto the bus when EO was high.

Ours does four operations, plus a compare, and **remembers** its result:

```
               alu_op (which operation)   alu_cmp (compare instead?)
                         │                        │
                ┌────────▼────────────────────────▼───┐
   rs_data ────▶│  ADD  SUB  MUL  DIV      compare    │
   rt_data ────▶│   └──────┬──────┘       (N, Z, P)   │
                │        pick one ◀───────────┘       │
                │           │                         │
                │    result register (flip-flops)     │──▶ alu_out
                └─────────────────▲───────────────────┘
                     only loads when execute=1 and enable=1
```

**One per thread.** A core has 4 threads, so 4 ALUs. All four get the same
`alu_op` from the decoder, but different `rs`/`rt` values from their own
registers. Same operation, different data: that's what "SIMD" means.

## 2. Every name in the file

| Name | Kind | Plain meaning |
|---|---|---|
| `DATA_BITS` | parameter | width of the numbers, in bits (default 8) |
| `clk`, `reset` | input | clock; "go back to starting values" |
| `enable` | input | 1 = this thread is in use |
| `execute` | input | 1 for one clock in the core's EXECUTE stage: "calculate now" |
| `alu_op` | input | which operation: `ALU_ADD`, `ALU_SUB`, `ALU_MUL`, `ALU_DIV` (from the decoder) |
| `alu_cmp` | input | 1 = this is a CMP instruction: output the compare flags instead of a number |
| `rs`, `rt` | input | the two numbers to work on, from this thread's registers |
| `alu_out` | output | the result, held until the next EXECUTE |
| `arith` | internal | the arithmetic result before it's stored |
| `nzp` | internal | the three compare flags before they're stored |
| `NZP_N`, `NZP_Z`, `NZP_P` | constants | which bit of `nzp` means **n**egative (rs < rt), **z**ero (rs == rt), **p**ositive (rs > rt). Defined in `gpu_pkg.sv` |

`unique case`, `always_comb`, `always_ff` and `'0` / `'1` are from lesson 1.
`DATA_BITS'(nzp)` is a width cast: "make this 3-bit value DATA_BITS wide".

## 3. When it acts

| Stage | ALU |
|---|---|
| FETCH, DECODE | idle (output holds the last result) |
| REQUEST, WAIT | idle; the registers deliver `rs`, `rt` |
| **EXECUTE** | `execute = 1`: calculate and store the result |
| UPDATE | idle; the register file copies `alu_out` into the destination register, and the PC copies the compare flags |

## 4. Read the code, with questions

Open `rtl/alu.sv` next to this guide.

**The `always_comb` block** computes *all* the answers all the time, like your
adder chips: they don't wait for a clock.

> **Q1.** With `DATA_BITS = 8`, `rs = 200`, `rt = 100`, `alu_op = ALU_ADD`, what is `arith`?
> <details><summary>Answer</summary>44. 300 doesn't fit in 8 bits, so it wraps: 300 − 256 = 44. There's no carry flag here, unlike your breadboard ALU.</details>

> **Q2.** What does `arith` become for `ALU_DIV` with `rt = 0`? Why not just let it be whatever?
> <details><summary>Answer</summary>All ones (255 at 8 bits). Dividing by zero in simulation would give X (unknown), which spreads through everything it touches. A fixed, recognisable value makes a bad kernel easy to spot. RISC-V CPUs do the same.</details>

> **Q3.** For `rs = 3`, `rt = 7`, what are the three bits of `nzp`?
> <details><summary>Answer</summary>`100`: N is set because 3 < 7. Exactly one of the three bits is always 1.</details>

**The `always_ff` block** is the result register.

> **Q4.** `execute` is 1 but `enable` is 0. What happens to `alu_out`?
> <details><summary>Answer</summary>Nothing: it keeps its old value. A switched-off thread must not change anything.</details>

> **Q5.** Why store the result in flip-flops at all, instead of wiring `arith` straight out?
> <details><summary>Answer</summary>Because the registers feeding `rs`/`rt` could change before UPDATE writes the result back. Storing it in EXECUTE freezes the answer, like your breadboard's A register holding a value until the next load.</details>

## 5. Try it

1. In the playground, open `alu.sv` and change `rs - rt` to `rt - rs`. Run the
   tests. Which tests fail, and what does the Results tab say? Undo with ⌘Z.
2. Open the **Waves** tab after a passing run. Find `execute` and `alu_out`:
   `alu_out` should only ever change on a clock edge where `execute` was high.

## 6. Check yourself

1. Why does every thread need its own ALU, but they can share one decoder?
2. Where do the N, Z, P flags go after the ALU, and which instruction reads them?
   (Hint: [pc.md](pc.md).)
