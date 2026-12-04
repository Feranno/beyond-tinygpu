# Guide: the decoder

**File:** `rtl/decoder.sv` · **Test:** `make test-decoder`

## 1. The picture

On your breadboard, the microcode EEPROM was the decoder. The instruction's
opcode (plus the step number) went in as an address, and out came the control
word: AI, AO, RI, EO, SU... each a wire telling one chip what to do.

Ours does the same job, for a 16-bit instruction:

```
   instruction (16 bits)
   ┌──────┬───────┬───────┬───────┐
   │15..12│ 11..8 │ 7..4  │ 3..0  │
   │opcode│  rd   │  rs   │  rt   │
   └──┬───┴───┬───┴───┬───┴───┬───┘
      │       └───────┴───────┴────▶ rd_addr, rs_addr, rt_addr, immediate, nzp
      ▼                              (copied straight out: "fields")
   ┌──────────────┐
   │ case(opcode) │───────────────▶ reg_write_enable, reg_src, mem_read_enable,
   └──────────────┘                 mem_write_enable, nzp_write_enable,
                                    alu_op, alu_cmp, branch, ret
                                    (the control word)
```

**One per core**, shared by all 4 threads. That's why every thread runs the
same instruction: there's only one decoder telling them what to do.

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

1. Map our signals to your breadboard: which of ours is most like RI? like AI? like J?
2. Why does a GPU core need only one decoder for many threads, when a CPU with
   4 cores needs 4?
