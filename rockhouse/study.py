"""v2 design study: which shape and structure give the most finished floor per dollar while the stone still stands
with every piece of steel gone.

  uv run python -m rockhouse.study      -> out/v2/study.json and a table of the best options

Each option changes params.yaml in memory (depth, wing length, pitch, buttress depth, sandstone thickness, rib size),
then runs every check in rockhouse.calcs. An option is kept only if all stone, foundation, seismic, water and durability
checks pass and the stone-only wing rib is at least as safe as v1's (geometric factor and earthquake push). Floor-beam
steel is left out here: v2 sizes its floors in the detailed design (mid-depth supports in the wings).

Cost: v1's bill (out/v1/bill.json) with each kind of stone scaled to the option's volume, floor areas from the layout
rules below, then rockhouse.cost.price, mid case. Floor areas use v2's layout rules for every option, v1 included:
H gallery on the second floor, finished attic, the same finished share of the basement as v1."""
import copy
import json
import math
import itertools
from multiprocessing import Pool
import yaml
from .model import House, ROOT
from .calcs.checks import quantities, run
from .calcs.thrust import Arch
from .cost import price

BASE = yaml.safe_load((ROOT / "params.yaml").read_text())
V1 = json.loads((ROOT / "out/v1/bill.json").read_text())
FLOOR_STEEL = ("Second floor beam", "Main floor beam", "Attic floor beam", "Gallery girder")
KIND = {"sandstone_walls": ["sandstone_wall", "footing"], "ribs": ["sandstone_rib"], "planks": ["sandstone_plank"],
        "roof_granite": ["granite_roof", "granite_eave", "granite_verge", "granite_ridge"], "wall_granite": ["granite_wall", "granite_sill"],
        "pier_granite": ["granite_pier"]}


def params(D=36, wing=36, hall=36, pitch=50, pier=7, ts=2.5, leaf=13, apex=8, spring=27, ctrl=None):
    p = copy.deepcopy(BASE); cw = p["plan"]["cross_wall"]; L = 2 * wing + hall + 2 * cw
    p["plan"].update(depth=D, length=L, wing=wing, hall=hall); p["roof"]["pitch_deg"] = pitch; p["pier"]["depth"] = pier; p["wall"]["sandstone"] = ts
    p["rib"].update(leaf_in=leaf, apex_depth=apex, spring_z=spring,
                    control=list(ctrl) if ctrl else [4 * D / 36, 27 + 14 * D / 36 * math.tan(math.radians(pitch)) / math.tan(math.radians(50))])
    n = max(2, round(wing / 9)); s = wing / n
    p["grid_x"] = sorted({round(i * s, 2) for i in range(n)} | {wing + 1, L - wing - 1} | {round(L - i * s, 2) for i in range(n)}
                         | {round(wing + cw + hall * k / 3, 2) for k in (1, 2)})
    return p


def rib(h, trib, depth, win):
    """(geometric safety factor, largest sideways acceleration in g) of one rib with no steel."""
    a = Arch(h, trib, depth, 7, win=win)
    if a.solve(1.0).status != 0: return 0.0, 0.0
    g, _ = a.gsf(); lo, hi = 0.0, 0.6
    for _ in range(9):
        m = (lo + hi) / 2
        if Arch(h, trib, depth, 7, win=win, ah=m).solve(1.0).status == 0: lo = m
        else: hi = m
    return g, lo


def floors(h, attic=True):
    """Finished and unfinished ft2 by the v2 layout rules. 6% of each floor goes to partitions."""
    f, cw, D = h.fin, h.p["plan"]["cross_wall"], h.D; wing, hall = h.p["plan"]["wing"], h.p["plan"]["hall"]; e = .94
    wings = 2 * (wing - 2 * f) * (D - 2 * f); hl = (hall - 2 * f) * (D - 2 * f); g = 6
    gallery = 2 * g * (D - 2 * f) + g * (hall - 2 * f - 2 * g)
    knee = h.p["roof"]["plank_z0"] - h.lv["attic"]
    att = (wings + hl - 150) if attic and knee >= 7 else 0
    base = wings + hl; fin = e * (wings + hl + wings + gallery + att + .36 * base)
    return {"main:finished": e * (wings + hl), "second:finished": e * (wings + gallery), "attic:finished": e * att,
            "basement:finished": e * .36 * base, "basement:unfinished": e * .64 * base}


