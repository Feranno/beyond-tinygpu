# Step 8 module · The memory controller: queue many requests onto a few paths into memory

**File:** `rtl/mem_controller.sv` · **Test:** `make test-mem_controller`

## Where you are

The module guides are for the parts that come already written. You read them,
answer the questions, and break them on purpose to see which test notices.

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter.
3. Steps 2–3: four lanes. Four ALUs share one decoder, and each lane has its own registers.
4. Steps 4–5: waiting for memory. The LSU and the scheduler.
5. Step 6: one complete core, `rtl/core.sv`.
6. Step 7: handing out work across two cores.
7. **Steps 8–9: shared memory, then your own program draws the ball.** ← this module: how two cores share one memory (Step 8).

## The problem this module solves

Two cores have 8 LSUs between them, and any of them may want data memory in the
same clock. Memory can only work on a few requests at once: here 4. From Start
here, one trip is 13 clocks (10 for memory, 3 for asking and collecting), so
requests that don't get a path have to **queue**. Something has to pick who goes
next, send each request down a free path, and hand the answer back to the right
LSU. That's the memory controller.

The GPU has two: one for data memory (8 LSUs, 4 channels, reads and writes) and
one for program memory (2 fetchers, 1 channel, reads only).

![Where it fits](../img/where-mem_controller.svg)

## You already built most of this

| Lesson task or exercise | What it taught | Where it is in `rtl/mem_controller.sv` |
|---|---|---|
| `ask.sv`, `load.sv` (Steps 4–5) | both sides of the valid/ready handshake | the controller is the "memory" side to each LSU, and the "asker" side to memory |
| `deal.sv` (Step 7) | hand each free core the next job, never the same one twice | each free channel takes the next waiting request, never one another channel already has |
| exercise 4, `rtl/dispatcher.sv` | the `found` loop: act on only the first one that qualifies | the `claimed` loop, which does the same for channels |

Read it after exercise 2 (LSU) and the fetcher.

---

## The code, wire by wire

![mem_controller.sv, wire by wire](../img/map-mem_controller.svg)

Open `rtl/mem_controller.sv` beside this. Each box is an `always` block, `assign` or instance in the file, each wire is a port or signal with its real name, and the black tags are the values in one example.

---

## 1. The picture

Your breadboard had one RAM chip and one thing using it at a time. Our GPU has
8 LSUs (2 cores × 4 threads) that may all want data memory in the same clock,
but memory can only work on 4 requests at once. Those 4 paths into memory are
**channels**. (A real GPU's HBM has many channels for the same reason.)

The controller is the queue in between, like a counter with a few clerks:
each free clerk (channel) calls the next waiting customer (consumer), takes
their order to the kitchen (memory), and hands back the answer.

![The data memory controller](../img/mem_controller.svg)

## 2. Every name in the file

**Parameters:**

| Name | Plain meaning |
|---|---|
| `ADDR_BITS`, `DATA_BITS` | width of an address, and of one memory word |
| `NUM_CONSUMERS` | how many units ask for memory (8 LSUs, or 2 fetchers) |
| `NUM_CHANNELS` | how many requests memory can work on at once |
| `WRITE_ENABLE` | 0 = read-only (program memory): write requests are ignored |
| `CONSUMER_BITS` | bits needed to store a consumer's number (8 consumers → 3) |

**Ports:** every port is an *array*, one entry per consumer or channel.
`logic [NUM_CONSUMERS-1:0][ADDR_BITS-1:0] consumer_read_address` means "one
address per consumer, side by side": consumer 2's address is
`consumer_read_address[2]`. (This is a *packed 2-D array*, which you met in Steps 2–3 as `light[0]` to
`light[3]` in `four.sv`.)

| Name | Plain meaning |
|---|---|
| `consumer_read_valid[c]`, `consumer_read_address[c]` | consumer c wants to read this address |
| `consumer_read_ready[c]`, `consumer_read_data[c]` | to consumer c: done, here's the data (one clock) |
| `consumer_write_valid/address/data[c]`, `consumer_write_ready[c]` | same for writes |
| `mem_read_valid[ch]`, `mem_read_address[ch]` | channel ch asks memory to read |
| `mem_read_ready[ch]`, `mem_read_data[ch]` | memory answers channel ch |
| `mem_write_*[ch]` | same for writes |

**Inside:**

| Name | Plain meaning |
|---|---|
| `ch_state[ch]` | channel's step: `CH_IDLE` (free), `CH_WAIT_MEM` (waiting on memory), `CH_RESPOND` (telling the consumer) |
| `ch_consumer[ch]` | which consumer this channel is serving |
| `ch_is_write[ch]` | 1 = serving a write |
| `taken[c]` | some channel is busy with consumer c |
| `claimed` | scratch: consumers picked earlier *in this same clock* |

## 3. When it acts

Every clock, independent of the core stages. It just answers whoever asks.
The cores feel it as the length of their WAIT (data) and FETCH (program) stages.

## 4. Read the code, with questions

> **Q1.** Why does a channel need the CH_RESPOND step? Why not go straight from WAIT_MEM back to IDLE?
> <details><summary>Answer</summary>The consumer's ready is high during the RESPOND clock, and the consumer only drops its valid at the end of that clock. If the channel were IDLE during that clock, it (or another channel) could see the still-high valid and serve the same request twice.</details>

> **Q2.** Channels 0 and 1 are both idle and only LSU 5 is waiting. Who gets it, and why doesn't the other channel take it too?
> <details><summary>Answer</summary>Channel 0, because the loop visits it first. It sets `claimed[5] = 1` with a blocking `=`, so when the loop reaches channel 1 a moment later in the same clock, consumer 5 already looks taken.</details>

> **Q3.** That `claimed` line uses `=` inside `always_ff`. Doesn't Step 1 say always `<=`?
> <details><summary>Answer</summary>`<=` is for flip-flops. `claimed` and `found` aren't flip-flops: they're temporary helper variables, recalculated from scratch every clock and never read in a later clock. Blocking `=` makes the loop see its own earlier steps. This is the one exception to the rule, and only for scratch variables declared inside the block.</details>

> **Q4.** All 8 LSUs ask at once and memory takes 10 clocks per request. Roughly how long until the last LSU gets its answer?
> <details><summary>Answer</summary>Two rounds of 4, so about 2 × (10 + a few clocks of overhead). This is why memory bandwidth limits GPUs: more threads than channels means waiting in line.</details>

## 5. Try it

1. Delete `claimed[c] = 1'b1;` (both places) and run the tests. Read the
   failure: two channels serve one consumer, so it gets a ready it wasn't
   expecting. Undo.
2. In Waves, find a clock where all 4 consumer valids are high but only 2
   `mem_read_valid` bits are (the test uses 2 channels). That's the queue.

## 6. Check yourself

<details>
<summary>1. Which consumer waits longest under heavy load, and why?</summary>

The highest-numbered one (LSU 7 in the data controller). Each free channel takes
the lowest-numbered waiting consumer, so when the queue is long, low numbers keep
winning ties. A fairer controller would take turns (round robin).
</details>

<details>
<summary>2. Why is the same module fine for program memory, with `WRITE_ENABLE = 0`?</summary>

A fetcher only ever reads, so the program controller never sees a write request.
`WRITE_ENABLE = 0` makes sure it ignores one anyway, so a bug can't overwrite
the program. Everything else, the queue and the handshake, is identical.
</details>

## What comes next

Every part is now built. The [GPU top level](gpu.md) wires them into one chip.
