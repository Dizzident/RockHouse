"""The masonry heater on the drawings: its cuts on the plans and sections (from the same solids as the scene, rockhouse.heater.solids) and the
heater detail sheet A-503. Feet in the model; x east, y north, z up."""
import math
from functools import lru_cache
import numpy as np
import shapely.geometry as sg
from shapely.ops import unary_union
from .engine import Sheet, View, ftin
from . import kitdraw as KD
from .. import heater as HT

MAT = dict(soapstone="soapstone", sandstone="sandstone", ashlar="sandstone", flags="sandstone", granite_tread="counter", counter="counter", firebrick="rock", glass="glass",
           black_steel="steel", bronze="steel", drywall="wood", oak="wood", oak_floor="wood")
CX, CY = HT.C


@lru_cache(maxsize=1)
def solids(): return {n: (mat, m) for n, (mat, m) in HT.solids().items() if mat in MAT}


def cuts(plane, at):
    """[(name, material, polygon)] of the heater's solids on a plane: 'x' (u = y), 'y' (u = x), 'z' (plan), as kitdraw.view."""
    M = np.array({"x": [[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -at]], "y": [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, at]], "z": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -at]]}[plane], float); out = []
    for n, (mat, m) in solids().items():
        b = m.bounding_box(); i = {"x": 0, "y": 1, "z": 2}[plane]
        if not b[i] < at < b[i + 3]: continue
        g = KD.geom(m.transform(M).slice(0.0))
        if not g.is_empty: out.append((n, MAT[mat], g))
    return out


def circ(r, n=96, c=HT.C): return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]


def plan(h, v, level, labels=True):
    """The heater on a floor plan (cut 4 ft above the floor, as the plans)."""
    zc = h.lv[level] + 4.0; P = HT.PIT; B = HT.BASIN; L = HT.LANDING
    if level == "basement":
        v.line(circ(B["ledge"][1]), "hidden", lw=.5); v.line(circ(B["ring"][0]), "hidden", lw=.5); v.line(circ(P["r_rim"]), "hidden", lw=.4)
        for n, m_, g in cuts("z", zc): v.poly(g, m_, "cut", lw=.9)
        if labels:
            v.text(CX, CY + 5.6, "HEATER BASIN ABOVE\nring beam on 8 stone piers", .075, bg=True); v.text(CX, CY, "HEARTH\nPIER", .07, bg=True)
            v.note((HT.HEARTH_PIER[0], CY), (CX - 13.5, CY - 7.5), "Combustion air grille: stone duct\nup the hearth pier to the ash pit", .07)
    elif level == "main":
        v.poly(sg.Point(HT.C).buffer(P["r_rim"], 96), "white", "edge", lw=.4, z=2.5)
        for n, m_, poly, z0, z1 in HT.pit_stone():
            if n in ("heater_pit_curb", "heater_hearth_ring", "heater_toe_plinths", "heater_pit_treads_top"): v.poly(sg.Polygon(poly).buffer(0), m_ if m_ in ("counter",) else "none", "light", lw=.35, z=2.6, hatch=False)
        for mat, poly, z0, z1, bev in HT.sofa_parts():
            if z1 > P["seat"] - .05: v.poly(sg.Polygon(poly).buffer(0), "none", "furn", lw=.35, z=2.7)
        for n, m_, g in cuts("z", zc): v.poly(g, m_, "cut", lw=1.0, z=3)
        fb = HT.FB; v.rect(CX - fb["w"] / 2, CY - fb["d"] / 2, CX + fb["w"] / 2, CY + fb["d"] / 2, "none", "hidden", lw=.5, z=3.5)
        if labels:
            v.text(CX, CY - P["r_rim"] - 1.0, f"SUNKEN PIT {ftin(-HT.FL)} DOWN: FOUR QUADRANT SOFAS, 3 FT AISLES", .075, bg=True)
            v.note((CX + 1.6, CY + .8), (CX + 10.5, CY + 6.5), "Soapstone heater, see-through firebox,\nglass doors N and S (A-503)", .075)
    elif level == "second":
        for n, m_, g in cuts("z", L["deck"][2] - .05):
            if n == "heater_landing_floor": v.poly(g, "none", "light", lw=.4, z=2.8)
        for n, m_, g in cuts("z", zc): v.poly(g, m_, "cut", lw=1.0, z=3)
        v.line(circ(L["well"] + L["ring"]), "light", lw=.4); v.line(circ(L["well"]), "edge", lw=.6)
        if labels: v.note((CX + L["well"] * .7, CY - L["well"] * .7), (CX + 7.5, CY - 8.0), f"Round landing, {ftin(2 * L['r'])} across; oculus {ftin(2 * L['well'])}\nround the column, which never touches it", .075)
    elif level == "attic":
        sq = HT.ATTIC_HOLE; v.rect(CX - sq, CY - sq, CX + sq, CY + sq, "none", "light", lw=.4)
        for n, m_, g in cuts("z", zc): v.poly(g, m_, "cut", lw=1.0, z=3)
        R = HT.REC; v.line([(CX - R["a"], CY), (CX - R["a"], R["ridge_y"] + R["a"]), (CX + R["a"], R["ridge_y"] + R["a"]), (CX + R["a"], CY)], "hidden", lw=.5)
        for y0, y1 in HT.YOKE["y"]: v.rect(HT.YOKE["x"][0], y0, HT.YOKE["x"][1], y1, "none", "hidden", lw=.4)
        if labels: v.note((CX + R["a"], CY), (CX + 6.5, CY - 7.0), f"Flue shell: plumb to {ftin(R['bend0'])}, raked 30 deg north to the\nridge line, held by a stone yoke at {ftin(HT.YOKE['z'][0])} (dashed)", .075)


