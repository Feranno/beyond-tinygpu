# beyond-tinygpu

A small GPU in SystemVerilog, built from scratch one module at a time.
Simulated with Icarus Verilog and tested with cocotb. Inspired by
[tiny-gpu](https://github.com/adam-maj/tiny-gpu), which is used only as a reference.

## New here? Start with the lessons

[`lessons/`](lessons/README.md) goes from a breadboard 8-bit computer to this GPU,
one short lesson and a few hands-on tasks at a time.

## Quick start

```sh
sudo apt install iverilog       # Icarus Verilog 12+
pip install cocotb              # cocotb 2.x
make test                       # run every unit test
make test-alu                   # run one (also: decoder, pc, registers)
make test DATA_BITS=16          # same tests at another width
```

## Architecture

![beyond-tinygpu architecture](docs/img/architecture.svg)

Every diagram in `docs/` is drawn by [`docs/img/gen.py`](docs/img/gen.py), and the
wire-by-wire code maps by [`docs/img/maps.py`](docs/img/maps.py). Start with [the big picture](docs/concepts.md).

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

Kernels live in `kernels/` and are assembled by `asm/assembler.py`.

Not in scope yet: caches, multiple warps per core, branch divergence, tensor/SFU units.

## Build plan

Each module gets its own cocotb test before moving on. Modules marked
**exercise** are left for you to write: each has a stub with its ports,
failing tests, and a step-by-step guide in [`docs/exercises/`](docs/exercises/).
Every finished module has a reading guide in [`docs/modules/`](docs/modules/README.md).

A module is ticked off only when it passes the [rigor checklist](docs/rigor.md).
Modules already ticked predate it and have not been checked against it.

- [x] ALU (`rtl/alu.sv`)
- [ ] **Exercise 1:** register file (`rtl/registers.sv`)
- [x] Decoder (`rtl/decoder.sv`)
- [x] PC and NZP flags (`rtl/pc.sv`)
- [ ] **Exercise 2:** LSU (`rtl/lsu.sv`)
- [ ] Fetcher (`rtl/fetcher.sv`): built and tested, rigor checklist not done yet
- [ ] Memory controller (`rtl/mem_controller.sv`): built and tested, rigor checklist not done yet
- [ ] Device control register (`rtl/dcr.sv`): built and tested, rigor checklist not done yet
- [ ] **Exercise 3:** scheduler (`rtl/scheduler.sv`)
- [ ] **Exercise 4:** dispatcher (`rtl/dispatcher.sv`)
- [ ] Core and GPU top (`rtl/core.sv`, `rtl/gpu.sv`): built; tests pass once exercises 1 to 4 are done
- [ ] Assembler (`asm/assembler.py`) and kernels (`kernels/`): built and tested

## Layout

```
docs/       architecture diagram (.excalidraw, .svg, .png)
rtl/        SystemVerilog (gpu_pkg.sv holds shared encodings)
test/       cocotb tests, one test_<module>.py per module
Makefile    make test / make test-<module>
```
