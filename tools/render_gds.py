#!/usr/bin/env python3
"""Draw a chip layout (a GDS file) as a PNG, one colour per layer. No layout tools needed.

    python3 render_gds.py gpu.gds layout.png [--size 2400] [--crop x0,y0,x1,y1]   (crop in microns)

A GDS file is a list of cells. Each cell holds shapes (polygons on numbered layers) and
references to other cells, placed with a shift, a rotation and maybe a mirror. This reads
the file, flattens every reference into the top cell, and paints the shapes layer by layer.
Layer numbers and colours below are for the SkyWater 130 nm process (sky130).
"""
import struct, sys, math, argparse
import numpy as np
from PIL import Image, ImageDraw

# sky130 drawing layers, bottom to top: (layer, datatype) -> (name, RGB, opacity)
LAYERS = [
    ((65, 20), "diffusion", (60, 160, 60), 0.55),
    ((66, 20), "polysilicon", (200, 60, 60), 0.55),
    ((67, 20), "local interconnect", (150, 110, 200), 0.45),
    ((68, 20), "metal 1", (70, 120, 230), 0.40),
    ((69, 20), "metal 2", (230, 150, 50), 0.40),
    ((70, 20), "metal 3", (60, 190, 190), 0.40),
    ((71, 20), "metal 4", (230, 80, 160), 0.40),
    ((72, 20), "metal 5", (200, 200, 70), 0.35),
]
KEEP = {k for k, *_ in LAYERS}

def real8(b):
    """GDS's own 8-byte float: sign, base-16 exponent (excess 64), 56-bit mantissa."""
    v = int.from_bytes(b, "big")
    sign = -1 if v >> 63 else 1
    exp = ((v >> 56) & 0x7F) - 64
    return sign * (v & ((1 << 56) - 1)) / (1 << 56) * 16.0 ** exp

def read(path):
    data, i = open(path, "rb").read(), 0
    cells, cur, el, unit = {}, None, None, 1e-9
    while i < len(data):
        ln, rt = struct.unpack(">HB", data[i:i + 3]); body = data[i + 4:i + ln]; i += ln
        if ln == 0: break
        if rt == 0x03: unit = real8(body[8:16])                      # UNITS: metres per database unit
        elif rt == 0x06: cur = cells.setdefault(body.rstrip(b"\0").decode(), {"shapes": [], "refs": []})
        elif rt in (0x08, 0x09): el = {"kind": "poly" if rt == 0x08 else "path", "width": 0}
        elif rt in (0x0A, 0x0B): el = {"kind": "ref", "mirror": False, "angle": 0.0, "mag": 1.0, "aref": rt == 0x0B}
        elif el is None: continue
        elif rt == 0x0D: el["layer"] = struct.unpack(">h", body)[0]
        elif rt == 0x0E: el["dt"] = struct.unpack(">h", body)[0]
        elif rt == 0x0F: el["width"] = abs(struct.unpack(">i", body)[0])
        elif rt == 0x12: el["name"] = body.rstrip(b"\0").decode()
        elif rt == 0x1A: el["mirror"] = bool(struct.unpack(">H", body)[0] & 0x8000)
        elif rt == 0x1B: el["mag"] = real8(body)
        elif rt == 0x1C: el["angle"] = real8(body)
        elif rt == 0x13: el["colrow"] = struct.unpack(">hh", body)
        elif rt == 0x10: el["xy"] = np.frombuffer(body, ">i4").reshape(-1, 2).astype(np.float64)
        elif rt == 0x11:                                                  # end of element
            if el["kind"] == "ref": cur["refs"].append(el)
            elif (el.get("layer"), el.get("dt")) in KEEP: cur["shapes"].append(el)
            el = None
    return cells, unit

def flatten(cells, name, out, m=np.eye(3)):
    """Collect every shape of `name` and its children, in top-cell coordinates."""
    c = cells[name]
    for s in c["shapes"]:
        pts = s["xy"] @ m[:2, :2].T + m[:2, 2]
        out.setdefault((s["layer"], s["dt"]), []).append((s["kind"], pts, s["width"] * abs(m[0, 0] + m[0, 1] + 1e-12) ** 0))
    for r in c["refs"]:
        a = math.radians(r["angle"]); k = r["mag"]
        t = np.array([[math.cos(a) * k, -math.sin(a) * k, 0], [math.sin(a) * k, math.cos(a) * k, 0], [0, 0, 1]])
        if r["mirror"]: t = t @ np.diag([1, -1, 1])                  # mirror about x, then rotate
        origins = [r["xy"][0]]
        if r["aref"]:                                                 # an array: columns x rows of copies
            (cols, rows), (o, pc, pr) = r["colrow"], r["xy"]
            dc, dr = (pc - o) / cols, (pr - o) / rows
            origins = [o + dc * i + dr * j for i in range(cols) for j in range(rows)]
        for o in origins:
            tt = t.copy(); tt[:2, 2] = o
            flatten(cells, r["name"], out, m @ tt)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("gds"); ap.add_argument("png")
    ap.add_argument("--size", type=int, default=2400); ap.add_argument("--crop", default=None)
    a = ap.parse_args()
    cells, unit = read(a.gds)
    top = next(n for n in cells if not any(r["name"] == n for c in cells.values() for r in c["refs"]) and cells[n]["refs"])
    shapes = {}; flatten(cells, top, shapes)
    um = unit * 1e6                                                   # database units -> microns
    allpts = np.vstack([p for v in shapes.values() for _, p, _ in v]) * um
    x0, y0 = allpts.min(0); x1, y1 = allpts.max(0)
    if a.crop: x0, y0, x1, y1 = map(float, a.crop.split(","))
    s = a.size / max(x1 - x0, y1 - y0); W, H = int((x1 - x0) * s) + 1, int((y1 - y0) * s) + 1
    img = np.full((H, W, 3), 18.0)
    n = 0
    for key, name, rgb, alpha in LAYERS:
        mask = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mask)
        for kind, p, w in shapes.get(key, []):
            q = [((x * um - x0) * s, (y1 - y * um) * s) for x, y in p]
            if kind == "poly" and len(q) >= 3: d.polygon(q, fill=255)
            elif kind == "path": d.line(q, fill=255, width=max(1, int(w * um * s)))
            n += 1
        m = np.asarray(mask, np.float64)[..., None] / 255 * alpha
        img = img * (1 - m) + np.array(rgb) * m
    Image.fromarray(img.clip(0, 255).astype(np.uint8)).save(a.png)
    print(f"{top}: {x1 - x0:.0f} x {y1 - y0:.0f} um, {n} shapes drawn -> {a.png} ({W}x{H})")

if __name__ == "__main__":
    main()