def roof(h, v):
    S = HT.STACK; o = S["cap_over"]; v.rect(S["x"][0] - o, S["y"][0] - o, S["x"][1] + o, S["y"][1] + o, "granite", "cut", lw=1.0, z=4)
    v.note((S["x"][1] + o, S["y"][1]), (S["x"][1] + 6, S["y"][1] + 7), "Heater stack: granite, stone only,\n3 ft above the ridge, cap on four posts", .08)


def section(h, v, plane, at):
    """The heater on a building section: the pit and the oculus opened, then the solids the plane cuts."""
    cu = CY if plane == "x" else CX; L = HT.LANDING
    if plane == "x" and abs(at - CX) > HT.PIT["r_rim"] or plane == "y" and abs(at - CY) > HT.PIT["r_rim"]: return
    d = abs(at - (CX if plane == "x" else CY)); w = math.sqrt(max(HT.PIT["r_rim"] ** 2 - d * d, 0)); v.rect(cu - w, HT.BASIN["slab"][1], cu + w, .02, "white", "light", outline=False, z=3)
    w2 = math.sqrt(max(L["well"] ** 2 - d * d, 0))
    if w2: v.rect(cu - w2, L["deck"][0] - .05, cu + w2, L["deck"][2] + .02, "white", "light", outline=False, z=3)
    w3 = math.sqrt(max(HT.CEIL_HOLE ** 2 - d * d, 0))
    if w3: v.rect(cu - w3, HT.CEIL - .2, cu + w3, h.lv["attic"] + .05, "white", "light", outline=False, z=3)
    for n, m_, g in cuts(plane, at): v.poly(g, m_, "cut", lw=.9, z=3.2)


# ---------------------------------------------------------------- A-503
def elevation(v, joints=True):
    """The column from the south: silhouette, course joints, the 24 flutes as they twist, the south door."""
    zs = np.r_[np.arange(HT.FL, HT.ZT, .1), HT.ZT]; L_, R_ = [], []
    for z in zs: xs = [p[0] for p in HT.outline(float(z), 240)]; L_.append((min(xs), z)); R_.append((max(xs), z))
    for z in np.linspace(HT.ZT, HT.CEIL, 12)[1:]: r = HT.collar_r(float(z)); L_.append((CX - r, z)); R_.append((CX + r, z))
    v.poly(sg.Polygon(L_ + R_[::-1]).buffer(0), "soapstone", "cut", lw=1.0, hatch=False)
    if joints:
        for z in HT.JOINTS:
            xs = [p[0] for p in HT.outline(float(z), 240)]; v.line([(min(xs), z), (max(xs), z)], "joint", lw=.3)
    N = HT.FLUTES["n"]; zf = np.arange(HT.FLUTES["stop"], HT.ZT, .1)
    for k in range(N):
        pts = []
        for z in zf:
            a, b, n = HT.section(float(z)); ph = math.radians(float(HT.twist(z))); th = 2 * math.pi * k / N + ph; r = float(HT.polar(a, b, n, th, ph))
            pts.append((CX + r * math.cos(th), z) if math.sin(th) < -.05 else None)
        run = []
        for p in pts + [None]:
            if p: run.append(p)
            elif len(run) > 1: v.line(run, "light", lw=.35); run = []
            else: run = []
    fb = HT.FB; dw, dh = fb["door"][0] / 2, fb["door"][1]; dz = fb["zf"] + fb["dz"]; v.rect(CX - dw, dz, CX + dw, dz + dh, "void", "edge", lw=.6)


