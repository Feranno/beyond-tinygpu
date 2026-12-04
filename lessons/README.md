# Lessons

Short exercises that lead up to the parts of this GPU. Each adds one idea, takes a
few lines and has its own tests. About 80% of the work is writing circuits, and the
rest is reading. In the playground, **Map** shows the order.

| Folder | You'll build | Then you're ready for |
|---|---|---|
| [Draw with wires](00-pictures/README.md) | circuits that draw, ending with a ball | |
| [Lesson 1](01-sv-basics/README.md) | a register, an adder and a counter | |
| [Four at once](02-four-at-once/README.md) | four pixels per clock, a small ALU, numbered registers | `rtl/registers.sv` |
| [Wait for an answer](03-waiting/README.md) | circuits that ask memory and wait | `rtl/lsu.sv`, `rtl/scheduler.sv` |
| [Share the work](04-sharing/README.md) | circuits that split up jobs | `rtl/dispatcher.sv` |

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
