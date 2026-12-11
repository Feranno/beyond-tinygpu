"""From the two-warps layout:
  - every placed standard cell's name, type and outline
  - the register flip-flops by warp, thread, register and bit (page/assets/regs.json)
  - a 16 x 9 um window around one of them, R5 bit 0 of warp 0 thread 0: each layer's polygons plus
    derived regions (shallow trench isolation = window minus active area; n+/p+ source/drain = active
    area under the implant masks minus the gates; transistor gates = poly AND active area), in work/window.json
  - the close-up regions the page renders: hires.json (80 x 40 um) and hires2.json (24 x 14 um)"""
import gdstk, json, math, re, collections, sys
import numpy as np
from map import netlist
from common import ASSETS, WORK, base
B = base("two-warps")
insts = netlist(B + ".v")
lib = gdstk.read_gds(B + ".gds"); top = lib.top_level()[0]
cells = {c.name: c for c in lib.cells}
def outline(c):
    bs = [q.bounding_box() for q in c.polygons if q.layer == 236 and q.datatype == 0]
    return bs[0] if bs else c.bounding_box()
place = []
for ref in top.references:
    props = ref.properties
    name = next((v[2].rstrip(b"\x00").decode() for v in props if v[1] == 61), None) if props else None
    cname = ref.cell.name
    (bx0, by0), (bx1, by1) = outline(ref.cell)
    pts = []
    for px, py in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
        if ref.x_reflection: py = -py
        r = ref.rotation or 0
        pts.append((ref.origin[0] + px * math.cos(r) - py * math.sin(r), ref.origin[1] + px * math.sin(r) + py * math.cos(r)))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    place.append({"name": (name or "").lstrip("\\"), "cell": cname, "box": [min(xs), min(ys), max(xs), max(ys)]})
byname = {p["name"]: p for p in place}
# register flip-flops: Q net names the register
regs = []
for n, i in insts.items():
    if "__df" not in i["cell"]: continue
    q = next((net for pin, net in i["pins"] if pin == "Q"), "")
    m = re.search(r"warp\[(\d)\]\.thread\[(\d)\]\.registers_inst\.regs\[(\d+)\]\[(\d)\]", q)
    if m and n in byname:
        regs.append({"w": int(m[1]), "t": int(m[2]), "r": int(m[3]), "b": int(m[4]), "box": byname[n]["box"], "cell": i["cell"], "inst": n})
print("register flops", len(regs))
# the cell-row pitch and site width, from the library cells themselves
hd = [outline(c) for n, c in cells.items() if n.startswith("sky130_fd_sc_hd__")]
heights = collections.Counter(round(b[1][1] - b[0][1], 3) for b in hd)
widths = sorted({round(b[1][0] - b[0][0], 3) for b in hd})
print("cell heights", heights.most_common(3), "narrowest widths", widths[:4])

# pick the flip-flop for R5 bit 0 of warp 0 thread 0
target = next(r for r in regs if (r["w"], r["t"], r["r"], r["b"]) == (0, 0, 5, 0))
fx0, fy0, fx1, fy1 = target["box"]
cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2
WW, WH = 16.0, 9.0
win = [cx - WW / 2, cy - WH / 2, cx + WW / 2, cy + WH / 2]
print("target", target, "window", win)

L = {"nwell": (64, 20), "diff": (65, 20), "tap": (65, 44), "poly": (66, 20), "licon": (66, 44), "li1": (67, 20), "mcon": (67, 44),
     "met1": (68, 20), "via1": (68, 44), "met2": (69, 20), "via2": (69, 44), "met3": (70, 20), "via3": (70, 44), "met4": (71, 20),
     "nsdm": (93, 44), "psdm": (94, 20), "npc": (95, 20)}
inv = {v: k for k, v in L.items()}
# flatten only what touches a slightly larger region (for the render)
RX0, RY0, RX1, RY1 = cx - 40, cy - 20, cx + 40, cy + 20
region = gdstk.rectangle((RX0, RY0), (RX1, RY1))
polys = collections.defaultdict(list)
for p in top.get_polygons():
    k = (p.layer, p.datatype)
    if k not in inv: continue
    (a0, b0), (a1, b1) = p.bounding_box()
    if a1 < RX0 or a0 > RX1 or b1 < RY0 or b0 > RY1: continue
    polys[inv[k]].append(p)
print({k: len(v) for k, v in polys.items()})
wrect = gdstk.rectangle((win[0], win[1]), (win[2], win[3]))
def clip(ps): return gdstk.boolean(ps, [wrect], "and") if ps else []
def pts(ps): return [np.round(p.points - (win[0], win[1]), 4).tolist() for p in ps]
out = {"window": win, "target": target, "layers": {}}
for k in L: out["layers"][k] = pts(clip(polys[k]))
active = clip(polys["diff"] + polys["tap"])
out["layers"]["sti"] = pts(gdstk.boolean([wrect], active, "not"))
gates = gdstk.boolean(clip(polys["poly"]), clip(polys["diff"]), "and")
out["layers"]["gate"] = pts(gates)
sd = gdstk.boolean(clip(polys["diff"]), clip(polys["poly"]), "not")
out["layers"]["nplus"] = pts(gdstk.boolean(sd, clip(polys["nsdm"]), "and"))
out["layers"]["pplus"] = pts(gdstk.boolean(sd, clip(polys["psdm"]), "and"))
out["layers"]["ntap"] = pts(gdstk.boolean(clip(polys["tap"]), clip(polys["nsdm"]), "and"))
out["layers"]["ptap"] = pts(gdstk.boolean(clip(polys["tap"]), clip(polys["psdm"]), "and"))
# cells in the window, and transistors inside the target flip-flop
out["cells"] = [{"name": p["name"], "cell": p["cell"], "box": [round(v, 3) for v in p["box"]]} for p in place
                if p["box"][2] > win[0] and p["box"][0] < win[2] and p["box"][3] > win[1] and p["box"][1] < win[3]]
fb = gdstk.rectangle((fx0, fy0), (fx1, fy1))
fg = gdstk.boolean(gdstk.boolean(polys["poly"], [fb], "and"), gdstk.boolean(polys["diff"], [fb], "and"), "and")
nw = gdstk.boolean(polys["nwell"], [fb], "and")
pm = sum(1 for g in fg if gdstk.inside([g.points.mean(0)], nw)[0])
out["flop_transistors"] = {"total": len(fg), "pmos": pm, "nmos": len(fg) - pm}
print("transistors in the flip-flop", out["flop_transistors"])
out["heights"] = dict(heights.most_common(1)); out["site"] = widths[0]
json.dump(out, open(WORK / "window.json", "w"))
json.dump({"regs": regs, "cells": len(place), "fill": sum(1 for p in place if re.search(r"decap|fill|tapvpwr|diode", p["cell"]))},
          open(ASSETS / "regs.json", "w"))

# the close-ups render.py draws: around the window at 40 px/um, and the window itself at 160 px/um
S = 40
json.dump({"region": [RX0, RY0, RX1, RY1], "scale": S}, open(ASSETS / "hires.json", "w"))
R2 = [cx - 12, cy - 7, cx + 12, cy + 7]
json.dump({"region": R2, "scale": 160}, open(ASSETS / "hires2.json", "w"))
