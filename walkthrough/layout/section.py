# The 3D window for the page, as solid pieces, each in two versions: the whole 16 x 9 um window ("full")
# and the half behind a cut line through one NMOS transistor of the flip-flop ("cut"), so the cut faces are real faces.
import gdstk, json, numpy as np, collections
from common import ASSETS, WORK, base
B = base("two-warps")
w = json.load(open(WORK / "window.json"))
wx0, wy0, wx1, wy1 = w["window"]
fx0, fy0, fx1, fy1 = w["target"]["box"]
L = {"nwell": (64, 20), "diff": (65, 20), "tap": (65, 44), "poly": (66, 20), "licon": (66, 44), "li1": (67, 20), "mcon": (67, 44),
     "met1": (68, 20), "via1": (68, 44), "met2": (69, 20), "via2": (69, 44), "met3": (70, 20), "via3": (70, 44), "met4": (71, 20),
     "nsdm": (93, 44), "psdm": (94, 20)}
inv = {v: k for k, v in L.items()}
lib = gdstk.read_gds(B + ".gds"); top = lib.top_level()[0]
P = collections.defaultdict(list)
for p in top.get_polygons():
    k = (p.layer, p.datatype)
    if k not in inv: continue
    (a0, b0), (a1, b1) = p.bounding_box()
    if a1 < wx0 - 1 or a0 > wx1 + 1 or b1 < wy0 - 1 or b0 > wy1 + 1: continue
    P[inv[k]].append(p)
rect = lambda x0, y0, x1, y1: gdstk.rectangle((x0, y0), (x1, y1))
WIN = rect(wx0, wy0, wx1, wy1)
AND = lambda a, b: gdstk.boolean(a, b, "and") if a and b else []
NOT = lambda a, b: gdstk.boolean(a, b, "not") if a else []
OR = lambda a, b: gdstk.boolean(a, b, "or") if (a or b) else []
for k in list(P): P[k] = AND(P[k], [WIN])
active = OR(P["diff"], P["tap"])
nwell = P["nwell"]
gates = AND(P["poly"], P["diff"])
# the transistor to cut through: an NMOS gate of the flip-flop near its middle
fb = [rect(fx0, fy0, fx1, fy1)]
ngates = [g for g in AND(gates, fb) if not gdstk.inside([g.points.mean(0)], nwell)[0]]
pgates = [g for g in AND(gates, fb) if gdstk.inside([g.points.mean(0)], nwell)[0]]
mid = (fx0 + fx1) / 2
T = min(ngates, key=lambda g: abs(g.points[:, 0].mean() - mid))
tb = T.bounding_box()
ycut = round(float((tb[0][1] + tb[1][1]) / 2), 3)
print("transistor", tb, "cut at y =", ycut, "nmos", len(ngates), "pmos", len(pgates))
sd = NOT(P["diff"], P["poly"])
pieces = {
  "pregion": NOT([WIN], nwell), "nwell": nwell,
  "act_n": AND(active, nwell), "act_p": NOT(active, nwell), "sti": NOT([WIN], active),
  "nplus": AND(sd, P["nsdm"]), "pplus": AND(sd, P["psdm"]),
  "ntap": AND(P["tap"], P["nsdm"]), "ptap": AND(P["tap"], P["psdm"]),
  "gate": gates, "poly": P["poly"],
}
for k in ["licon", "li1", "mcon", "met1", "via1", "met2", "via2", "met3", "via3", "met4"]: pieces[k] = P[k]
CUT = [rect(wx0, ycut, wx1, wy1)]
rel = lambda ps: [np.round(p.points - (wx0, wy0), 4).tolist() for p in ps]
out = {"window": w["window"], "ycut": ycut - wy0, "full": {}, "cut": {}}
for k, ps in pieces.items():
    out["full"][k] = rel(ps); out["cut"][k] = rel(AND(ps, CUT))
    print(k, len(ps), len(out["cut"][k]))
rb = lambda b: [round(b[0][0] - wx0, 4), round(b[0][1] - wy0, 4), round(b[1][0] - wx0, 4), round(b[1][1] - wy0, 4)]
out["transistor"] = rb(tb)
out["flop"] = [fx0 - wx0, fy0 - wy0, fx1 - wx0, fy1 - wy0]
out["flop_gates"] = {"nmos": [rb(g.bounding_box()) for g in ngates], "pmos": [rb(g.bounding_box()) for g in pgates]}
out["cells"] = [{**c, "box": [c["box"][0] - wx0, c["box"][1] - wy0, c["box"][2] - wx0, c["box"][3] - wy0]} for c in w["cells"]]
out["target"] = w["target"]
json.dump(out, open(ASSETS / "section.json", "w"))
