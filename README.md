# beyond-tinygpu

A small GPU in SystemVerilog that rebuilds [tiny-gpu](https://github.com/adam-maj/tiny-gpu)'s design, adds four of the features it leaves out (an instruction cache, branch divergence, warps and pipelining), and measures what each one buys.

**[Step through the chip →](https://feranno.github.io/projects/beyond-tinygpu/step/)** · **[Read the course that builds it →](https://feranno.github.io/beyond-tinygpu-course/)**

[![The two-warps layout, coloured by layer](docs/img/walkthrough.jpg)](https://feranno.github.io/projects/beyond-tinygpu/step/)

The walkthrough starts at the layout and goes down to one transistor. It comes back up to the GPU's parts, then runs a 25-instruction shader through them clock by clock, next to tiny-gpu's design. Every shape comes from the layout file, and every clock from a simulation of `rtl/`.

On that shader, a shaded ball of 255 pixels on one core with memory answering in 10 clocks:

| | tiny-gpu's design | two warps |
|---|---|---|
| Clocks | 30,849 | 4,907 (6.3× fewer) |
| Wrong pixels | 46 | 0 |
| ALUs busy | 2.9% | 18.3% |
| Clocks with no warp past `FETCH` | 72.4% | 6.4% |
| Layout, SkyWater 130 nm | 509 × 226 µm, 7,174 logic cells | 1,378 × 226 µm, 17,063 logic cells |

Both layouts pass Tiny Tapeout's checks. Neither has been manufactured.

## Contents

- [The design, briefly](#the-design-briefly)
- [Where the clocks go](#where-the-clocks-go)
- [How we know the numbers are right](#how-we-know-the-numbers-are-right)
- [What each feature buys](#what-each-feature-buys)
- [What's still left out](#whats-still-left-out)
- [Run it](#run-it)
- [What's in the repo](#whats-in-the-repo)

# The design, briefly

![beyond-tinygpu architecture](docs/img/architecture.svg)

It keeps tiny-gpu's architecture and its 11-instruction ISA, with the same opcodes. Like tiny-gpu, it has no graphics hardware, data caches or shared memory.

To launch a kernel, the host loads program and data memory, writes the thread count into the **device control register**, and holds `start` until the GPU raises `done`.

The **dispatcher** cuts the threads into **blocks** of four and hands each block to a free core. 10 threads become blocks of 4, 4 and 2.

![Threads, blocks and cores](docs/img/blocks.svg)

Every memory request uses a **valid/ready handshake**: the asker holds `valid` and the address, and memory raises `ready` for one clock when it's done. The memory controllers queue the requests: eight threads share four data channels, and both cores share one program channel. The lower-numbered requester wins a tie.

![The valid/ready handshake](docs/img/handshake.svg)

Each **core** runs one block of four threads. One scheduler, fetcher and decoder serve the block. Each thread has its own registers, ALU, load-store unit and program counter. The shared parts are why threads move together; the per-thread parts are why they hold different numbers.

R13 to R15 are read-only and tell each thread who it is (`%blockIdx`, `%blockDim`, `%threadIdx`), so a kernel finds its element as `blockIdx × blockDim + threadIdx`.

On a branch, tiny-gpu's design follows thread 0, assuming every thread lands on the same line. When they don't, the others silently compute the wrong thing. That's where the ball's 46 wrong pixels come from.

The [reference](docs/reference.md) has the full instruction encoding and parameters.

# Where the clocks go

The scheduler steps each instruction through six stages, one instruction at a time, each finished before the next starts:

![The six stages](docs/img/stages.svg)

`FETCH` reads the instruction, `DECODE` turns it into control signals, `REQUEST` reads registers and starts any load or store, `WAIT` waits for every thread's memory access, `EXECUTE` is when the ALUs compute, and `UPDATE` writes the results.

Here are the first four instructions of the Mandelbrot program:

```
 clock line  instruction                        thread 0     thread 1     thread 2     thread 3
    11    0  MUL R0, %blockIdx, %blockDim              0            0            0            0
    21    1  ADD R0, R0, %threadIdx                    0            1            2            3
    31    2  CONST R1, 72                             72           72           72           72
    41    3  DIV R2, R0, R1                            0            0            0            0
```

Each takes 10 clocks, and the ALUs work in one of them.

The share of ALU-clocks spent on arithmetic is the **ALU utilization**. On the nine programs below it's 5 to 8% when memory answers at once (**latency 0**), and 2 to 3% when memory takes 10 extra clocks (**latency 10**), which is closer to a real chip.

_Most of a core's clocks go to getting ready to compute._ Three of the four features go after one reason each.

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

They use a 32-bit build with 16-bit addresses. XTEA is the outside check: it's a published cipher with a published test value, so one wrong bit of arithmetic changes the whole output.

**Two simulators.** Icarus Verilog and Verilator give the same output words and clock counts on all 20 launches.

**The walkthrough's run.** The two-warps layout was built from a separately written warp core. `rtl/` with the same switches matches its recorded state on every one of the 4,907 clocks.

# What each feature buys

Each feature is a switch on `gpu.sv`, built in `rtl/sm.sv` and `rtl/icache.sv`:

| Feature | Switch | What it fixes |
|---|---|---|
| Instruction cache | `ICACHE_LINES` | Fetching the same instructions again for every block |
| Divergence | `DIVERGE` | Wrong answers when threads take different sides of a branch |
| Warps | `WARPS` | ALUs idle while a block fetches, decodes or waits |
| Pipelining | `PIPELINE` | The fetcher idle while the ALUs work |

`python3 programs/beyond.py` measures the first three on all nine programs. Each row adds one change to the row above:

| Mandelbrot | Clocks, latency 0 | ALUs busy | Clocks, latency 10 | ALUs busy |
|---|---|---|---|---|
| tiny-gpu's design | 2,659,828 | 7.9% | 6,880,043 | 3.1% |
| + instruction cache | 2,399,485 | 8.8% | 2,534,089 | 8.3% |
| + divergence | 2,399,485 | 8.8% | 2,534,089 | 8.3% |
| + 2 warps | 1,199,827 | 17.6% | 1,272,201 | 16.6% |
| + 4 warps | 603,789 | 34.9% | 654,522 | 32.2% |

Together they run Mandelbrot 4.4 times faster at latency 0, and 10.5 times faster at latency 10.

## Instruction cache

tiny-gpu's design fetches every instruction from program memory, every time, for every block, and both cores queue on one program channel.

The cache keeps each core's recent instructions across blocks, and answers a repeat fetch in 1 clock. On Mandelbrot, program memory reads drop from 520,992 to 102.

That saves 6 to 10% of clocks at latency 0, and cuts them by 2.1 to 2.9 times at latency 10, because fetch was where the waiting was.

A cache smaller than the loop doesn't help. With 32 lines instead of 64, the 68-instruction edge detector evicts its own instructions every pass, and runs slower than with no cache: 997,918 clocks against 841,382 at latency 0.

## Divergence

Each thread keeps its own program counter. The block runs the lowest one among its live threads, and threads at another line are masked off, writing nothing, until they catch up.

On the nine programs it changes nothing, because their branches already converge. Its point is a program that couldn't run correctly before: `programs/divergent/mandelbrot` lets each pixel stop as soon as it escapes. Without divergence it draws the wrong picture.

Correctness costs some speed: the right answer takes 1,108,336 clocks against 1,023,045 for the wrong one. That's still far faster than running every pixel the full count, 2,399,485 clocks.

## Warps

A second core would keep the ALUs busier, but it copies the ALUs too.

A warp copies only what holds a block's place in the program: registers, program counters, load-store units, a fetcher and a decoder. Several blocks live in a core at once, and each clock one warp that's ready to execute gets the shared ALUs, picked round-robin.

At latency 0, two warps about halve the clocks on eight of the nine programs, and four warps cut them by 3.5 to 4 times. XTEA doesn't speed up: its 8 threads make one block per core, so the extra warp slots have nothing to run.

Warps cost storage, not arithmetic. In the 32-bit build each warp adds 2,048 bits of registers for the same 4 ALUs.

Here a warp is a whole 4-thread block. In NVIDIA GPUs a warp is 32 threads, and a block holds many warps.

## Pipelining

The fetcher fetches the next line while this instruction waits and executes. If the warp goes there, it skips `FETCH`; after a taken branch the early fetch is dropped.

On one generation of Game of Life, 1,024 threads at latency 0 (`python3 programs/life/life.py`):

| Game of Life | Clocks | ALUs busy |
|---|---|---|
| tiny-gpu's design | 67,972 | 4.9% |
| + instruction cache | 61,972 | 5.4% |
| + pipelining | 37,872 | 8.8% |
| + 4 warps | 10,919 | 30.5% |

It isn't in `beyond.py` yet, so the nine programs haven't been measured with it.

## Where it stops

A run takes at least as long as its slowest limit: clocks per instruction, trips to program memory, or trips to data memory. Each feature removes one, and the next takes over.

At latency 10, going from 2 warps to 4 only takes the tumour classifier from 40,600 clocks to 38,017. Its 11,154 loads and stores share 4 data channels, so at 10 extra clocks each they need at least 27,885 clocks, however many warps are waiting. None of the four features touch data memory.

# What's still left out

- **Data cache and shared memory.** Every `LDR` still goes to data memory, which is what holds the tumour classifier back.
- **Memory coalescing.** Four threads loading neighbouring addresses make four trips; real GPUs merge them into one.
- **Barriers.** Without a way for a block's threads to wait for each other, shared memory can't be used safely.
- **Warps inside a block.** Here a warp is a whole block, so a waiting block can't be hidden by its own threads.

# Run it

You'll need [Icarus Verilog](https://steveicarus.github.io/iverilog/usage/installation.html) 12 or newer and [cocotb](https://docs.cocotb.org/en/stable/install.html) 2.x:

```sh
brew install icarus-verilog      # or: sudo apt install iverilog
pip install cocotb
```

Then, from the repository root:

```sh
make test                                 # the 52 unit tests (each file should end FAIL=0)
python3 programs/watch.py mandelbrot 40   # one program, one instruction at a time
python3 programs/replay.py                # every output word and clock count, all nine (about 4 min)
python3 programs/show.py                  # all nine running live in a browser page
make walkthrough                          # the step-through, at http://localhost:8804
```

The feature measurements need [Verilator](https://verilator.org): `python3 programs/beyond.py`, and `python3 programs/life/life.py` for pipelining. `sh programs/web/build.sh` compiles the same SystemVerilog to WebAssembly, so the nine programs run in a browser tab.

[`walkthrough/`](walkthrough/README.md) says how each of the walkthrough's assets is made, and how to rebuild them from the layouts.

# What's in the repo

```
rtl/          the GPU: 12 modules from tiny-gpu's design, plus sm.sv and icache.sv for the four features
test/         cocotb unit tests, one per module
asm/          the assembler
kernels/      small kernels, and ball.asm, the walkthrough's shader
programs/     the nine programs, their saved runs, beyond.py and the in-browser build
walkthrough/  the step-through page and the scripts that make its assets
docs/         reference.md and the diagrams above
```

The layouts are built in [tt-beyond-tinygpu](https://github.com/Feranno/tt-beyond-tinygpu): `main` is tiny-gpu's design, `two-warps` is the build in the walkthrough.

To build the GPU yourself one tested part at a time, see [beyond-tinygpu-course](https://github.com/Feranno/beyond-tinygpu-course). **[Read the course online →](https://feranno.github.io/beyond-tinygpu-course/)**: all 17 steps with their guides and the worked code for every part, read-only. To write the code and run the tests, clone the course and run `make playground`.

## Next steps

- [ ] Add pipelining to `programs/beyond.py`, so all nine programs are measured with it
- [ ] Add memory coalescing, and measure it on the same nine programs
- [ ] Submit the two-warps layout for manufacturing
