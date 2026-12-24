# The walkthrough

`page/` is the step-through [hosted on feranno.github.io](https://feranno.github.io/projects/beyond-tinygpu/step/): one static page using three.js. It plays on its own: click the right or left half, or use the arrow keys, to move, and press space to pause. `?step=N` opens step N, paused.
<!-- Prompt: say how many steps the page has, how they are grouped into modules, and how ?module=<id> opens one. -->

```sh
make -C walkthrough serve      # downloads the five layout images, then serves page/ at http://localhost:8804
```

## Where each asset comes from

Every file in `page/assets/` is made by a script here. Rerunning the scripts reproduces the hosted files byte for byte.

| Asset | Made by | From |
|---|---|---|
| `run.json`, `run_tiny.json` | `trace/` (cocotb), then `prep_run.py` | `rtl/` and `kernels/ball.asm` |
| `die-0.jpg`, `die-1.jpg`, `die-tiny.jpg`, `hires.jpg`, `hires2.jpg` | `layout/render.py` | the GDS of each layout |
| `regs.json`, `hires.json`, `hires2.json` | `layout/cells.py` | the two-warps GDS and netlist |
| `section.json` | `layout/section.py` | the two-warps GDS |
| `part-*.png`, `parts.json`, `partbox.json` | `layout/map.py`, then `layout/parts.py` | the two-warps GDS and netlist |

<!-- Prompt: describe run_divergence.json, run_cache.json, run_pipeline.json and run_fetchahead.json. -->

The five images are 20 MB, so they aren't in git: `make fetch` downloads them, and `make layout` renders them.

### The clock-by-clock run

`trace/trace_top.sv` puts one core of `rtl/gpu.sv` on `fixed_memory.sv`, a memory that answers every request in 10 clocks. `trace.py` launches the ball's 255 threads and records each warp's stage, program counter, active threads, fetch-ahead state and block on every clock. It checks the output against `isa.py`, a 32-line model of the instruction set.

<!-- Prompt: describe the divergence, cache, pipeline and fetch-ahead builds alongside the two builds below. -->

- **tiny-gpu's design**: every switch off. 30,849 clocks; 46 of 255 pixels wrong, because it follows thread 0 at the ball's one branch.
- **two warps**: `WARPS=2`, `ICACHE_LINES=32`, `DIVERGE=1`, `PIPELINE=1`. 4,907 clocks, every pixel right.

```sh
make -C walkthrough run
```
<!-- Prompt: describe run_warps.json and `make -C walkthrough/trace sweep`: fourteen clocks-only builds of the ball with 1, 2 and 4 warps, with and without the cache, memory at 10, 15 and 20 clocks, which modules G2 and G6 quote. -->
<!-- Prompt: say that `make -C walkthrough/trace sweep` also builds tiny-gpu's design on 2 cores (CORES=2 DIV=0), which module G1 quotes, and that prep_run.py writes mandelbrot.json, each pixel's loop count from programs/divergent/mandelbrot, which module G3 quotes. -->
<!-- Prompt: say that LAT=<clocks> on `make -C walkthrough/trace` reruns a build with slower or faster memory and writes ball_<design>_lat<clocks>.json, which module G5 quotes for 20. -->

<!-- Prompt: describe run_limits.json and `make -C walkthrough limits`: the tumour classifier on rtl/ for 1, 2 and 4 warps, 2, 4 and 8 data channels and memory at 0, 10, 15 and 20 clocks, plus tiny-gpu's and the two-warps builds, which module G7 quotes. -->

### The layouts

The layouts are built from [tt-beyond-tinygpu](https://github.com/Feranno/tt-beyond-tinygpu) by Tiny Tapeout's GitHub Actions flow, on SkyWater's 130 nm process. `main` is tiny-gpu's design and `two-warps` is the build in the walkthrough.

To rebuild the layout assets:

1. From each branch's Actions run, download the `tt_submission` artifact.
2. Unzip it into `layout/builds/<main or two-warps>/tt_submission/`, or point `BUILDS` at another folder holding the same structure.
3. Run:

```sh
pip install gdstk numpy pillow
make -C walkthrough layout     # about 20 s
```

`map.py` sorts every placed cell into a part of the GPU. Cells driving named wires take the wire's part, for example `...thread[2].alu_inst.rs` is the ALU. Cells driving only numbered wires take the majority part of their neighbours in the netlist. The shared ALUs of the two-warps build lost their wire names in synthesis, so `two-warps-override.json` assigns those cells by tracing back from the ALU outputs.

Layer thicknesses in the 3D views (poly 0.18 µm, li1 0.1 µm, met1 and met2 0.36 µm, met3 0.845 µm) come from SkyWater's PDK stack diagram. The heights between layers are matched to that diagram's labels.
