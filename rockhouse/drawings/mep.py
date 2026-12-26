"""Building services sheets (owner, 2026-12-19): HVAC plans (M-101, M-102), the plant room (M-201), plumbing (P-101), the single-line and panel
schedules (E-101), power and lighting (E-102) and the site services (C-101). Everything from rockhouse.services and rockhouse.calcs.mep."""
import math
import shapely.geometry as sg
from .engine import Sheet, View, ftin, W as SW, H as SH
from .arch import draw_walls, draw_items, draw_stairs, LV
from .. import services as SV
from ..calcs.mep import run

S18, S14 = 1 / 8, 1 / 4
WIN, WSZ = (-6.0, -8.0), (125.0, 68.0)                                                # plan window (model ft) and size at 1/8"
BAND = {"basement": (-15.0, -2.0), "main": (-2.0, 12.0), "second": (12.0, 26.0), "attic": (26.0, 40.0)}
COL = {"duct": "#2b8cbe", "pipe": "#c0392b", "drain": "#1a5e20", "vent": "#7d9f35", "water": "#1668c7", "conduit": "#6a3d9a", "gas": "#b8860b"}
LEG = [("duct", "DOAS supply / outdoor air duct"), ("pipe", "radiant and loop mains"), ("drain", "drain, waste"), ("vent", "vent"), ("water", "water"), ("conduit", "conduit"), ("gas", "propane")]


def legend(sh, x, y, kinds=None):
    for k, (kd, s) in enumerate([q for q in LEG if not kinds or q[0] in kinds]):
        yy = y - k * .22; sh.ax.plot([x, x + .5], [yy, yy], color=COL[kd], lw=2.2 if kd == "duct" else 1.4, zorder=6); sh.ptext(x + .6, yy + .06, s, .095)


def rooms(h, v, level, R=None):
    """Room names, and with R the zone loads: heating and sensible cooling kW, and the fan-coil when the floor cannot hold the room."""
    Z = {r: z for z in (R["zones"] if R else []) for r in z["rooms"]}
    for r in h.rooms:
        if r.level != level: continue
        q = max(r.rects, key=lambda q: (q[2] - q[0]) * (q[3] - q[1])); cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; s = r.name.upper()
        z = Z.get(r.id)
        if z and z["rooms"][0] == r.id and z["heat"] > 50: s += f"\nH {z['heat'] / 1000:.1f} / C {z['cool_s'] / 1000:.1f} kW" + (f"\n{z['unit'].upper()} {z['fancoil_n']} x {z['fancoil_size']:g} kW" if z["fancoil_kw"] else "")
        v.text(cx, cy, s, .075, bg=True)


def runs(v, level, kinds=None, label=True):
    """The trunk runs in this level's band (plan legs), risers as squares; labels at the longest leg."""
    z0, z1 = BAND[level]
    for r in SV.RUNS:
        if kinds and r["kind"] not in kinds: continue
        w = SV.half(r)[0]; best = None
        for a, b in zip(r["pts"], r["pts"][1:]):
            if a[2] == b[2] and z0 <= a[2] < z1:
                v.line([a[:2], b[:2]], "edge", lw=2.6 if r["kind"] == "duct" else 1.4, color=COL[r["kind"]]); L = abs(a[0] - b[0]) + abs(a[1] - b[1])
                if best is None or L > best[0]: best = (L, a, b)
            elif a[2] != b[2] and min(a[2], b[2]) < z1 and max(a[2], b[2]) > z0: v.rect(a[0] - w, a[1] - w, a[0] + w, a[1] + w, "none", "edge", lw=1.2)
        if label and best and best[0] > 6:
            (L, a, b) = best; m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); s = r["size"]; sz = f"{s[0]}x{s[1]}" if isinstance(s, tuple) else f"{s:g}"
            v.text(m[0], m[1] + (1.1 if a[1] == b[1] else 0), f"{r['id']} {sz}\"", .07, rot=0 if a[1] == b[1] else 90, color=COL[r["kind"]], bg=True)


