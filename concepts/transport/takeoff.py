"""This house: the real pieces in build order, and every other material with its source. plan.py uses it when no CSV of pieces is given.

Stone and steel come piece by piece from rockhouse.pieces in the folder ROCKHOUSE_ROOT (set by plan.py from inputs.yaml: pieces.house). The rest comes
from the bill where it has a quantity, and from a stated ASSUMED weight where it does not. Units: tonnes, metres."""
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True                                               # leave nothing behind in the folder it reads
ROOT = Path(os.environ.get("ROCKHOUSE_ROOT") or Path(__file__).resolve().parents[2]); sys.path.insert(0, str(ROOT))
import rockhouse                                                             # noqa: E402
from rockhouse import pieces as PC                                           # noqa: E402
from rockhouse.cost import price, STONES                               # noqa: E402
from rockhouse.model import House                                            # noqa: E402

FT = .3048; M3 = FT ** 3; G = 9.81
RHO = {"granite": STONES["stones"]["grey_granite"]["gamma"] / G, "sandstone": STONES["stones"][STONES["slots"]["backing"]["default"]]["gamma"] / G, "steel": 7.8}      # t/m3, as rockhouse.cost has them
WALL = ("sandstone_wall", "granite_wall", "granite_pier", "granite_head", "granite_baffle", "granite_tie")
COVER = ("granite_strut", "granite_strip", "granite_roof", "granite_eave", "granite_verge")
SPLIT_COURSE = 19                                                             # walls go up together to this course (the springers RS11 to RS19 are built in); above it the gables and cross walls rise bay by bay


def order(P, h):
    """The real build order (sheet S-106; docs/review_2026-12-22/allstone_build.md), not the game's: the game sets all the steel before any wall.
    1 footings; 2 walls, piers and floor steel by course to the springing, with springers RS11 to RS19; 3 rib by rib with the planks, keys and gable
    or cross wall of the bay behind it; 4 bars and their plates from both eaves up; 5 ridge, the heater's stack, sills."""
    B = np.array([p.m.bounding_box() for p in P]); c = (B[:, :3] + B[:, 3:]) / 2; around = np.arctan2((c[:, 1] - h.D / 2) / (h.D / 2 + 4), (c[:, 0] - h.L / 2) / 60)
    ribs = sorted({(p.key[1], round(float(c[i, 0]), 2)) for i, p in enumerate(P) if p.kind == "sandstone_rib" and p.key[0] == 9}); rx = np.array([x for _, x in ribs])
    turn = {}                                                                # order of the work above the springing: two ribs, the bay between them, the gable bay, then a rib and a bay at a time
    for n, q in enumerate([("r", 0), ("r", 1), ("b", 1), ("b", 0)] + [(a, j) for j in range(2, len(rx)) for a in "rb"] + [("b", len(rx))]): turn[q] = n
    K = []; stage = []
    for i, p in enumerate(P):
        k = p.kind; q = p.key; z1 = B[i, 5]
        if k == "footing" and p.code.startswith("GP"): key = (2, q[0] + .4, around[i], 0)                          # the skin's plinth blocks stand on pier footings: after them, with the wall
        elif k == "footing": key = (1, q[0], around[i], 0)
        elif k == "steel": key = (2, np.ceil(B[i, 2] * 12 / 21 - .3) - .05, q[1], q[2] if len(q) > 2 else 0)       # after the course its seat is in
        elif k == "sandstone_rib" and q[0] <= 8: key = (2, 11 + q[0], around[i], 0)
        elif k == "sandstone_rib": key = (3, turn["r", q[1]], q[0], q[2])
        elif k in WALL and q[0] <= SPLIT_COURSE: key = (2, q[0] + PC.STEP.get(k, 0), around[i], 0)
        elif k in WALL or k in ("sandstone_plank", "granite_plank", "granite_key"): key = (3, turn["b", int(np.searchsorted(rx, c[i, 0]))], z1 + (.01 if k == "granite_key" else 0), c[i, 0])
        elif k in COVER: key = (4, q[0] + PC.STEP[k], q[1], 0)
        elif k == "granite_ridge": key = (5, 0, q[0], 0)
        elif k == "granite_stack": key = (5, 1, q[0], 0)
        elif k == "granite_sill": key = (5, 2, q[0], around[i])
        else: raise ValueError(k)
        K.append(tuple(float(v) for v in key)); stage.append(int(key[0]))
    return sorted(range(len(P)), key=lambda i: K[i]), stage, B, len(rx)


