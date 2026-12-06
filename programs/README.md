# Nine programs

Nine real programs from the capability report, saved with their exact inputs and outputs, that run on this GPU in simulation.
Needs only Python 3 and Icarus Verilog.

| I want to | Run (from the repo root) |
| --- | --- |
| See all nine run live in a browser, nothing to install | [feranno.github.io/projects/beyond-tinygpu/nine](https://feranno.github.io/projects/beyond-tinygpu/nine/) |
| The same page on my machine, on any GPU | `python3 programs/show.py` |
| Rebuild the browser version (Verilator + Emscripten) | `sh programs/web/build.sh` |
| Check every output word and clock count in a terminal (about 4 min) | `python3 programs/replay.py` |
| Watch one program, one instruction at a time, in a terminal | `python3 programs/watch.py cancer` |
| Do the same on my own GPU in `rtl/` | add `--mine` (once exercises 1-4 pass) |

- `runs/<program>/launch*/` holds the exact program (`program.txt` is readable), input, output and clock count of each saved run.
- `figures/` holds the pictures, drawn from those saved outputs.
- `show_text.py` holds each program's explanation and its algorithm in Python.
- `web/` compiles the same SystemVerilog to WebAssembly with Verilator, a second simulator. It gives the same output words and clock counts as Icarus on all 20 launches.
- A run passes only if every output word and the clock count match the saved run. Change one instruction in the GPU and it fails.
