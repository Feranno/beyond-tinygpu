# Module guides

Start with [the big picture](../concepts.md): what the GPU is for, who's who,
the six stages and the handshake. The guides build on it and don't repeat it.

These guides cover the parts that come **already written**. The parts you write
yourself have their own guides in [`../exercises/`](../exercises/).

Every guide has the same shape:

1. **Where you are**: the 7-stage path, with this module's step marked.
2. **The problem this module solves**: why the GPU needs it, with Start here's numbers.
3. **You already built most of this**: which lesson tasks it grows out of.
4. **The code, wire by wire**: a map of the `.sv` with example values.
5. The picture, every name defined, and when it acts.
6. **Questions**: predict first, then open the answer.
7. **Try it**: break it on purpose and see which test notices.
8. **Check yourself** (answers folded) and **What comes next**.

Read them in this order. It follows the path, and each guide's last line points
to the next one.

| Step | Guide | Module | What it does |
|---|---|---|---|
| 2–3 | [The ALU](alu.md) | `rtl/alu.sv` | each lane's calculator, which also compares for branches |
| 2–3 | [The decoder](decoder.md) | `rtl/decoder.sv` | turns 16 bits into the orders all four lanes obey, one per core |
| 6 | [The program counter](pc.md) | `rtl/pc.sv` | which instruction runs next, and when to jump |
| 6 | [The fetcher](fetcher.md) | `rtl/fetcher.sv` | brings the next instruction in from slow program memory, one per core |
| 6 | [The core](core.md) | `rtl/core.sv` | one scheduler, fetcher and decoder driving four lanes |
| 7 | [The DCR](dcr.md) | `rtl/dcr.sv` | holds how many threads the host asked for |
| 8 | [The memory controller](mem_controller.md) | `rtl/mem_controller.sv` | queues many memory requests onto a few paths |
| 8 | [The whole GPU](gpu.md) | `rtl/gpu.sv` | every part wired together; one launch from start to finish |
| 9 | [The assembler](assembler.md) | `asm/assembler.py` | turns the program you write into the numbers the GPU runs |

**How to use a guide:** open the module in the playground (left list, "Finished
modules"); the guide shows on the right. Answer each question in your head or
on paper *before* opening the answer. Getting it wrong first is how it sticks.
