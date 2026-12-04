# Module guides

Start with [the big picture](../concepts.md): what the GPU is for, who's who,
the six stages and the handshake. The guides build on it and don't repeat it.

One guide per module that's already built. Each one follows the same order as
the exercises: the vision (where it sits in the GPU) first, then the code
wire by wire (a map of the .sv with example values), then the picture, every name defined, when it acts, then a
walk through the code with **predict-then-check** questions and small
experiments. Read them in this order; it's the order an instruction flows.

| Guide | Module | One line |
|---|---|---|
| [alu.md](alu.md) | `rtl/alu.sv` | does the arithmetic, one per thread |
| [decoder.md](decoder.md) | `rtl/decoder.sv` | turns an instruction into control signals, one per core |
| [pc.md](pc.md) | `rtl/pc.sv` | works out the next instruction address, one per thread |
| [dcr.md](dcr.md) | `rtl/dcr.sv` | holds the thread count the host wrote |
| [fetcher.md](fetcher.md) | `rtl/fetcher.sv` | reads the next instruction from program memory, one per core |
| [mem_controller.md](mem_controller.md) | `rtl/mem_controller.sv` | queues many memory requests onto a few channels |
| [core.md](core.md) | `rtl/core.sv` | wires one block's worth of everything together |
| [gpu.md](gpu.md) | `rtl/gpu.sv` | the whole chip: DCR, dispatcher, cores, memory controllers |
| [assembler.md](assembler.md) | `asm/assembler.py` | turns `.asm` text into instructions |

Exercises you write yourself have their own guides in [`../exercises/`](../exercises/).

**How to use a guide:** open the module in the playground (left list, "Finished
modules"); the guide shows on the right. Answer each question in your head or
on paper *before* opening the answer. Getting it wrong first is how it sticks.
