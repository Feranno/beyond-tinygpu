# Guide: the GPU top level

**File:** `rtl/gpu.sv` · **Test:** `make test-gpu` (needs all four exercises finished)

## 1. The picture

```
                       host (cocotb testbench)
                        │ dcr_write   │ start        ▲ done
                        ▼             ▼              │
   ┌──────────────────────────── gpu ────────────────┴────────────────┐
   │  DCR ──thread_count──▶ dispatcher ──start/reset/block_id──▶ cores│
   │                                                                  │
   │   core 0 (4 threads)                   core 1 (4 threads)        │
   │    │fetcher  │4 LSUs                    │fetcher  │4 LSUs        │
   │    ▼         ▼                          ▼         ▼              │
   │  program memory controller ◀─────────────┘   data memory controller
   │  (2 fetchers → 1 channel)                    (8 LSUs → 4 channels)│
   └──────┬───────────────────────────────────────────────┬───────────┘
          ▼                                               ▼
   program memory (testbench)                      data memory (testbench)
```

Everything on the left of your breadboard (clock, program loading by DIP
switches) is now the host: a Python testbench that loads both memories, writes
the thread count, and raises `start`.

**Harvard architecture:** program and data live in separate memories with
separate paths. Your breadboard kept both in one RAM (von Neumann). Separating
them means fetching an instruction never waits behind a load.

## 2. Every name in the file

| Name | Plain meaning |
|---|---|
| `NUM_CORES`, `THREADS_PER_BLOCK` | 2 cores × 4 threads |
| `DATA_CHANNELS`, `PROGRAM_CHANNELS` | 4 and 1 paths into the memories |
| `NUM_LSUS` | 8: every thread of every core has an LSU |
| `dcr_write_enable/data` | host writes the thread count |
| `program_mem_*[ch]`, `data_mem_*[ch]` | the memory channels, served by the testbench |
| `core_*[c]` | dispatcher ↔ core c |
| `fetch_*[c]` | core c's fetcher ↔ program memory controller |
| `lsu_*[L]` | LSU number L ↔ data memory controller. L = core × 4 + thread |
| `cores[c].core_inst` | the generated copy of core c |

## 3. A whole launch, start to finish

1. Host resets the GPU and loads both memories.
2. Host writes the thread count to the DCR, raises `start`.
3. The dispatcher starts block 0 on core 0, then block 1 on core 1.
4. Each core runs its block: FETCH, DECODE, REQUEST, WAIT, EXECUTE, UPDATE per
   instruction, until RET. Their memory requests queue in the controllers.
5. A finished core is reset and given the next block, until none are left.
6. `done` goes high; the host reads the results out of data memory.

## 4. Questions

> **Q1.** Core 1, thread 2's LSU is which consumer of the data memory controller?
> <details><summary>Answer</summary>L = 1 × 4 + 2 = 6.</details>

> **Q2.** Both cores fetch at the same moment. What happens, given 1 program channel?
> <details><summary>Answer</summary>The program memory controller serves core 0 first (lower number wins), core 1 waits a few clocks in FETCH. Real GPUs avoid this with instruction caches.</details>

> **Q3.** Why does `core_inst`'s reset input say `reset || core_reset[c]`?
> <details><summary>Answer</summary>Two reasons to wipe a core: the whole GPU is reset, or the dispatcher is holding that core idle between blocks.</details>

## 5. Try it

Run `make test-gpu` and read the log lines like
`8 threads finished in 186 cycles (26 instruction fetches, 16 loads, 8 stores)`.
Predict first: if you set `max_latency` to 0 in `test_gpu.py`, will the cycle
count drop a little or a lot? Then try it.

## 6. Check yourself

Draw this page's picture from memory, then check it against the code.
