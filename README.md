# beyond-tinygpu

A small GPU in SystemVerilog that rebuilds tiny-gpu's design, then measures what four real-GPU features buy back.

Built with 12 SystemVerilog modules and 52 cocotb tests, plus nine real programs with saved outputs and clock counts.

Two more modules add an instruction cache, branch divergence, pipelining and warps, each behind a switch. A one-core version is laid out as a chip for Tiny Tapeout: 509 × 226 µm of SkyWater's 130 nm process.

## Table of Contents

- [Overview](#overview)
- [The design, briefly](#the-design-briefly)
- [Where the clocks go](#where-the-clocks-go)
- [How we know the numbers are right](#how-we-know-the-numbers-are-right)
- [What each feature buys](#what-each-feature-buys)
- [What's still left out](#whats-still-left-out)
- [Run it](#run-it)
- [Next steps](#next-steps)

# Overview

If you want to learn how a GPU is put together, [tiny-gpu](https://github.com/adam-maj/tiny-gpu) is the clearest place to start.

It stops where the interesting trade-offs begin.

Its last section names the features real GPUs add: caches, warp scheduling, branch divergence and pipelining.

It explains each in a paragraph, but none of them are finished, so none of them are measured.

That's a structural limit of any minimal design: you can't see what a feature buys without running the same programs with it and without it.

This is why I built `beyond-tinygpu`.

> [!IMPORTANT]
>
> **beyond-tinygpu** rebuilds tiny-gpu's design one tested module at a time, then adds four of the features it leaves out, each behind a switch.
>
> With every switch off, the GPU is built from `core.sv`, a core that follows tiny-gpu's design. Below, that's what "tiny-gpu's design" means. Every number is a before-and-after on the same programs, one change at a time.

It keeps tiny-gpu's architecture and its 11-instruction ISA, with the same opcodes.

It leaves out graphics hardware, data caches and shared memory, as tiny-gpu does, because the core ideas don't need them.

The headline is one number.

On tiny-gpu's design, the ALUs do arithmetic in 5 to 8% of clocks when memory is fast, and 2 to 3% when it's slow.

This README answers three questions about that number:

1. **[Where do the clocks go?](#where-the-clocks-go)** What the core does in the other 92 to 98%.
2. **[How do we know the numbers are right?](#how-we-know-the-numbers-are-right)** What every measurement has to pass before it counts.
3. **[What does each feature buy?](#what-each-feature-buys)** Clocks and ALU use, before and after each one.

First, just enough of the design to follow them.

# The design, briefly

![beyond-tinygpu architecture](docs/img/architecture.svg)

beyond-tinygpu runs one kernel at a time.

To launch one, the host loads program memory and data memory, writes the thread count into the **device control register**, then holds `start` high until the GPU raises `done`.

The GPU has two cores, a dispatcher that feeds them, and two memory controllers that connect them to memory.

This section covers only the parts that the four features change. The [reference](docs/reference.md) has the rest, including the full instruction encoding.

## Dispatcher

The dispatcher cuts the threads into **blocks** of four and hands each block to a free core.

A launch of 10 threads becomes three blocks: 4, 4 and the last 2.

![Threads, blocks and cores](docs/img/blocks.svg)

## Memory controllers

Program memory holds instructions and data memory holds numbers. Both sit outside the GPU, in the testbench.

Every request uses a two-wire **valid/ready handshake**: the asker holds `valid` and the address steady, and memory raises `ready` for one clock when it's done.

![The valid/ready handshake](docs/img/handshake.svg)

Memory serves only a fixed number of requests at once, but every thread can ask at the same time.

The memory controllers queue them: eight threads share four data channels, and both cores share one program channel.

When two units ask at once, the lower-numbered one wins. Production arbiters usually rotate priority instead, so no requester waits forever.

Real controllers also do **memory coalescing**, merging requests for neighbouring addresses into one trip. Here every request travels alone.

## Core

Each core runs one block of four threads at a time.

One scheduler, one fetcher and one decoder serve the whole block.

Each thread has its own register file, ALU, load-store unit and program counter.

The shared parts are why threads move together. The per-thread parts are why they can hold different numbers.

### Fetcher

The fetcher reads the instruction at the program counter from program memory.

It fetches every instruction again for every block, and both cores' fetchers wait on the one program channel. The [instruction cache](#instruction-cache) removes those trips.

### Scheduler

The scheduler steps the block through six stages for every instruction, waiting in each as long as it needs.

It runs one block to completion before the core takes another. **Warp scheduling** lets another block use the core while this one waits; see [Warps](#warps).

### Register file

Each thread has 16 registers. R0 to R12 are for the kernel's own use.

R13 to R15 are read-only and tell the thread who it is: `%blockIdx`, `%blockDim` and `%threadIdx`.

A kernel uses them to find its own element: `i = blockIdx * blockDim + threadIdx`. For thread 1 of block 2, that's 2 × 4 + 1 = 9.

### Program counter

By default, the program counter moves to the next instruction.

On `BRnzp` it jumps if the flags saved by the last `CMP` match the condition. _This is how loops and conditionals are implemented._

tiny-gpu's design assumes every thread lands on the same next instruction, and follows thread 0. That's a naive assumption for the sake of simplicity.

In real GPUs, threads that take different sides of a branch split apart. That's **branch divergence**; see [Divergence](#divergence).

### The rest

- **Decoder**: turns a 16-bit instruction into a control word in one clock.
- **ALU**: one per thread, for `ADD`, `SUB`, `MUL`, `DIV` and `CMP`. Arithmetic is unsigned and wraps around.
- **Load-store unit**: one per thread, for `LDR` and `STR`. The block can't move on until every thread's load or store is done.

# Where the clocks go

Each core runs every instruction through six stages:

1. `FETCH` - Read the instruction at the program counter from program memory.
2. `DECODE` - Turn it into a control word.
3. `REQUEST` - Read the registers, and start any load or store.
4. `WAIT` - Wait until every thread's load or store has finished.
5. `EXECUTE` - The ALUs calculate, and each program counter works out the next line.
6. `UPDATE` - Write the registers and flags, and move the program counter.

![The six stages](docs/img/stages.svg)

The stages run one instruction at a time, each finished before the next starts. That keeps the control simple.

It resembles the microcode steps of an 8-bit breadboard CPU. The difference is that one set of control signals drives four threads at once.

Here is what that costs. These are the first four instructions of the Mandelbrot program, one line per instruction:

```
 clock line  instruction                        thread 0     thread 1     thread 2     thread 3
    11    0  MUL R0, %blockIdx, %blockDim              0            0            0            0
    21    1  ADD R0, R0, %threadIdx                    0            1            2            3
    31    2  CONST R1, 72                             72           72           72           72
    41    3  DIV R2, R0, R1                            0            0            0            0
```

Each instruction takes 10 clocks, and the ALUs work in one of them, during EXECUTE.

The share of ALU-clocks spent on arithmetic is the **ALU utilization**: arithmetic operations done, divided by clocks × 8 ALUs.

Across the nine programs below, it's 5 to 8% at **latency 0**, and 2 to 3% at **latency 10**.

Latency is the number of clocks memory takes beyond the fastest possible. Latency 0 is fast memory; latency 10 is closer to a real chip, where memory is slow.

_Most of a core's clocks go to getting ready to compute, not computing._

Each feature below goes after one reason for that. First, though, the numbers have to be trustworthy.

# How we know the numbers are right

A speedup means nothing if the faster run gives a different answer.

So every number in this README comes from a run that has to match a saved answer exactly.

## The unit tests

Each module has its own cocotb test file, 52 tests in all. `make solutions` runs them against the working design.

They use an 8-bit build. The tests for parts that wait on others (the load-store unit, the memory controller, the dispatcher and the whole GPU) randomize the timing, so a part that only works with one exact delay fails.

The GPU test runs this kernel on 8 threads, with memory taking a random 0 to 3 extra clocks per request. Every thread runs the same code, and finds its own element from the three read-only registers:

```asm
; Vector add: C[i] = A[i] + B[i]. A at 0..7, B at 8..15, C at 16..23.

    MUL   R0, %blockIdx, %blockDim   ; i = blockIdx * blockDim
    ADD   R0, R0, %threadIdx         ;   + threadIdx

    CONST R1, 0                      ; base address of A
    CONST R2, 8                      ; base address of B
    CONST R3, 16                     ; base address of C

    ADD   R4, R1, R0                 ; address of A[i]
    LDR   R4, R4                     ; R4 = A[i]
    ADD   R5, R2, R0                 ; address of B[i]
    LDR   R5, R5                     ; R5 = B[i]
    ADD   R6, R4, R5                 ; R6 = A[i] + B[i]
    ADD   R7, R3, R0                 ; address of C[i]
    STR   R7, R6                     ; C[i] = R6
    RET
```

A second kernel, `kernels/times3_loop.asm`, adds a loop with `CMP` and `BRn`. Every thread loops the same number of times, so it runs correctly on tiny-gpu's design.

## The nine programs

Two small kernels prove the parts connect. These nine programs show the GPU doing real work:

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

They use a 32-bit build with 16-bit addresses, at latency 0 or 10. Every clock count from here on uses this setup.

Each run's program, input, output and clock count are saved in `programs/runs/`.

A run passes only if every output word and the clock count match the saved run.

XTEA is the outside check. It's a published cipher with a published test value, so one wrong bit of arithmetic anywhere changes the whole output.

The same SystemVerilog also runs in a second simulator, Verilator. It gives the same output words and clock counts as Icarus Verilog on all 20 launches.

## On a chip layout

A one-core, four-thread version is wrapped in Tiny Tapeout's 24 pins, on the [`tinytapeout`](https://github.com/Feranno/beyond-tinygpu/tree/tinytapeout) branch.

Its cocotb tests play the host, serve memory one byte at a time through the pins, and run the vector-add kernel.

GitHub Actions turns it into a layout that passes Tiny Tapeout's checks: 509 × 226 µm, filling 3 × 2 tiles. It hasn't been sent for manufacturing yet.

With the numbers checked, each feature can be switched on and measured.

# What each feature buys

Three of the four features cut a kind of waiting. The fourth, divergence, fixes wrong answers.

| Feature | Switch on `gpu.sv` | Where it goes | What it fixes |
|---|---|---|---|
| Instruction cache | `ICACHE_LINES` | One per core, between its fetchers and the program memory controller | Fetching the same instructions again for every block |
| Divergence | `DIVERGE` | The scheduler reads every thread's next PC, runs the lowest, and masks the rest | Wrong answers after an `if` |
| Warps | `WARPS` | Registers, PCs, load-store units, a fetcher and a decoder per warp; the ALUs stay shared | ALUs idle while a block fetches, decodes or waits |
| Pipelining | `PIPELINE` | The fetcher fetches the next instruction while this one waits and executes | The fetcher idle while the ALUs work |

They live in `solutions/rtl/sm.sv` and `solutions/rtl/icache.sv`.

The first three are measured on all nine programs by `python3 programs/beyond.py`. Each row adds one change to the row above:

| Mandelbrot | Clocks, latency 0 | ALUs busy | Clocks, latency 10 | ALUs busy |
|---|---|---|---|---|
| tiny-gpu's design | 2,659,828 | 7.9% | 6,880,043 | 3.1% |
| + instruction cache | 2,399,485 | 8.8% | 2,534,089 | 8.3% |
| + divergence | 2,399,485 | 8.8% | 2,534,089 | 8.3% |
| + 2 warps | 1,199,827 | 17.6% | 1,272,201 | 16.6% |
| + 4 warps | 603,789 | 34.9% | 654,522 | 32.2% |

Together, these three run Mandelbrot 4.4 times faster at latency 0, and 10.5 times faster at latency 10.

Pipelining is measured separately, on Game of Life; see [Pipelining](#pipelining).

## Instruction cache

**The wait:** tiny-gpu's design fetches every instruction from program memory, every time, for every block.

Both cores share one program channel, so their fetches queue, and at latency 10 each fetch is slow.

**The fix:** the instruction cache keeps each core's recent instructions, one per line, across blocks. A repeat fetch is answered in 1 clock.

**Measured:** on Mandelbrot, program memory reads drop from 520,992 to 102.

At latency 0 that saves 6 to 10% of clocks across the nine programs.

At latency 10 it cuts them by 2.1 to 2.9 times, because fetch was where the waiting was. Mandelbrot's ALUs go from 3.1% busy to 8.3%.

A cache smaller than the loop doesn't help. With 32 lines instead of 64, the 68-instruction edge detector evicts its own instructions every pass.

It runs slower than with no cache at all: 997,918 clocks against 841,382 at latency 0, and 2,172,868 against 2,145,132 at latency 10.

The cache removes the fetch trips, but not the clocks the ALUs spend waiting on everything else.

## Divergence

**The problem:** tiny-gpu's design follows thread 0 at every branch. If another thread should have gone the other way, it silently gets the wrong answer.

**The fix:** each thread keeps its own program counter. The block runs the lowest one among its live threads.

Threads at another line are masked off, writing nothing, and catch up later.

**Measured:** on the nine programs it changes nothing, because their branches already converge.

Its point is a program that couldn't run correctly before. `programs/divergent/mandelbrot` lets each pixel stop as soon as it escapes, with a real `if`.

Without divergence, that program draws the wrong picture. With it, the picture is right.

Correctness costs some speed. At latency 0, masked lanes drop ALU use from 7.5% to 6.9%, and the right answer takes 1,108,336 clocks against 1,023,045 for the wrong one.

It's still far faster than the version without the `if`, where every pixel runs the full count: 2,399,485 clocks.

Divergence makes the answers right. The biggest wait is still there: a core with one block can only wait with it.

## Warps

**The wait:** tiny-gpu's design runs one block per core. While that block fetches, decodes or waits on memory, its four ALUs sit idle.

**The fix:** a second core would help, but it copies the ALUs too.

A warp copies what holds a block's place in the program: registers, program counters, load-store units, a fetcher and a decoder. It reuses ALUs that were idle anyway.

With warps on, several blocks live in a core at once. Each clock, one warp that's ready to execute gets the ALUs, picked round-robin.

**Measured:** at latency 0, two warps about halve the clocks on eight of the nine programs, and four warps cut them by 3.5 to 4 times.

Mandelbrot's ALUs go from 8.8% busy to 34.9%.

XTEA doesn't speed up at all. Its 8 threads make one block per core, so the extra warp slots have nothing to run.

_A GPU only pays off when the work splits into many more threads than it has ALUs._

Warps cost storage, not arithmetic. In the 32-bit build, each warp adds 16 registers for each of 4 threads, 2,048 bits, for the same 4 ALUs.

Here a warp is a whole 4-thread block. In NVIDIA GPUs a warp is 32 threads, and a block holds many warps.

## Pipelining

**The wait:** even with the cache, every instruction starts with a fetch, and the fetcher does nothing while the instruction waits and executes.

**The fix:** the fetcher uses that time to fetch the next line. If the warp does go there, it skips FETCH. After a taken branch, the early fetch was the wrong line, so it's dropped.

**Measured:** on one generation of Game of Life, 1,024 threads at latency 0, by `python3 programs/life/life.py`:

| Game of Life | Clocks | ALUs busy |
|---|---|---|
| tiny-gpu's design | 67,972 | 4.9% |
| + instruction cache | 61,972 | 5.4% |
| + pipelining | 37,872 | 8.8% |
| + 4 warps | 10,919 | 30.5% |

Pipelining cuts the clocks by 39% on top of the cache. It isn't in `beyond.py` yet, so the nine programs haven't been measured with it.

## Where it stops

A run takes at least as long as its slowest limit allows.

There are three: the clocks each instruction takes, trips to program memory, and trips to data memory.

Each feature removes one limit, and the next takes over.

The tumour classifier shows it. At latency 10, going from 2 warps to 4 only takes it from 40,600 clocks to 38,017.

Its 169 threads make 11,154 loads and stores, which share 4 data channels. At 10 extra clocks each, those trips alone need at least 27,885 clocks, however many warps are waiting.

Data memory is now the limit, and none of the four features touch it.

# What's still left out

Each of these removes a limit that's still there once all four features are on.

## Data cache and shared memory

**The limit:** every `LDR` still goes to data memory. That's what holds the tumour classifier back.

Real GPUs cache data at several levels, and give each block **shared memory**, a small fast space its threads read and write together.

## Memory coalescing

**The limit:** four threads loading four neighbouring addresses make four separate trips.

Real GPUs merge them into one, so a block's load costs about one trip instead of four.

## Barriers

**The limit:** without a way to wait for each other, threads can't safely share data, so shared memory can't be used.

Real GPUs provide **barriers**: a thread stops until every thread in its block reaches the same point.

## Warps inside a block

**The limit:** here a warp is a whole block, so a block that's waiting can't be hidden by its own threads.

Real GPUs split a large block into many 32-thread warps and schedule them separately, so one block alone can hide its own memory waits.

# Run it

You'll need [Icarus Verilog](https://steveicarus.github.io/iverilog/usage/installation.html) 12 or newer and [cocotb](https://docs.cocotb.org/en/stable/install.html) 2.x:

```sh
brew install icarus-verilog      # or: sudo apt install iverilog
pip install cocotb
```

Then, from the repository root:

```sh
make solutions                            # the 52 unit tests against the working design
python3 programs/watch.py mandelbrot 40   # one program, one instruction at a time
python3 programs/replay.py                # every output word and clock count, all nine (about 4 min)
python3 programs/show.py                  # all nine running live in a browser page
```

`make solutions` should end each test file with `FAIL=0`.

The GPU test also prints how long each launch took, for example `8 threads finished in 186 cycles`. Test output says cycles; this README says clocks. They're the same thing.

`watch.py` prints one line per instruction: the clock, the line, the instruction, and the result in each of the first four threads, as in [Where the clocks go](#where-the-clocks-go).

To see all nine without installing anything, open [the live page](https://feranno.github.io/projects/beyond-tinygpu/nine/). It runs the same SystemVerilog compiled to WebAssembly.

The feature measurements need [Verilator](https://verilator.org): `python3 programs/beyond.py` for the nine programs, and `python3 programs/life/life.py` for pipelining.

**Build it yourself:** [`sandbox/`](sandbox/README.md) walks you through writing every module, one tested part at a time. Run `make playground`.

Commands, parameters and the full instruction encoding are in the [reference](docs/reference.md).

# Next steps

- [ ] Add pipelining to `programs/beyond.py`, so all nine programs are measured with it
- [ ] Submit the Tiny Tapeout layout for manufacturing
- [ ] Add memory coalescing, and measure it on the same nine programs
- [ ] Write the lessons for sandbox steps 3 to 16 (steps 1, 2 and 17 have them)

**If you're building it yourself and get stuck, open an issue. I want you to get this running.**
