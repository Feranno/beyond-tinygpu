"""Worked examples for the page, from the trained model (programs/lm/model.json) and Python's
integer model, which every GPU matched exactly. Adds an "ex" section to lm.json.

  python3 programs/lm/examples.py
"""
import json, math
from pathlib import Path
import model
HERE = Path(__file__).resolve().parent


def main():
    q = json.loads((HERE / "model.json").read_text()); L = json.loads((HERE / "lm.json").read_text())
    abc = q["abc"]; ctx = [abc.index(c) for c in "far"]
    x = [q["E"][c][t] for c in ctx for t in range(8)]
    j = 0
    prods = [w * v for w, v in zip(q["W1"][j], x)]
    s = sum(prods) + q["b1"][j]; idx = (s + q["off"]) // q["step"]
    sc, a = model.int_scores(q, ctx)
    z = [v / q["score_scale"] for v in sc]; mx = max(z); e = [math.exp(v - mx) for v in z]; t = sum(e)
    top = sorted(range(27), key=lambda i: -sc[i])[:6]
    # a negative sum, to show why the offset is there
    jn = next(k for k in range(64) if sum(w * v for w, v in zip(q["W1"][k], x)) + q["b1"][k] < 0)
    sn = sum(w * v for w, v in zip(q["W1"][jn], x)) + q["b1"][jn]
    L["ex"] = {"ctx": "far", "idx": ctx, "E_rows": [q["E"][c] for c in ctx], "x": x, "W1_0": q["W1"][j], "prods": prods,
               "b1_0": q["b1"][j], "sum0": s, "off": q["off"], "step": q["step"], "index0": idx, "tanh0": q["tanh"][idx],
               "neg": {"j": jn, "sum": sn, "unsigned": sn & 0xFFFFFFFF, "index": (sn + q["off"]) // q["step"]},
               "top": [{"letter": abc[i], "score": sc[i], "p": e[i] / t} for i in top], "scale": q["score_scale"],
               "a": a, "b1_1": q["b1"][1]}
    (HERE / "lm.json").write_text(json.dumps(L, separators=(",", ":")))
    print(L["ex"]["sum0"], L["ex"]["index0"], L["ex"]["tanh0"], L["ex"]["neg"], L["ex"]["top"][:3])


if __name__ == "__main__":
    main()
