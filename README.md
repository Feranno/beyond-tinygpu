# beyond-tinygpu

A small GPU in SystemVerilog that rebuilds [tiny-gpu](https://github.com/adam-maj/tiny-gpu)'s design, adds four of the features it leaves out (an instruction cache, branch divergence, warps and pipelining), and measures what each one buys.

### Table of contents

- [Overview](#overview)
- [Architecture](#architecture)
- [The four features](#the-four-features)
  - [Instruction cache](#instruction-cache)
  - [Divergence](#divergence)
  - [Warps](#warps)
  - [Pipelining](#pipelining)
- [Where it stops](#where-it-stops)
- [How we know the numbers are right](#how-we-know-the-numbers-are-right)
- [Fabrication](#fabrication)
- [Reproducing the numbers](#reproducing-the-numbers)
- [Next steps](#next-steps)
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

Divergence adds no speed on Mandelbrot, because its branches already converge. It exists so that programs whose threads take different sides of a branch get the right answer. [Divergence](#divergence) shows one that does.

**What to know first.** This README covers only what beyond-tinygpu adds. It keeps tiny-gpu's GPU, core and 11-instruction ISA, so read [tiny-gpu's README](https://github.com/adam-maj/tiny-gpu) first; [docs/reference.md](docs/reference.md) has the encoding and every parameter. For how a production NVIDIA GPU is organised, Branch Education's video is a good overview (Branch Education, 2024).

**Two words used throughout.** *Latency* is how many extra clocks memory takes to answer: *latency 0* answers at once, *latency 10* adds 10 clocks, which is closer to a real chip. *ALU utilization* is the share of ALU-clocks spent on arithmetic.

The [step-through](https://feranno.github.io/projects/beyond-tinygpu/step/) runs the ball kernel from [Divergence](#divergence) through the two-warps build clock by clock, on that build's chip layout.

# Architecture

The four features are parameters on `rtl/gpu.sv`. With all four off, `gpu.sv` builds `rtl/core.sv`, a copy of tiny-gpu's core. With any of them on, it builds `rtl/sm.sv`, the extended core drawn below.

| Feature | Parameter | Built in |
|---|---|---|
| Instruction cache | `ICACHE_LINES` | `rtl/icache.sv` |
| Divergence | `DIVERGE` | `rtl/sm.sv` |
| Warps | `WARPS` | `rtl/sm.sv` |
| Pipelining | `PIPELINE` | `rtl/sm.sv` |

![The extended core: an instruction cache shared by two warps, each warp with its own fetcher, decoder, scheduler and four threads, and four ALUs between the warps that they share](docs/img/sm.svg)

Every part of the GPU belongs to one thread, one warp, one core or the whole GPU. The level sets how many copies of a part the chip holds, and which work can overlap.

| Level | Parts | What the features change |
|---|---|---|
| Each thread | registers, load-store unit, program counter | With divergence, each thread's program counter decides which line it runs next. |
| Each warp | fetcher, decoder, scheduler stage, fetch-ahead register | Warps copy these. Pipelining adds the fetch-ahead register. |
| Each core | 4 ALUs, instruction cache | The warps share the ALUs. The cache is new. |
| The GPU | dispatcher, program and data memory controllers | The dispatcher gets one slot per warp. |

A launch runs like this. The dispatcher sees `cores × warps` slots and hands each free slot one block of four threads, so 2 cores with 4 warps hold 8 blocks at once. Each warp steps its block through tiny-gpu's six stages on its own: `FETCH`, `DECODE`, `REQUEST`, `WAIT`, `EXECUTE` and `UPDATE`. The warps of a core overlap in every stage except `EXECUTE`, where the 4 ALUs take one warp per clock. Each warp's fetches go through its core's instruction cache, and only misses reach the program memory controller, which both cores share. Every thread's loads and stores go to the data memory controller's 4 channels, which every warp on the GPU shares.

Inside a warp, the threads still run one instruction at a time, together. With divergence, the warp runs the lowest program counter among its threads and masks off the rest. With pipelining, the warp's fetcher reads the next line while the current instruction runs.

# The four features

On tiny-gpu's design each instruction takes 10 clocks at latency 0 (a load takes 14), and the ALUs work in one of them. `FETCH` takes 5 of the 10, the round trip through the program memory controller's handshake. The other five stages take one clock each. At latency 10 `FETCH` takes 15 clocks on one core. _Most of a core's clocks go to getting ready to compute._

`python3 programs/beyond.py` measures the first three on all nine programs. The ball is measured by `python3 programs/ball_breakdown.py`, on 2 cores with 4 ALUs each. Each row adds one change to the row above:

| The ball | Clocks, latency 0 | ALUs busy | Clocks, latency 10 | ALUs busy |
|---|---|---|---|---|
| tiny-gpu's design | 7,811 | 5.8% | 19,854 | 2.3% |
| + instruction cache | 7,068 | 6.4% | 7,727 | 5.8% |
| + divergence | 7,215 | 6.2% | 7,871 | 5.7% |
| + 2 warps | 3,683 | 12.2% | 4,204 | 10.7% |
| + 4 warps | 1,906 | 23.6% | 2,379 | 18.9% |

The first two rows get 46 pixels wrong, because the ball's one branch needs divergence. Every row after that draws every pixel right. Divergence costs 147 clocks at latency 0 and 144 at latency 10, and the ball needs it to be correct. Together the features run the ball 4.1 times faster at latency 0 and 8.3 times faster at latency 10.

## Instruction cache

**The problem.** In tiny-gpu's design the fetcher reads every instruction from program memory, every time, for every block, and both cores queue on one program channel. Mandelbrot is 51 instructions long, and its run reads program memory 520,992 times. At latency 10 its fetches average 20.7 clocks each, because a fetch often waits for the other core's.

**The change.** Each core gets an instruction cache between its fetchers and the program memory controller (`rtl/icache.sv`). It is direct-mapped: an instruction at address `a` can only live in line `a mod lines`, and the line keeps the full address to tell a hit from a miss. A hit answers from the line. A miss goes to program memory and fills the line. The cache is not cleared when a warp is reset for its next block, so later blocks on the same core find the instructions earlier blocks fetched.

**What it bought.** A hit keeps `FETCH` to 4 clocks at any latency. At latency 0 that saves one clock of the five, and the cache cuts 6 to 10% of clocks on the nine programs. At latency 10 it replaces fetches that averaged 19 to 21 clocks, and cuts clocks by 2.1 to 2.9 times. On Mandelbrot, program memory reads drop from 520,992 to 102.

**How it works with the others.** All of a core's warps fetch through its one cache, which takes their requests in turn, and the fetch-ahead of pipelining goes through it too. Warps without the cache mostly queue for program memory; [Warps](#warps) measures it.

**Where it fails.** A cache smaller than the code each block runs makes things worse. With 32 lines instead of 64, every instruction of the 68-instruction edge detector shares its line with another 32 addresses away, which evicts it before the next block reads it. All 156,468 fetches miss. A miss takes 7 clocks of `FETCH` against 5 with no cache, because the request and the answer each wait one clock in the cache. The run takes 997,918 clocks, against 841,382 with no cache at latency 0.

## Divergence

**The problem.** tiny-gpu's design gives each thread a program counter, but after a branch the whole block follows thread 0's. Threads that disagree with thread 0 run thread 0's path and write wrong values, and nothing reports it.

`kernels/ball.asm` shows it. It draws a shaded ball on a 16 × 16 picture, and thread `i` writes pixel `i`. Each thread computes `(column - 7) × (column - 8) + (row - 7) × (row - 8)` into `R6`, which grows with the distance from the picture's centre. Then the branch decides whether this pixel is inside the ball:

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

Thread 0 jumps and threads 1 to 3 do not. In tiny-gpu's design the block follows thread 0, so the whole block jumps to line 23 and stores `R11` as it stands. Threads 1 to 3 write 0 where they should write 40, 100 and 150. Blocks like this one, where the threads disagree at the branch, are where the ball's 46 wrong pixels come from.

**The change.** Each thread keeps its own program counter, and the warp keeps a live bit per thread, cleared at that thread's `RET` (`rtl/sm.sv`). After each instruction the warp moves to the lowest program counter among its live threads. Only the threads at that line run. The others are masked off and write no register, memory or flag until the warp reaches their line. The warp is done when no thread is live. In the table above, threads 1 to 3 are at line 19 and thread 0 is at line 23. The warp runs lines 19 to 22 with thread 0 masked off, and then all four threads are at line 23 and run together again.

**Why the lowest line.** After an `if`, the first line both paths reach comes after both of them, so running the lowest line finishes the lower path first and the threads meet there. In a loop, the threads still looping branch back to lower lines and run first, while the threads that left wait at the exit. The hardware for it is a live bit per thread and a circuit that finds the lowest of four program counters. It works whenever the meeting point sits after both paths in the program, as it does for an if, an if-else or a loop written in the usual order.

Real GPUs find the same meeting point in other ways. Pascal and earlier NVIDIA GPUs keep one program counter and an active mask per warp, and restore the mask where the paths meet (NVIDIA, 2017). Fung et al. (2007) describe a stack of active masks per warp that brings the threads back together at the branch's immediate post-dominator: the nearest block that every path from the branch to the end of the program goes through. Volta and later keep a program counter per thread, as this design does (NVIDIA, 2017).

**What it bought.** On the nine programs it changes nothing, because their branches already converge. Its point is a program that could not run correctly before: `programs/divergent/mandelbrot` lets each pixel stop as soon as it escapes. Without divergence it gets 591 output words wrong.

**What it costs.** A masked thread's ALU sits idle, so a warp whose threads split runs both paths one after the other. With the cache on at latency 0, the early-exit Mandelbrot's right answer takes 1,108,336 clocks against 1,023,045 for the wrong one. Running every pixel the full count, as the nine-program Mandelbrot does, takes 2,399,485.

## Warps

**The problem.** The ALUs idle while a block fetches, decodes or waits on memory: on tiny-gpu's design they work in one clock of ten at latency 0. A second core would keep them busier, but it copies the ALUs too.

**The change.** A warp copies only what holds a block's place in the program: registers, program counters, load-store units, a fetcher, a decoder and a scheduler stage. Several blocks live in a core at once, one per warp. The dispatcher treats each warp as a slot and hands it the next block when its block finishes. Each clock, the shared ALUs take one warp whose loads and stores have finished, picked round-robin (`rtl/sm.sv`).

**What it bought.** At latency 0, compared with one warp, two warps about halve the clocks on eight of the nine programs, and four warps cut them by 3.5 to 4 times. XTEA does not speed up: its 8 threads make one block per core, so the extra warp slots have nothing to run. At latency 10 the step from 2 warps to 4 gains less on programs that load a lot, for the reason in [Where it stops](#where-it-stops).

**How it works with the others.** Warps need the cache, because a core's warps share one path to program memory. On one core at latency 10, four warps without the cache run the ball in 21,524 clocks against 31,809 with one warp, 1.5 times faster, and program memory is handling a fetch on 16,896 of those clocks. With a 32-line cache, four warps run it in 4,111 clocks against 15,238, 3.7 times faster.

**What it costs.** Warps cost storage and no arithmetic. In the 32-bit build each warp adds 2,048 bits of registers (4 threads × 16 registers × 32 bits) for the same 4 ALUs. [Fabrication](#fabrication) gives the area of a two-warps build.

**A naming difference.** Here a warp is a whole 4-thread block. In NVIDIA GPUs a warp is 32 threads, and a block holds many warps (NVIDIA, n.d.). The scheduling carries over: each cycle, an SM's warp scheduler picks one warp that is ready to issue from the warps resident on it, and a large pool of warps stalled on memory is how the SM hides that wait (Modal, n.d.).

## Pipelining

**The problem.** In tiny-gpu's design the fetcher sits idle from `DECODE` until the next instruction's `FETCH`, while the ALUs work.

**The change.** At `REQUEST`, the warp's fetcher starts reading line `pc + 1`, and keeps going while this instruction waits and executes. If the warp goes to that line next, it skips `FETCH` and decodes the early copy. After a taken branch the early copy is the wrong line, so it is dropped and the warp fetches as before.

![Pipelining: the fetcher reads the next line while the instruction runs](docs/img/pipeline.svg)

**How it works with the others.** The early fetch hides about 4 clocks of `FETCH` per instruction, and the cache decides whether that is all of it. On one core at latency 10, the ball runs 1,536 instructions. With the cache, it spends 6,469 clocks in `FETCH`, and adding pipelining leaves 647: a 4-clock hit fits inside the overlap. Without the cache, pipelining cuts `FETCH` from 23,040 clocks to 16,688, because a 15-clock trip to program memory is longer than the overlap.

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

**Unit tests.** Each module has a cocotb test file, 52 tests in all. The tests for parts that wait on others randomize the memory timing, so a part that only works with one exact delay fails.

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

The two-warps build takes 2.7 times the area and 2.4 times the logic cells, and runs the ball 6.3 times faster. The step-through draws both layouts and names each part.

# Reproducing the numbers

You need Icarus Verilog 12 or newer and cocotb 2.x ([docs/reference.md](docs/reference.md) has the install commands), and Verilator for the feature measurements. From the repository root:

```sh
python3 programs/beyond.py                # the cache, divergence and warps on all nine programs
python3 programs/ball_breakdown.py        # the ball table in The four features
python3 programs/life/life.py             # the Game of Life table
python3 programs/replay.py                # every output word and clock count, all nine (about 5 min)
make test                                 # the 52 unit tests (each file should end FAIL=0)
make walkthrough                          # the step-through, at http://localhost:8804
```

The one-core ball numbers in [Warps](#warps) and [Pipelining](#pipelining) are the step-through's recorded runs, which `make -C walkthrough run` re-records.

# Next steps

- **Data cache and shared memory.** Every `LDR` still goes to data memory, which is what holds the tumour classifier back.
- **Memory coalescing.** Four threads loading neighbouring addresses make four trips. Real GPUs merge them into one.
- **Barriers.** Without a way for a block's threads to wait for each other, shared memory cannot be used safely.
- **Warps inside a block.** Here a warp is a whole block, so a waiting block cannot be hidden by its own threads.

# References

[1] Adam Majmudar. "tiny-gpu." GitHub, 2024. https://github.com/adam-maj/tiny-gpu. More of his chip write-ups: "Chips deep dives." adammaj.com, 2024. https://adammaj.com/deep-dives

[2] Branch Education. "How do Graphics Cards Work? Exploring GPU Architecture." YouTube, 2024. https://www.youtube.com/watch?v=h9Z4oGN89MU

[3] NVIDIA. "NVIDIA Tesla V100 GPU Architecture." Whitepaper WP-08608-001_v1.1, 2017. https://images.nvidia.com/content/volta-architecture/pdf/volta-architecture-whitepaper.pdf

[4] Wilson W. L. Fung, Ivan Sham, George Yuan and Tor M. Aamodt. "Dynamic Warp Formation and Scheduling for Efficient GPU Control Flow." MICRO 2007. https://people.ece.ubc.ca/aamodt/papers/wwlfung.micro2007.pdf

[5] NVIDIA. "CUDA C++ Programming Guide." n.d. https://docs.nvidia.com/cuda/cuda-c-programming-guide/

[6] Modal. "Warp Execution State." GPU Glossary, n.d. https://modal.com/gpu-glossary/perf/warp-execution-state
