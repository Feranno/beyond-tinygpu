# Reference

Commands, parameters, registers and the full instruction encoding. For what the project is and what it measures, start with the [README](../README.md). To build the GPU yourself, see [beyond-tinygpu-course](https://github.com/Feranno/beyond-tinygpu-course).

## Commands

```sh
sudo apt install iverilog       # Icarus Verilog 12+
pip install cocotb              # cocotb 2.x
make test                       # every unit test, against rtl/
make test-alu                   # run one (also: decoder, pc, registers)
make test DATA_BITS=16          # same tests at another width
python3 programs/show.py        # nine real programs running live on the GPU, step by step
make walkthrough                # the chip step-through at http://localhost:8804
```

## Architecture

![beyond-tinygpu architecture](img/architecture.svg)

The diagrams in `docs/img` are drawn by `docs/img/gen.py` in
[beyond-tinygpu-course](https://github.com/Feranno/beyond-tinygpu-course), except `pipeline.svg` and `sm.svg`, which are drawn by hand in the same style.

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

The core in `rtl/core.sv` follows tiny-gpu's design. The instruction cache, divergence, pipelining and warps are in `rtl/sm.sv` and `rtl/icache.sv`, behind switches on `gpu.sv`; see [The four features](../README.md#the-four-features). Not built: data caches, shared memory, coalescing, tensor or special-function units.

## Layout

```
rtl/          the GPU in SystemVerilog (gpu_pkg.sv holds shared encodings)
test/         cocotb tests, one test_<module>.py per module
asm/          the assembler
kernels/      small kernels, and ball.asm, the walkthrough's program
programs/     nine real programs, saved runs, the feature measurements, the in-browser build
walkthrough/  the chip step-through (page/) and the scripts that make its assets
docs/         this reference and the README's diagrams
Makefile      make test / make test-<module> / make walkthrough
```
