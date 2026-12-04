# Module guides

One guide per module that's already built. Each one follows the same order as
the exercises: the picture first, every name defined, when it acts, then a
walk through the code with **predict-then-check** questions and small
experiments. Read them in this order; it's the order an instruction flows.

| Guide | Module | One line |
|---|---|---|
| [alu.md](alu.md) | `rtl/alu.sv` | does the arithmetic, one per thread |
| [decoder.md](decoder.md) | `rtl/decoder.sv` | turns an instruction into control signals, one per core |
| [pc.md](pc.md) | `rtl/pc.sv` | works out the next instruction address, one per thread |

Exercises you write yourself have their own guides in [`../exercises/`](../exercises/).

**How to use a guide:** open the module in the playground (left list, "Finished
modules"); the guide shows on the right. Answer each question in your head or
on paper *before* opening the answer. Getting it wrong first is how it sticks.