def bill(h, q, q1, attic=True):
    b = copy.deepcopy(V1); r = {k: q[k] / q1[k] for k in KIND}
    for t in b["pieces"]:
        for k, kinds in KIND.items():
            if t["kind"] in kinds: t["count"] *= r[k]
    s = h.D / 36; b["steel_ft3"] *= s * s * h.L / 112 * (1.25 if attic else 1)
    b["floor_ft2"] = floors(h, attic); fp = (h.L + 2 * h.tw + 2) * (h.D + 2 * h.tw + 2) / V1["footprint_ft2"]
    b["soil_ft3"] *= fp; b["rock_ft3"] *= fp; b["glazing_ft2"] *= h.L / 112; b["glazing_ft2"] += 500 if attic else 0
    return b


Q1 = quantities(House())


def evaluate(kw):
    h = House(p=params(**kw)); C = run(h); bad = [c.item for c in C if not c.ok and c.group != "Steel"]
    g, a = rib(h, h.bays[0], h.p["pier"]["depth"], .35)
    clear = next((y for y in [i / 4 for i in range(80)] if h.rib_intrados(y) >= h.lv["attic"] + 7), 99)
    q = quantities(h); b = bill(h, q, Q1); m = price(b, "mid"); lo = price(b, "low"); hi = price(b, "high")
    return dict(kw=kw, ok=not bad, bad=bad, gsf=g, quake=a, rib_clear=clear, ridge=h.ridge, L=h.L, stone_ft3=sum(v for k, v in q.items() if k != "roof_area"),
                finished=m["finished_ft2"], mid=m["total"], low=lo["total"], high=hi["total"], per_ft2=m["per_ft2"], q=q)


def main():
    grid = [dict(D=D, wing=w, pitch=p, pier=d, ts=t, apex=a, spring=sp, ctrl=c) for D, w, p, d, t, a, sp, c in itertools.product(
        (42, 46, 50, 54), (30, 33, 36), (45, 50), (7, 9, 11), (2.0, 2.5), (12, 16), (20, 23, 26), ((8, 48), (12, 54), (16, 60)))]
    with Pool(14) as P: R = P.map(evaluate, grid, chunksize=4)
    v1 = evaluate(dict()); v1g, v1a = v1["gsf"], v1["quake"]
    for r in R: r["pass"] = r["ok"] and r["gsf"] >= v1g - .005 and r["quake"] >= v1a - .002
    out = ROOT / "out/v2"; out.mkdir(parents=True, exist_ok=True); json.dump(dict(v1=v1, options=R), open(out / "study.json", "w"), indent=1, default=float)
    print(f"v1 (v2 layout rules): ${v1['mid'] / 1e6:.1f}M mid, {v1['finished']:.0f} ft2, ${v1['per_ft2']:,.0f}/ft2, gsf {v1g:.2f}, {v1a:.3f} g")
    ok = sorted([r for r in R if r["pass"]], key=lambda r: r["per_ft2"])
    print(len(ok), "of", len(R), "pass")
    for r in ok[:15]:
        print(f"{r['kw']}  ${r['mid'] / 1e6:5.1f}M mid ({r['low'] / 1e6:.1f}-{r['high'] / 1e6:.1f})  {r['finished']:6.0f} ft2  ${r['per_ft2']:,.0f}/ft2  "
              f"stone {r['stone_ft3'] / 1e3:.0f}k  gsf {r['gsf']:.2f} {r['quake']:.3f}g  ridge {r['ridge']:.1f}  rib clear {r['rib_clear']:.1f} ft")


if __name__ == "__main__": main()