def fixed(h, v, level, R):
    """Chases, sleeves, slots, fan-coils, grilles and panels on this level."""
    z0, z1 = BAND[level]; fit = {z["zone"] for z in R["fancoils"]}
    for k, c in SV.CHASES.items():
        if any(a < z1 and b > z0 for a, b in c["z"]): v.rect(*c["box"], "open", "edge"); v.text((c["box"][0] + c["box"][2]) / 2, c["box"][3] + 1.2, k, .08, bold=True, bg=True)
    for q in SV.SLEEVES:
        b = q["box"]
        if z0 <= (b[2] + b[5]) / 2 < z1: v.rect(b[0], b[1], b[3], b[4], "steel", "steel", lw=.6); v.text(b[3] + 1.5, (b[1] + b[4]) / 2, q["id"], .07, ha="left", bg=True)
    for x0, y0, x1, y1, z in SV.SLOTS:
        if z0 <= z < z1: v.rect(x0, y0, x1, y1, "counter", "edge", lw=.6)
    for z, f in SV.FANCOIL_SPOTS.items():
        if z not in fit or next(q["level"] for q in R["zones"] if q["zone"] == z) != level: continue
        b = f["box"]; v.rect(b[0], b[1], b[3], b[4], "none", "hidden"); v.text((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, "UH" if z == "0E1" else "FC", .08, bold=True, bg=True)
    if level == "basement":                                                               # the wine cooling's cellar units, in the floor zone over the rooms they serve
        for k, u in SV.CELLAR["units"].items(): b = u["box"]; v.rect(b[0], b[1], b[3], b[4], "none", "hidden"); v.text((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, k, .075, bold=True, bg=True)
    for p in SV.PANELS:
        b = p["box"]
        if z0 <= b[2] < z1: v.rect(b[0] - .3, b[1], b[3] + .3, b[4], "steel", "steel"); v.text(b[3] + 1.0, (b[1] + b[4]) / 2, f"PANEL {p['id']}", .075, ha="left", bg=True)


def plan(h, sh, level, at, title, R, kinds=None, items=True, loads=True):
    v = View(sh, title, at, (WSZ[0] * S18, WSZ[1] * S18), WIN, S18, '1/8" = 1\'-0"'); zc = {"basement": -10.0, "main": 4.0, "second": 18.0, "attic": 30.5}[level]
    draw_walls(h, v, level, zc)
    if items: draw_items(h, v, level)
    rooms(h, v, level, R if loads else None); fixed(h, v, level, R); runs(v, level, kinds); return v


def hvac(h, proj, R, levels, no, title, notes):
    sh = Sheet(no, title, proj)
    for k, lv in enumerate(levels):
        plan(h, sh, lv, (.7, 13.4 - k * 11.6), f"{LV[lv]}: HVAC (runs in the floor zone under it and the ceiling over the plant)", R, kinds=("duct", "pipe"))
    legend(sh, 17.1, 2.2, ("duct", "pipe"))
    Z = [z for z in R["zones"] if z["level"] in levels and z["A"] > 0 and z["heat"] > 50]
    rows = [[z["name"][:30], LV[z["level"]][:6], f"{z['A']:.0f}", f"{z['heat'] / 1000:.2f}", f"{z['cap_h'] / 1000:.2f}", f"{z['cool_s'] / 1000:.2f}", f"{z['cap_c'] / 1000:.2f}", f"{z['q_sup']:.0f}",
             (f"{z['fancoil_n']} x {z['fancoil_size']:g}" if z["fancoil_kw"] else "-")] for z in Z]
    sh.table(17.0, 22.9, ["Zone", "Level", "m2", "Heat kW", "Floor kW", "Cool kW", "Floor+air", "L/s", "Fan-coil kW"], rows, [3.2, .9, .6, .8, .8, .8, .9, .6, 1.1], h=.085,
             title="ZONE LOADS AT THE DESIGN (heating -30 C, cooling 30 C / 22 C wet bulb)")
    sh.side_notes(notes); return sh


def m201(h, proj, R):
    sh = Sheet("M-201", "Plant room", proj); v = View(sh, "Plant room (0E1), basement", (.8, 3.0), (44 * S14, 58 * S14), (72.0, -4.0), S14, '1/4" = 1\'-0"')
    draw_walls(h, v, "basement", -10.0); rooms(h, v, "basement")
    for q in SV.PLANT:
        if "box" in q: b = q["box"]; v.rect(b[0], b[1], b[3], b[4], "grey", "cut", lw=.9)
        else: cx, cy, r = q["cyl"]; v.circle((cx, cy), r, "cut", "grey")
        x0, y0, x1, y1 = SV.plan(q); v.text((x0 + x1) / 2, (y0 + y1) / 2, q["id"], .085, bold=True); v.rect(*SV.svc_box(q), "none", "hidden")
    for x in (85, 94, 103): v.rect(x - .3, 24.7, x + .3, 25.3, "steel", "steel")
    for k_, b_ in SV.ROUTE.items(): v.rect(*b_, "none", "center")                                # the equipment route: kept clear to 7 ft
    v.text(108.0, 37.0, "D22 FROM\nTHE AREAWAY", .075, bold=True, bg=True); v.text(78.0, 46.5, "D14", .075, bold=True, bg=True); v.text(96.0, 39.6, "EQUIPMENT ROUTE (dash-dot): kept clear to 7 ft", .07, bg=True)
    fixed(h, v, "basement", R); runs(v, "basement"); runs(v, "main", ("drain", "vent", "water", "pipe", "duct"), label=False)
    v.text(94, 36.5, "Dashed: working space in front of each unit (3 ft; 1 m at the electrical frame).\nNothing fixed to the stone: frames stand 1 ft off the walls.", .085, bg=True)
    g, d, w, dh = R["gshp"], R["doas"], R["well"], R["dhw"]
    rows = [[q["id"], q["name"][:70]] for q in SV.PLANT] + [["UH", "Hydronic unit heater, plant room (calc: " + next((f"{z['fancoil_n']} x {z['fancoil_size']:g} kW" for z in R["fancoils"] if z["zone"] == "0E1"), "-") + ")"]]
    yb = sh.table(13.0, 22.9, ["Tag", "Equipment"], rows, [.8, 6.8], h=.09, title="EQUIPMENT")
    S = [["Heat pump", f"{g['modules']} x {g['module_kw']} kW modules (B0/W35), {g['cap_design']:.1f} kW at the design fluid; design load {R['heat']['design'] / 1000:.1f} kW at -30 C"],
         ["Bore field", f"{g['n']} x {g['depth']:.0f} m in granite, {g['spacing']:g} m apart (needs {g['L']:.0f} m; k 3.0 W/mK ASSUMED, test it)"],
         ["Cooling", f"plant {R['cool']['plant'] / 1000:.1f} kW (rooms {R['cool']['sens'] / 1000:.1f} sensible, {R['cool']['lat'] / 1000:.1f} latent; DOAS coil {(R['cool']['coil_lat'] + R['cool']['coil_sens']) / 1000:.1f})"],
         ["DOAS", f"{d['Q']:.0f} L/s continuous (OBC {d['Q_obc']:.0f}, ASHRAE 62.2 {d['Q_622']:.0f}), {d['boost']:.0f} L/s summer; supply dew point {R['cool']['sup_dp']:.1f} C"],
         ["Hot water", f"{dh['tanks']} x {dh['tank_l']} L at 60 C, heat pump 8 kW; peak hour {dh['peak40']:.0f} L at 40 C"],
         ["Water", f"well {w['depth']:.0f} m (yield {w['yield_ls']} L/s ASSUMED), {w['day']:.0f} L/day, cisterns 2 x 2000 L"],
         ["Annual", f"heat {g['Q_heat'] / 1000:.0f} MWh, cool {g['Q_cool'] / 1000:.0f} MWh, heat pump electricity about {g['elec_kwh'] / 1000:.0f} MWh"]]
    sh.table(13.0, yb - .4, ["Item", "Size"], S, [1.3, 7.8], h=.09, title="SIZING (rockhouse.calcs.mep)")
    WI = R["walkins"]["boxes"]
    sh.side_notes(["1. Plant in the unfinished east half of the basement (owner, 2026-12-20: the service stair came out). People come in from the basement lounge by D14 (solid-core, self-closing, smoke-sealed), past the bar's south end; "
                   "equipment by the areaway at the east gable (A-402): a boom truck sets it on the landing, it rolls through the 6 ft door D22 and along the dash-dot route (at least 4 ft wide, nothing below 7 ft) to every unit's working space. Largest piece: the DOAS, in two sections.",
                   "2. Two heat pump modules: if one fails, the other, the heater and the buffer tank's 10 kW element (interlocked) hold 8 C or more at the design cold. MAU runs with the kitchen hood and the hood only with it.", "3. Ducts and pipes hang under the beams (1.97 ft below the floor); the drains run between the joists' undersides and the beams, through designed web openings.",
                   "4. Basement fixtures (plant drains, condensate) go to the above-floor ejector: nothing is laid under the basement floor's glass.", "5. Every service is replaceable in its own life (25-50 years) without touching stone.",
                   f"6. CU: water-cooled condensing units of the walk-in freezer ({WI['walk-in freezer']['cu_kw']:g} kW) and cooler ({WI['walk-in cooler']['cu_kw']:g} kW) under the pantry, rejecting {R['walkins']['reject_kw']:.1f} kW to the ground-loop header (G-CU); line sets R-F, R-C down the east gable's service layer; defrost and condensate drains C-F, C-C to the ejector.",
                   "7. No fuel-burning appliance in the plant room: the generator and the battery stand outdoors. Separation of the plant room from the finished basement to confirm with the building official."]); return sh


def basement_inset(h, sh, at, s, title, R, kinds):
    """The basement's lounge, bar and wine walls (owner 2026-12-20; H walkway) with the runs that serve them: the bar sink's pumped drain and water (P-101), its power,
    the wine cooling's condensing unit, line sets and cellar units (E-102). Plan from the west cross wall to the plant room."""
    v = View(sh, title, at, (64 * s, 52 * s), (36.0, -1.5), s, {.12: 'about 1/8" = 1\'-0"', .15: 'about 5/32" = 1\'-0"'}.get(s))
    draw_walls(h, v, "basement", -10.0); draw_items(h, v, "basement"); draw_stairs(h, v, "basement", labels=False); rooms(h, v, "basement")
    for lv in ("basement", "main"): runs(v, lv, kinds, label=lv == "main")
    for f in R["fixtures"]["list"]:
        if f["level"] == "basement" and f["type"] == "bar": v.circle((f["x"], f["y"]), .45, "water"); v.text(f["x"], f["y"] - 1.2, "BAR SINK", .06, bg=True)
    for k, u in SV.CELLAR["units"].items():
        b = u["box"]
        if b[0] > 36: v.rect(b[0], b[1], b[3], b[4], "none", "hidden"); v.text((b[0] + b[3]) / 2, b[1] - .9, k, .065, bold=True, bg=True)
    cu = next(q for q in SV.PLANT if q["id"] == "CU-W"); b = cu["box"]; v.rect(b[0], b[1], b[3], b[4], "grey", "cut", lw=.9); v.text((b[0] + b[3]) / 2, b[1] - .9, "CU-W", .065, bold=True, bg=True)
    return v


def p101(h, proj, R):
    sh = Sheet("P-101", "Plumbing: plans, riser, sizing", proj); kinds = ("drain", "vent", "water", "gas")
    for k, lv in enumerate(("main", "second")):
        v = plan(h, sh, lv, (.7, 13.4 - k * 11.6), f"{LV[lv]}: drains, vents, water (runs in the floor zone under it)", R, kinds=kinds, loads=False)
        for f in R["fixtures"]["list"]:
            if f["level"] == lv: v.circle((f["x"], f["y"]), .45, "water"); v.text(f["x"], f["y"] - 1.0, f["type"].upper()[:3], .055)
    legend(sh, 17.4, 2.6, kinds)
    S38 = 3 / 8; b = next(b for b in h.attic_baths if not b["east"]); q = b["room"]                                 # the attic bath, enlarged: its shower drain and vent
    v = View(sh, "Attic bath W (E mirrored): shower drain", (25.3, 12.4), ((q[2] - q[0] + 3) * S38, (q[3] - q[1] + 2) * S38), (q[0] - 1.5, q[1] - 1.0), S38, '3/8" = 1\'-0"')
    draw_walls(h, v, "attic", 30.5); draw_items(h, v, "attic"); runs(v, "attic", ("drain", "vent"), label=False)
    for r in SV.RUNS:
        if r["id"] in ("S-W", "S-AW"): x, y, _ = r["pts"][0]; v.rect(x - .2, y - .2, x + .2, y + .2, "none", "edge", lw=1.0)
    o = b["outlet"]; d = b["drain"]
    x0_, y0_, x1_, y1_ = b["shower"]; v.text(d[0] + .1, d[1] - .75, "LINEAR DRAIN,\nTRAP UNDER", .065, ha="left", bg=True)
    v.text((x0_ + x1_) / 2, y0_ + 1.3, f"WALK-IN SHOWER\n{ftin(x1_ - x0_)} x {ftin(y1_ - y0_)}\nporcelain tiles to {ftin(b['top'])}", .065, bg=True); v.text(o[0] + 1.6, 47.0, "S-AW 2\" TO THE HEAD\nOF STACK W (CW BELOW)", .065, ha="left", color=COL["drain"], bg=True)
    v.text(o[0] - .6, q[3] + .55, "V-AW UP THE WET WALL TO THE AAV (6'-6\"), TOP FLAG REMOVABLE", .06, color=COL["vent"], bg=True)
    x0, y0 = 17.3, 21.8; zs = {"basement": -14, "main": 0, "second": 14, "attic": 28}; sc = .3                     # riser diagram, not to scale
    sh.ptext(x0, y0 + .9, "RISER DIAGRAM (NOT TO SCALE)", .16, bold=True)
    for lv, z in zs.items(): yy = y0 - (42 - z) * sc * .55; sh.pline([(x0, yy), (x0 + 6.8, yy)], .4, "#999999"); sh.ptext(x0 + 6.9, yy + .05, LV[lv].upper(), .085)
    Y = lambda z: y0 - (42 - z) * sc * .55
    for x, lab, ztop, zbot in ((x0 + 1.2, "STACK W (CW) 4\"", 28, -1.7), (x0 + 3.8, "STACK E (CE, CP) 4\"", 28, -1.7)):
        sh.pline([(x, Y(ztop + 3)), (x, Y(zbot))], 1.8, COL["drain"]); sh.ptext(x - .1, Y(ztop + 3.6), lab + "\nAAV in the attic shower's wet wall", .085)
        for z in (0, 14, 28): sh.pline([(x, Y(z + .5)), (x + .7, Y(z + .5))], 1.0, COL["drain"])
    sh.pline([(x0 + 1.2, Y(-1.7)), (x0 + 5.6, Y(-1.7)), (x0 + 5.6, Y(-3.0)), (x0 + 6.6, Y(-3.0))], 1.8, COL["drain"]); sh.ptext(x0 + 4.4, Y(-3.6), "BUILDING DRAIN 4\" TO SEPTIC (SL-7)", .085)
    sh.pline([(x0 + 5.0, Y(-1.7)), (x0 + 5.0, Y(-3.2)), (x0 + 6.6, Y(-3.2))], 1.2, COL["vent"]); sh.ptext(x0 + 4.4, Y(-4.4), "MAIN VENT 3\" TO THE VENT PILLAR (SL-9)", .085, color=COL["vent"])
    sh.pline([(x0 + 2.6, Y(0)), (x0 + 2.6, Y(-1.7))], 1.2, COL["drain"]); sh.ptext(x0 + 2.0, Y(1.2), "KITCHEN 3\"", .085)
    sh.pline([(x0 + .3, Y(-13)), (x0 + .3, Y(-11)), (x0 + 1.0, Y(-11)), (x0 + 1.0, Y(-1.7))], 1.0, "#555555"); sh.ptext(x0 - .1, Y(-13.5), "EJECTOR / BAR PUMP", .085)
    basement_inset(h, sh, (19.9, 1.3), .12, "Basement: bar sink drain (pumped) and water", R, ("drain", "water"))
    F = R["fixtures"]["total"]; FX = h.p["mep"]["fixtures"]
    rows = [[t, n, FX[t][0], FX[t][1], f"{FX[t][0] * n:g}", f"{FX[t][1] * n:g}"] for t, n in sorted(F.items())] + [["TOTAL", sum(F.values()), "", "", f"{R['dfu_total']:g}", f"{R['sfu']:g}"]]
    yb = sh.table(17.3, 10.9, ["Fixture", "No.", "DFU", "WSFU", "DFU", "WSFU"], rows, [1.6, .6, .6, .6, .7, .7], h=.085, title="FIXTURE UNITS (OBC 7.4.9, ASSUMED values)")
    s = R["septic"]; w = R["well"]
    sh.table(22.6, 10.9, ["Item", "Size"], [["Stacks", ", ".join(f"{k} {v}\"" for k, v in R["stacks"].items()) + f"; building drain {R['building_drain']}\" at 2%"],
                                            ["Peak demand", f"{R['peak_ls']:.2f} L/s (Hunter, {R['sfu']:.0f} WSFU)"], ["Well", f"{w['depth']:.0f} m drilled; {w['day']:.0f} L/day; cisterns 2 x 2000 L"],
                                            ["Septic flow", f"{s['Q']:,.0f} L/day (limit {s['limit']:,} without MECP)"], ["Tanks", f"{s['tank']:,.0f} L (2 days), treatment unit (Level IV)"],
                                            ["Bed", f"Type A: stone {s['stone']:.0f} m2, sand {s['sand']:.0f} m2, mantle {h.p['mep']['septic']['mantle_m']:g} m; fill about {s['fill']:.0f} m2"]], [1.4, 4.4], h=.085, title="WATER, DRAINAGE, SEPTIC")
    sh.side_notes(["1. Stacks rise in drywall chases (CW in the study / laundry and CW2 above it in bedroom 2, CE in bedroom 3, each on the stone between two windows; CE dropping in the second-floor zone to CP on the pantry's west wall). No pipe in stone but through the sleeve stones.",
                   "2. Stack vents end in air admittance valves (accessible behind the removable top tile panel of each attic shower's wet wall); the one open vent leaves below grade through SL-9 and rises in a granite vent pillar on the site. "
                   "Both need approval as an alternative solution (OBC 7.5); the roof stays unpierced.", "3. Drains fall 1% in the floor zones (11 in clear under the joists); crossings of the frame beams are designed web openings.",
                   "4. Nothing under the basement floor: the plant room drains and the bar sink are pumped.", "5. Attic baths: each walk-in shower drains by a linear drain along its back wall, trapped under it, through a 2 in branch in the attic floor zone (S-AW, S-AE) to the head of its stack; the trap arm's vent rises in the wet wall.",
                   f"6. Septic flow {s['Q']:,.0f} L/day is {100 * s['Q'] / s['limit']:.0f}% of the 10,000 L/day Part 8 limit, the galleries' floor counted" + (": MINISTRY APPROVAL (ECA) REQUIRED BEFORE CONSTRUCTION." if s["Q"] > s["limit"] else ".")]); return sh


def e101(h, proj, R):
    sh = Sheet("E-101", "Electrical: single line, panels, load calculation", proj); el, b, g = R["elec"], R["battery"], R["generator"]
    x, y = 1.0, 21.6; box = lambda x0, y0, w, hh, s: (sh.pline([(x0, y0), (x0 + w, y0), (x0 + w, y0 - hh), (x0, y0 - hh), (x0, y0)], 1.0), sh.ptext(x0 + w / 2, y0 - hh / 2, s, .1, ha="center", va="center", bold=True))
    sh.ptext(x, y + .6, "SINGLE LINE (NOT TO SCALE)", .16, bold=True)
    box(x, y, 2.2, .8, "UTILITY\n120/240 V\nunderground"); sh.pline([(x + 2.2, y - .4), (x + 3.0, y - .4)], 1.4); box(x + 3.0, y, 1.6, .8, "METER\npedestal")
    sh.pline([(x + 4.6, y - .4), (x + 5.4, y - .4)], 1.4); box(x + 5.4, y, 2.4, .8, f"MAIN {el['service']} A\nservice disconnect")
    sh.pline([(x + 7.8, y - .4), (x + 8.6, y - .4)], 1.4); box(x + 8.6, y + .2, 3.0, 1.2, f"MICROGRID INTERCONNECT\nand transfer switch\n(grid / battery / generator)")
    box(x + 8.6, y - 2.0, 3.0, .9, f"BATTERY {b['whole_nominal']:.0f} kWh\nPCS {b['pcs_kw']} kW, grid-forming"); sh.pline([(x + 10.1, y - 1.0), (x + 10.1, y - 2.0)], 1.4)
    box(x + 12.4, y - 2.0, 2.6, .9, f"GENERATOR {g['kw']} kW\npropane, auto-start"); sh.pline([(x + 11.6, y - .4), (x + 13.7, y - .4), (x + 13.7, y - 2.0)], 1.4)
    sh.pline([(x + 8.6, y - .7), (x + 6.6, y - .7), (x + 6.6, y - 3.6)], 1.4); box(x + 5.0, y - 3.6, 3.2, .9, "MAIN PANEL MDP\n(whole house)")
    sh.pline([(x + 6.6, y - 4.5), (x + 6.6, y - 5.2), (x + 2.0, y - 5.2), (x + 2.0, y - 5.6)], 1.2); box(x + .6, y - 5.6, 2.8, .8, "PANEL EP\nessentials")
    sh.pline([(x + 6.6, y - 5.2), (x + 6.6, y - 5.6)], 1.2); box(x + 5.2, y - 5.6, 2.8, .8, "PANEL W\nwest wing (1W7)")
    sh.pline([(x + 6.6, y - 5.2), (x + 11.2, y - 5.2), (x + 11.2, y - 5.6)], 1.2); box(x + 9.8, y - 5.6, 2.8, .8, "PANEL E\neast wing (1E4)")
    sh.ptext(x, y - 6.9, "On a grid outage the interconnect opens and the battery carries the whole house; the generator starts on a low state of charge (or a long cold snap)\n"
             "and recharges it. A shed list drops the heat pumps' second module, then all but panel EP, if both are short.", .095)
    A = lambda kw, n=2: next(a for a in (15, 20, 30, 40, 50, 60, 70, 80, 100, 125, 150, 175, 200, 225) if a >= kw * 1000 / (240 if n == 2 else 120) * 1.25)
    hp = R["gshp"]["module_kw"] * h.p["mep"]["gshp"]["derate_design"] / h.p["mep"]["gshp"]["cop_design"]
    MDP = [["1-2", "Heat pump module 1", "2P", A(hp)], ["3-4", "Heat pump module 2", "2P", A(hp)], ["5-6", "Hot water heat pump", "2P", A(8 / 2.8)], ["7-8", "DOAS (fans, DX stage, reheat)", "2P", A(4.5)],
           ["9-10", "Loop and zone pumps", "2P", A(1.7)], ["11-12", "Panel W (feeder)", "2P", 100], ["13-14", "Panel E (feeder)", "2P", 125], ["15-16", "Panel EP (feeder)", "2P", 100],
           ["17", "Fan-coils and unit heater", "1P", 20], ["23", "Make-up air unit (interlocked with the hood)", "1P", 20], ["24-25", "Buffer tank element, 10 kW (interlocked: one module out)", "2P", 60], ["18", "Range hood", "1P", 20], ["19-20", "Dishwashers (2)", "1P", 20], ["21-22", "Spare", "2P", 60]]
    EP = [["1-2", "Well pump", "2P", 20], ["3-4", "Booster pump", "2P", 20], ["5", "Septic treatment unit and effluent pump", "1P", 20], ["6", "Refrigerators", "1P", 20], ["13-14", "Walk-in freezer condensing unit", "2P", 20], ["15-16", "Walk-in cooler condensing unit", "2P", 15], ["17-18", "Walk-in evaporators, defrost, door heaters, lights", "2P", 20], ["7", "Essential lighting", "1P", 15],
          ["8", "Network, alarms, controls", "1P", 15], ["9", "ERV fans (on the DOAS)", "1P", 15], ["10", "Radiant circulators (one per wing)", "1P", 15], ["11", "Ejector and bar pump", "1P", 20], ["12", "Heater damper, sump, radon fan", "1P", 15], ["19-20", "Propane vaporizer", "2P", 20], ["21", "Service cabinet heater", "1P", 15]]
    yb = sh.table(17.2, 22.9, ["Ckt", "Load", "Pole", "A"], MDP, [.7, 3.4, .5, .5], h=.09, title=f"MAIN PANEL MDP, {el['service']} A, 120/240 V")
    sh.table(22.8, 22.9, ["Ckt", "Load", "Pole", "A"], EP, [.6, 3.6, .5, .5], h=.09, title="PANEL EP, ESSENTIALS, 100 A")
    W_ = [r for r in h.rooms if r.finish == "finished" and r.level != "basement" and (r.rects[0][0] + r.rects[0][2]) / 2 < 56 and r.name not in ("Great hall", "Entry")]
    E_ = [r for r in h.rooms if r.finish == "finished" and r.level != "basement" and (r.rects[0][0] + r.rects[0][2]) / 2 >= 56 and r.name not in ("Great hall", "Entry")]
    yb2 = sh.table(17.2, yb - .4, ["Panel", "Serves", "Circuits"], [["W", f"{len(W_)} rooms of the west wing and attic west, the great hall and the basement west", f"about {2 * len(W_) + 10} (lighting 15 A, receptacles 20 A, AFCI)"],
                                                                     ["E", f"{len(E_)} rooms of the east wing and attic east, the kitchen", f"about {2 * len(E_) + 14} (kitchen counters 20 A each)"]], [.7, 4.6, 3.0], h=.09, title="WING PANELS (on partitions, never on stone)")
    C = [["Living area (8-110)", f"{el['living']:.0f} m2"], ["Basic load", f"{el['basic'] / 1000:.1f} kW"], ["Space heating (8-106: heat pump input)", f"{el['space'] / 1000:.1f} kW (cooling {el['cool_in'] / 1000:.1f} kW, the larger counted)"],
         ["Hot water", f"{el['dhw'] / 1000:.1f} kW"], ["Other loads over 1.5 kW", f"{el['other'] / 1000:.1f} kW"], ["Calculated load", f"{el['calc'] / 1000:.1f} kW = {el['amps']:.0f} A"],
         ["Service", f"{el['service']} A (x {h.p['mep']['elec']['growth']} for growth)"], ["Design-day peak", f"{el['peak_kw']:.1f} kW at -30 C"]]
    yb3 = sh.table(17.2, yb2 - .4, ["CEC Rule 8-200", "Value"], C, [3.4, 4.9], h=.09, title="SERVICE LOAD CALCULATION")
    BT = [["Whole house, 3 days", f"{b['day_whole']:.0f} kWh/day at {b['t_snap']:g} C ({b['snap_heat']:.1f} kW of heat)", f"{b['whole_usable']:.0f} kWh usable; {b['whole_modules']} x {h.p['mep']['battery']['module_kwh']:g} kWh = {b['whole_nominal']:.0f} kWh"],
          ["Essentials only, 3 days", f"{b['day_ess']:.0f} kWh/day", f"{b['ess_usable']:.0f} kWh usable; {b['ess_modules']} modules = {b['ess_nominal']:.0f} kWh"],
          ["Generator", f"{g['kw']} kW propane; {g['lpd']:.0f} L/day at full house", f"tank {g['tank_usg']} USWG: {g['days']:g} days"]]
    sh.table(17.2, yb3 - .4, ["Backup", "Demand", "Size"], BT, [1.9, 3.3, 3.8], h=.09, title="BATTERY AND GENERATOR (usable = nominal x 0.9 DoD x 0.95 x 0.8 end of life)")
    sh.side_notes(["1. Design-stage sizes for the electrical engineer; ESA permit required. The battery must be a listed system (UL 9540 / CSA C22.2 No. 340) with an outdoor enclosure 3 m from the house.",
                   f"2. A {b['whole_nominal']:.0f} kWh battery is utility-scale for a house: it needs the ESA's and the utility's review, and NFPA 855 / CSA C22.1 Section 64 limits apply.",
                   "3. Panels W and E stand on drywall partitions in the storage closet and the pantry (on the wall at its north end, beside chase CP); the main panel, EP and the transfer equipment in the weatherproof service cabinet outdoors by the generator (2026-12-22: a flooded basement must not take the power); only the plant's sub-panel is in the basement.",
                   "4. Wiring runs in the drywall rooms' 2 1/2 in service layer and the floor zones; the bare-stone rooms get floor boxes and fittings fed from below."]); return sh


def e102(h, proj, R):
    sh = Sheet("E-102", "Electrical: power and lighting plans", proj)
    for k, lv in enumerate(("main", "second")):
        v = plan(h, sh, lv, (.7, 13.4 - k * 11.6), f"{LV[lv]}: panels, feeders, lighting and power by room", R, kinds=("conduit",), loads=False)
        for r in h.rooms:
            if r.level != lv or r.finish != "finished": continue
            q = max(r.rects, key=lambda q: (q[2] - q[0]) * (q[3] - q[1])); cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; pn = "W" if cx < 56 else "E"
            n = max(1, round(r.area / 150)); v.circle((cx - 2.5, cy - 2.2), .5, "edge"); v.text(cx - 2.5, cy - 3.3, f"L {pn}", .055); v.text(cx + 2.0, cy - 2.2, f"{n} x 20 A recept.", .055)
    sh.ptext(17.2, 22.9, "LIGHTING AND POWER", .16, bold=True)
    sh.ptext(17.2, 22.5, "\n".join(["Circle: lighting (the fixtures are a fit-out allowance; the circuits are on panel W or E as marked).",
                                    "Receptacles: one 20 A circuit per 150 sq ft of room, kitchen counters on their own circuits.",
                                    "Bare-stone rooms (hall, entry, rec room, the basement's west and east cross walls): floor boxes in the floor zone, uplights in the floor slots' plenum;",
                                    "  no box, conduit or fitting on the sandstone. The heater's ring chandelier was removed (A-503).",
                                    "Wiring: in the drywall rooms' 2 1/2 in service layer and in the floor zones; vertical runs in the chases.",
                                    "Feeders: main panel (outdoor service cabinet) through SL-2 to panel W through SL-10 and SL-11 in the main-floor zone; to panel E up CP."]), .11)
    basement_inset(h, sh, (17.4, 9.2), .15, "Basement: lounge, bar and arcade power; wine cooling", R, ("conduit", "pipe"))
    sh.ptext(17.4, 8.6, "\n".join(["E-B: bar and lounge circuits from panel W, under the plant room's beams and through SL-10, down inside the back bar: two refrigerators, ice maker,",
                                    "  the sink's drain pump, the back bar's onyx and shelf lighting, the vaults' LED, four arcade cabinets and the popcorn cart.",
                                    "R-W: refrigerant line sets from the condensing unit CU-W (plant room) to the cellar units WC-1 (north wine wall), WC-3 (west) and WC-2 (reserve cellar),",
                                    "  in the main-floor zone through SL-10 and SL-11, between the spiral wells and the heater's basin. CU-W and the cellar units on their own 240 V circuit from the plant sub-panel (backed by",
                                    "  the whole-house battery and the generator)."]), .1)
    sh.side_notes(["1. Lighting design (scenes, fixtures) is fit-out; this sheet fixes circuits and routes only.", "2. Lightning protection: duplex down conductors at each gable (S-001)."]); return sh


def c101(h, proj, R):
    sh = Sheet("C-101", "Site services plan", proj); lot = h.p["mep"]["lot"]; sc = 1 / 30
    v = View(sh, "Site services", (.8, 1.2), ((lot[2] - lot[0] + 20) * sc, (lot[3] - lot[1] + 20) * sc), (lot[0] - 10, lot[1] - 10), sc, '1" = 30\'-0"')
    v.poly(sg.box(*lot).exterior.buffer(.4), "none", "center"); v.text((lot[0] + lot[2]) / 2, lot[3] - 6, "LOT LINE (ASSUMED UNTIL THE SURVEY)", .09, bg=True)
    t = h.tw; v.rect(-t, -t, h.L + t, h.D + t, "granite", "cut"); v.rect(-16, -27, h.L + 16, h.D + 24, "none", "light"); v.text(56, 25, "HOUSE", .14, bold=True, bg=True)
    S = SV.SITE
    for k in ("tank", "bed"): b = S[k]["box"]; v.rect(*b, "gravel" if k == "bed" else "grey", "edge"); v.text((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, S[k]["name"], .075, bg=True)
    for k in ("generator", "ess", "service", "propane", "pedestal"): b = S[k]["box"]; v.rect(*b, "steel", "steel"); v.text(b[2] + 3, (b[1] + b[3]) / 2, S[k]["name"], .075, ha="left", bg=True)
    for q in S["snorkels"] + [S["vent"]]: v.rect(*q["box"], "granite", "edge")
    v.text(124, 18, "SNORKELS", .07, ha="left", bg=True); v.text(121, 81, "VENT PILLAR", .07, ha="left", bg=True)
    w = S["well"]["c"]; v.circle(w, 2.0, "cut", "steel"); v.text(w[0] + 4, w[1], S["well"]["name"], .075, ha="left", bg=True)
    sep = h.p["mep"]["sep"]; v.circle(w, sep["bed"]["well"] / .3048, "hidden"); v.text(w[0], w[1] - sep["bed"]["well"] / .3048 - 4, "15 m FROM THE WELL", .07, bg=True)
    for x, y in R["gshp"]["bores"]: v.circle((x, y), 1.0, "edge", "steel")
    bx = [p[0] for p in R["gshp"]["bores"]]; by = [p[1] for p in R["gshp"]["bores"]]
    v.text((min(bx) + max(bx)) / 2, min(by) - 8, f"BORE FIELD: {R['gshp']['n']} x {R['gshp']['depth']:.0f} m, {R['gshp']['spacing']:g} m apart (header vault at the house)", .08, bg=True)
    for s, kd, pts in SV.SITE_LINES: v.line(pts, "edge", lw=1.4, color=COL.get({"loop": "pipe", "elec": "conduit"}.get(kd, kd), "#555555"))
    rows = [[a, b_, f"{d:.1f}", f"{req:g}", "ok" if d >= req else "SHORT"] for a, b_, d, req in SV.separations(h)]
    sh.table(17.6, 22.9, ["From", "To", "m", "Req. m", ""], rows, [2.2, 2.0, .7, .8, .7], h=.09, title="SEPARATIONS (OBC 8.2.1.6, CSA B149.1, NFPA 855; ASSUMED readings, confirm)")
    legend(sh, 17.7, 12.5, ("drain", "vent", "water", "pipe", "conduit", "gas"))
    sh.side_notes(["1. The lot is bare rock: the septic system is a treatment unit (Level IV) and a raised Type A bed on imported fill with its mantle; no in-ground bed." + (" MINISTRY APPROVAL (ECA) REQUIRED BEFORE CONSTRUCTION." if h.p["mep"]["septic"]["route"] == "ECA" else ""),
                   "2. All lines are buried below frost in trenches blasted in the rock, insulated where shallow; they enter the house only through the sleeve stones.",
                   "3. Three granite snorkels at the east gable: the intakes (heater, DOAS, kitchen make-up air) in one, the DOAS exhaust 10 ft south under the hood's outlet, the radon exhaust south of that. Gas lines go round the pads, never under them; a vaporizer stands by the propane tank; the main vent rises in a granite pillar.",
                   "4. Bores: thermal response test before the field is fixed; grouted full depth.", "5. Survey, a hydrogeologist's well location and the septic designer's percolation work are needed.",
                   f"6. Hail: the generator, battery and service cabinets have {h.p['hail']['lid_mm']:g} mm galvanized steel lids that overhang the louvres; the makers must accept them."]); return sh


def sheets(h, proj):
    R = run(h)
    n = ["1. Radiant floors heat and cool every finished room, above the dew point (a sensor stops each loop first). The DOAS supplies dried fresh air through small ducts and the brushed stainless floor slots.",
         "2. Concealed fan-coils only where the calcs say the floor cannot hold the room (FC). Nothing hangs in, or is fixed to, a bare-stone room; its air comes in through floor slots.",
         "3. Ducts and mains run in the floor zones (11 in clear under the joists); crossings of the frame beams are designed web openings. Every stone wall is crossed by a sleeve stone (SL).",
         "4. The heater stays the only roof penetration: the DOAS breathes through snorkels at the east gable.",
         "5. Radon: a membrane on the floor's glass, sealed to walls, posts and lids; V-RN and its fan draw on the gravel under it. Eleven interlinked CO alarms: bedrooms, hall, kitchen, rec room, lounge, plant room.",
         "6. A-F / A-FC bring the heater its own outdoor air: 8 in insulated, a tight damper at the gable, then a lidded channel in the basement floor, under the round room's north arch, into the table's pedestal."]
    return [hvac(h, proj, R, ("basement", "main"), "M-101", "HVAC plans: basement and main floor", n), hvac(h, proj, R, ("second", "attic"), "M-102", "HVAC plans: second floor and attic", n),
            m201(h, proj, R), p101(h, proj, R), e101(h, proj, R), e102(h, proj, R), c101(h, proj, R)]
