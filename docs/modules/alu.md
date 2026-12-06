# Steps 2–3 module · The ALU: each lane's calculator, which also compares numbers for branches

**File:** `rtl/alu.sv` · **Test:** `make test-alu`

## Where you are

The module guides are for the parts that come already written. You read them,
answer the questions, and break them on purpose to see which test notices.

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter.
3. **Steps 2–3: four lanes** ← this module: one ALU per lane.
4. Steps 4–5: waiting for memory. The LSU and the scheduler.
5. Step 6: one complete core, `rtl/core.sv`.
6. Step 7: handing out work across two cores.
7. Steps 8–9: shared memory, then your own program draws the ball.

## The problem this module solves

Start here's first chip had one ALU, and it drew the ball in 123,072 clocks.
Step 2's fix is **four lanes**: four ALUs that obey the same instruction at the
same time, each on its own lane's numbers. That made the GPU 3.6× faster.

So each lane needs a calculator that can do every arithmetic instruction the
ball kernel uses (ADD, SUB, MUL, DIV), and one more job: **compare** two numbers,
so that the program can branch. The box picture needs that: "if the column is
less than 4, make the pixel black" is a compare followed by a jump.

![Where it fits](../img/where-alu.svg)

## You already built most of this

| Lesson task | What it taught | Where it is in `rtl/alu.sv` |
|---|---|---|
| `adder.sv` (Step 1) | add or subtract, chosen by one wire | the `ALU_ADD` and `ALU_SUB` lines |
| `calc.sv` (Steps 2–3) | an `always_comb` with a `case` on `op`, every answer worked out all the time | the `case (alu_op)` that makes `arith` |
| `register.sv` (Step 1) | load on a clock edge, hold otherwise | `alu_out`, loaded only in EXECUTE |

New here: DIV, the compare flags (`nzp`), and the `execute`/`enable` rules
every per-lane part follows.

---

## The code, wire by wire

![alu.sv, wire by wire](../img/map-alu.svg)

Open `rtl/alu.sv` beside this. Each box is an `always` block, `assign` or instance in the file, each wire is a port or signal with its real name, and the black tags are the values in one example.

---

## 1. The picture

Your breadboard ALU was two 74LS283 adders plus XOR gates: it could add or
subtract, chosen by the SU line, and the result went onto the bus when EO was high.

Ours does four operations, plus a compare, and **remembers** its result:
the two `always_comb` boxes and the `alu_out` register in the map above.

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

`always_comb` is from the Warm-up, `always_ff` and `'0` / `'1` from Step 1, and
`case` from Steps 2–3. `unique case` is a `case` that also promises exactly one
branch matches, so the simulator warns you if none does.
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

<details>
<summary>1. Why does every thread need its own ALU, but they can share one decoder?</summary>

The decoder works out **what** to do, which is the same for every thread. The
ALU does the arithmetic on **this thread's** numbers, which are different in each
lane. Sharing the ALU would mean doing the lanes one after another, which is the
first chip again.
</details>

<details>
<summary>2. Where do the N, Z, P flags go after the ALU, and which instruction reads them?</summary>

After a `CMP`, the ALU puts the flags in the bottom 3 bits of `alu_out`. In
UPDATE the PC saves them in `nzp_flags`. The next `BRnzp` reads them to decide
whether to jump. See [pc.md](pc.md).
</details>

<details>
<summary>3. In Try it 1, which tests fail when you swap `rs - rt` to `rt - rs`?</summary>

`test_edge_cases` and `test_random`: the only two that check a subtraction's
answer. The other three check reset and holding, which don't care what the
calculation is.
</details>

## What comes next

The ALU calculates whatever it's told. The next guide is the part that does the telling: the [decoder](decoder.md).