def stage_name(stage, z, h):
    """Stage of the build for the rate table: the walls are split by storey, by the height of the piece (ft)."""
    if stage == 2: return ("2 Walls and floors, basement", "3 Walls and floors, main", "4 Walls and floors, second, springers")[int(z > h.lv["main"]) + int(z > h.lv["second"])]
    return {1: "1 Footings", 3: "5 Ribs, planks, gables", 4: "6 Roof bars", 5: "7 Ridge, heater stack, sills"}[stage]


def stone_and_steel(cfg, bill):
    """One row per piece, in build order: code, kind, source, mass, lying size (m), stage. `extra_h`: crew hours besides the setting."""
    h = House(); P = PC.Shell(h).P; o, stage, B, nrib = order(P, h); T = {t["code"]: t for t in bill["pieces"] if t.get("code", "HS")[:2] != "HS"}; rows = []; seen = set()
    C = Counter(p.code for p in P if p.code); off = {k: (C[k], T[k]["count"] if k in T else 0) for k in set(C) | set(T) if C[k] != (T[k]["count"] if k in T else 0)}
    if off: raise SystemExit(f"The bill does not match the model in {ROOT}: (model, bill) = {dict(list(off.items())[:8])}. Run rockhouse.bill there, or point pieces.bill at the right file")
    for i in o:
        p = P[i]; mat = "steel" if p.kind == "steel" else "sandstone" if p.mat == "sandstone" else "granite"; v = (T[p.code]["ft3"] if p.code in T else p.m.volume()) * M3; t = v * RHO[mat]          # stones trimmed round the stack travel whole
        d = [float(x) * FT for x in sorted(T[p.code]["dims"] if p.code in T else B[i, 3:] - B[i, :3])]; extra = 0.
        if p.kind == "sandstone_rib" and p.key[0] == 9 and p.key[1] not in seen: seen.add(p.key[1]); extra = cfg["schedule"]["frame_move_h"]          # the support frame rolls to this rib first
        rows.append(dict(piece=i, code=p.code or p.kind.upper(), kind=p.kind, source=mat, t=t, m3=v, h=d[0], w=d[1], l=d[2], extra_h=extra, hours=cfg["schedule"]["steel_piece_h"] if mat == "steel" else None, stage=stage_name(stage[i], (B[i, 2] + B[i, 5]) / 2, h), part=stage[i]))
    return rows, B, P, h


def glass_rows(bill, cfg):
    """Cellular glass as pallets, each tied to the fraction of the stone work it follows."""
    g = cfg["glass"]; out = []
    follow = {"floor": (2, 0, .15), "basement": (2, 0, .30), "wall": (2, .3, 1.0), "roof": (4, 0, 1.0), "eave_break": (4, 0, .2)}       # stage of the build, from, to
    for part, f3 in bill["cg_ft3"].items():
        n = int(np.ceil(f3 * M3 * (1 + g["breakage"]) / g["pallet_m3"])); s, a, b = follow[part]
        out += [dict(part=part, stage=s, frac=a + (b - a) * (j + .5) / n) for j in range(n)]
    return out


