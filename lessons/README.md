# Lessons

A path from a breadboard 8-bit computer to this GPU. Each lesson is short,
ends with hands-on tasks you run with cocotb, and a few questions to answer
in the project thread before moving on.

| # | Lesson | You'll be able to | Then |
|---|---|---|---|
| 1 | [SystemVerilog through your 8-bit computer](01-sv-basics/README.md) | write registers, an adder and a counter, and test them | |
| 2 | Reading this repo | find your way around, trace a signal from test to module, read waveforms | read `alu.sv` with its test |
| 3 | From 8-bit computer to GPU | explain program vs data memory, threads, blocks, cores, lockstep, the six stages | **Exercise 1: register file** |
| 4 | State machines and handshakes | write a `case` FSM and a valid/ready handshake | **Exercise 2: LSU** |
| 5 | The scheduler: one instruction, many threads | step a whole block through fetch to update | **Exercise 3: scheduler** |
| 6 | Many cores: dispatching blocks | split a launch into blocks and hand them to free cores | **Exercise 4: dispatcher** |
| 7 | The whole GPU | run a real kernel (matrix add) through the assembler and read the trace | |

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
