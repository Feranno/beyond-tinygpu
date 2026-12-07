"""Worked examples for the page from the same simulated data bci.py used (same seeds), through
Python's integer model, which every GPU matched exactly. Adds an "ex" section to bci.json.

  python3 programs/bci/examples.py
"""
import json
from pathlib import Path
import numpy as np
import monkey as mk, bci
HERE = Path(__file__).resolve().parent


def main():
    B = json.loads((HERE / "bci.json").read_text())
    nrn = mk.neurons()
    train = bci.trials(nrn, np.repeat(bci.ANGLES, 5), 1)
    X = np.concatenate([mk.counts(t["v"]) for t in train]); Y = np.concatenate([t["vel"] for t in train])
    Xa = np.hstack([X, np.ones((len(X), 1))])
    sol = np.linalg.solve(Xa.T @ Xa + 10.0 * np.eye(Xa.shape[1]), Xa.T @ Y)
    W = np.round(sol[:-1].T * bci.WSCALE).astype(int); b = np.round(sol[-1] * bci.WSCALE).astype(int)
    test = bci.trials(nrn, bci.ANGLES, 2); v = test[0]["v"]; s0 = 12 * mk.BIN
    seg = v[:, s0:s0 + mk.BIN + 1]; cnt = mk.counts(seg)[0]
    # an electrode with a spike in this bin: the samples around its first crossing
    c = int(np.flatnonzero(cnt)[0]); bl = mk.below(seg[c]); t = int(np.flatnonzero(bl[1:] * (1 - bl[:-1]))[0]) + 1
    rows = [{"t": int(k), "v": int(seg[c, k]), "u": int(seg[c, k] - mk.THRESH + 256), "q": int((seg[c, k] - mk.THRESH + 256) // 256),
             "below": int(bl[k]), "cross": int(bl[k] * (1 - bl[k - 1])) if k else 0} for k in range(t - 3, t + 7)]
    vel = W @ cnt + b
    contrib = sorted(range(mk.CH), key=lambda k: -abs(W[0, k] * cnt[k]))[:5]
    # the bin-boundary mistake: drop the shared sample and count again
    lost = 0
    for k in range(mk.TRIAL_BINS):
        a = v[:, k * mk.BIN:(k + 1) * mk.BIN + 1]; bb = mk.below(a)
        right = (bb[:, 1:] * (1 - bb[:, :-1])).sum(); wrong = (bb[:, 2:] * (1 - bb[:, 1:-1])).sum()
        lost += int(right - wrong)
    total = int(mk.counts(v).sum())
    naive = int((mk.below(v[:, 1:]) == 1).sum())
    B["ex"] = {"electrode": c, "rows": rows, "count": int(cnt[c]), "counts_total": int(cnt.sum()),
               "vel_int": vel.tolist(), "vel": (vel / bci.WSCALE).round(2).tolist(), "b": b.tolist(),
               "contrib": [{"e": int(k), "w": int(W[0, k]), "n": int(cnt[k])} for k in contrib],
               "true_vel": test[0]["vel"][12].round(2).tolist(), "lost": lost, "total": total, "naive": naive,
               "thresh": mk.THRESH}
    (HERE / "bci.json").write_text(json.dumps(B, separators=(",", ":")))
    print(json.dumps(B["ex"])[:900])


if __name__ == "__main__":
    main()
