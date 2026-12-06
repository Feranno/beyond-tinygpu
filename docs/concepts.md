# The big picture

Read this once before any guide. Every guide starts from here and only adds
what is new for its own module.

## The vision

![beyond-tinygpu](img/architecture.svg)

A CPU is one fast worker. A GPU is many slow workers doing **the same thing
to different data**. Adding two lists of 8 numbers? A CPU loops 8 times. Our
GPU gives each pair to its own **thread**, and all 8 add in the same few clocks.

Your 8-bit computer had one control unit driving one set of registers and one
ALU. Our GPU keeps **one control unit per core** but gives it **four sets** of
registers, ALU, LSU and PC, one per thread. Every set obeys the same control
word, so all four run the same instruction on their own numbers. That's
**SIMT**: single instruction, multiple threads.

## Who's who

| Part | How many | Job | File |
|---|---|---|---|
| DCR | 1 per GPU | holds "how many threads" the host asked for | `rtl/dcr.sv` |
| dispatcher | 1 per GPU | cuts the threads into blocks and hands blocks to cores | `rtl/dispatcher.sv` |
| memory controller | 2 per GPU | queues many memory requests onto a few channels | `rtl/mem_controller.sv` |
| core | 2 per GPU | runs one block of threads | `rtl/core.sv` |
| scheduler | 1 per core | steps the block through the six stages | `rtl/scheduler.sv` |
| fetcher | 1 per core | reads the next instruction | `rtl/fetcher.sv` |
| decoder | 1 per core | turns it into a control word | `rtl/decoder.sv` |
| register file | 1 per thread | the thread's 16 registers | [exercise 1](exercises/01-registers.md) |
| ALU | 1 per thread | arithmetic and compare | `rtl/alu.sv` |
| LSU | 1 per thread | loads and stores data memory | `rtl/lsu.sv` |
| PC | 1 per thread | works out the next instruction address | `rtl/pc.sv` |

"1 per core" parts are why threads move together. "1 per thread" parts are
why they can hold different numbers.

## Two memories

Your breadboard kept the program and the data in one RAM. Ours keeps them
apart: **program memory** holds instructions (read by fetchers), **data
memory** holds numbers (read and written by LSUs). Both live outside the GPU,
in the testbench, standing in for a real card's HBM.

## Threads and blocks

The host asks for, say, 10 threads. A core runs 4 at a time, so the
dispatcher cuts them into **blocks** of 4: blocks 0 and 1 get 4 threads,
block 2 gets the last 2. Each thread finds out who it is from three read-only
registers:

| Register | Alias | Value for thread 1 of block 2 |
|---|---|---|
| R13 | `%blockIdx` | 2 (which block) |
| R14 | `%blockDim` | 4 (threads per block) |
| R15 | `%threadIdx` | 1 (which thread in the block) |

![Threads, blocks and cores](img/blocks.svg)

A kernel works out its own piece of data with
`i = blockIdx * blockDim + threadIdx` (here 2 × 4 + 1 = 9).

## The six stages

Your breadboard ran each instruction as microcode steps T0, T1, T2... Each
core does the same with six named **stages**, chosen by the scheduler:

![The six stages](img/stages.svg)

| Stage | What happens | Clocks |
|---|---|---|
| FETCH | fetcher reads the instruction at the PC | until memory answers |
| DECODE | decoder turns it into a control word | 1 |
| REQUEST | registers read `rs`/`rt`; LSUs start any memory access | 1 |
| WAIT | wait for every LSU to finish | until all LSUs are done |
| EXECUTE | ALUs calculate; PCs work out `next_pc` | 1 |
| UPDATE | registers written; flags saved; PC moves on | 1 |

The core turns the stage into one-clock **strobes** (`fetch`, `decode`,
`request`, `execute`, `update`), and each module acts only on its own strobe.
Between strobes its outputs hold steady, because other modules are reading them.

## The valid/ready handshake

Memory takes an unknown number of clocks, so every memory request uses the
same two-wire agreement, like ordering at a counter:

1. The asker raises **valid** with the address (and data, for a write), and
   holds all of them steady.
2. Memory raises **ready** for exactly one clock when it's done. For a read,
   the data is there in that same clock.
3. On that clock the asker takes the data and drops valid.

![The valid/ready handshake](img/handshake.svg)

The LSU, the fetcher and the memory controller all speak it.
