"""Quantities and price of the three small buildings. Stone by v3's quant.py and v2's price code and book (kit/costs.yaml); what stands inside is counted line by line at the project's
rates where there is one and at a planning figure where there is none (ASSUMED below). 2025 Canadian dollars with the project's markups; no HST, no land.
`python concepts/small_building/price.py`   writes out/small_building/price.json"""
import json, math
import numpy as np, yaml
import shell as SH
from shell import B, M_, F, ROOT, OUT
import quant as Q
from rockhouse import cost as K
F2, F3 = F * F, F ** 3; X3, XH = Q.X3, Q.XH; LINE = Q.LINE
# planning figures with no line in the price books: [low, high] in C$. None has a quote.
ASSUMED = {
    "crane to the site and back, access, protection of the ground": [3000, 12000],
    "clearing and cleaning the rock, setting out": [2000, 8000],
    "props for the lintels, bracing until the roof is on": [2000, 8000],
    "wood stove, set, with its hearth": [4000, 12000],
    "electricity from the house: feed, small panel, outlets": [4000, 12000],
    "lights": [1000, 4000],
    "kitchenette: oak cabinets, sink, two-burner cooktop, small refrigerator": [12000, 35000],
    "hot water tank": [2000, 6000],
    "fresh-air unit (small heat-recovery ventilator), ducts, bath fan": [4000, 10000],
    "electric back-up heat": [1500, 5000],
    "water, drain and power lines to the house: trenches in rock, pumps": [15000, 50000],
}


def stones(h, name):
    q = Q.Quant.__new__(Q.Quant); q.__dict__.update(h=h, sawn=False, brackets=0); q.stones(); q.P = [p for p in q.P if p["count"]]
    if name.startswith("A"): q.P = [p for p in q.P if p["name"] != "sill or threshold"]        # the foot course under the opening is the threshold; there is no window
    q.n = sum(p["count"] for p in q.P); q.ft3 = sum(p["count"] * p["ft3"] for p in q.P); return q


def sig(m):
    b = m.bounding_box(); return (round(m.volume(), 1), round(m.surface_area()), tuple(sorted(round(b[i + 3] - b[i], 1) for i in range(3))))


def v3_shapes():
    h = B.House(); return {sig(p["m"]) for p in h.S}


def areas(name, h):
    d = SH.DESIGNS[name]; wx, dy = (d["bay"] - 1) * M_, (d["D"] - 2) * M_; O = h.open
    op = [(o, True) for o in O["S"][0]] + [(o, False) for o in O["N"][0]] + [(o, False) for i in (0, 1) for o in O["walls"][i]]
    hole = sum((o[1] - o[0]) * M_ * (min(o[3], h.head) - o[2]) for o, _ in op)
    floor = (wx - 2 * LINE) * (dy - 2 * LINE); gables = h.D * h.nr * h.c      # both, as v3 counts them
    walls = 2 * (wx + dy) * h.head + gables - hole; roof = 2 * (dy / 2) * math.sqrt(2) * wx
    return dict(wx=wx, dy=dy, floor=floor, walls=walls, roof=roof, glass=max(0, hole - 18), stone_floor=wx * dy, loft=(wx - 2 * LINE) * 7.0 if name == "C" else 0.)


