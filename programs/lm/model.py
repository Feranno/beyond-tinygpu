"""Train a tiny character-level language model on English words, then turn it into integers
the GPU can run exactly.

  python3 programs/lm/model.py          writes programs/lm/model.json

The model (Bengio et al., 2003, made small): the last 3 letters -> an 8-number embedding each ->
64 hidden units (tanh) -> 27 scores, one per letter or end-of-word. Trained with numpy.
"""
import json, re
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ABC = ".abcdefghijklmnopqrstuvwxyz"          # "." is start and end of a word
K, D, H, V = 3, 8, 64, 27


def words():
    w = [l.strip().lower() for l in open("/usr/share/dict/words")]
    return sorted({x for x in w if re.fullmatch(r"[a-z]{3,10}", x)})


def dataset(ws):
    X, Y = [], []
    for w in ws:
        ctx = [0] * K
        for ch in w + ".":
            X.append(ctx); Y.append(ABC.index(ch)); ctx = ctx[1:] + [ABC.index(ch)]
    return np.array(X), np.array(Y)


def forward(p, X):
    e = p["E"][X].reshape(len(X), K * D)
    h = np.tanh(e @ p["W1"].T + p["b1"])
    return e, h, h @ p["W2"].T + p["b2"]


def train(X, Y, steps=30000, batch=256, seed=0):
    rng = np.random.default_rng(seed)
    p = {"E": rng.normal(0, 1, (V, D)), "W1": rng.normal(0, (K * D) ** -.5, (H, K * D)) * 5 / 3, "b1": np.zeros(H),
         "W2": rng.normal(0, H ** -.5, (V, H)) * .1, "b2": np.zeros(V)}
    m = {k: np.zeros_like(v) for k, v in p.items()}; s = {k: np.zeros_like(v) for k, v in p.items()}
    for t in range(1, steps + 1):
        i = rng.integers(0, len(X), batch); x, y = X[i], Y[i]
        e, h, z = forward(p, x)
        z -= z.max(1, keepdims=True); pr = np.exp(z); pr /= pr.sum(1, keepdims=True)
        dz = pr; dz[np.arange(batch), y] -= 1; dz /= batch
        g = {"W2": dz.T @ h, "b2": dz.sum(0)}
        dh = dz @ p["W2"] * (1 - h * h)
        g["W1"], g["b1"] = dh.T @ e, dh.sum(0)
        de = (dh @ p["W1"]).reshape(batch, K, D)
        g["E"] = np.zeros_like(p["E"]); np.add.at(g["E"], x, de)
        lr = 3e-3 if t < steps * .7 else 3e-4
        for k in p:   # Adam
            m[k] = .9 * m[k] + .1 * g[k]; s[k] = .999 * s[k] + .001 * g[k] ** 2
            p[k] -= lr * (m[k] / (1 - .9 ** t)) / (np.sqrt(s[k] / (1 - .999 ** t)) + 1e-8)
    return p


def loss(z, Y):
    z = z - z.max(1, keepdims=True)
    return float(np.mean(np.log(np.exp(z).sum(1)) - z[np.arange(len(Y)), Y]))


def quantize(p):
    """Integers only. Embeddings and weights are 8-bit; tanh is a 256-entry table."""
    se = 127 / np.abs(p["E"]).max(); sw1 = 127 / np.abs(p["W1"]).max(); sw2 = 127 / np.abs(p["W2"]).max()
    E = np.round(p["E"] * se).astype(int); W1 = np.round(p["W1"] * sw1).astype(int)
    b1 = np.round(p["b1"] * se * sw1).astype(int); W2 = np.round(p["W2"] * sw2).astype(int)
    b2 = np.round(p["b2"] * 127 * sw2).astype(int)
    # The largest hidden sum any 3-letter context can make, found by trying all 27^3 of them.
    ctx = np.array(np.meshgrid(*[range(V)] * K, indexing="ij")).reshape(K, -1).T
    acc = E[ctx].reshape(len(ctx), K * D) @ W1.T + b1
    off = int(np.abs(acc).max()); step = -(-(2 * off + 1) // 256)
    mid = (np.arange(256) * step + step / 2 - off) / (se * sw1)
    tanh = np.round(127 * np.tanh(mid)).astype(int)
    return {"E": E.tolist(), "W1": W1.tolist(), "b1": b1.tolist(), "W2": W2.tolist(), "b2": b2.tolist(),
            "off": off, "step": step, "tanh": tanh.tolist()}


def int_scores(q, ctx):
    """Exactly what the GPU computes for one context: 27 integer scores."""
    x = [q["E"][c][t] for c in ctx for t in range(D)]
    a = [q["tanh"][(sum(w * v for w, v in zip(q["W1"][j], x)) + q["b1"][j] + q["off"]) // q["step"]] for j in range(H)]
    return [sum(w * v for w, v in zip(q["W2"][i], a)) + q["b2"][i] for i in range(V)], a


def main():
    ws = words(); rng = np.random.default_rng(1); rng.shuffle(ws)
    n = int(len(ws) * .9); Xtr, Ytr = dataset(ws[:n]); Xte, Yte = dataset(ws[n:])
    p = train(Xtr, Ytr)
    q = quantize(p)
    # held-out loss, float and integer
    sub = np.random.default_rng(2).integers(0, len(Xte), 4000)
    zf = forward(p, Xte[sub])[2]
    sw2 = 127 / np.abs(p["W2"]).max(); zi = np.array([int_scores(q, list(c))[0] for c in Xte[sub]], float) / (127 * sw2)
    out = q | {"abc": ABC, "K": K, "D": D, "H": H, "V": V, "words": len(ws), "train_words": n,
               "loss_float": loss(zf, Yte[sub]), "loss_int": loss(zi, Yte[sub]), "loss_uniform": float(np.log(V)),
               "score_scale": 127 * sw2}
    (HERE / "model.json").write_text(json.dumps(out))
    print(f"{len(ws):,} words; held-out loss: float {out['loss_float']:.3f}, integer {out['loss_int']:.3f}, guessing {np.log(V):.3f}")
    print(f"hidden sums within ±{q['off']:,}; tanh table step {q['step']:,}")


if __name__ == "__main__":
    main()