def sheet(h, proj):
    from ..calcs import heater as CH
    R = CH.run(h); o, b_, y_, st, cs, ct, bs = R["output"], R["bearing"], R["yoke"], R["stack"], R["column_service"], R["column_stone_only"], R["basin"]
    sh = Sheet("A-503", "Masonry heater", proj); s8, s14, s38, s12 = 1 / 8, 1 / 4, 3 / 8, 1 / 2
    # 1 section N-S on the heater's axis, basement to the stack
    s316 = 3 / 16; v = View(sh, f"Section on the heater's axis, x = {ftin(CX)} (looking west)", (.9, 2.2), (57 * s316, 96 * s316), (-4, -18), s316, '3/16" = 1\'-0"')
    from .arch import ns_section
    ns_section(h, v, CX + .01, labels=False)
    v.note((CY, 4.0), (-2.5, 8.0), "Soapstone heater", .08); v.note((CY, HT.CORE["z"][0] + 2), (-2.5, 28.0), "Sandstone core through\nthe attic floor", .08)
    v.note((CY, 40), (-2.5, 44), "Flue shell, 12 x 16 in flue", .08); v.note((HT.REC["ridge_y"], 56), (34, 64), "Stone yoke on the\nrib leaves (both sides)", .08)
    v.note((HT.REC["ridge_y"], st["top_z"] - .5), (34, 78), f"Granite stack, top {ftin(st['top_z'])}", .08); v.note((CY + 7, -3.5), (36, -8), "Basin on ring beam and\n8 stone piers; hearth pier", .08)
    # 2 the column from the south
    v = View(sh, "The column from the south", (12.4, 2.2), (11 * s12, 29 * s12), (CX - 5.6, -3.0), s12, '1/2" = 1\'-0"'); elevation(v)
    v.dim((CX - 2.5, -2.6), (CX + 2.5, -2.6), -2.6, h=.08); v.dim((CX + 4.0, HT.FL), (CX + 4.0, HT.CEIL), CX + 4.0, "y", h=.08)
    v.note((CX + 1.45, 14), (CX + 3.0, 17.5), f"{HT.FLUTES['n']} flutes, {HT.FLUTES['depth'] * 12:.1f} in deep,\ntwist {HT.TWIST:g} deg/ft", .07)
    v.note((CX + 1.6, 2.5), (CX + 3.0, 5.5), f"Smooth below {ftin(HT.FLUTES['stop'])}", .07); v.note((CX + 2.0, HT.CEIL - .3), (CX + 2.4, HT.CEIL + 1.6), "Flat collar, 1/4 in\nshadow gap to the ceiling", .07)
    # 3, 4, 5 plans
    win = (CX - 11, CY - 11); sz = (22 * s14, 22 * s14)
    for k, (lv, t) in enumerate((("main", "Plan at the pit"), ("second", "Plan at the landing"), ("basement", "Plan of the piers"))):
        v = View(sh, t, ((19.0, 25.4, 19.0)[k], (16.4, 16.4, 9.6)[k]), sz, win, s14, '1/4" = 1\'-0"'); plan(h, v, lv, labels=False)
        if lv == "main":
            v.dim((CX - HT.PIT["r_rim"], CY - 10.2), (CX + HT.PIT["r_rim"], CY - 10.2), CY - 10.2, h=.07); v.text(CX + 6.5, CY + 9.6, "AISLE 3'-0\"", .07, bg=True)
        if lv == "second": v.dim((CX - HT.LANDING["r"], CY - 10.2), (CX + HT.LANDING["r"], CY - 10.2), CY - 10.2, h=.07)
    # 6 the firebox, enlarged
    v = View(sh, "Firebox, section N-S", (25.4, 9.6), (5.0, 5.4), (CY - 5.0, -3.4), s12 * 1.0, '1/2" = 1\'-0"'); section(h, v, "x", CX + .01)
    for n, m_, g in cuts("x", CX + .01):
        if n in ("heater_column", "heater_firebox", "heater_door_frame", "heater_door_glass", "heater_hearth_ring", "heater_basin", "heater_hearth_pier"): v.poly(g, m_, "cut", lw=.8, z=3.3)
    v.note((CY, HT.FB["zf"] + 1.2), (CY + 3.0, 4.2), "Firebrick firebox, glass doors N and S", .07); v.note((CY - .6, -2.5), (CY - 3.6, -3.1), "Air from the hearth pier", .07)
    # 7 table, 8 notes
    rows = [["Fuel a firing", f"{o['fuel_kg']} kg (firebox allows {o['fuel_max_kg']})"], ["Heat", f"{o['heat_kwh']} kWh: {o['kw_12h']} kW / 12 h"], ["Gas path", f"{o['path_m']} m (min {o['path_min_m']})"],
            ["Surfaces at peak", f"body {o['t_body']:.0f} C, doors {o['t_hot']:.0f} C, column {o['t_column']:.0f} C"], ["Soapstone", f"{R['soapstone_t']} t, about 100 blocks, 1 ft courses"],
            ["All heater stone", f"{R['mass_t']} t"], ["Column, no steel", f"{ct['capacity_g']:.2f} g vs {ct['demand_g']:.2f} g"], ["Stone yoke", f"{y_['stress_MPa']:.2f} MPa (limit {y_['limit_MPa']:.1f})"],
            ["Stack rocking", f"{st['capacity_g']:.2f} g vs {st['demand_g']:.2f} g"], ["Hearth pier on rock", f"{b_['hearth_pier_kPa']} kPa (limit {b_['rock_kPa']})"], ["Ring piers on rock", f"{b_['ring_pier_kPa']} kPa"],
            ["Basin slab", f"{bs['stress_MPa']:.2f} MPa (limit {bs['limit_MPa']:.1f})"]]
    sh.table(19.0, 8.0, ["Heater", "Value (rockhouse.calcs.heater)"], rows, [2.0, 3.4], h=.095, title="KEY NUMBERS")
    sh.ptext(24.9, 8.0, "NOTES", .14, bold=True)
    sh.ptext(24.9, 7.7, "\n".join([
        "1. Owner's choice 2026-12-19: one oiled soapstone column, 24 flutes twisting 7 deg/ft, smooth below 4'-3\" and round the doors; 1 ft courses of four blocks, the head joints turning with the twist.",
        "2. Contraflow heater: firebox, bell in the flare, two down channels, a loop under the black hearth ring, riser to a 12 x 16 in flue up the core. Fire one load a day; two in the coldest weeks.",
        "3. Soapstone set dry (no mortar): a firing heats it 35-40 K and the courses must move. The firebox and channels are firebrick in fireclay, free of the soapstone.",
        "4. No steel holds stone. The attic floor's frame round the core bears laterally only. Without it the column and flue stand between the flare and the stone yoke.",
        "5. The bridge never touches the column: 1 ft clear at the deck. Glass guards 42 in on the oculus and the landing arc.",
        "6. Cleanouts: two lifting flags in the hearth ring, a soapstone plug on the flare, a plug at the flue's lower bend in the rec room, the stack top.",
        "7. Combustion air in a stone duct from the basement through the hearth pier to the ash pit: the fire never draws on the hall.",
        "8. Combustibles 4 in clear of the heater everywhere (audit check i). Nothing combustible within 48 in of a door: the sofas start 5.6 ft out.",
        "9. RISKS: the stack is a stone thermal bridge through the roof's cellular glass (about 2.8 W/K); the surface temperatures use a simple release model; a certified heater mason must size and sign the core."]), .09, wrap=66)
    return sh
