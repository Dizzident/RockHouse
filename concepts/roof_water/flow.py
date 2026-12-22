"""Step 3: can the joints carry the water? Rain sheet on the longest slope against the 3/8 in side slot, the gutter and the weep; and the wind that supplies each lift.
  uv run python concepts/roof_water/flow.py  -> out/roof_water/flow.json"""
import json, math, sys
from pathlib import Path
R_ = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R_))
from rockhouse.model import House
h = House(); c, s = math.cos(h.pitch), math.sin(h.pitch); I = .0254; ye = h.roof_zones[1][2]; run = (h.D / 2 - ye) * .3048; O = {}
def film(q): return (3 * 1.3e-6 * q / (9.81 * s)) ** (1 / 3)                       # laminar sheet, m2/s per m
def mann(b, d, S, n=.016): A = b * d; return A * (A / (b + 2 * d)) ** (2 / 3) * math.sqrt(S) / n * 1000        # l/s
for mmh in (100, 200, 300):
    Q = mmh / 3.6e6 * run; O[f"{mmh} mm/h"] = dict(sheet_l_s_per_bar=round(Q * .9144 * 1000, 2), sheet_mm=round(film(Q) * 1000, 2), falls_straight_into_one_side_slot_l_s=round(Q * .375 * I * 1000 * 1, 4))
O["side slot, water 10 mm deep, l/s"] = round(mann(.375 * I, .010, s), 2)
O["gutter 1 in deep, l/s"] = round(mann(I, I, s), 2); O["gutter 2 in deep, l/s"] = round(mann(I, 2 * I, s), 2); O["weep 1.5 x 3/8 in, l/s"] = round(.6 * 1.5 * I * .375 * I * math.sqrt(2 * 9.81 * .375 * I / 2) * 1000, 3)
O["wind (m/s, km/h) whose full stagnation pressure lifts water this high"] = {f"{mm} mm": [round(v := math.sqrt(2 * 9.81 * mm / 1.29), 1), round(v * 3.6)] for mm in (12.5, 13.4, 16, 31, 43, 80)}
g = 1.4 * h.p["climate"]["q50"] * 2 / 9.81 * 1000; O["design gust mm"] = round(g); O["share of the design gust each lift stands"] = {f"{mm} mm": round(mm / g, 2) for mm in (12.5, 13.4, 16, 31, 43, 80)}
(R_ / "out/roof_water/flow.json").write_text(json.dumps(O, indent=1)); print(json.dumps(O, indent=1))
