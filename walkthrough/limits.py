"""Module G7's sweep: the tumour classifier on rtl/, clocks only, with the data-memory side varied.
Writes page/assets/run_limits.json. Run it from anywhere:  python3 walkthrough/limits.py   (or `make -C walkthrough limits`)

Each row is [program, warps, data channels, memory latency, clocks, design], design being "swept" (divergence on,
32-line cache) or one of the two chips' own builds. Every run is checked: the classifier must reproduce its saved
output words or the script stops. The ball is left out: modules M0 to G6 already show every ball measurement. The bench is programs/tb.sv, whose memory rules
match trace/fixed_memory.sv: LAT is the clocks memory takes to answer; rtl/mem_controller.sv
holds a channel LAT + 3 clocks per request (claim, LAT + 1 waiting, respond)."""
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "programs"))
import sim  # noqa: E402

OUT = HERE / "page" / "assets" / "run_limits.json"
CANCER = ROOT / "programs" / "runs" / "cancer" / "launch01"
SWEPT = dict(ICL=32, DIV=1)
TWO_WARPS = dict(WARPS=2, ICL=32, DIV=1, PIPE=1)
TINY = {}
GRID = [(w, d, lat) for w in (1, 2, 4) for d in (2, 4, 8) for lat in (0, 10, 15, 20)]


def main():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        launches = {"cancer": (CANCER, (CANCER / "output.hex").read_text())}
        jobs = [(p, w, d, lat, "swept", dict(WARPS=w, **SWEPT)) for p in launches for (w, d, lat) in GRID]
        jobs += [(p, w, 4, 10, name, params) for p in launches for name, params, w in (("tiny", TINY, 1), ("two-warps", TWO_WARPS, 2))]

        def run(job):
            p, w, d, lat, name, params = job
            tag = f"{p}-{name}-{w}-{d}-{lat}"
            exe = sim.build(ROOT / "rtl", t / f"{tag}.vvp", DW=32, AW=16, DCH=d, LAT=lat, **params)
            out, clocks, _ = sim.run(exe, launches[p][0])
            if out != launches[p][1]:
                sys.exit(f"{tag}: output differs from the reference")
            return [p, w, d, lat, clocks, name]

        with ThreadPoolExecutor(6) as ex:
            rows = list(ex.map(run, jobs))
    OUT.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    print(f"{len(rows)} runs written to {OUT.relative_to(ROOT)}")


main()
