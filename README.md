# beyond-tinygpu

A small GPU in SystemVerilog, built from scratch one module at a time.
Simulated with Icarus Verilog and tested with cocotb. Inspired by
[tiny-gpu](https://github.com/adam-maj/tiny-gpu), which is used only as a reference.

## Quick start

```sh
sudo apt install iverilog       # Icarus Verilog 12+
pip install cocotb              # cocotb 2.x
make test                       # run every unit test
make test-alu                   # run one
make test DATA_BITS=16          # same tests at another width
```

## Architecture

```
            ┌──────────────────────┐
 host ────▶ │ device control reg   │  thread count
            └─────────┬────────────┘
                      ▼
            ┌──────────────────────┐
            │ dispatcher           │  splits threads into blocks, sends to free cores
            └──┬────────────────┬──┘
               ▼                ▼
          ┌─────────┐      ┌─────────┐
          │ core 0  │ ...  │ core N  │  fetcher, decoder, scheduler (one block, lockstep)
          │ T0..T3  │      │ T0..T3  │  per thread: ALU, LSU, register file, PC
          └──┬───┬──┘      └──┬───┬──┘
             ▼   ▼            ▼   ▼
   program mem controller   data mem controller
             ▼                    ▼
     program memory          data memory      (simulated in the testbench)
```

Each instruction goes through six stages, run by the core's scheduler:
**fetch → decode → request → wait → execute → update**.

## Parameters (defaults)

| Parameter | Default | Meaning |
|---|---|---|
| `NUM_CORES` | 2 | cores |
| `THREADS_PER_BLOCK` | 4 | threads per core, run in lockstep |
| `DATA_BITS` | 8 | data word width |
| `DATA_ADDR_BITS` | 8 | 256 B data memory |
| `PROGRAM_BITS` | 16 | instruction width |
| `PROGRAM_ADDR_BITS` | 8 | 256 program slots |
| `NUM_REGS` | 16 | registers per thread |
| `DATA_CHANNELS` | 4 | data memory ports |
| `PROGRAM_CHANNELS` | 1 | program memory ports |

## Registers

R0 to R12 are general purpose. R13 to R15 are read-only:
R13 = `%blockIdx`, R14 = `%blockDim`, R15 = `%threadIdx`.

## ISA

16-bit instructions, opcode in `[15:12]`.

| Opcode | Mnemonic | Encoding `[11:8] [7:4] [3:0]` | Effect |
|---|---|---|---|
| `0000` | NOP | | nothing |
| `0001` | BRnzp | `nzp,0` `imm8` | if `(NZP & nzp) != 0` then `PC = imm8` |
| `0010` | CMP | `-` `rs` `rt` | `NZP = compare(rs, rt)` (unsigned) |
| `0011` | ADD | `rd` `rs` `rt` | `rd = rs + rt` |
| `0100` | SUB | `rd` `rs` `rt` | `rd = rs - rt` |
| `0101` | MUL | `rd` `rs` `rt` | `rd = rs * rt` (low bits) |
| `0110` | DIV | `rd` `rs` `rt` | `rd = rs / rt`, all ones if `rt = 0` |
| `0111` | LDR | `rd` `rs` `-` | `rd = mem[rs]` |
| `1000` | STR | `-` `rs` `rt` | `mem[rs] = rt` |
| `1001` | CONST | `rd` `imm8` | `rd = imm8` |
| `1111` | RET | | thread is done |

Arithmetic is unsigned and wraps at `DATA_BITS`. NZP bits are
`[2] = N (rs < rt)`, `[1] = Z (rs == rt)`, `[0] = P (rs > rt)`, the same
order as the `nzp` field of BRnzp.

Not in scope yet: caches, multiple warps per core, branch divergence, tensor/SFU units.

## Build plan

Each module gets its own cocotb test before moving on.

- [x] ALU (`rtl/alu.sv`)
- [ ] Register file
- [ ] LSU
- [ ] PC and decoder
- [ ] Scheduler
- [ ] Core
- [ ] Dispatcher and memory controllers
- [ ] Assembler (`asm/`)

## Layout

```
rtl/        SystemVerilog (gpu_pkg.sv holds shared encodings)
test/       cocotb tests, one test_<module>.py per module
Makefile    make test / make test-<module>
```
