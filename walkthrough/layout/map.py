"""Which part of the GPU each cell on the chip belongs to.

For each build ($BUILDS/<b>/tt_submission/..., see common.py): the GDS gives every cell's name
and position (property 61); the gate-level netlist gives the wires on each
cell's pins, and wires keep the RTL's names (gpu_inst...thread[2].alu_inst.rs).
A cell belongs to the part whose wires it drives; cells that drive only
numbered wires (_1234_) take the part of the cells around them in the netlist
(majority of their pins' parts), repeated until nothing changes.

Writes work/<b>.json (die size, per-part cell count and area, centroid, bbox)
and work/<b>-<part>.png masks at SCALE pixels per micron.
"""
import json, re, sys, collections
from common import WORK, base as build_base, HERE
import gdstk
from PIL import Image, ImageDraw

SCALE = 4  # pixels per micron in the masks
OUT_PINS = {"X", "Y", "Q", "Q_N", "COUT", "SUM", "HI", "LO", "GCLK"}
PARTS = ["registers", "alu", "lsu", "pc", "decoder", "fetcher", "icache",
         "control", "dispatch", "memctl", "io"]


def part_of(net):
    n = net.lstrip("\\")
    if not n.startswith("gpu_inst"):   # the tile's own pins; any other name is the tools' (buffers, clock tree)
        return "io" if re.match(r"(ui_in|uo_out|uio_in|uio_out|uio_oe|clk|rst_n|ena)\b", n) else None
    if "registers_inst" in n: return "registers"
    if "alu_inst" in n: return "alu"
    if "lsu_inst" in n: return "lsu"
    if "pc_inst" in n: return "pc"
    if "decoder_inst" in n: return "decoder"
    if "fetcher_inst" in n: return "fetcher"
    if re.search(r"core_inst\.(line|tag|valid)\b", n): return "icache"
    if re.search(r"\.thread\[\d+\]\.[a-z_]+$", n.split(" ")[0].rsplit("[", 1)[0]) and "warp[" in n:
        return "pc"                      # per-thread state directly in a warp: its PC and branch mask
    if "dispatcher_inst" in n or "dcr_inst" in n: return "dispatch"
    if "mem_controller" in n: return "memctl"
    if "core_inst" in n or "cores[" in n or "scheduler_inst" in n or "warp[" in n: return "control"
    return "io"


def netlist(path):
    insts = {}
    cur = None
    for line in open(path):
        m = re.match(r"\s*(sky130_fd_sc_hd__\w+)\s+(\S+)\s*\(", line)
        if m:
            cur = {"cell": m.group(1), "pins": []}
            insts[m.group(2).lstrip("\\")] = cur
        if cur is not None:
            for pin, net in re.findall(r"\.(\w+)\(([^()]*?)\s*\)", line):
                if net: cur["pins"].append((pin, net.strip()))
            if ");" in line: cur = None
    return insts


