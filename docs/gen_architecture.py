"""Generate docs/architecture.excalidraw.

Run: python3 docs/gen_architecture.py
Then open the .excalidraw file at excalidraw.com to view or edit it.
"""
import json
import random
from pathlib import Path

# ---------------------------------------------------------------- palette
# Excalidraw's open-color shades: (background, stroke)
PALETTE = {
    "control": ("#e5dbff", "#6741d9"),  # violet: scheduling and decode
    "compute": ("#ffd8a8", "#e8590c"),  # orange: math
    "local":   ("#c3fae8", "#099268"),  # teal: per-thread state
    "access":  ("#d0ebff", "#1971c2"),  # blue: anything that talks to memory
    "global":  ("#ffc9c9", "#c92a2a"),  # red: global memory
    "host":    ("#f1f3f5", "#495057"),  # gray: outside the GPU
    "stage":   ("#f3f0ff", "#7950f2"),  # light violet: pipeline stages
    "frame":   ("transparent", "#1e1e1e"),
    "future":  ("transparent", "#adb5bd"),
}
FONT = 3            # Cascadia (monospace, so text width is easy to compute)
CHAR_W = 0.6        # monospace advance as a fraction of font size
LINE_H = 1.25

rng = random.Random(7)
elements = []
_n = 0


def _id(prefix):
    global _n
    _n += 1
    return f"{prefix}{_n}"


def _base(kind, x, y, w, h, stroke, bg="transparent", **kw):
    e = {
        "id": _id(kind[:2]), "type": kind, "x": x, "y": y, "width": w, "height": h,
        "angle": 0, "strokeColor": stroke, "backgroundColor": bg,
        "fillStyle": "solid", "strokeWidth": 2, "strokeStyle": "solid",
        "roughness": 1, "opacity": 100, "groupIds": [], "frameId": None,
        "roundness": None, "seed": rng.randrange(1, 2**31), "version": 1,
        "versionNonce": rng.randrange(1, 2**31), "isDeleted": False,
        "boundElements": [], "updated": 1, "link": None, "locked": False,
    }
    e.update(kw)
    elements.append(e)
    return e


def text(x, y, s, size=18, color="#1e1e1e", align="left", container=None,
         valign="top", cx=None):
    lines = s.split("\n")
    w = max(len(l) for l in lines) * size * CHAR_W
    h = len(lines) * size * LINE_H
    if cx is not None:
        x = cx - w / 2
    t = _base("text", x, y, w, h, color, text=s, originalText=s, fontSize=size,
              fontFamily=FONT, textAlign=align, verticalAlign=valign,
              containerId=container["id"] if container else None,
              lineHeight=LINE_H, baseline=round(h - size * 0.25), strokeWidth=1)
    if container:
        container["boundElements"].append({"type": "text", "id": t["id"]})
    return t


def box(x, y, w, h, label="", cat="host", size=18, valign="middle", dashed=False,
        stroke_w=2):
    bg, stroke = PALETTE[cat]
    r = _base("rectangle", x, y, w, h, stroke, bg,
              strokeStyle="dashed" if dashed else "solid", strokeWidth=stroke_w,
              roundness={"type": 3} if cat not in ("frame",) else None)
    if label:
        lines = label.split("\n")
        th = len(lines) * size * LINE_H
        tw = max(len(l) for l in lines) * size * CHAR_W
        ty = y + (h - th) / 2 if valign == "middle" else y + 8
        text(x + (w - tw) / 2, ty, label, size, stroke if cat != "frame" else "#1e1e1e",
             "center", r, valign)
    return r


def frame(x, y, w, h, title, header_cat):
    """A titled panel: outer border plus a filled header strip."""
    box(x, y, w, h, cat="frame")
    bg, stroke = PALETTE[header_cat]
    hdr = _base("rectangle", x, y, w, 44, "#1e1e1e", bg)
    text(0, y + 44 / 2 - 22 * LINE_H / 2, title, 22, "#1e1e1e", "center",
         hdr, "middle", cx=x + w / 2)


def arrow(x1, y1, x2, y2, color="#1e1e1e", both=False, dashed=False, pts=None):
    pts = pts or [(0, 0), (x2 - x1, y2 - y1)]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    _base("arrow", x1, y1, max(xs) - min(xs), max(ys) - min(ys), color,
          points=[list(p) for p in pts], lastCommittedPoint=None,
          startBinding=None, endBinding=None,
          startArrowhead="arrow" if both else None, endArrowhead="arrow",
          strokeStyle="dashed" if dashed else "solid", roughness=0,
          roundness={"type": 2})


def line(x1, y1, x2, y2, color="#1e1e1e"):
    _base("line", x1, y1, abs(x2 - x1), abs(y2 - y1), color,
          points=[[0, 0], [x2 - x1, y2 - y1]], lastCommittedPoint=None,
          startBinding=None, endBinding=None, startArrowhead=None,
          endArrowhead=None, roughness=0)


# ================================================================ left: GPU
L = 0
box(L, 0, 780, 64, "Host  ·  cocotb testbench\nloads memories, writes thread_count, starts kernel",
    "host", 16)
arrow(390, 64, 390, 172)

