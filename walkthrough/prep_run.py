"""Turns the clock traces into files the walkthrough page plays. Run `make -C walkthrough/trace` first.

  python3 walkthrough/prep_run.py

Per clock: each warp's [stage, pc, active lanes, fetch-ahead state, fetch-ahead pc, block]. Derived:
  miss   run.json only: 1 on every clock of a FETCH during which program memory read an instruction for that
         warp (a cache miss, or a fetch-ahead still out at memory), 0 on a FETCH the cache answered
  done   the clock each pixel was stored: its warp left WAIT on the STR (pc 23)
  alu    running count of lane-clocks the ALUs spent on math (CMP ADD SUB MUL DIV in EXECUTE)"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRACE, ASSETS = HERE / "trace", HERE / "page" / "assets"
MATH = {2, 3, 4, 5, 6}
STR_PC = 23


def source():
    """The ball's instructions as the page lists them: no comments, no labels."""
    lines = [l.split(";")[0].strip() for l in (HERE.parent / "kernels" / "ball.asm").read_text().splitlines()]
    return [l.split(":", 1)[1].strip() if ":" in l else l for l in lines if l]


def stored(tr, lanes_only_active):
    done = [None] * 256
    for i in range(1, len(tr)):
        for w, (s0, pc0, a0, _, _, b0) in enumerate(tr[i - 1][1]):
            if s0 == 4 and pc0 == STR_PC and tr[i][1][w][0] != 4:
                for l in range(4):
                    if (a0 >> l & 1 or not lanes_only_active) and b0 * 4 + l < 256 and done[b0 * 4 + l] is None:
                        done[b0 * 4 + l] = tr[i][0]
    return done


def alu_count(tr, prog):
    out, acc = [], 0
    for _, ws in tr:
        acc += sum(bin(a).count("1") for s, pc, a, *_ in ws if s == 5 and prog[pc] >> 12 in MATH)
        out.append(acc)
    return out


def extended(design, warps):
    d = json.loads((TRACE / f"ball_{design}.json").read_text())
    tr, n = d["trace"], len(d["trace"])
    result = {"src": source(), "clocks": d["clocks"], "w": [ws for _, ws in tr],
              "done": stored(tr, True), "alu": alu_count(tr, d["program"]), "pix": d["out"]}
    if warps == 2:
        prog, miss = d["prog"], [[0] * warps for _ in tr]
        for w in range(warps):
            i = 0
            while i < n:
                if tr[i][1][w][0] == 1:
                    j = i
                    while j < n and tr[j][1][w][0] == 1 and tr[j][1][w][1] == tr[i][1][w][1]:
                        j += 1
                    read = int(any(prog[k][w] for k in range(i, j)))
                    for k in range(i, j):
                        miss[k][w] = read
                    i = j
                else:
                    i += 1
        # Preserve the existing two-warp output's field order.
        result = {"src": result["src"], "clocks": result["clocks"], "w": result["w"], "miss": miss,
                  "done": result["done"], "alu": result["alu"], "pix": result["pix"]}
    else:
        result["want"] = d["want"]
        result["wrong"] = [i for i in range(255) if d["out"][i] != d["want"][i]]
    return result


def tiny():
    d = json.loads((TRACE / "ball_tiny.json").read_text())
    tr = d["trace"]
    done = stored(tr, False)
    done[255] = None          # the 256th pixel is past the 255 threads launched
    wrong = [i for i in range(256) if d["out"][i] != d["want"][i]]
    return {"clocks": d["clocks"], "w": [ws[0] for _, ws in tr], "done": done, "alu": alu_count(tr, d["program"]),
            "pix": d["out"], "want": d["want"], "wrong": wrong}


if __name__ == "__main__":
    for name, data in (("run.json", extended("two_warps", 2)), ("run_tiny.json", tiny()),
                       *((f"run_{design}.json", extended(design, 1)) for design in ("divergence", "cache", "pipeline", "fetchahead"))):
        (ASSETS / name).write_text(json.dumps(data, separators=(",", ":")))
        print(f"{name}: {data['clocks']:,} clocks, ALU busy {100 * data['alu'][-1] / (4 * data['clocks']):.1f}%")