def lines(name, h, a, v):
    """Everything that is not the stones: {group: {line: $}}. v(e): a [low, high] pair or a price-book entry -> the scenario's figure."""
    A = {k: v(e) for k, e in ASSUMED.items()}; take = lambda *k: {q: A[q] for q in k}; C = K.COST; s = C["services"]
    g = {"site": take("crane to the site and back, access, protection of the ground", "clearing and cleaning the rock, setting out"), "stone: temporary works": take("props for the lintels, bracing until the roof is on"),
         "proof": {"roof slabs loaded at the quarry, a shaking test at small size, engineer's report": v(XH["proof"])}}
    if name.startswith("A"):
        g["floor"] = {"stone flags on gravel inside": a["stone_floor"] * F2 * v(XH["terrace_m2"]), "gravel fill under the flags, 0.6 m": a["stone_floor"] * F2 * .6 * v(C["gravel_m3"])}; return g
    m2 = F2; inside = a["walls"] + a["roof"]
    g["insulation"] = {"insulated lining of walls and roof, drained and replaceable": inside * m2 * v(XH["lining_m2"]), "underlay below the roof slabs": a["roof"] * m2 * v(XH["underlay_m2"]), "insulated floor on the rock": a["stone_floor"] * v(XH["ground_floor_ft2"])}
    g["finishes"] = {"studs of the lining": inside * m2 * v(XH["fitout"]["studs_m2"]), "light oak boards on walls and roof": inside * v(XH["fitout"]["floor_ft2"]), "floor finish": a["floor"] * v(XH["fitout"]["floor_ft2"]),
                     "oak trim, brushed silver fittings": a["floor"] * v(XH["fitout"]["trim_ft2"])}
    g["windows and door"] = {"triple glazing in frames": a["glass"] * v(C["glazing_ft2"]), "laminated outer pane (hail)": a["glass"] * v(C["glazing_hail_ft2"]), "insulated oak door": v(XH["side_door"])}
    g["heat and power"] = {**take("wood stove, set, with its hearth", "electricity from the house: feed, small panel, outlets", "lights"), "granite chimney over a gable": v(XH["chimney"]), "insulated flue liner, 6 m": 6 * v(s["liner_m"])}
    if name == "C":
        g["kitchen and shower room"] = {**take("kitchenette: oak cabinets, sink, two-burner cooktop, small refrigerator", "hot water tank"), "shower room: stone and glass, vanity (price book's bathroom)": v(X3["fitout"]["bath"]),
                                        "rough-in, 3 fixtures": 3 * v(s["plumbing_fixture"]), "3 fixtures and fittings": 3 * v(s["fixture_fitout"]), "trunk pipe inside, 15 m": 15 * v(s["trunk_m"])}
        g["heat and power"] |= take("fresh-air unit (small heat-recovery ventilator), ducts, bath fan", "electric back-up heat")
        g["sleeping loft"] = {"oak loft deck and beams": a["loft"] * v(X3["fitout"]["loft_ft2"]), "ladder": v(C["kitchen"]["ladder"]), "guard": a["wx"] * v(XH["guards_ft"])}
        g["connection to the house"] = take("water, drain and power lines to the house: trenches in rock, pumps")
    return g


def strip(p, sc, v):
    """One strip, from a rejected block: the stone and its freight, its sawn faces, two saw passes, its split outer face, its setting."""
    C = K.COST["stone_handling"]; i = K.SC[sc]; raw = K.STONES["stones"]["grey_granite_reclaimed"]; y, pr = (np.mean(raw["yield"]), np.mean(raw["price"])) if sc == "mid" else (raw["yield"][i], raw["price"][i])
    rate = lambda k: sum(C[k]["v"]["granite"]) / 2 if sc == "mid" else C[k]["v"]["granite"][i]; S = C["setting"]; X = lambda e: sum(e) / 2 if sc == "mid" else e[i]
    b = p["m"].bounding_box(); vol = p["m"].volume() * F3; t = vol * 26.5 / 9.81; face = (b[3] - b[0]) * (b[5] - b[2]) * F2
    return vol / y * pr + t * v(C["freight_t"]) + (p["m"].surface_area() * F2 - face) * rate("sawn_m2") + face * rate("split_m2") + 2 * rate("pass") + X(S["crew_h"]) * (X(S["h_piece"]) + X(S["h_tonne"]) * t)


def price(name, sc="mid", first=True, reject_roof=False, q=None):
    h = SH.build(name); q = q or stones(h, name); i = K.SC[sc]; C = K.mean(K.COST) if sc == "mid" else K.COST; X = lambda e: sum(e) / 2 if sc == "mid" else e[i]
    def v(e): e = e["v"] if isinstance(e, dict) else e; return X(e) if isinstance(e, list) else e
    P = [{**p, "reject": True} if reject_roof and p["kind"] == "granite_roof" else p for p in q.P]; foot = h.N * h.D * M_ + 2 * (h.X[-1] - h.X[0] + M_) * M_
    bill = dict(version=name, pieces=P, lime_bed_m2=q.bed, footing_pad_m3=foot * F2 * .075, steel_ft3=0, steel_floor_ft3=0, stone_roof=dict(frame=0, gable_ties=0), floor_ft2={"all:finished": 1.}, glazing_ft2=0, ext_doors=0, int_doors=0, soil_ft3=0, rock_ft3=0)
    r = K.price(bill, sc, dict(skin="grey_granite", backing="quartz_sandstone"), K.COST); G = {k: dict(d) for k, d in r["groups"].items() if k.startswith("stone")}; [d.pop("honed face", 0) for k, d in G.items() if k.startswith("stone: skin")]
    G.pop("stone: temporary works", None)
    raw = K.STONES["stones"]["grey_granite_reclaimed" if reject_roof else "grey_granite"]; y, pr = (np.mean(raw["yield"]), np.mean(raw["price"])) if sc == "mid" else (raw["yield"][i], raw["price"][i])
    G.setdefault("stone: long slabs", {})["extra for slabs over 15 ft"] = q.long * F3 / y * pr * v(XH["long_slab"])
    if not first:
        for d in G.values(): d.pop("programs and jigs", None); d.pop("trial mixes, frost and healing tests", None)
    G["stone: eave strips"] = {"granite strips that close the slot under the eaves": sum(strip(p, sc, v) for p in SH.eaves(h, name))}
    work = sum(sum(d.values()) for d in G.values()); G["stone: temporary works"] = {"scaffold, crane standing, protection": work * v(C["stone_handling"]["temporary"])}
    a = areas(name, h)
    for k, d in lines(name, h, a, v).items():
        if first or k != "proof": G.setdefault(k, {}).update(d)
    direct = sum(sum(d.values()) for d in G.values()); tot = direct
    for k, e in C["markups"].items(): tot *= 1 + v(e)
    return dict(total=tot, direct=direct, markup=tot / direct, stone=sum(sum(d.values()) for k, d in G.items() if k.startswith("stone")), groups=G)