frame(L, 110, 780, 574, "GPU", "host")
box(L + 20, 174, 740, 64, "Device Control Register\nthread_count", "control", 18)
arrow(390, 238, 390, 256)
box(L + 20, 258, 740, 80, "Dispatcher\nsplits threads into blocks of 4, sends each to a free core",
    "control", 18)
arrow(200, 338, 200, 356)
arrow(580, 338, 580, 356)
box(L + 20, 358, 360, 130, "Compute Core 0\nruns 1 block\n(4 threads)", "compute", 20)
box(L + 400, 358, 360, 130, "Compute Core 1\nruns 1 block\n(4 threads)", "compute", 20)
box(L + 20, 508, 740, 56, "Cache  (not built yet)", "future", 18, dashed=True)
box(L + 20, 584, 360, 80, "Program Memory Controller\n2 fetchers → 1 channel", "access", 16)
box(L + 400, 584, 360, 80, "Data Memory Controller\n8 LSUs → 4 channels", "access", 16)

arrow(200, 664, 200, 806, PALETTE["access"][1], both=True)
text(210, 724, "1 channel", 14, PALETTE["access"][1])
arrow(580, 664, 580, 806, PALETTE["access"][1], both=True)
text(590, 724, "4 channels", 14, PALETTE["access"][1])

frame(L, 744, 780, 220, "Global Memory  (simulated in testbench)", "global")
box(L + 20, 808, 360, 136, "Program Memory\n256 × 16-bit\nread-only", "global", 20)
box(L + 400, 808, 360, 136, "Data Memory\n256 × 8-bit\nread / write", "global", 20)

# ============================================================ right: core
R = 860
frame(R, 0, 860, 810, "Compute Core  (×2)", "compute")

# Scheduler with the six-stage pipeline inside it
box(R + 20, 64, 820, 140, "Scheduler", "control", 20, valign="top")
stages = ["FETCH", "DECODE", "REQUEST", "WAIT", "EXECUTE", "UPDATE"]
sw, gap = 112, 24
sx = R + 20 + (820 - (6 * sw + 5 * gap)) / 2
for i, s in enumerate(stages):
    box(sx + i * (sw + gap), 108, sw, 44, s, "stage", 15, stroke_w=1)
    if i:
        arrow(sx + i * (sw + gap) - gap + 2, 130, sx + i * (sw + gap) - 2, 130,
              PALETTE["stage"][1])
text(0, 166, "repeat until every thread reaches RET", 14, PALETTE["control"][1],
     cx=R + 430)

arrow(R + 220, 204, R + 220, 222)
box(R + 20, 224, 400, 64, "Fetcher\nPC → instruction (via PMC)", "access", 16)
arrow(R + 420, 256, R + 438, 256)
box(R + 440, 224, 400, 64, "Decoder\ninstruction → control signals", "control", 16)

# Control bus fanning out from the decoder to every thread
line(R + 640, 288, R + 640, 318)
lane_w, lane_gap = 190, 20
first, last = R + 20 + 47, R + 20 + 3 * (lane_w + lane_gap) + 142
line(first, 318, last, 318)

for t in range(4):
    lx = R + 20 + t * (lane_w + lane_gap)
    box(lx, 336, lane_w, 384, cat="future", dashed=True, stroke_w=1)
    arrow(lx + 47, 318, lx + 47, 358)
    arrow(lx + 142, 318, lx + 142, 358)
    box(lx + 10, 360, 75, 56, "ALU", "compute", 18)
    box(lx + 105, 360, 75, 56, "PC\n+NZP", "local", 15)
    arrow(lx + 86, 388, lx + 104, 388, PALETTE["compute"][1])
    arrow(lx + 47, 418, lx + 47, 444, PALETTE["compute"][1], both=True)
    box(lx + 10, 446, 170, 150,
        "Registers\nR0–R12   rw\nR13 blockIdx\nR14 blockDim\nR15 threadIdx", "local", 15)
    arrow(lx + 95, 598, lx + 95, 624, PALETTE["access"][1], both=True)
    box(lx + 10, 626, 170, 50, "LSU", "access", 18)
    text(lx + 10, 690, f"thread {t}", 14, "#868e96")
    arrow(lx + 95, 678, lx + 95, 738, PALETTE["access"][1])

box(R + 20, 740, 820, 50, "→ Data Memory Controller  (4 LSUs per core, 4 shared channels)",
    "access", 16)

# ================================================================== key
frame(R, 850, 860, 140, "Key", "host")
items = [("control", "Control"), ("compute", "Compute"), ("local", "Thread-local state"),
         ("access", "Memory access"), ("global", "Global memory"), ("host", "Host"),
         ("future", "Not built yet")]
for i, (cat, name) in enumerate(items):
    col, row = i % 4, i // 4
    x, y = R + 24 + (0, 180, 360, 600)[col], 912 + row * 40
    box(x, y, 26, 26, cat=cat, dashed=(cat == "future"))
    text(x + 36, y + 3, name, 16)

doc = {
    "type": "excalidraw", "version": 2, "source": "beyond-tinygpu/docs/gen_architecture.py",
    "elements": elements,
    "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
    "files": {},
}
out = Path(__file__).with_name("architecture.excalidraw")
out.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
print(f"wrote {out} ({len(elements)} elements)")
