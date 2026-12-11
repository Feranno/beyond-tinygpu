"""The layouts in saturated colours, screen-blended on near-black so overlaps glow: the same palette as the
page's 3D materials. Writes to page/assets:
  die-0.jpg, die-1.jpg   the two-warps die at 10 px/um, in two halves (13,782 px is past the 8,192 px
                         texture limit of many GPUs)
  die-tiny.jpg           tiny-gpu's design at 10 px/um
  hires.jpg, hires2.jpg  close-ups at 40 and 160 px/um, regions from cells.py
The whole-die views show metal 1-4 and vias only; the close-ups show every layer.

  python3 render.py [die] [tiny] [hires] [hires2]      (default: all)"""
import io
import json
import sys

import gdstk
import numpy as np
from PIL import Image, ImageDraw

from common import ASSETS, base

Image.MAX_IMAGE_PIXELS = None


def jpeg_twice(img):
    """The page's die images were saved at quality 90, then re-saved at 84: do the same, so they reproduce."""
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=90)
    return Image.open(buf)
PAL = {  # layer: colour, strength (whole die), strength (close)
  (65, 20): ("#00e676", 0.0, 0.5), (65, 44): ("#00c853", 0.0, 0.45), (66, 20): ("#ff3d3d", 0.0, 0.75),
  (67, 20): ("#b388ff", 0.0, 0.45), (68, 20): ("#2f7dff", 0.12, 0.55), (69, 20): ("#ff2e9a", 0.75, 0.65),
  (70, 20): ("#00e5ff", 0.85, 0.7), (71, 20): ("#ffc83d", 0.95, 0.85),
  (66, 44): ("#ffffff", 0.0, 0.55), (67, 44): ("#ffffff", 0.0, 0.45), (68, 44): ("#ffffff", 0.0, 0.55), (69, 44): ("#ffffff", 0.35, 0.6), (70, 44): ("#ffffff", 0.4, 0.6)}


def layers(build):
    top = gdstk.read_gds(base(build) + ".gds").top_level()[0]
    polys = {k: [] for k in PAL}
    for p in top.get_polygons():
        if (p.layer, p.datatype) in PAL:
            polys[(p.layer, p.datatype)].append(p.points)
    (_, _), (w, h) = top.bounding_box()
    return polys, w, h


def render(polys, x0, y0, x1, y1, S, close):
    w, h = int(round((x1 - x0) * S)), int(round((y1 - y0) * S))
    acc = np.zeros((h, w, 3), np.float32)
    for k, (hexc, s_far, s_close) in PAL.items():
        s = s_close if close else s_far
        if s <= 0: continue
        m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
        for q in polys[k]:
            if q[:, 0].max() < x0 or q[:, 0].min() > x1 or q[:, 1].max() < y0 or q[:, 1].min() > y1: continue
            d.polygon([((x - x0) * S, (y1 - y) * S) for x, y in q], fill=255)
        a = np.array(m, np.float32)[..., None] / 255 * s
        col = np.array([int(hexc[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
        acc = 1 - (1 - acc) * (1 - a * col)          # screen blend
    bg = np.array([5, 9, 14], np.float32) / 255
    out = 1 - (1 - acc) * (1 - bg)
    return Image.fromarray((np.clip(out, 0, 1) ** 0.9 * 255).astype(np.uint8))

which = sys.argv[1:] or ["die", "tiny", "hires", "hires2"]
if {"die", "hires", "hires2"} & set(which):
    polys, W, H = layers("two-warps")
    if "die" in which:
        img = jpeg_twice(render(polys, 0, 0, W, H, 10, False))
        m = img.width // 2
        img.crop((0, 0, m, img.height)).save(ASSETS / "die-0.jpg", quality=84)
        img.crop((m, 0, img.width, img.height)).save(ASSETS / "die-1.jpg", quality=84)
        print("die", img.size, "split at", m)
    for name, scale in (("hires", 40), ("hires2", 160)):
        if name in which:
            img = render(polys, *json.load(open(ASSETS / f"{name}.json"))["region"], scale, True)
            img.save(ASSETS / f"{name}.jpg", quality=90); print(name, img.size)
if "tiny" in which:
    polys, W, H = layers("main")
    img = jpeg_twice(render(polys, 0, 0, W, H, 10, False))
    img.save(ASSETS / "die-tiny.jpg", quality=84); print("tiny", img.size)
