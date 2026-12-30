# beyond-tinygpu

A small GPU in SystemVerilog that rebuilds [tiny-gpu](https://github.com/adam-maj/tiny-gpu)'s design, adds four of the features it leaves out (an instruction cache, branch divergence, warps and pipelining), and measures what each one buys.

[![The two-warps layout, coloured by layer](docs/img/walkthrough.jpg)](https://feranno.github.io/projects/beyond-tinygpu/step/)

The picture is the two-warps build as a chip layout. Click it for the [step-through](https://feranno.github.io/projects/beyond-tinygpu/step/), which starts at that layout, goes down to one transistor, comes back up to the GPU's parts, and runs a 25-instruction shader through them clock by clock.

### Table of contents

- [Overview](#overview)
- [Architecture](#architecture)
  - [GPU](#gpu)
  - [Memory](#memory)
  - [Core](#core)
- [ISA](#isa)
- [Execution](#execution)
  - [Core](#core-1)
  - [Thread](#thread)
- [The four features](#the-four-features)
- [Where it stops](#where-it-stops)
- [How we know the numbers are right](#how-we-know-the-numbers-are-right)
- [Fabrication](#fabrication)
- [Simulation](#simulation)
- [Next steps](#next-steps)
- [What's in the repo](#whats-in-the-repo)
- [References](#references)

# Overview

tiny-gpu is the clearest write-up I found for learning how a GPU is put together (Majmudar, 2024). It leaves out the advanced part, and that part is what I wanted to understand. What happens when we add in all the features? What does each one give, and what does it cost in chip area?

On tiny-gpu's design, the ALUs do arithmetic in 2 to 3% of clocks when memory takes 10 extra clocks to answer. On the Mandelbrot program they sit idle 96.9% of the time. Instead of spending chip space on massive caches or branch predictors, a GPU spends it on keeping its ALUs busy. Three of the features each go after one reason the ALUs wait, and the fourth, divergence, fixes wrong answers. With the cache, divergence and 4 warps added, the ALUs on Mandelbrot are busy 32% of the time:

| Mandelbrot, memory latency 10 | Clocks | ALUs busy |
|---|---|---|
| tiny-gpu's design | 6,880,043 | 3.1% |
| + instruction cache | 2,534,089 | 8.3% |
| + divergence | 2,534,089 | 8.3% |
| + 2 warps | 1,272,201 | 16.6% |
| + 4 warps | 654,522 | 32.2% |

Divergence adds no speed on Mandelbrot, because its branches already converge. It exists so that programs whose threads take different sides of a branch get the right answer. [The four features](#the-four-features) shows one that does.

**What to know first.** Read [tiny-gpu's README](https://github.com/adam-maj/tiny-gpu) first. This one reuses its architecture and its instruction set, and spends its words on what is new. You should know what a clock cycle is and what an ALU does. Assembly is explained as it appears. For how a production NVIDIA GPU is organised, Branch Education's video is a good overview (Branch Education, 2024).

**How to read this.** The README goes top-down. [Architecture](#architecture) covers the whole GPU, then memory, then one core. [ISA](#isa) lists the instructions. [Execution](#execution) follows one instruction through the core, then one thread through a whole kernel. [The four features](#the-four-features) adds each feature as a switch on the GPU and measures it. [Fabrication](#fabrication) says what two of the builds cost in chip area.

**Two words used throughout.** *Latency* is how many extra clocks memory takes to answer: *latency 0* answers at once, *latency 10* adds 10 clocks, which is closer to a real chip. *ALU utilization* is the share of ALU-clocks spent on arithmetic.

# Architecture

![beyond-tinygpu architecture](docs/img/architecture.svg)

The left column of the diagram is the whole GPU above the off-chip memory it talks to. The right column is the inside of one core.

## GPU

The GPU runs one kernel at a time. To launch one, the host does four things:

1. Load program memory with the kernel's instructions.
2. Load data memory with the kernel's data.
3. Write the thread count into the device control register.
4. Hold `start` high until the GPU raises `done`.

```mermaid
flowchart LR
  H[Host] -->|thread count| D[Device control register]
  D --> P[Dispatcher]
  P -->|a block| C0[Core 0]
  P -->|a block| C1[Core 1]
  C0 & C1 -->|fetch| PM[Program memory controller]
  C0 & C1 -->|load, store| DM[Data memory controller]
  P -->|done| H
```

The parts of the GPU:

- **Device control register.** Holds the thread count the host wrote.
- **Dispatcher.** Cuts the threads into **blocks** of four and hands each block to a free core. 10 threads become blocks of 4, 4 and 2. When every block has finished, it raises `done`.
- **Cores.** 2 by default. Each runs one block at a time.
- **Memory controllers.** One for program memory and one for data memory.

![Threads, blocks and cores](docs/img/blocks.svg)

This repo keeps tiny-gpu's architecture and its 11-instruction ISA, with the same opcodes. Like tiny-gpu, it has no graphics hardware, no data caches and no shared memory.

## Memory

The GPU talks to an external program memory and an external data memory. Every request uses a **valid/ready handshake**: the asker holds `valid` and the address, and memory raises `ready` for one clock when it is done.

![The valid/ready handshake](docs/img/handshake.svg)

More threads ask for memory than memory can answer at once. Eight threads share four data channels, and both cores share one program channel. The **memory controllers** queue the requests, give each channel to one requester at a time, and send the reply back to whoever asked. The lower-numbered requester wins a tie.

By default, data memory holds 256 words of 8 bits and program memory holds 256 instructions of 16 bits. The nine programs use a 32-bit build with 16-bit addresses. The [reference](docs/reference.md) lists every parameter.

## Core

Each core runs one block of four threads. One scheduler, one fetcher and one decoder serve the whole block. Each thread has its own register file, ALU, load-store unit and program counter. The shared parts are why the threads move together. The per-thread parts are why they hold different numbers.

- **Scheduler** (`rtl/scheduler.sv`). Steps the block through six stages, one instruction at a time. [Execution](#core-1) walks through them.
- **Fetcher** (`rtl/fetcher.sv`). Reads the instruction at the current program counter from program memory.
- **Decoder** (`rtl/decoder.sv`). Turns the instruction into control signals.
- **Register file** (`rtl/registers.sv`). 16 registers per thread. R0 to R12 are free to read and write. R13 to R15 are read-only and tell the thread who it is: `%blockIdx`, `%blockDim` and `%threadIdx`. A kernel finds its own element as `blockIdx × blockDim + threadIdx`.
- **ALU** (`rtl/alu.sv`). Does `ADD`, `SUB`, `MUL` and `DIV`, and `CMP`, which sets the `NZP` flags (negative, zero, positive) that a later branch reads.
- **Load-store unit** (`rtl/lsu.sv`). Sends `LDR` and `STR` to data memory and waits for the handshake.
- **Program counter** (`rtl/pc.sv`). Holds the next instruction's address and the `NZP` flags. It adds 1 after each instruction, and jumps when a `BRnzp` matches.

On a branch, tiny-gpu's design follows thread 0's program counter, assuming every thread lands on the same line. When they don't, the others silently compute the wrong thing. That assumption is the first thing to go in [The four features](#the-four-features).

**What this repo adds to the core.** The core above is `rtl/core.sv`, and it is a copy of tiny-gpu's design. The four features live in `rtl/sm.sv` and `rtl/icache.sv`, behind four parameters on `gpu.sv`. With all four off, `gpu.sv` builds `core.sv`, and `sm.sv` behaves clock for clock like it on the nine programs.

| Feature | Parameter | Built in |
|---|---|---|
| Instruction cache | `ICACHE_LINES` | `rtl/icache.sv` |
| Divergence | `DIVERGE` | `rtl/sm.sv` |
| Warps | `WARPS` | `rtl/sm.sv` |
| Pipelining | `PIPELINE` | `rtl/sm.sv` |

# ISA

Instructions are 16 bits wide, with the opcode in bits 15 to 12. The 11 instructions:

| Opcode | Mnemonic | What it does |
|---|---|---|
| `0001` | `BRnzp` | Jump to a line if the `NZP` flags match the instruction's `nzp` bits. This is how loops and `if` statements work. |
| `0010` | `CMP` | Compare two registers and set `NZP`. |
| `0011` | `ADD` | `rd = rs + rt` |
| `0100` | `SUB` | `rd = rs - rt` |
| `0101` | `MUL` | `rd = rs * rt`, low bits |
| `0110` | `DIV` | `rd = rs / rt`, all ones if `rt` is 0 |
| `0111` | `LDR` | `rd = mem[rs]` |
| `1000` | `STR` | `mem[rs] = rt` |
| `1001` | `CONST` | `rd = imm8` |
| `1111` | `RET` | This thread is done. |

Arithmetic is unsigned and wraps at the data width. `CMP` compares unsigned too. `NOP` (`0000`) exists and does nothing. The [reference](docs/reference.md) has the bit layout of every instruction and the full parameter list.

The assembler is `asm/assembler.py`. Kernels in `kernels/` are written in its syntax, with `;` starting a comment and `NAME:` marking a line to branch to.

# Execution

## Core

The scheduler steps each instruction through six stages, each finished before the next starts:

![The six stages](docs/img/stages.svg)

1. `FETCH`: the fetcher reads the instruction from program memory.
2. `DECODE`: the decoder turns it into control signals.
3. `REQUEST`: each thread reads its registers and starts any load or store.
4. `WAIT`: the core waits until every thread's memory access is finished.
5. `EXECUTE`: the ALUs compute.
6. `UPDATE`: each thread writes its result and its `NZP` flags, and the core picks the next instruction.

Here are the first instructions of the Mandelbrot program, from `python3 programs/watch.py mandelbrot 40`. Each row shows what the four threads of the first block hold after that instruction:

```
 clock line  instruction                        thread 0     thread 1     thread 2     thread 3
    11    0  MUL R0, %blockIdx, %blockDim              0            0            0            0
    21    1  ADD R0, R0, %threadIdx                    0            1            2            3
    31    2  CONST R1, 72                             72           72           72           72
    41    3  DIV R2, R0, R1                            0            0            0            0
    51    4  MUL R3, R2, R1                            0            0            0            0
    61    5  SUB R3, R0, R3                            0            1            2            3
    71    6  CONST R4, 200                           200          200          200          200
    81    7  ADD R4, R4, R2                          200          200          200          200
    95    8  LDR R4, R4                          -529203      -529203      -529203      -529203
```

Two things to read off it. Line 1 is where the threads split: the same `ADD` gives 0, 1, 2 and 3 because `%threadIdx` is different in each thread's register file. And each instruction takes 10 clocks (a load takes 14), while the ALUs work in one of them. This run has latency 0, so none of those clocks are memory being slow. `FETCH` takes 5 of the 10, the round trip through the program memory controller's handshake. The other five stages take one clock each.

The share of ALU-clocks spent on arithmetic is the ALU utilization. On the nine programs below it is 5 to 8% at latency 0 and 2 to 3% at latency 10. _Most of a core's clocks go to getting ready to compute._ Three of the four features each go after one reason.

## Thread

`kernels/ball.asm` is the program the step-through runs: it draws a shaded ball on a 16 × 16 picture, and thread `i` writes pixel `i`. It is 25 instructions. Its first six find the thread's pixel, row and column:

```
MUL R0, %blockIdx, %blockDim   ; R0 = the first thread of my block
ADD R0, R0, %threadIdx         ; R0 = which pixel I am, i
CONST R1, 16                   ; 16 pixels in a row
DIV R2, R0, R1                 ; R2 = my row
MUL R3, R2, R1
SUB R3, R0, R3                 ; R3 = my column
```

The next ones compute `(column - 7) × (column - 8) + (row - 7) × (row - 8)` into `R6`, which grows with the distance from the picture's centre. Then the branch decides whether this pixel is inside the ball:

```
CONST R10, 43                  ; the ball's edge
CONST R11, 0                   ; black, unless inside the ball
CMP R6, R10
BRzp DONE                      ; 43 or more: outside, stay black
CONST R11, 250                 ; inside: start almost white
CONST R12, 5
MUL R6, R6, R12
SUB R11, R11, R6               ; dimmer towards the edge
DONE: STR R0, R11
RET
```

Take the block of threads that draws pixels 112 to 115, the left end of row 7, one of the two rows through the centre. Their distances are 56, 42, 30 and 20:

| Thread | Pixel | `R6` | `CMP R6, R10` | `BRzp DONE` | Final `R11` |
|---|---|---|---|---|---|
| 0 | 112 | 56 | positive | jumps to line 23 | 0, black |
| 1 | 113 | 42 | negative | falls through to line 19 | 40 |
| 2 | 114 | 30 | negative | falls through to line 19 | 100 |
| 3 | 115 | 20 | negative | falls through to line 19 | 150 |

Thread 0 jumps and threads 1 to 3 do not. In tiny-gpu's design the block follows thread 0, so the whole block jumps to line 23 and stores `R11` as it stands. Threads 1 to 3 write 0 where they should write 40, 100 and 150. Blocks like this one, where the threads disagree at the branch, are where the ball's 46 wrong pixels come from. The [divergence](#divergence) feature fixes it.

# The four features

Each feature is a switch on `gpu.sv`. `python3 programs/beyond.py` measures the first three on all nine programs. The ball is measured by `python3 programs/ball_breakdown.py`, on 2 cores with 4 ALUs each. Each row adds one change to the row above:

| The ball | Clocks, latency 0 | ALUs busy | Clocks, latency 10 | ALUs busy |
|---|---|---|---|---|
| tiny-gpu's design | 7,811 | 5.8% | 19,854 | 2.3% |
| + instruction cache | 7,068 | 6.4% | 7,727 | 5.8% |
| + divergence | 7,215 | 6.2% | 7,871 | 5.7% |
| + 2 warps | 3,683 | 12.2% | 4,204 | 10.7% |
| + 4 warps | 1,906 | 23.6% | 2,379 | 18.9% |

The first two rows get 46 pixels wrong, because the ball's one branch needs divergence. Every row after that draws every pixel right. Divergence costs 147 clocks at latency 0 and 144 at latency 10, and the ball needs it to be correct. Together the features run the ball 4.1 times faster at latency 0 and 8.3 times faster at latency 10.

The nine programs are described in [How we know the numbers are right](#how-we-know-the-numbers-are-right).

## Instruction cache

**The problem.** In tiny-gpu's design the fetcher reads every instruction from program memory, every time, for every block, and both cores queue on one program channel.

**The fix.** `rtl/icache.sv` keeps each core's recent instructions across blocks. It is direct-mapped with one instruction per line, and it answers a repeat fetch in 1 clock. On Mandelbrot, program memory reads drop from 520,992 to 102.

**What it bought.** It saves 6 to 10% of clocks at latency 0, and cuts them by 2.1 to 2.9 times at latency 10, because fetch was where the waiting was.

**Where it fails.** A cache smaller than the loop does not help. With 32 lines instead of 64, the 68-instruction edge detector evicts its own instructions every pass and runs slower than with no cache: 997,918 clocks against 841,382 at latency 0.

## Divergence

**The problem.** The ball above: threads that take different sides of a branch, and a core that follows only thread 0.

**The fix.** Each thread keeps its own program counter. The block runs the lowest one among its live threads, and threads at another line are masked off, writing nothing, until they catch up. In the table above, threads 1 to 3 are at line 19 and thread 0 is at line 23. The block runs lines 19 to 22 with thread 0 masked off, and then all four threads are at line 23 and run together again.

**What it bought.** On the nine programs it changes nothing, because their branches already converge. Its point is a program that could not run correctly before: `programs/divergent/mandelbrot` lets each pixel stop as soon as it escapes. Without divergence it gets 591 output words wrong.

**What it costs.** Correctness costs some speed. With the cache on at latency 0, the right answer takes 1,108,336 clocks against 1,023,045 for the wrong one. Running every pixel the full count, as the nine-program Mandelbrot does, takes 2,399,485.

## Warps

**The problem.** The ALUs idle while a block fetches, decodes or waits. A second core would keep them busier, but it copies the ALUs too.

**The fix.** A warp copies only what holds a block's place in the program: registers, program counters, load-store units, a fetcher and a decoder. Several blocks live in a core at once, and each clock one warp that is ready to execute gets the shared ALUs, picked round-robin (`rtl/sm.sv`).

**What it bought.** At latency 0, two warps about halve the clocks on eight of the nine programs, and four warps cut them by 3.8 to 4.4 times. XTEA does not speed up: its 8 threads make one block per core, so the extra warp slots have nothing to run.

**What it costs.** Warps cost storage and no arithmetic. In the 32-bit build each warp adds 2,048 bits of registers (4 threads × 16 registers × 32 bits) for the same 4 ALUs.

**A naming difference.** Here a warp is a whole 4-thread block. In NVIDIA GPUs a warp is 32 threads, and a block holds many warps (NVIDIA, n.d.). Parallel Routines' video shows how a real GPU schedules them (Parallel Routines, 2026).

## Pipelining

**The problem.** The fetcher sits idle while the ALUs work.

**The fix.** At `REQUEST`, the fetcher starts reading line `pc + 1`, and keeps going while this instruction waits and executes. If the warp goes to that line next, it skips `FETCH` and decodes the early copy. After a taken branch the early copy is the wrong line, so it is dropped and the warp fetches as before.

```mermaid
flowchart LR
  F[FETCH] --> D[DECODE] --> R[REQUEST] --> W[WAIT] --> E[EXECUTE] --> U[UPDATE]
  U -->|"next line is pc + 1, already fetched"| D
  U -->|"taken branch: drop the early fetch"| F
```

**What it bought.** On one generation of Game of Life, 1,024 threads at latency 0 (`python3 programs/life/life.py`):

| Game of Life | Clocks | ALUs busy |
|---|---|---|
| tiny-gpu's design | 67,972 | 4.9% |
| + instruction cache | 61,972 | 5.4% |
| + pipelining | 37,872 | 8.8% |
| + 4 warps | 10,919 | 30.5% |

Pipelining is not in `beyond.py` yet, so the nine programs have not been measured with it.

# Where it stops

A run takes at least as long as its slowest limit: clocks per instruction, trips to program memory, or trips to data memory. Each feature removes one limit, and the next takes over.

At latency 10, going from 2 warps to 4 only takes the tumour classifier from 40,600 clocks to 38,017. Its 11,154 loads and stores share 4 data channels, so at 10 extra clocks each they need at least 27,885 clocks, however many warps are waiting. None of the four features touch data memory.

# How we know the numbers are right

A speedup means nothing if the faster run gives a different answer, so every number here comes from a run that has to match a saved answer exactly.

**Unit tests.** Each module has a cocotb test file, 52 tests in all. The tests for parts that wait on others randomize the memory timing, so a part that only works with one exact delay fails.

**Nine programs.** Each has a saved input, output and clock count in `programs/runs/`. A run passes only if every output word and the clock count match.

| Program | Threads | Instructions |
|---|---|---|
| Flag malignant tumours | 169 | 31 |
| Detect neurons firing | 32 | 41 |
| Read handwritten digits | 200 | 79 |
| Find CRISPR off-target sites | 4,000 | 27 |
| Price a stock option | 4,000 | 47 |
| Find edges in a photo | 9,204 | 68 |
| Simulate heat spreading (12 launches) | 2,116 | 32 |
| Draw the Mandelbrot fractal | 3,456 | 51 |
| Encrypt data (XTEA) | 8 | 73 |

They use a 32-bit build with 16-bit addresses. XTEA is the outside check: it is a published cipher with a published test value, so one wrong bit of arithmetic changes the whole output.

**Two simulators.** Icarus Verilog and Verilator give the same output words and clock counts on all 20 launches.

**The step-through's run.** The two-warps layout was built from a separately written warp core. `rtl/` with the same switches matches its recorded state on every one of the 4,907 clocks.

# Fabrication

Two builds were laid out for [Tiny Tapeout](https://tinytapeout.com) in SkyWater's 130 nm process, and the layouts live in [tt-beyond-tinygpu](https://github.com/Feranno/tt-beyond-tinygpu). `main` is tiny-gpu's design. `two-warps` is the build in the step-through: 2 warps per core, with the instruction cache, divergence and pipelining on. Both pass Tiny Tapeout's checks. Neither has been manufactured.

The step-through's ball is 255 threads on one core with memory answering in 10 clocks:

| | tiny-gpu's design | two warps |
|---|---|---|
| Clocks | 30,849 | 4,907 (6.3× fewer) |
| Wrong pixels | 46 | 0 |
| ALUs busy | 2.9% | 18.3% |
| Clocks with no warp past `FETCH` | 72.4% | 6.4% |
| Layout | 509 × 226 µm, 7,174 logic cells | 1,378 × 226 µm, 17,063 logic cells |

The two-warps build takes 2.7 times the area and 2.4 times the logic cells, and runs the ball 6.3 times faster. The step-through draws both layouts, names each part, and goes down to the transistors; Gray Chang's video shows how a CMOS inverter's two transistors are built (Chang, 2020).

# Simulation

You need Icarus Verilog 12 or newer and cocotb 2.x:

```sh
brew install icarus-verilog      # or: sudo apt install iverilog
pip install cocotb
```

Then, from the repository root:

```sh
make test                                 # the 52 unit tests (each file should end FAIL=0)
python3 programs/watch.py mandelbrot 40   # one program, one instruction at a time (about 2 min)
python3 programs/replay.py                # every output word and clock count, all nine (about 4 min)
make walkthrough                          # the step-through, at http://localhost:8804
```

`make walkthrough` downloads five layout images (about 20 MB) the first time. The feature measurements need Verilator: `python3 programs/beyond.py`, `python3 programs/ball_breakdown.py` and `python3 programs/life/life.py`.

To run your own kernel, write it in the assembler's syntax like `kernels/matadd.asm`, which adds two 8-element vectors on 8 threads. `test/test_gpu.py` shows how a test loads memory, sets the thread count and checks the result.

# Next steps

- **Data cache and shared memory.** Every `LDR` still goes to data memory, which is what holds the tumour classifier back.
- **Memory coalescing.** Four threads loading neighbouring addresses make four trips. Real GPUs merge them into one.
- **Barriers.** Without a way for a block's threads to wait for each other, shared memory cannot be used safely.
- **Warps inside a block.** Here a warp is a whole block, so a waiting block cannot be hidden by its own threads.

# What's in the repo

```
rtl/          the GPU: 12 modules from tiny-gpu's design, plus sm.sv and icache.sv for the four features
test/         cocotb unit tests, one per module
asm/          the assembler
kernels/      small kernels, and ball.asm, the step-through's shader
programs/     the nine programs, their saved runs, beyond.py and the in-browser build
walkthrough/  the step-through page and the scripts that make its assets
docs/         reference.md and the diagrams above
```

# References

[1] Adam Majmudar. "tiny-gpu." GitHub, 2024. https://github.com/adam-maj/tiny-gpu. More of his chip write-ups: "Chips deep dives." adammaj.com, 2024. https://adammaj.com/deep-dives

[2] Branch Education. "How do Graphics Cards Work? Exploring GPU Architecture." YouTube, 2024. https://www.youtube.com/watch?v=h9Z4oGN89MU

[3] NVIDIA. "CUDA C++ Programming Guide." https://docs.nvidia.com/cuda/cuda-c-programming-guide/

[4] Parallel Routines. "GPU Warps Explained: How SIMT Really Works Under the Hood (Visual Deep Dive) | M2L3." YouTube, 2026. https://www.youtube.com/watch?v=GveaLmXPJEY

[5] Gray Chang. "CMOS Tech: NMOS and PMOS Transistors in CMOS Inverter (3-D View)." YouTube, 2020. https://www.youtube.com/watch?v=oSrUsM0hoPs