def amounts(name):
    h = SH.build(name); q = stones(h, name); S = K.COST["stone_handling"]["setting"]; rho = 26.5 * 1000 / 9.81; E = SH.eaves(h, name)
    t = [(p["count"], p["ft3"] * F3 * rho / 1000) for p in q.P] + [(1, p["m"].volume() * F3 * rho / 1000) for p in E]
    hours = lambda i: sum(n * (S["h_hand"][i] if m * 1000 <= S["hand_kg"] else S["h_piece"][i] + S["h_tonne"][i] * m) for n, m in t)
    V = v3_shapes(); own = {(round(p["m"].volume(), 1)) for p in h.S}
    shapes = [p for p in q.P if "shape_of" not in p]
    mine = {}                                                  # one solid per shape of the stones themselves
    for p in h.S: mine.setdefault(sig(p["m"]), []).append(p)
    return dict(stones=int(q.n) + len(E), eave_strips=len(E), shapes=len(shapes) + len({round(p["m"].volume(), 2) for p in E}), solid_shapes=len(mine), v3_shapes=sum(s in V for s in mine), stones_of_v3_shape=sum(len(L) for s, L in mine.items() if s in V), solid_stones=len(h.S),
                new=sorted({f"{L[0]['kind']} {' x '.join(map(str, s[2]))} ft" for s, L in mine.items() if s not in V}), tonnes=sum(n * m for n, m in t), heaviest=max(m for _, m in t),
                crew_hours=[hours(0), (hours(0) + hours(1)) / 2, hours(1)], days=[hours(0) / 8, (hours(0) + hours(1)) / 16, hours(1) / 8],
                longest_slab_ft=max(p["m"].bounding_box()[3] - p["m"].bounding_box()[0] for p in h.S if p["kind"] in ("slab", "ridge")), areas=areas(name, h))


if __name__ == "__main__":
    out = {}
    for n in SH.DESIGNS:
        m = amounts(n); R = {f"{sc}_{'first' if f else 'repeat'}": price(n, sc, f) for sc in ("low", "mid", "high") for f in (True, False)}; R["mid_first_reject_roof"] = price(n, "mid", True, True); R["mid_repeat_reject_roof"] = price(n, "mid", False, True)
        out[n] = dict(amounts=m, price=R)
        print(f"\n== {n} {SH.NAMES[n]}: {m['stones']} stones, {m['shapes']} shapes ({m['v3_shapes']} of {m['solid_shapes']} solid shapes are v3's, {m['stones_of_v3_shape']} of {m['solid_stones']} stones), {m['tonnes']:.0f} t, heaviest {m['heaviest']:.2f} t, {m['days'][1]:.1f} crew-days ({m['days'][0]:.1f}-{m['days'][2]:.1f}), slab {m['longest_slab_ft']:.1f} ft")
        print("   new shapes:", m["new"])
        for k in ("first", "repeat"): print(f"   {k:6s} " + " / ".join(f"{R[f'{sc}_{k}']['total'] / 1e3:,.0f}k" for sc in ("low", "mid", "high")) + f"   reject roof mid {R[f'mid_{k}_reject_roof']['total'] / 1e3:,.0f}k")
        for g, d in R["mid_first"]["groups"].items():
            if sum(d.values()) > 0: print(f"      {g:34s} {sum(d.values()) / 1e3:6.1f}k  " + ", ".join(f"{a} {b / 1e3:.1f}" for a, b in d.items() if b > 500))
    (OUT / "price.json").write_text(json.dumps(out, indent=1))
