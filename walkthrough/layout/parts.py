"""The GPU's parts as the page shows them, from map.py's cell masks (run `python3 map.py two-warps` first).
Groups map.py's parts into seven, and writes for each: page/assets/part-<group>.png (white where its cells
are, 4 px/um), its share of the logic area and cell count (parts.json), and its box in um (partbox.json)."""
import json

import numpy as np
from PIL import Image

from common import ASSETS, WORK

GROUPS = {"regfile": ["registers"], "alu": ["alu"], "icache": ["icache"], "fetch": ["fetcher", "decoder"],
          "thread": ["pc", "lsu"], "control": ["control"], "mem": ["memctl", "dispatch", "io"]}
meta = json.load(open(WORK / "two-warps.json"))
W, H = meta["die"]
logic = sum(v["area_um2"] for k, v in meta["parts"].items() if k not in ("fill", "unknown"))
out, boxes = {}, {}
for g, ps in GROUPS.items():
    m = None
    for p in ps:
        a = np.array(Image.open(WORK / f"two-warps-{p}.png"))
        m = a if m is None else np.maximum(m, a)
    im = Image.new("RGBA", (m.shape[1], m.shape[0]), (255, 255, 255, 0))
    im.putalpha(Image.fromarray(m))
    im.save(ASSETS / f"part-{g}.png", optimize=True)
    area = sum(meta["parts"][p]["area_um2"] for p in ps)
    out[g] = {"area": area, "share": round(100 * area / logic, 1), "cells": sum(meta["parts"][p]["cells"] for p in ps)}
    # the box the camera zooms to: the 4th to 96th percentile of the part's pixels, so stray cells don't widen it
    px = np.array(im).astype(float)
    on = (px[..., 3] * px[..., :3].mean(-1) / 255) > 60
    ys, xs = np.nonzero(on); s = on.shape[1] / W
    x0, x1 = np.percentile(xs, [4, 96]) / s; y0, y1 = np.percentile(ys, [4, 96]) / s
    boxes[g] = [round(float(x0), 1), round(float(H - y1), 1), round(float(x1), 1), round(float(H - y0), 1)]
out["logic_area"] = logic
out["logic_cells"] = sum(v["cells"] for k, v in meta["parts"].items() if k != "fill")
json.dump(out, open(ASSETS / "parts.json", "w"), indent=1)
json.dump(boxes, open(ASSETS / "partbox.json", "w"))
print(json.dumps({g: out[g]["share"] for g in GROUPS}))
