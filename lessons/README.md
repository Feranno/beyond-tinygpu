# Lessons

Short exercises that lead up to the parts of this GPU. Each lesson follows a
step of **Start here** ([Keep the ALUs busy](https://feranno.github.io/build-a-gpu/)),
explains every new piece of SystemVerilog with an example, and ends at the real
module in `rtl/` that uses it. About 80% of the work is writing circuits, and the
rest is reading. In the playground, **Map** shows the order.

Every guide has the same shape:

1. **Where you are**: the step on the path, and the problem from Start here it solves.
2. **What you'll build**: each task, and the part of the GPU it becomes.
3. **SystemVerilog you need**: the new syntax, with examples and the traps.
4. **Tasks**: the goal, what the test checks, how to think about it, common
   mistakes, and hints that open one at a time.
5. **Check yourself**: short questions with the answers folded away.

| Lesson | The problem from Start here | You'll build | Then you're ready for |
|---|---|---|---|
| [Warm-up · Draw with wires](00-pictures/README.md) | the job: shade 256 pixels of a ball | circuits that turn a pixel's position into a brightness, ending with the ball | |
| [Step 1 · Registers and logic](01-sv-basics/README.md) | the first chip: one ALU, like your breadboard | a register, an adder/subtractor and a program counter | `rtl/alu.sv`, `rtl/pc.sv` |
| [Steps 2–3 · Four lanes](02-four-at-once/README.md) | add three more ALUs that share one decoder | four pixels per clock, an ALU that chooses its operation, registers chosen by number | `rtl/registers.sv` |
| [Steps 4–5 · Waiting for memory](03-waiting/README.md) | memory takes 13 clocks a trip, and you can't know how many | circuits that ask, wait any time and keep the answer, and a stage counter that waits for the slowest lane | `rtl/lsu.sv`, `rtl/scheduler.sv` |
| [Step 7 · Handing out work](04-sharing/README.md) | copy the whole machine: two cores | circuits that split threads into groups of four and deal them out | `rtl/dispatcher.sv` |

## Setup (once)

```sh
# macOS
brew install icarus-verilog
python3 -m pip install cocotb

# Ubuntu / Debian
sudo apt install iverilog
python3 -m pip install cocotb
```

Check it works: from the repo root, `make test-alu` should end with `PASS=5`.

## The easy way: SV Playground

Rather than juggling an editor and a terminal, run `make playground` from the
repo root. It opens one window with the task list, an editor that flags errors
as you type, a Run button, plain-English test results and a waveform view.
See [playground/README.md](../playground/README.md).

Optional but very useful from lesson 2: a waveform viewer,
[Surfer](https://surfer-project.org) or GTKWave (`brew install --cask gtkwave`).