def others(bill, h):
    """Everything else, one row a material: tonnes, m3 as packed, how it travels, when it is needed, where the number comes from."""
    b = bill; H, F, S = b["heater"], b["fitout"], b["services"]; gr, sa = RHO["granite"], RHO["sandstone"]; fin = sum(a for k, a in b["floor_ft2"].items() if k.endswith(":finished")); m2 = FT ** 2
    up = sum(a for k, a in b["floor_ft2"].items() if k.split(":")[0] in ("main", "second", "attic")) * m2; rooms = {r.name: 0. for r in h.rooms}
    for r in h.rooms: rooms[r.name] += r.area * m2
    flags = sum(rooms.get(n, 0) for n in ("Great hall", "Entry", "Kitchen", "Mudroom", "Pantry")); tile = sum(rooms.get(n, 0) for n in ("Ensuite", "Attic bath", "Powder"))
    floor = b["cg_ft3"]["floor"] * M3 / (h.p["thermal"]["base"]["slab_cg_in"] * .0254); per = 2 * (h.L + h.D + 4 * h.tw) * FT; goods = sum((i.x1 - i.x0) * (i.y1 - i.y0) * (i.z1 - i.z0) for i in h.items) * M3
    glaz = b["glazing_ft2"] * m2; soil, rock = b["soil_ft3"] * M3, b["rock_ft3"] * M3; R = []
    def add(group, name, t, pack, veh, when, src, note=""): R.append(dict(group=group, name=name, t=float(t), m3=float(pack), vehicle=veh, start=when[0], end=when[1], source=src, note=note))
    # when: fractions of the stone programme; below 0 is before the first footing, above 1 after the last stone
    st = lambda f3, rho: (f3 * M3 * rho, f3 * M3 * 1.6)
    add("Heater and round room", f"Soapstone column ({H['soapstone_blocks']} blocks)", *st(H["soapstone_ft3"], 2.95), "quad", (1.02, 1.05), "bill volume; density 2.95 ASSUMED")
    add("Heater and round room", "Sandstone: round wall, piers, basin, pit, shell", *st(H["sandstone_ft3"] + H["sandstone_pit_ft3"], sa), "quad", (.05, .30), "bill")
    add("Heater and round room", "Black granite: hearth, toes, table, oculus ring", *st(H["black_granite_ft3"], 29.0 / G), "crane_truck", (1.02, 1.05), "bill")
    add("Heater and round room", "Firebrick, doors, glass, steel", H["firebrick_ft3"] * M3 * 2.1 + .6, 1.5, "crane_truck", (1.02, 1.05), "bill volume; fittings 0.6 t ASSUMED")
    add("Bar and wine room", "Soapstone, black granite, sandstone", F["soapstone_ft3"] * M3 * 2.95 + F["black_granite_ft3"] * M3 * 29 / G + F["sandstone_ft3"] * M3 * sa, (F["soapstone_ft3"] + F["black_granite_ft3"] + F["sandstone_ft3"]) * M3 * 1.8, "crane_truck", (1.08, 1.12), "bill")
    add("Stone not in the bill", "Basement floor: 12 in of granite reject slabs over the glass", floor * .3048 * gr, floor * .3048 * 1.3, "quad", (.08, .18), "area from the bill's glass; 12 in from params.yaml; granite ASSUMED", "The bill of stones leaves this out")
    add("Stone not in the bill", "Floor flags, 3 in granite (hall, entry, kitchen, mudroom, pantry)", flags * .0762 * gr, flags * .0762 * 1.5, "quad", (1.10, 1.25), "room areas from the model; 3 in from sheet S-201")
    add("Stone not in the bill", "Outlet drain channels and covers, granite rejects", b["outlet_drain_m"] * .22 * gr, b["outlet_drain_m"] * .22 * 1.4, "quad", (0, .10), "length from the bill; 0.22 m2 of stone a metre ASSUMED")
    add("Stone not in the bill", "Granite tile, spiral and areaway stair treads", tile * .025 + 2 * 72 * .045 + 4.0, tile * .02 + 8, "crane_truck", (1.10, 1.30), "areas and 144 treads from the model; weights ASSUMED")
    add("Openings", "Windows: triple glass, laminated outer pane, stainless frames", glaz * .075, glaz * .6, "van", (.93, 1.08), "area from the bill; 75 kg/m2 (24 mm of glass at 2.5 kg/m2 per mm, plus frame) and 0.6 m3 of rack a m2 ASSUMED")
    add("Openings", "Doors: 3 outside, 31 inside, solid oak", b["ext_doors"] * .25 + b["int_doors"] * .06, b["ext_doors"] * 1.2 + b["int_doors"] * .35, "van", (1.05, 1.35), "count from the bill; weights ASSUMED")
    add("Floors and fit-out", "Joists, subfloor, straps, stone trays", up * .032, up * .085, "tridem", (.30, .60), "area from the bill; 32 kg/m2 ASSUMED")
    add("Floors and fit-out", "Drywall, framing, oak floors, plaster, paint", fin * m2 * .062, fin * m2 * .13, "van", (1.05, 1.45), "area from the bill; 62 kg/m2 of floor ASSUMED")
    add("Floors and fit-out", "Kitchen, cabinets, baths, appliances, furniture", goods * .14 + 3, goods * 1.25, "van", (1.35, 1.65), "bulk of 147 items from the model; 0.14 t/m3 ASSUMED")
    add("Floors and fit-out", "Glass guards, gable ties, shims, small steel", H["glass_guard_ft"] * FT * 1.1 * .045 + 72 * .006 + 1.5, 12, "crane_truck", (.40, 1.20), "counts from the bill; weights ASSUMED")
    add("Mortar and lime", "Lime for the packed joints; heater mortar", 3.0, 3.0, "crane_truck", (.20, .80), "ASSUMED: the house is laid dry")
    add("Services", f"Battery, {S['ess_kwh']:,} kWh, with racks and inverter", S["ess_kwh"] * .010, S["ess_kwh"] * .022, "crane_truck", (1.20, 1.30), "size from the bill; 10 kg/kWh ASSUMED")
    add("Services", "Heat pumps, tanks, air unit, ducts, pipe, wiring, panels", 22, 150, "van", (.70, 1.35), "ASSUMED")
    add("Services", "Bore grout, loop pipe, well casing", S["bore_m"] * .0177 * .85 * 1.7 + 3 + S["well_m"] * .025, 45, "tridem", (-.10, -.02), "bore length from the bill; 150 mm hole, grout 1.7 t/m3 ASSUMED")
    add("Services", "Generator, propane tank, septic tanks (precast)", 1.5 + .9 + 24, 60, "quad", (-.05, .05), "ASSUMED")
    add("Imported fill", "Septic bed sand and stone", S["bed_fill_m2"] * .9 * 1.65, S["bed_fill_m2"] * .9, "dump", (.85, .95), "area from the bill; 0.9 m deep, 1.65 t/m3 ASSUMED")
    gravel = floor * h.p["thermal"]["base"]["gravel_in"] * .0254; ring = per * .3048 * (-h.lv["basement"] + h.lv["grade"] + 2) * FT; trench = b["outlet_drain_m"] * .8
    add("Imported fill", "Clear stone: under the floor, round the walls, drain trenches", (gravel + ring + trench) * 1.6, gravel + ring + trench, "dump", (-.02, .20), "floor area and wall height from the model; 1 ft round the walls, 0.8 m3/m of trench ASSUMED", "Can be crushed from the blasted rock on site")
    add("Imported fill", "Driveway, crane pads, lay-down base", 900, 900 / 1.6, "dump", (-.15, -.03), "ASSUMED", "Can be crushed from the blasted rock on site")
    add("Temporary works", "Rolling support frame, rails, shores", 12, 60, "tridem", (.42, .45), "8 t from concepts/allstone; rails and shores 4 t ASSUMED; goes home again")
    add("Temporary works", "Scaffold", 40, 160, "tridem", (.05, .35), "ASSUMED: about 2,000 m2 of face at 20 kg/m2; goes home again")
    nc = 2; add("Temporary works", "Cranes, telehandler, excavator, drill rigs (moves in)", nc * 40 + 14 + 35 + 2 * 25, 0, "lowbed", (-.15, 0), "ASSUMED: 6 machines, in and out")
    spoil = [dict(name="Blasted rock", t=rock * 2.65, m3=rock * 1.5, source="bill volume; 2.65 t/m3, swell 1.5 ASSUMED"), dict(name="Soil", t=soil * 1.8, m3=soil * 1.25, source="bill volume; 1.8 t/m3, swell 1.25 ASSUMED")]
    return R, spoil


def values(bill):
    """Mid-case price of each piece family without its freight and setting, $ (rockhouse.cost), and the lines for the other goods."""
    out = {}; G0 = price(bill, "mid")["groups"]
    for k in sorted({t["kind"] for t in bill["pieces"] if t["kind"] != "steel"}):
        g = price(dict(bill, pieces=[t for t in bill["pieces"] if t["kind"] == k]), "mid")["groups"]
        out[k] = sum(v for s, q in g.items() if s.startswith("stone: ") and "temporary" not in s for a, v in q.items() if a not in ("freight", "setting"))
    out["steel"] = G0["steel"]["galvanized floor steel"]; out["glass"] = sum(G0["insulation"].values()); out["windows"] = G0["openings"]["glazing"] + G0["openings"]["laminated outer panes (hail)"] + G0["openings"].get("windows from a maker's range", 0)
    return out, sum(q.get("freight", 0) for s, q in G0.items() if s.startswith("stone: "))