def run(b):
    base = build_base(b)
    insts = netlist(base + ".v")
    lib = gdstk.read_gds(base + ".gds")
    top = lib.top_level()[0]
    die = top.bounding_box()
    W, H = die[1][0], die[1][1]
    def outline(c):                      # the cell's placement outline (prBoundary, layer 236/0 here), not its outermost shapes
        boxes = [q.bounding_box() for q in c.polygons if q.layer == 236 and q.datatype == 0]
        return boxes[0] if boxes else c.bounding_box()
    sizes = {c.name: outline(c) for c in lib.cells}

    # 1. parts from named wires on output pins
    part, drivers = {}, collections.defaultdict(list)
    for name, i in insts.items():
        c = i["cell"]
        if re.search(r"decap|fill|tapvpwr|diode", c):
            part[name] = "fill"; continue
        votes = collections.Counter(p for pin, net in i["pins"] if pin in OUT_PINS and (p := part_of(net)))
        if votes: part[name] = votes.most_common(1)[0][0]
        for pin, net in i["pins"]:
            if pin in OUT_PINS: drivers[net].append(name)
    # 2. the rest: majority of their pins' parts (a numbered wire takes its driver's part)
    for _ in range(12):
        changed = 0
        for name, i in insts.items():
            if name in part: continue
            votes = collections.Counter()
            for pin, net in i["pins"]:
                p = part_of(net)
                if p is None:
                    p = next((part[d] for d in drivers.get(net, []) if part.get(d) not in (None, "fill")), None)
                if p: votes[p] += 1
            if votes:
                part[name] = votes.most_common(1)[0][0]; changed += 1
        if not changed: break

    # 2b. parts the netlist lost their names for, traced by hand from the ALU outputs back: the shared ALUs of two-warps
    import os
    if (HERE / f"{b}-override.json").exists():
        part.update(json.load(open(HERE / f"{b}-override.json")))
    # 3. place them
    stats = collections.defaultdict(lambda: {"cells": 0, "area": 0.0, "sx": 0.0, "sy": 0.0,
                                             "x0": 1e9, "y0": 1e9, "x1": 0, "y1": 0})
    masks = {p: Image.new("L", (round(W * SCALE), round(H * SCALE)), 0) for p in PARTS + ["fill", "unknown"]}
    draws = {p: ImageDraw.Draw(m) for p, m in masks.items()}
    found = 0
    for ref in top.references:
        props = ref.properties
        name = next((v[2].rstrip(b"\x00").decode() for v in props if v[1] == 61), None) if props else None
        if name is None: continue
        name = name.lstrip("\\")
        p = part.get(name, "unknown" if name in insts else None)
        if p is None: continue
        found += 1
        cname = ref.cell.name if hasattr(ref.cell, "name") else ref.cell
        (bx0, by0), (bx1, by1) = sizes[cname]
        import math
        pts = []
        for px, py in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
            if ref.x_reflection: py = -py
            r = ref.rotation or 0
            qx, qy = px * math.cos(r) - py * math.sin(r), px * math.sin(r) + py * math.cos(r)
            pts.append((ref.origin[0] + qx, ref.origin[1] + qy))
        x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
        x1, y1 = max(p[0] for p in pts), max(p[1] for p in pts)
        s = stats[p]; a = (x1 - x0) * (y1 - y0)
        s["cells"] += 1; s["area"] += a; s["sx"] += a * (x0 + x1) / 2; s["sy"] += a * (y0 + y1) / 2
        s["x0"] = min(s["x0"], x0); s["y0"] = min(s["y0"], y0); s["x1"] = max(s["x1"], x1); s["y1"] = max(s["y1"], y1)
        # image y grows downwards
        draws[p].rectangle([x0 * SCALE, (H - y1) * SCALE, x1 * SCALE - 1, (H - y0) * SCALE - 1], fill=255)

    out = {"build": b, "die": [W, H], "scale": SCALE, "cells_in_netlist": len(insts), "placed": found, "parts": {}}
    for p, s in stats.items():
        out["parts"][p] = {"cells": s["cells"], "area_um2": round(s["area"], 1),
                           "centroid": [round(s["sx"] / s["area"], 1), round(s["sy"] / s["area"], 1)] if s["area"] else None,
                           "bbox": [round(s["x0"], 1), round(s["y0"], 1), round(s["x1"], 1), round(s["y1"], 1)]}
        masks[p].save(WORK / f"{b}-{p}.png")
    json.dump(out, open(WORK / f"{b}.json", "w"), indent=1)
    logic = sum(v["area_um2"] for k, v in out["parts"].items() if k not in ("fill", "unknown"))
    print(b, "die", W, H, "placed", found, "of", len(insts))
    for k, v in sorted(out["parts"].items(), key=lambda kv: -kv[1]["area_um2"]):
        print(f"  {k:10s} {v['cells']:6d} cells {v['area_um2']:10.0f} um2  {100*v['area_um2']/logic if k not in ('fill','unknown') else 0:5.1f}% of logic")


if __name__ == "__main__":
    for b in sys.argv[1:] or ["main", "two-warps"]:
        run(b)
