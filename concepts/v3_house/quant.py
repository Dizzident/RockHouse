"""v3 house: quantities and price from its own stones and its own plan, by v2's price book and code (kit/costs.yaml, rockhouse.cost) plus kit/costs_v3_house.yaml for what v2 never had. The plant is sized by v2's methods (plant.py).
python concepts/v3_house/quant.py "dict()" ...     one line for each variant of the house; `full` prints every line of the first; `counted` prices its fit-out room by room beside v2's flat rate"""
import copy, math, sys
import numpy as np, yaml
from shapely.geometry import box
from shapely.ops import unary_union
from blocks import BEST, DEEP, FRONT, House, ROOT, SETBACK, F, M_
from rockhouse import cost as K
from rockhouse.bill import cuts, shape
import geometry as g, plan as PL, plant
F2, F3 = F * F, F ** 3; X3 = yaml.safe_load((ROOT / "kit/costs_v3.yaml").read_text()); XH = yaml.safe_load((ROOT / "kit/costs_v3_house.yaml").read_text())
LINE = .85                                                      # ft: gap, insulation and finish inside an outer wall
SILL = dict(v=2 * M_ * 1.45 * .35, A=2 * 2 * M_ * 1.45 + 2 * .35 * (2 * M_ + 1.45))      # one shape of sill and threshold, 2 modules long, sloped, with a drip


def book(kwh):
    """v2's prices, with the plant of a house this size (kit/costs_v3.yaml); the trenches to well, septic bed and road are v2's; the battery's pad and installation in proportion to its size."""
    C = copy.deepcopy(K.COST); s = XH["battery_small"]; f = min(1, max(0, (kwh - s["kwh"]) / (2605 - s["kwh"])))
    for k, e in X3["services"].items(): C["services"][k] = e if k != "site_trench" else C["services"][k]
    for k in ("pad_fire", "install"): C["services"]["battery"][k]["v"] = [a + f * (b - a) for a, b in zip(s[k], C["services"]["battery"][k]["v"])]
    return C


