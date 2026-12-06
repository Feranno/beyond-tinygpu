# Steps 2–3 module · The decoder: one per core, turning 16 bits into the orders all four lanes obey

**File:** `rtl/decoder.sv` · **Test:** `make test-decoder`

## Where you are

The module guides are for the parts that come already written. You read them,
answer the questions, and break them on purpose to see which test notices.

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter.
3. **Steps 2–3: four lanes** ← this module: the one decoder the four lanes share.
4. Steps 4–5: waiting for memory. The LSU and the scheduler.
5. Step 6: one complete core, `rtl/core.sv`.
6. Step 7: handing out work across two cores.
7. Steps 8–9: shared memory, then your own program draws the ball.

## The problem this module solves

Four lanes only help if something tells all four the **same thing** at the same
time: "add R2 and R3 and put the answer in R1". Start here's Step 2 shares one
decoder between four ALUs. That's the whole trick of a GPU: the expensive part
that works out *what to do* is built once, and only the cheap parts that *do it*
are copied.

The program is stored as 16-bit numbers. The decoder reads one and sets every
control wire for that instruction: which registers to read and write, which ALU
operation, whether to load, store or branch.

![Where it fits](../img/where-decoder.svg)

## You already built most of this

| Lesson task | What it taught | Where it is in `rtl/decoder.sv` |
|---|---|---|
| `calc.sv` (Steps 2–3) | `op` picks the ALU's operation | the decoder is what sets `alu_op` from the instruction's top 4 bits |
| `shelf.sv` (Steps 2–3) | registers picked by a 4-bit **number** | `rd_addr`, `rs_addr`, `rt_addr` are three of those numbers, cut straight out of the instruction |
| `register.sv` (Step 1) | load on a clock edge, hold otherwise | every output is loaded in DECODE and held for the rest of the instruction |

New here: cutting fields out of a 16-bit word (`instruction[11:8]`), and
setting every control signal to 0 before turning on the ones this instruction needs.

---

## The code, wire by wire

![decoder.sv, wire by wire](../img/map-decoder.svg)

Open `rtl/decoder.sv` beside this. Each box is an `always` block, `assign` or instance in the file, each wire is a port or signal with its real name, and the black tags are the values in one example.

---

## 1. The picture

On your breadboard, the microcode EEPROM was the decoder. The instruction's
opcode (plus the step number) went in as an address, and out came the control
word: AI, AO, RI, EO, SU... each a wire telling one chip what to do.

Ours does the same job, for a 16-bit instruction:

![The decoder](../img/decoder.svg)

## 2. Every name in the file

**Instruction layouts** (the opcode is always bits 15 to 12):

| Instruction | Example | Means | Fields used |
|---|---|---|---|
| ADD, SUB, MUL, DIV | `ADD R1, R2, R3` | R1 = R2 + R3 | rd, rs, rt |
| LDR | `LDR R1, R2` | R1 = memory[R2] | rd, rs |
| STR | `STR R2, R3` | memory[R2] = R3 | rs, rt |
| CMP | `CMP R2, R3` | compare R2 with R3, set N/Z/P flags | rs, rt |
| CONST | `CONST R1, 42` | R1 = 42 | rd, imm8 (bits 7 to 0) |
| BRnzp | `BRnp 9` | if the flags match n/p, jump to instruction 9 | nzp (bits 11 to 9), imm8 |
| NOP, RET | | do nothing; this thread is finished | none |

**Ports:**

| Name | Plain meaning |
|---|---|
| `clk`, `reset` | clock; back to starting values |
| `decode` | 1 for one clock in the DECODE stage: "decode now" |
| `instruction` | the 16-bit instruction the fetcher read |
| `rd_addr`, `rs_addr`, `rt_addr` | register numbers: destination, source 1, source 2 |
| `immediate` | the 8-bit number inside CONST, or the jump target of BRnzp |
| `nzp` | which flags a branch tests (n = less, z = equal, p = greater) |
| `reg_write_enable` | 1 = this instruction writes a register |
| `reg_src` | where that value comes from: ALU, LSU (memory) or the immediate |
| `mem_read_enable`, `mem_write_enable` | 1 = LDR / 1 = STR: tells the LSU to act |
| `nzp_write_enable` | 1 = CMP: tells the PC to save new flags |
| `alu_op`, `alu_cmp` | which ALU operation; 1 = compare |
| `branch` | 1 = BRnzp |
| `ret` | 1 = RET: this thread is done |
| `op` (internal) | the opcode bits, given a name from the `opcode_t` list in `gpu_pkg.sv` |

## 3. When it acts

Only in **DECODE** (`decode = 1`). Its outputs then hold steady through
REQUEST, WAIT, EXECUTE and UPDATE, so every other module sees the same control
word for the whole instruction, just like your EEPROM's outputs held for a step.

## 4. Read the code, with questions

> **Q1.** The decoder copies `rd_addr`, `rs_addr`, `rt_addr` *and* `immediate` for every instruction, even though `immediate` overlaps with `rs`/`rt` (bits 7 to 0). Why is that OK?
> <details><summary>Answer</summary>Each module only looks at the fields its control signals tell it to. For ADD, nothing reads `immediate`; for CONST, nothing reads `rs_addr`. Copying everything keeps the decoder tiny, and unused wires cost nothing.</details>

> **Q2.** Right after `else if (decode) begin`, every control signal is set to 0 before the `case`. What would go wrong without those default lines?
> <details><summary>Answer</summary>Signals from the previous instruction would stick. After an LDR, `mem_read_enable` would stay 1 during the next ADD, and the LSU would do a load nobody asked for.</details>

> **Q3.** Decode `0x3123` by hand. Which opcode, which registers, which control signals are 1?
> <details><summary>Answer</summary>Opcode 3 = ADD, rd = 1, rs = 2, rt = 3: `ADD R1, R2, R3`. `reg_write_enable = 1`, `alu_op = ALU_ADD`, everything else 0.</details>

> **Q4.** Decode `0x1A09`. (Hint: bits 11 to 9 are n, z, p.)
> <details><summary>Answer</summary>Opcode 1 = BRnzp. Bits 11..8 = `1010`, so n=1, z=0, p=1 (`nzp = 101`). Target = 9. It's `BRnp 9`: "jump to 9 unless the last compare was equal". Only `branch = 1`.</details>

## 5. Try it

1. In `decoder.sv`, delete the `reg_src <= REG_SRC_LSU;` from the LDR line and
   run the tests. Read the failure: which signal does it name? Undo.
2. `test/asm_util.py` has `enc()`, which builds instructions. Read it and
   predict what `enc("SUB", 4, 5, 6)` returns in hex. (Answer: `0x4456`.)

## 6. Check yourself

<details>
<summary>1. Map our signals to your breadboard: which of ours is most like RI? like AI? like J?</summary>

RI (RAM in) is `mem_write_enable`: STR writes memory. AI (A register in) is
`reg_write_enable`, with `rd_addr` saying *which* register, because we have 16
instead of one. J is `branch`, with `nzp` saying when.
</details>

<details>
<summary>2. Why does a GPU core need only one decoder for many threads, when a CPU with 4 cores needs 4?</summary>

A CPU's cores run different programs, or different places in one program, so
each needs its own instruction worked out. A GPU core's threads all run the same
instruction at the same moment, so it only has to be worked out once.
</details>

## What comes next

The decoder says *what* this instruction does. Something has to say *which* instruction comes next, including jumps: the [program counter](pc.md).
