# beyond-tinygpu

A small GPU in SystemVerilog, built from scratch one module at a time.
Simulated with Icarus Verilog and tested with cocotb. Inspired by
[tiny-gpu](https://github.com/adam-maj/tiny-gpu), which is used only as a reference.

![beyond-tinygpu as pixel art: the chip on its board, its two cores' four thread LEDs lit, a simulation waveform on the monitor](docs/img/scene.png)

## New here? Start with One step

Run `make playground`. It opens one page that walks you through building this GPU
yourself in [`sandbox/`](sandbox/README.md), one module and one small part at a time.

## Quick start

```sh
sudo apt install iverilog       # Icarus Verilog 12+
pip install cocotb              # cocotb 2.x
make test                       # run every unit test
make test-alu                   # run one (also: decoder, pc, registers)
make test DATA_BITS=16          # same tests at another width
make solutions                  # every test against the worked solutions (solutions/)
python3 programs/show.py        # nine real programs running live on the GPU, step by step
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

You write every module. Each starts as a stub with only its ports, and failing
tests. The lessons lead up to them; so far they reach `rtl/registers.sv`, which has
a step-by-step guide in [`docs/exercises/01-registers.md`](docs/exercises/01-registers.md).
More get added once you finish that.

## Layout

```
docs/       architecture diagram (.excalidraw, .svg, .png)
rtl/        SystemVerilog: yours to fill in (gpu_pkg.sv holds shared encodings)
solutions/  working code for every module and every One step part
programs/   nine real programs, saved runs, and a live step-through page
sandbox/    One step: build the GPU one small part at a time
test/       cocotb tests, one test_<module>.py per module
Makefile    make test / make test-<module>
```