class Quant:
    """h: House. beds, baths, fixtures, doors: the programme. void: depth of the two-storey part of the great hall, ft. attic: share of the attic's 5 ft-high part that is finished. days: how long the battery carries the whole house; 0: three days of the essentials alone.
    fire: the masonry heater, lit twice a day, counted in an outage. sprinklers. sawn: the outer walls sawn and not split. proof: the tests an exemption from the code needs, once for all such houses."""
    def __init__(q, h, beds=5, baths=5.5, fixtures=28, int_doors=len(PL.DOORS), ext_doors=2, glass_doors=3, void=16.2, attic=.9, walls=.045, unfinished=110., terrace=dict(now=910., lined=925., open=888., mirror=928.)[FRONT], switch=(56. + 38.) * (FRONT == "mirror"), flights=2, bridge=.85, sawn=False, days=0, fire=False, sprinklers=True, brackets=60, proof=True):
        q.__dict__.update({k: v for k, v in locals().items() if k != "q"}); q.stones(); q.rooms()

    def stones(q):
        """Every stone by shape. Beds sawn; both faces of the inner walls sawn, those of the outer walls split; ends split but for a sawn margin (0.2). Stones that bend or shed the roof's water are prime, the rest rejects. Saw passes by v2's own count (rockhouse.bill.cuts)."""
        h = q.h; T = {}; q.bed = 0.; q.long = 0.
        for p in h.S:
            FC = g.faces(p["m"]); A = sum(f.area for _, _, f, _, _ in FC); v = p["m"].volume(); b = np.array(p["m"].bounding_box()); d = b[3:] - b[:3]; out = p["part"] in ("S", "N", "W0", f"W{h.N - 1}"); ax = 1 if p["part"] in ("S", "N") else 0; k = p["kind"]
            lev = sum(f.area for n, _, f, _, _ in FC if abs(n[2]) > .9); big = sum(f.area for n, _, f, _, _ in FC if abs(n[ax]) > .95); ends = A - lev - big; prime = k in ("slab", "ridge", "lintel") or max(d) > 4.95
            split = 0 if k in ("slab", "ridge", "lintel", "arch") or q.sawn else (big if out or k == "foot" else 0) + .8 * ends * (k in ("wall", "side", "foot")); nm = "block" if k in ("wall", "side", "foot") else k; key = (nm, p["mat"], prime, out or k == "foot", round(v, 1), round(A, 0))
            if key not in T: T[key] = dict(n=0, v=0., A=0., split=0., f=len(FC), cut=cuts(p["m"]), sh=shape(p["m"]))
            t = T[key]; t["n"] += 1; t["v"] += v; t["A"] += A; t["split"] += split
            if k not in ("slab", "ridge"): q.bed += lev / 2 * F2
            if k in ("slab", "ridge") and d[0] > 15.3: q.long += v                # v2 has planks of 15.2 ft at the plain price
        kerf = lambda k: 2 * (k in ("slab", "ridge"))                    # a slot in each end for the loose strip
        q.P = [dict(kind="granite_roof" if k in ("slab", "ridge") else ("granite" if m == "granite" else "sandstone") + "_wall", name=k, count=t["n"], ft3=t["v"] / t["n"], ft2=t["A"] / t["n"], faces=t["f"], passes=max(6, t["cut"][0]) + kerf(k), positioned=t["cut"][1], run_ft=t["cut"][2], split_ft2=t["split"] / t["n"], reject=not pr, chiral=t["sh"][4] != 0) for (k, m, pr, *_), t in sorted(T.items())]; seen = set()
        nk, ns = 2 * h.nr * h.N, 2 * h.nr * (h.N - 2); more = lambda kind, name, n, v, A, reject=False, faces=6: dict(kind=kind, name=name, count=n, ft3=v, ft2=A, faces=faces, passes=faces, positioned=0, split_ft2=0, reject=reject, chiral=False)
        O = h.open; wide = sum(o[1] - o[0] for s in "SN" for B in O[s] for o in B) + sum(o[1] - o[0] for i in (0, h.N - 1) for o in O["walls"][i]); q.windows = sum(o[2] > 0 for s in "SN" for B in O[s] for o in B) + sum(o[2] > 0 for i in (0, h.N - 1) for o in O["walls"][i])
        q.P += [more("granite_key", "loose key", nk, .25 * .25 * 1.2, 1.3), more("granite_strip", "loose strip in a slab joint", ns, h.w * .33 * .035, 2 * h.w * .33), more("granite_sill", "sill or threshold", math.ceil(wide / 2), SILL["v"], SILL["A"], faces=8), more("sandstone_wall", "block", q.brackets, 2 * M_ ** 3, 10 * M_ ** 2, True)]      # the last: blocks set across the wall as brackets for the floors; what they take beyond the stones they replace
        for p in q.P:                                                       # one program for a shape, whatever its stone and the look of its faces
            key = (round(p["ft3"], 1), round(p["ft2"]))
            if key in seen: p["shape_of"] = "above"
            seen.add(key)
        q.strips = 6 * (len(h.bays) - 1); wide = lambda i: h.X[i + 1] - h.X[i] - h.tw; q.battens = sum(map(wide, range(len(h.bays)))) + 2 * (h.nr - 1) * 2 * wide(0) + 4 * 3 * h.nr * math.hypot(h.r, h.c); q.cuts = 2 * h.nr * (h.N - 2 + 2)       # rain.py: strips on the long walls' heads (three a bay on each side, none over the glazed middle); battens over the ridge and, in the two bays by the gables, behind the slabs' heads and three up the slope in each corner; gutters in the seats of the four inner walls, drips at the two gables
        q.n = sum(p["count"] for p in q.P) + q.strips; q.ft3 = sum(p["count"] * p["ft3"] for p in q.P)

    def rooms(q):
        h = q.h; W = [b - a - (h.tw / 2 if 0 < i else h.tg / 2 + LINE) - (h.tw / 2 if i < len(h.bays) - 1 else h.tg / 2 + LINE) for i, (a, b) in enumerate(zip(h.X, h.X[1:]))]; q.W = W; dep = h.D - 2 * (h.tf + LINE); mid = W[len(W) // 2]; q.ground = sum(W) * dep; q.upper = sum(W) * dep - mid * q.void; q.low = (5 + 1.0 / math.cos(math.atan2(h.c, h.r)) - h.nose) * h.r / h.c; q.loft = sum(W) * (h.D - 2 * q.low)    # where 5 ft of headroom begins under the lined slope
        q.fin = (q.ground + q.upper + q.loft * q.attic) * (1 - q.walls) - q.unfinished; lo, hi = h.X[0] - h.tg / 2, h.X[-1] + h.tg / 2; L = hi - lo; q.L = L; O = h.open; area = lambda o: (o[1] - o[0]) * M_ * (min(o[3], h.head) - o[2]); high = lambda o: (o[1] - o[0]) * M_ * (o[3] - o[2])       # the long walls end at the eaves, the gables go on: the two attic windows count (they did not until 2026-12-25)
        q.panel = {"now": 0., "lined": 24., "open": 24. + 14 / 3 * 18 + 28 / 3 * 1.1, "mirror": 14 / 3 * 18 + 28 / 3 * 1.1 + 2 * 4 * 7.1 - 18 / M_ ** 2 + 24}[h.front] * M_ * M_; q.recess = 2 * (28 - SETBACK) * M_ * h.head * (h.front in DEEP); q.switched = q.switch * M_ * M_;      # insulated oak boards in the glazed openings; the two walls of the set-back front, lined on their other side
        q.glass = sum(area(o) for s in "SN" for B in O[s] for o in B) + sum(high(o) for i in (0, h.N - 1) for o in O["walls"][i]) - q.ext_doors * 18; q.wall = 2 * L * h.head + 2 * (h.D * h.head + h.D * h.nr * h.c / 2) - q.glass + q.recess; q.roof = 2 * h.nr * math.hypot(h.r, h.c) * L; f2 = q.ground * F2
        if tuple(h.bays) == BEST["bays"] and h.DM == BEST["D"]: q.fin, q.unfinished = PL.finished(), PL.area("Plant")                 # the rooms as drawn, wall to wall (the attic where it is over 5 ft high)
        b = (h.N - 2) * F * q.bridge * (2 * h.head + 2 * h.nr * math.hypot(h.r, h.c)); q.reveal = (h.N - 2) * 2 * .35 * F * (2 * h.head + 2 * h.nr * math.hypot(h.r, h.c)); q.UA = dict(walls=q.wall * F2 * .2, roof=q.roof * F2 * .15, glass=((q.glass - q.panel) * .8 + q.panel * .25) * F2, doors=q.ext_doors * 18 * F2 * 1.6, stone_bridges=b); q.UAf = f2 * .16      # bridges: each inner wall runs into the cold outer stone at both ends and along the roof; W/mK from heat.py, sandstone between 2.3 and 3.5 W/mK, the lining carried 0.35 m along the wall
        q.vol = (q.ground * 10.8 + q.ground * 8.6 + q.loft * 9) * F3; q.pl = Z = plant.size(sum(q.UA.values()), q.UAf, q.vol, h.head + 2 * h.nr * h.c / 2 + 1, L, h.D, q.fin * F2, q.beds, q.fixtures * 1.2, days=q.days or 3, fire=q.fire); q.kwh = Z["battery"] if q.days else Z["battery_ess"]; q.kw = Z["kw"]
        q.services = dict(air_barrier_m2=0, humidifier_kg_h=5, makeup_ls=400, co_alarms=8, radon_m2=round(f2), liner_m=13, septic_eca=int(Z["lpd"] > 10000), gshp_kw=Z["gshp"], bore_m=Z["bores"] * Z["bore_m"], bores=Z["bores"], radiant_m2=round(q.fin * F2 * .7), doas_ls=130, fancoils=3, duct_m=100, trunk_m=140, slot_m=14,
                          fixtures=q.fixtures, dhw_tanks=1, well_m=120, septic_lpd=round(Z["lpd"]), bed_fill_m2=round(Z["bed"]), service_a=200, gen_kw=Z["gen"], propane_usg=Z["tank"], vaporizer_kg_h=Z["vaporizer"], ess_kwh=round(q.kwh), ess_kwh_essentials=round(Z["battery_ess"]), pcs_kw=Z["pcs"] if q.days else 12, sleeves=6, chases=3)      # no air barrier here: it is in the lining
        foot = (h.N * h.D * h.tw + 2 * L * h.tf); q.drains = (2 * (L + h.D) + 2 * math.hypot(36, 34)) * F; q.bill = dict(version="v3 house", pieces=q.P, lime_bed_m2=q.bed, footing_pad_m3=foot * F2 * .075, steel_ft3=0, steel_floor_ft3=0, stone_roof=dict(frame=0, gable_ties=0), floor_ft2={"all:finished": q.fin, "all:unfinished": q.unfinished + q.loft * (1 - q.attic)}, services=q.services, glazing_ft2=q.glass, ext_doors=1, kitchen=dict(upper_ft=8, slab_ft2=12), int_doors=q.int_doors, outlet_drain_m=q.drains, soil_ft3=L * h.D * 1.25 * 1.5, rock_ft3=L * h.D * .15 + foot * .5)

    def extras(q, v, C):
        X = XH; h = q.h; raw = K.STONES["stones"]["grey_granite"]; y, pr = (np.mean(raw["yield"]), np.mean(raw["price"])) if q.sc == "mid" else (raw["yield"][q.i], raw["price"][q.i])
        return {"stone: skin (grey_granite)": {"extra for slabs over 13 ft": q.long * F3 / y * pr * v(X["long_slab"])}, "stone: skin (grey_granite_reclaimed)": {"strips that close the eaves": q.strips * v(X["eave_strip"]), "gutters in the seats, drips at the gables": q.cuts * v(X["water_cut"])}, "stone: temporary works": {"arch centres, props, bracing": v(X["props"])}, "floors": {"timber floors, upper": (q.upper + sum(q.W) * h.D * .8) * v(X["timber_floor_ft2"]), "ground floor on the rock": q.ground * v(X["ground_floor_ft2"]), "stone terrace": q.terrace * F2 * v(X["terrace_m2"])},
                "insulation": {"insulated lining of outer walls and roof": ((q.wall + q.roof) * F2 + q.reveal) * v(X["lining_m2"]), "underlay below the roof slabs": q.roof * F2 * v(X["underlay_m2"]), "battens that keep wind out of the laps": q.battens * v(X["battens_ft"])}, "stairs, chimney, porch": {"stairs": q.flights * v(X["stair"]), "guards": 34 * v(X["guards_ft"]), **({"porch": v(X["porch"])} if h.front == "now" else {"oak panels, under the price of glass": q.panel * (v(X["panel_ft2"]) - v(C["glazing_ft2"]) - v(C["glazing_hail_ft2"]))}), **({"set-back front: paving, insulated soffit": 14 * M_ * (28 - SETBACK) * M_ * v(X["recess_ft2"])} if h.front in DEEP else {}), **({"switchable layer inside the windows": q.switched * v(X["switch_ft2"])} if h.front == "mirror" else {})}, "heater": q.heater(v, C), "openings": {"glazed doors to the terrace, over the price of their glass": q.glass_doors * v(X["glass_door"]), "side door": (q.ext_doors - 1) * v(X["side_door"])}, "proof for the building official": {"slabs loaded, a bay tilted and shaken, report": q.proof * v(X["proof"])},
                "sprinklers": {"three storeys, tank and pump": q.sprinklers * (q.fin * v(X["sprinkler_ft2"]) + v(X["sprinkler_tank"]))}}

    def heater(q, v, C):
        """v2's soapstone column with the twisting flutes, 20 ft high and 0.86 as wide (0.68 of its stone), its fire on four sides, at v2's rates; no pit, piers or built-in sofas. A base on the rock, a flue of sandstone up through the loft, a granite stack on the wall behind it."""
        c, m = C["heater"], F3; return {"soapstone column": 191.9 * .68 * m * v(c["soapstone_m3"]), "firebox, glass, channels": v(c["core"]), "base, flue in the loft": (50 + 113) * m * v(c["sandstone_m3"]), "hearth": 7 * m * v(c["black_granite_m3"]), "chimney over the roof": v(XH["chimney"]), "roof stones trimmed round the stack": 4 * v(c["roof_trim"])}

    def fitout(q, v):
        """What stands in the rooms of plan.py, item by item, in place of v2's flat rate for a finished square foot."""
        A = X3["fitout"]; B = XH["fitout"]; h = q.h; part = 0.; ft = lambda n: sum(max(c - a, d - b) for a, b, c, d in PL.ROOMS[n][1]) * M_
        for l, high in ((0, 10.6), (1, 8.4), (2, 8.)):
            gx = h.g; clear = unary_union([box(a + 1, 1 + PL.L, b, 27 - PL.L) if l < 2 else box(a + 1, 5, b, 23) for a, b in zip(gx, gx[1:])]); R = [box(*b).buffer(.002, join_style=2) for r in PL.ROOMS.values() if r[0] == l for b in r[1]] + ([box(23, 1, 37, 15), box(38, 18, 48, 27)] if l == 1 else [box(38, 18, 48, 23)] if l == 2 else [box(23, 1, 37, 27)]); part += clear.difference(unary_union(R)).area / PL.P * M_ * high
        q.partition = part - 22 * 20; gab = lambda i: h.D * h.head + h.D * h.nr * h.c / 2; bare = (4 * 2 * gab(0) - 2 * sum((o[1] - o[0]) * M_ * (o[3] - o[2]) for i in range(1, h.N - 1) for o in h.open["walls"][i])) * F2
        return {"partitions": q.partition * v(A["partition_ft2"]), "studs and plaster on the lining": (q.wall + q.roof * .8) * v(B["plaster_ft2"]) + ((q.wall + q.roof) * F2 + q.reveal) * v(B["studs_m2"]), "ceilings": q.upper * 2 * v(B["ceiling_ft2"]), "floor finishes": q.fin * v(B["floor_ft2"]), "oak trim": q.fin * v(B["trim_ft2"]), "bare stone walls cleaned": bare * v(A["stone_inside_m2"]), "kitchen": v(A["kitchen"]), "pantry": v(A["pantry"]), "main bath": v(A["bath_primary"]), "four baths": 4 * v(A["bath"]), "powder": v(A["powder"]),
                "wardrobes": (1.6 * ft("Dressing") + ft("Closet 2") + ft("Closet 3") + 1.4 * ft("Dressing 4") + (ft("Coats") if "Coats" in PL.ROOMS else 6.)) * v(A["closet_ft"]), "laundry and mudroom": v(A["laundry_mud"]), "office and library": v(A["office_loft"]), "loft": v(B["loft"]), "against echo": v(A["quiet"]), "cleaning": q.fin * v(A["clean_ft2"]), "plant room": q.unfinished * 60}

    def price(q, scenario="mid", over=None, counted=False, site=1., extra=None):
        """over: {group: dollars} to put in place of a group's own; extra: {line: dollars} on top: to price a rule kept."""
        C = book(q.kwh); r = K.price(q.bill, scenario, dict(skin="grey_granite", backing="quartz_sandstone"), C); i = K.SC[scenario]; q.i, q.sc = i, scenario; C = K.mean(C) if scenario == "mid" else C; v = lambda e: (sum(e["v"]) / 2 if scenario == "mid" else e["v"][i]) if isinstance(e["v"], list) else e["v"]
        gr = r["groups"]; gr.pop("markups"); [d.pop("honed face", 0) for k, d in gr.items() if k.startswith("stone: skin")]
        for k, d in q.extras(v, C).items(): gr.setdefault(k, {}).update(d)
        if counted: gr["interior"] = q.fitout(v)
        for k, x in (over or {}).items(): gr[k] = {"instead": x}
        if extra: gr["added"] = extra
        tot = direct = sum(sum(d.values()) for d in gr.values()); m = {}
        for k, e in C["markups"].items(): m[k] = tot * v(e); tot += m[k]
        gr["markups"] = m; shell = sum(sum(d.values()) for k, d in gr.items() if k.startswith("stone")); return dict(groups=gr, direct=direct, total=tot, fin=q.fin, per_ft2=tot / q.fin, shell=shell)


def line(q, name="", **k):
    r = q.price(**k); return f"${r['total'] / 1e6:.2f}M  {q.fin:,.0f} ft2  ${r['per_ft2']:,.0f}/ft2  stone shell ${r['shell'] / 1e6:.2f}M direct of {r['direct'] / 1e6:.2f}; {q.n:,.0f} pieces, {sum('shape_of' not in p for p in q.P)} shapes, {q.ft3:,.0f} ft3; {q.kw:.0f} kW, {q.pl['bores']} bores, battery {q.kwh:.0f} kWh, glass {q.glass:.0f} ft2   {name}"


if __name__ == "__main__":
    A = [a for a in sys.argv[1:] if a not in ("full", "counted")] or ["dict()"]; own = ("beds", "baths", "fixtures", "ext_doors", "glass_doors", "terrace", "sawn", "days", "fire", "sprinklers", "brackets", "void", "proof", "switch")
    def make(a): d = eval(a); return Quant(House(**{k: v for k, v in d.items() if k not in own}), **{k: v for k, v in d.items() if k in own})
    for a in A:
        q = make(a); print(line(q, a), flush=True)
        if "counted" in sys.argv: print("   counted:", line(q, "", counted=True))
    if "full" in sys.argv:
        q = make(A[0]); r = q.price(); print({k: round(v) for k, v in q.UA.items()}, {k: v if isinstance(v, (int, tuple)) else round(v, 1) for k, v in q.pl.items()}, "bays", [round(w, 1) for w in q.W], "ground", round(q.ground), "upper", round(q.upper), "attic", round(q.loft)); [print(s, f"${q.price(s)['total'] / 1e6:.2f}M") for s in ("low", "high")]
        for k, d in r["groups"].items():
            if sum(d.values()): print(f"  {k:44s} {sum(d.values()) / 1e3:7.0f}k  " + ", ".join(f"{a} {b / 1e3:.0f}" for a, b in d.items() if b > 900))
        f = q.price(counted=True)["groups"]["interior"]; print(f"  counted fit-out {sum(f.values()) / 1e3:.0f}k:", ", ".join(f"{a} {b / 1e3:.0f}" for a, b in f.items()), "| partitions", round(q.partition), "ft2")
        for p in q.P: print(f"   {p['kind']:15s} {p['name']:12s} {p['count']:5.0f} x {p['ft3']:6.1f} ft3, {p['ft2']:4.0f} ft2, split {p['split_ft2']:3.0f}, passes {p['passes']}, positioned {p['positioned']}, {'reject' if p['reject'] else 'prime'} {'' if 'shape_of' in p else 'NEW SHAPE'}{' chiral' if p['chiral'] else ''}")
