"""The ball's breakdown: kernels/ball.asm on tiny-gpu's design and with each beyond-tinygpu change.

  python3 programs/ball_breakdown.py    prints the rows of the ball table in the README's "The four features" section

The same rtl/, switches, bench and 8 ALUs as beyond.py, with the ball's 255 threads as the launch.
The expected picture comes from walkthrough/trace/isa.py. A row counts only if every pixel matches it.
"""
import sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import beyond, sim

ROOT = sim.HERE.parent
sys.path[:0] = [str(ROOT / "asm"), str(ROOT / "walkthrough" / "trace")]
from assembler import assemble  # noqa: E402
import isa  # noqa: E402


def launch(d):
    prog = assemble((ROOT / "kernels" / "ball.asm").read_text())
    want = isa.run(prog, [], 255)
    (d / "run.json").write_text('{"threads": 255}')
    (d / "program.hex").write_text("\n".join(f"{w:04x}" for w in prog) + "\n")
    (d / "input.hex").write_text("0\n")
    (d / "output.hex").write_text(sim.trim("\n".join(f"{w & 0xFFFFFFFF:x}" for w in want[:255])))
    return d


def main():
    tmp = Path(tempfile.mkdtemp()); d = launch(tmp)
    jobs = [(name, lat) for name, _ in beyond.CONFIGS for lat in beyond.LATS]
    exes = {(n, l): beyond.build(dict(beyond.CONFIGS)[n] | {"LAT": l}, tmp / f"v{i}") for i, (n, l) in enumerate(jobs)}
    with ThreadPoolExecutor() as ex:
        res = dict(zip(jobs, ex.map(lambda j: beyond.run(exes[j], d), jobs)))
    for n, _ in beyond.CONFIGS:
        print(f"| {n} |", " | ".join(f"{res[n, l]['cycles']:,} | {res[n, l]['mathops'] / (res[n, l]['cycles'] * 8) * 100:.1f}%" for l in beyond.LATS),
              "| every pixel right" if all(res[n, l]["ok"] for l in beyond.LATS) else f"| WRONG pixels: {[res[n, l]['wrong'] for l in beyond.LATS]}")


if __name__ == "__main__":
    main()
