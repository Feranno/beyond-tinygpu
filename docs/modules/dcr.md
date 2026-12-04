# Guide: the device control register (DCR)

**File:** `rtl/dcr.sv` · **Test:** `make test-dcr` · The smallest module in the GPU.

## The vision

![Where it fits](../img/where-dcr.svg)

The DCR is the GPU's front door: the host writes how many threads to launch,
then presses start. One per GPU. It's the smallest module, and the
[dispatcher](../concepts.md#threads-and-blocks) reads it.

---

## The code, wire by wire

![dcr.sv, wire by wire](../img/map-dcr.svg)

Open `rtl/dcr.sv` beside this. Each box is an `always` block, `assign` or instance in the file, each wire is a port or signal with its real name, and the black tags are the values in one example.

---

## 1. The picture

On your breadboard, you loaded a program with DIP switches and pressed a button
to start. A GPU is started by a CPU (the **host**) instead: the host writes
some settings into the GPU, then says "go". The DCR is where the setting lives: the single `thread_count` register in the
map above.

It's exactly your A register from lesson 1: load when `write_enable` is 1,
hold otherwise.

## 2. Every name in the file

| Name | Kind | Plain meaning |
|---|---|---|
| `DATA_BITS` | parameter | width of the stored number (8 → up to 255 threads) |
| `clk`, `reset` | input | clock; back to 0 |
| `write_enable` | input | host says "store write_data now" |
| `write_data` | input | the number of threads to launch |
| `thread_count` | output | the stored number, read by the dispatcher |

**Host:** the CPU that controls the GPU. Here, the Python testbench plays it.
**Launch:** one run of a kernel (program) on the GPU, with a chosen number of threads.
**Grid:** CUDA's name for all the threads of one launch.

## 3. When it acts

Before a launch, not during one. The host writes it, then raises `start`; the
six core stages don't touch it.

## 4. Questions

> **Q1.** The host writes 10, then sets `write_data = 99` but leaves `write_enable = 0`. What's `thread_count`?
> <details><summary>Answer</summary>Still 10. Without write_enable, the flip-flops hold.</details>

> **Q2.** Why not wire the host's number straight to the dispatcher, without a register?
> <details><summary>Answer</summary>The host might change its wires while the GPU is running. The register freezes the launch size for the whole run, the way your breadboard's program stayed in RAM after you moved the DIP switches.</details>

## 5. Check yourself

Compare `rtl/dcr.sv` with your `lessons/01-sv-basics/register.sv`. What's different besides the names?
