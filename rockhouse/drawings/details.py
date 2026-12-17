"""Cover, details, stone shop drawings, structure, schedules, services."""
import math
import numpy as np
import shapely.geometry as sg
from shapely.ops import unary_union
from matplotlib.patches import Polygon as MPoly
from .engine import Sheet, View, ftin, inch, LAYERS
from .arch import stone_polys, grid_lines, draw_walls, S316, S14, NORTH, legend, roof_outline, draw_stair
from ..calcs import checks
from .. import stone as ST
from ..model import ROOT


def cover(h, proj, index, render=None):
    sh = Sheet("G-001", "Cover and index", proj)
    sh.ptext(1.1, 22.9, "ROCKHOUSE", .8, bold=True); sh.ptext(1.15, 21.75, "A granite, sandstone and stainless steel house designed for a 10,000-year shell", .22)
    if render and render.exists(): sh.image(render, 1.1, 9.9, 19.9, 19.9 * 9 / 16)
    else: sh.pline([(1.1, 9.9), (21, 9.9), (21, 21.1), (1.1, 21.1), (1.1, 9.9)])
    q = checks.quantities(h); t = lambda f3, g: f"{f3 * g / 2000:,.0f}"
    gross = {lv: 112 * 36 for lv in ("basement", "main", "second")}; hall = 33 * 26
    gr = q["roof_granite"] + q["wall_granite"] + q["pier_granite"]; ss = q["sandstone_walls"] + q["ribs"] + q["planks"]
    sh.table(21.8, 21.6, ["Sheet", "Title"], index, [1.3, 5.0], h=.115, title="DRAWING INDEX", rh=.235)
    sh.table(21.8, 21.6 - .3 - (len(index) + 1) * .235 - .6, ["Project data", ""], [
        ["Interior, inside stone", f"112'-0\" x 36'-0\""], ["Outside, ring wall", "119'-0\" x 43'-0\""], ["Main floor area", f"{gross['main']:,} sf"], ["Second floor area", f"{gross['second'] - hall:,} sf + open hall"],
        ["Basement area", f"{gross['basement']:,} sf"], ["Bedrooms", "4, each 407 sf net"], ["Ridge above grade", ftin(h.ridge_top - h.lv['grade'])], ["Granite", f"{t(gr, 168.7)} tons"], ["Sandstone", f"{t(ss, 146.4)} tons"]], [2.6, 3.7], h=.115, title="PROJECT DATA", rh=.25)
    sh.ptext(1.1, 9.4, "READ THIS FIRST", .18, bold=True)
    sh.ptext(1.1, 9.0, "\n".join([
        "1. This set is a coordinated design proposal with calculations. It is not sealed and must not be built from until an Ontario professional engineer has verified and sealed the structure, and the code review is complete.",
        "2. The 10,000-year target covers the shell: granite, sandstone, ribs, piers and rock foundations. Glass, framing, drywall, insulation, wiring, plumbing and appliances have ordinary lives. They are replaceable from inside.",
        "3. Duplex stainless steel carries the roof and floors in service. Nobody has evidence of stainless performance beyond about a century, so the stone roof and walls are shaped to stand alone if it is lost. Floors would not survive that loss.",
        "4. The granite uses no sealant. It keeps water out by lapped joints, upstands and drained gutters. This is verified by geometry and calculation only. Build a full-size wall and roof panel and test it for wind-driven rain before ordering stone.",
        "5. Snow, wind and earthquake values are conservative placeholders. Replace them with the OBC SB-1 values for the actual municipality.",
        "6. Sandstone properties are assumed. Quarry testing for strength, absorption and freeze-thaw is required before design is final."]), .135, wrap=178)
    return sh


def criteria(h, proj):
    sh = Sheet("G-002", "Design criteria and site", proj); p = h.p; c = p["climate"]; L = checks.loads(h); m = p["materials"]
    y = sh.table(1.1, 22.8, ["Item", "Value", "Status / source"], [
        ["Ground snow Ss / Sr", f"{c['Ss']} / {c['Sr']} kPa", "PROVISIONAL, confirm in OBC SB-1"], ["Roof snow, no slope reduction", f"{L['snow']:.1f} kPa", "0.8 Ss + Sr"], ["Wind q 1/50", f"{c['q50']} kPa", "PROVISIONAL, confirm in OBC SB-1"],
        ["Seismic Sa(0.2)", f"{c['Sa02']} g", "PROVISIONAL, confirm for site"], ["Roof dead load, on plan", f"{L['roof_dead']:.1f} kPa", f"Granite {L['granite']:.1f} + sandstone {L['plank']:.1f}"], ["Roof factored load", f"{L['roof_factored']:.1f} kPa", "1.25 D + 1.5 S"],
        ["Floor live load", f"{p['live']['floor']} kPa living, {p['live']['bedroom']} bedrooms", "At or above OBC residential"], ["Rock bearing", f"{p['rock_bearing_kpa']} kPa", "ASSUMED, geotechnical report required"], ["Erosion, design", "8.7 mm per 1,000 years", "Igneous outcrop mean, Portenga & Bierman 2011"], ["Erosion, upper check", "25 mm per 1,000 years", "Temperate outcrop mean, all rocks, same source"]],
        [3.6, 3.6, 5.2], h=.125, title="DESIGN LOADS AND CRITERIA")
    y2 = sh.table(1.1, y - .6, ["Material", "Unit weight", "Strength used", "Basis"], [["Granite", f"{m['granite']['gamma']} kN/m3", f"f'c {m['granite']['fc']} MPa, MOR {m['granite']['mor']} MPa", "ASTM C615 minimum"], ["Sandstone", f"{m['sandstone']['gamma']} kN/m3", f"f'c {m['sandstone']['fc']} MPa, MOR {m['sandstone']['mor']} MPa", "ASSUMED, test quarry stone"], ["Duplex 2205", "77 kN/m3", "Fy 450 MPa, Fu 620 MPa", "Plate minimums"], ["Stone tension limit", "", "20% of MOR", "Long-term crack growth"]], [2.4, 2.4, 4.4, 3.2], h=.125, title="MATERIALS")
    s = 1 / 16; v = View(sh, "Site concept (no survey available)", (15.6, 8.6), (15.8, 13.6), (-66, -92), s, '1/16" = 1\'-0"')
    v.poly(sg.box(-40, -75, 152, 88), "none", "hidden"); v.poly(sg.box(-3.5, -3.5 - h.p["pier"]["hall_depth"], 115.5, 46.5).buffer(9), "gravel", "light"); v.poly(roof_outline(h), "roof", "cut"); v.line([(-5.5, 18), (117.5, 18)], "edge")
    v.line([(-12, 54), (124, 54), (124, -26), (-12, -26), (-12, 54)], "water", ls="--"); v.line([(124, -26), (160, -60)], "water"); v.note((142, -43), (84, -62), "Gravity drain in rock-cut trench, 1% minimum.\nOutlet below 16'-6\", screened, rock-armoured", .11)
    v.note((56, 52), (30, 72), "Granite splash apron over drain, falls 5% away", .11); v.line([(50, 88), (50, 52)], "light"); v.line([(62, 88), (62, 52)], "light"); v.text(56, 80, "DRIVE / WALK", .09, rot=90); v.text(56, 10, "HOUSE", .16, bold=True, bg=True); v.text(56, -28.6, "PERIMETER DRAIN AT FOOTING", .09, color="#1668c7", bg=True)
    from .arch import north; north(sh, 30.6, 20.8)
    sh.ptext(1.1, y2 - .5, "SITE ASSUMPTIONS", .16, bold=True)
    sh.ptext(1.1, y2 - .85, "\n".join(["1. Flat lot on sound, massive granite or gneiss within 2 ft of grade. Geotechnical engineer to map joints, shear zones and groundwater.",
        "2. The lot must include a point lower than the basement drain, reached by gravity. A flat lot may not have one. This is the largest open question on the site.", "3. Big window faces south, away from the open north-west. Adjust for the real exposure. A lake-facing site may justify a different orientation and a deeper porch.",
        "4. Blast only by controlled perimeter methods. Loose or cracked rock under piers must be removed to sound rock.", "5. Keep trees at least 60 ft away. Over centuries, roots and fallen trunks are a bigger threat to the joints than rain."]), .13, wrap=100)
    sh.ptext(15.6, 7.2, "CODE ITEMS TO RESOLVE", .16, bold=True)
    sh.ptext(15.6, 6.85, "\n".join(["1. Structure is outside Part 9 prescriptive limits, so Part 4 design by a P.Eng. applies.", "2. Confirm building area and classification with the municipality. Ring-wall footprint is 5,117 sf (475 m2); roof projection is much larger.", "3. Height and zoning variance. Septic, well, gas (propane) and fire access approvals.",
        "4. Energy compliance (SB-12) by performance path. Large glass area and mass walls need modelling.", "5. Bedroom egress windows, smoke and CO alarms, garage or fuel separation, radon rough-in.", "6. CSA S16 does not cover stainless design directly. Engineer to select the governing standard, for example AISC 370."]), .13, wrap=100)
    return sh


# ------------------------------------------------------------ kitchen and stair
def kitchen(h, proj):
    sh = Sheet("A-401", "Kitchen", proj); s = S316 * 2; from .arch import draw_items, draw_openings, draw_doors
    v = View(sh, "Kitchen plan", (.9, 10.1), (39 * s, 35.5 * s), (75, -2.5), s, '3/8" = 1\'-0"'); draw_walls(h, v, "main", 4.0); draw_items(h, v, "main"); draw_openings(h, v, 4.0); draw_doors(h, v, "main")
    e = h.L - h.fin
    v.dim((99, 6.2), (104, 6.2), 4.6, h=.1); v.dim((104, 8), (e - 2.1, 8), 5.4, h=.1); v.dim((99, 6.2), (99, 20.8), 96.6, "y", h=.1); v.chain([2.8, 10.5, 15.5, 19.4, 24.5], 107.6, 109, "y", h=.085, metric=False)
    for x, y, t in ((101.5, 17.6, "ISLAND\n5'-0\" x 14'-7\""), (84, 22, "DINING"), (90, 27.5, "BREAKFAST ROOM"), (106, 31.5, "WALK-IN\nPANTRY")): v.text(x, y, t, .12, bold=True, bg=True)
    v.text(110.2, 13, "60 in gas range", .1, rot=90, bg=True); v.text(110.2, 22, "60 in fridge / freezer", .09, rot=90, bg=True); v.note((102.7, 13.4), (89, 11.5), "Island sink, cut from the slab", .11); v.note((98.5, 1.8), (83, 4), "Main sink under window, cut from the slab", .11)
    w = View(sh, "East wall elevation", (16.5, 14.6), (38 * s, 14 * s), (-1, -1), s, '3/8" = 1\'-0"')   # x axis = 36 - y (looking east, north on the left)
    X = lambda y: 36 - y
    w.rect(X(35.3), 0, X(.7), 12, "grey", "edge")
    for a, b, z0, z1, m in ((.7, 10.5, 0, 2.83, "wood"), (15.5, 19.4, 0, 2.83, "wood"), (.7, 10.5, 2.83, 3, "counter"), (15.5, 19.4, 2.83, 3, "counter"), (2.7, 10.3, 4.6, 8.5, "wood"), (15.7, 19.4, 4.6, 8.5, "wood"), (10.5, 15.5, 0, 3, "glass"), (10.5, 15.5, 6, 8.5, "glass"), (19.5, 24.5, 0, 7.5, "glass"), (25, 25.5, 0, 12, "white")): w.rect(X(a), z0, X(b), z1, m, "edge")
    for y in (4, 6, 8, 17.4): w.line([(X(y), 0), (X(y), 2.83)], "light"); w.line([(X(y), 4.6), (X(y), 8.5)], "light")
    w.line([(X(22), 0), (X(22), 7.5)], "edge"); w.line([(X(13), 0), (X(13), 2.6)], "edge")
    w.text(X(13), 1.4, "RANGE", .1, bg=True); w.text(X(13), 7.2, "HOOD", .1, bg=True); w.text(X(22), 5, "REFRIG.", .1, bg=True); w.text(X(30.5), 6, "PANTRY", .11, bold=True, bg=True); w.dim((X(.7), 0), (X(.7), 3), 36.5, "y", h=.09, metric=False); w.dim((X(35.3), 0), (X(35.3), 12), -.1, "y", h=.09)
    sx = .25; k = View(sh, "Integral granite sink, section", (16.8, 5.2), (46 * sx / 2 + 1.2, 22 * sx), (-3, -12), sx / 1.35, "about 2 1/4\" = 1'-0\"", unit="in")
    slab = sg.box(0, 0, 26, 2).difference(sg.box(4, -1, 20, 3)); bowl = sg.box(2.5, -10.5, 21.5, 0).difference(sg.box(4, -9, 20, 1)); k.poly(unary_union([slab, bowl]), "granite", "cut"); k.line([(4, -9), (11.5, -9.3), (12.5, -9.3), (20, -9)], "water"); k.dim((4, -9), (20, -9), -11.4, metric=False, h=.1)
    k.note((2, 1), (24, -6), "Counter and bowl from one block", .1) if False else None
    sh.ptext(23.6, 11.6, "KITCHEN NOTES", .16, bold=True)
    sh.ptext(23.6, 11.2, "\n".join(["1. Counters and sinks: 2 in granite. Sinks are milled from the same block as the counter so there is no seam at the bowl.", "2. Island slab is 5'-0\" x 14'-7\". Make it in two pieces with the joint clear of the sink. Each piece weighs about 1,000 lb.",
        "3. Range: about 130,000 BTU/h on propane. Provide make-up air sized to the hood. Gas fitter to design.", "4. Hood duct runs north in the ceiling above the pantry and leaves through the sheltered north recess. Nothing goes through the roof.",
        "5. Aisle between island and range is 5'-2 1/2\".", "6. Floor beams under the island are at grid 11. Counter and cabinet load is within the 4.5 kPa dead load allowance."]), .125, wrap=68)
    return sh


def stair(h, proj):
    sh = Sheet("A-402", "Stair and bannister", proj); s = S316 * 2; st = h.stair
    v = View(sh, "Stair section (looking west)", (1.1, 8.2), (38 * s, 36 * s), (-1, -16), s, '3/8" = 1\'-0"')
    for base, dash in ((0, False), (-14, False)):
        pts = []; z = base
        for a, b, t in st["steps"]: pts += [(a, base + t - st["rise"]), (a, base + t), (b, base + t)]
        pts += [(st["y1"], base + 14)]
        low = [(st["y1"], base + 14 - 1.0)] + [(b, base + t - 1.05) for a, b, t in reversed(st["steps"]) if t > 1.3] + [(st["y0"] + 1.9, base)]
        v.poly([(st["y0"], base)] + pts + low, "steel" if False else "wood", "cut")
        rail = [(a + .4, base + t + 3.0) for a, b, t in st["steps"]]; v.line(rail, "cut", lw=1.8)
        for a, b, t in st["steps"]:
            for q in ((a + .25, a + .65) if b - a < 1.2 else [a + .25 + .4 * i for i in range(12)]): v.line([(q, base + t), (q, base + t + 3.0 + (0 if b - a < 1.2 else 0))], "light", lw=.3)
    for z, x0 in ((14, 31), (0, 31), (-14, -1)): v.rect(x0, z - .17, 36, z, "wood", "cut")
    v.rect(0, -.17, 6, 0, "wood", "cut"); v.rect(31, 12, 36, 13.83, "wood", "edge"); v.rect(31, -2, 36, -.17, "wood", "edge")
    v.dim((6, 0), (6, 14), 3.2, "y", h=.1); v.dim((st["y0"], 0), (st["y1"], 0), -1.2, h=.1); v.dim((6, -14), (6, 0), 3.2, "y", h=.1)
    m = st["steps"][11]; v.note(((m[0] + m[1]) / 2, m[2]), (19, 3.2), f"Landing {ftin(st['landing'])} long at mid-height", .11); v.level(33, 14, "SECOND"); v.level(33, 0, "MAIN"); v.level(33, -14, "BASEMENT")
    w = View(sh, "Balcony bannister, elevation and section", (17.2, 12.6), (10.2, 9.2), (-.5, -2.6), 1.0, '1" = 1\'-0"')
    w.rect(-.5, -2.0, 7.2, 0, "wood", "edge"); w.rect(-.5, 3.36, 7.2, 3.5, "wood", "cut")
    for k in range(20): w.rect(-.3 + k * .375, .25, -.3 + k * .375 + .055, 3.36, "steel", "steel", lw=.3)
    for x in (.4, 4.4): w.rect(x, 0, x + .17, 3.36, "steel", "steel")
    w.rect(-.5, .18, 7.2, .25, "steel", "steel", lw=.4); w.dim((6.8, 0), (6.8, 3.5), 7.5, "y", h=.11); w.dim((.485, 4), (4.485, 4), 4.2, h=.11, metric=False); w.note((1.39, 1.5), (2.2, -1.2), "Balusters 4 1/2 in c-c, 3 7/8 in clear", .11)
    w.rect(8.4, -2, 9.2, -.17, "steel", "steel"); w.rect(8.3, -.17, 9.6, 0, "wood", "edge"); w.rect(8.5, 0, 8.62, 3.36, "steel", "steel"); w.rect(8.43, 3.36, 8.69, 3.5, "wood", "cut"); w.text(8.8, -1.1, "G1", .13, color="white", bold=True)
    sh.ptext(17.2, 11.2, "NOTES", .16, bold=True)
    sh.ptext(17.2, 10.8, "\n".join([f"1. {st['n']} risers at {inch(st['rise'] * 12)}, treads 11 in, clear width 3'-10\" inside rails.", "2. Balcony guard 42 in. Balusters at 4 1/2 in centres leave 3 7/8 in clear, so a 4 in ball cannot pass.", "3. Posts are 2 in square duplex steel, welded to brackets on girder G1 at 4'-0\" maximum.", "4. Guard design loads to OBC 4.1.5.14: 0.75 kN/m on the rail and a 1.0 kN point load. Engineer to size brackets.", "5. The balcony is the second-floor hallway. It runs the full width of the great hall and looks down on the living room and out through the two-storey window.", "6. The basement stair sits directly below and keeps more than 12 ft of headroom, less the stair structure."]), .13, wrap=88)
    return sh


# ------------------------------------------------------------ windows
def windows(h, proj):
    sh = Sheet("A-501", "Window details", proj); s = S316 * 2; pz = h.z_plank
    v = View(sh, "Two-storey window, interior elevation (looking south)", (.9, 11.9), (36.5 * s, 25.6 * s), (37.8, -1.5), s, '3/8" = 1\'-0"'); g = h.glass; X = lambda x: 112 - x
    v.rect(38, 0, 74, 24, "grey", "edge")
    for a, b in h.glass_bays:
        a, b = X(b), X(a); v.rect(a, g["z0"], b, g["z1"], "glass", "cut")
        for k in (1, 2): x = a + (b - a) * k / 3; v.line([(x, g["z0"]), (x, g["z1"])], "cut", lw=1.8)
        for z in (8, 15.25): v.line([(a, z), (b, z)], "edge", lw=1.1)
    for x in h.hall_lines: v.rect(X(x) - 1.5, 0, X(x) + 1.5, 24, "sandstone", "cut"); v.text(X(x), 12, "SANDSTONE PIER, EXPOSED", .09, rot=90, bg=True)
    v.chain(sorted({round(X(q), 3) for ab in h.glass_bays for q in ab}), -.95, 0, h=.1, metric=False) if False else [v.dim((X(b), 0), (X(a), 0), -.95, h=.1, metric=False) for a, b in h.glass_bays]; v.dim((X(g["x1"]), g["z0"]), (X(g["x1"]), g["z1"]), 39.0, "y", h=.1)
    def niche(v, dp, sill, head, zs):
        v.rect(-2.5, -3, 0, sill - .75, "sandstone", "cut"); v.rect(-3.5, -3, -2.5, sill - .85, "granite", "cut")
        fall = math.tan(math.radians(10)); v.poly([(-3.75, sill - .85 - 0), (0, sill - .75 + .0), (0, sill + .25), (-.4, sill + .25), (-.4, sill), (-3.75, sill - 3.35 * fall * 1.0)], "granite", "cut") if sill - 3.35 * fall > sill - .85 else None
        v.rect(0, sill + .0, .42, head, "glass", "glass"); v.rect(.02, sill, .4, sill + .25, "steel", "steel"); v.rect(.02, head - .25, .4, head, "steel", "steel")
        v.rect(-2.5, head, 0, head + 1.6, "sandstone", "cut"); v.rect(-3.5, head - .25, -2.5, head + 1.6, "granite", "cut")
        v.rect(0.02, head, .7, head + 1.6, "wood", "edge"); v.rect(.02, -3, .7, sill - .0, "wood", "edge")
    s2 = .75; w = View(sh, "Sill and head at recess, section", (15.4, 12.2), (9.0, 9.6), (-5.6, 5.6), s2, '3/4" = 1\'-0"  (head shown at 10\'-0")')
    niche(w, 7, 8.0, 10.0, 0) if False else None
    H = 10.0; Z = 7.6
    w.rect(-2.5, 5.6, 0, Z - .6, "sandstone", "cut"); w.rect(-3.5, 5.6, -2.5, Z - .75, "granite", "cut")
    f = math.tan(math.radians(10)); w.poly([(-3.8, Z - .75), (-2.5, Z - .75), (-2.5, Z - .6), (0, Z - .6), (0, Z + .25), (-.4, Z + .25), (-.4, Z), (-3.8, Z - 3.4 * f)], "granite", "cut"); w.rect(-3.72, Z - .78, -3.62, Z - .68, "white", "edge")
    w.rect(.02, Z, .42, Z + .22, "steel", "steel"); w.rect(.17, Z + .22, .27, H - .22, "glass", "glass"); w.rect(.02, H - .22, .42, H, "steel", "steel")
    w.rect(-2.5, H, 0, 18, "sandstone", "cut"); w.poly([(-3.5, H - .25), (-2.5, H - .25), (-2.5, 18), (-3.5, 18)], "granite", "cut"); w.rect(-3.35, H - .27, -3.25, H - .17, "white", "edge")
    w.rect(.17, 5.6, .7, Z, "wood", "edge"); w.rect(.17, H + .05, .7, 18, "wood", "edge"); w.line([(-3.3, Z - 3 * f + .12), (-5, Z - 3.1 * f - .5)], "water")
    w.note((.22, 9.2), (1.6, 9.2), "Glazing unit, removable\nfrom inside", .11); w.note((-.2, Z + .25), (1.6, Z + 1.0), "3 in rear upstand in sill", .11); w.note((-2, Z - .3), (1.6, 6.4), "One-piece granite sill W3,\n10 deg fall, end dams", .11); w.note((-1.2, H + .8), (1.6, 11.6), "Sandstone lintel course", .11); w.note((-3.0, H - .1), (1.6, 13), "Granite head, drip groove,\n3 in lower than the glass head", .11); w.note((.4, 14), (1.6, 14.6), "2 in gap, insulated framing", .11); w.dim((-3.5, 15.4), (0, 15.4), 16.4, h=.11)
    p = View(sh, "Panel edge at pier, plan section", (25.2, 13.2), (6.4, 8.0), (-4.6, -5.2), s2, '3/4" = 1\'-0"')
    p.rect(-4.6, -2.5, -1.2, 0, "sandstone", "cut"); p.rect(-4.6, -5.2, -1.2, -2.5, "granite", "cut"); p.rect(-1.2 - .0, 0, -.98, .42, "steel", "steel") if False else None
    p.rect(-1.24, -.38, -1.06, -.04, "steel", "steel"); p.rect(-1.06, -.27, 3.9, -.17, "glass", "glass"); p.note((-1.15, -.2), (-.6, 1.8), "Frame sits in a 1/2 in rebate cut\nin the pier. Inner angle unbolts\nso glass comes out from inside", .1); p.rect(-1.06, -.16, -.94, -.04, "steel", "steel"); p.note((-2.5, -3.6), (-.7, -4.2), "Granite pier", .1); p.note((-2.5, -1.2), (-.7, -1.6), "Sandstone jamb", .1)
    s3 = S316; r = View(sh, "Rain shelter at the big window", (.9, 1.5), (44 * s3 * 1.3, 33 * s3 * 1.3 * .98), (-31, -3.5), s3 * 1.3, None)
    he = h.roof_zones[1][2]; zt = h.z_top(he); c5, s5 = math.cos(h.pitch), math.sin(h.pitch); WW = lambda n, q: (he + q * c5 + n * s5, zt + q * s5 - n * c5)
    r.poly([WW(0, 0), WW(0, 30), WW(1.5, 30), WW(1.5, .53), WW(33.5 / 12, .53), WW(33.5 / 12, 0)], "granite", "cut"); r.poly([WW(19 / 12, .6), WW(19 / 12, 30), WW(33 / 12, 30), WW(33 / 12, .6)], "sandstone", "cut"); r.rect(he + 2, -1.5, -3.5, -1.4, "granite", "edge"); r.rect(-2.5, 22.5, 0, 35, "sandstone", "cut"); r.rect(-3.5, 22.5, -2.5, 31, "granite", "cut"); r.rect(0, .5, .4, 22.5, "glass", "glass"); r.line([(-30, -1.5), (-3.5, -1.5)], "cut"); r.rect(-3.5, -3, 0, .5, "sandstone", "cut")
    for vv, col in ((4, "#9ecae1"), (6, "#6baed6"), (8, "#3182bd"), (10, "#08519c"), (12, "#08306b")):
        zn = min(((zt + he / (vv / 6.5)), he, zt), (WW(33.5 / 12, 0)[1] + WW(33.5 / 12, 0)[0] / (vv / 6.5), *WW(33.5 / 12, 0))); z1, y1 = zn[0], 0
        if z1 < -1.5: y1 = zn[1] + (zn[2] + 1.5) * vv / 6.5; z1 = -1.5
        r.line([(zn[1], zn[2]), (y1, z1)], "water", color=col, lw=1.2); r.text(y1 + .6 if y1 >= 0 else y1, z1 if y1 >= 0 else -2.5, f"{vv} m/s", .085, ha="left" if y1 >= 0 else "center")
    sh.table(12.6, 10.4, ["Wind at wall", "Big window wet up to", "Wing windows, main floor", "Wing windows, second floor"],
             [[f"{a} m/s ({a * 3.6:.0f} km/h)", "dry" if b <= g["z0"] else f"{ftin(b - g['z0'])} above sill", "dry" if c <= 1 else (f"{ftin(min(c, 10) - 1)} above sill" if c < 10 else "fully wet"), "dry" if c <= 15 else f"{ftin(c - 15)} above sill"] for a, b, c in checks.rain_reach(h)], [2.8, 3.2, 3.6, 3.8], h=.12, title="HOW FAR WIND-DRIVEN RAIN REACHES")
    sh.ptext(12.6, 7.2, "\n".join(["1. Table assumes 2 mm drops falling at 6.5 m/s and wind blowing straight at the wall. Side fins shelter the glass from angled wind.", "2. The big window stays dry in ordinary rain and gets wet at the bottom in storms. Main-floor windows in the wings get wet in almost any wind, so their granite sills, end dams and frames are detailed to drain. Deepening the wing piers to 9 ft would shelter them better and darken the rooms.",
        "3. Each panel meets the stone piers at both sides, at the inner face of the sandstone, 3'-3\" behind the granite face and up to 17'-6\" behind the pier noses.", "4. Frames are duplex steel with triple glazing. Expect to replace sealed units every 25 to 40 years. All are removed from inside.", "5. Mullions M1 span floor to head. Transoms are at 8'-0\" and 15'-3\". Lower panes must be safety glass.",
        "6. One casement per bedroom meets egress size. Big window is fixed; ventilation is mechanical plus casements in the wings."]), .125, wrap=165)
    return sh


# ------------------------------------------------------------ stone shop drawings
def iso(sh, mesh, at, size, title, az=-35, el=25):
    """Shaded parallel projection: z-buffer image plus vector edges with hidden lines removed."""
    V = mesh.vertices; V = np.c_[-V[:, 0], V[:, 2], V[:, 1]]                      # (-u, depth, up): right-handed, so the view is not a mirror image
    a, e = math.radians(az), math.radians(el); V = V @ np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]).T
    X, Z, D_ = V[:, 0], V[:, 2] * math.cos(e) + V[:, 1] * math.sin(e), V[:, 1] * math.cos(e) - V[:, 2] * math.sin(e)
    res = 170; sc = min(size[0] / np.ptp(X), size[1] / np.ptp(Z)) * .94; W_, H_ = int(size[0] * res), int(size[1] * res)
    px = (X - (X.min() + X.max()) / 2) * sc * res + W_ / 2; py = (Z - (Z.min() + Z.max()) / 2) * sc * res + H_ / 2
    zb = np.full((H_, W_), np.inf); im = np.ones((H_, W_, 4)); im[..., 3] = 0; Q = np.c_[X, D_, Z]; L = np.array([-.35, -.7, .62])
    for f in mesh.faces:
        (x0, x1, x2), (y0, y1, y2), d = px[f], py[f], D_[f]; den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9: continue
        n = np.cross(Q[f[1]] - Q[f[0]], Q[f[2]] - Q[f[0]]); n /= np.linalg.norm(n) + 1e-12; n = n if n[1] < 0 else -n
        xs, ys = np.arange(max(0, int(min(x0, x1, x2))), min(W_, int(max(x0, x1, x2)) + 2)), np.arange(max(0, int(min(y0, y1, y2))), min(H_, int(max(y0, y1, y2)) + 2)); gx, gy = np.meshgrid(xs, ys)
        l0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den; l1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den; l2 = 1 - l0 - l1
        zz = l0 * d[0] + l1 * d[1] + l2 * d[2]; m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6) & (zz < zb[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1])
        c = .56 + .4 * max(0, float(n @ L)); zb[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1][m] = zz[m]; im[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1][m] = (c * .95, c * .965, c, 1)
    sh.ax.imshow(im, extent=(at[0], at[0] + size[0], at[1], at[1] + size[1]), origin="lower", zorder=2, aspect="auto", interpolation="bilinear"); sh.ax.set_xlim(0, 36); sh.ax.set_ylim(0, 24)
    for (p, q), ang in zip(mesh.face_adjacency_edges, mesh.face_adjacency_angles):
        if ang < .02: continue
        n = max(2, int(math.hypot(px[p] - px[q], py[p] - py[q]) / 4)); t = np.linspace(0, 1, n + 1); ex, ey, ed = (v[p] + (v[q] - v[p]) * t for v in (px, py, D_)); vis = np.zeros(n + 1, bool)
        for dx in (-2, 0, 2):
            for dy in (-2, 0, 2):
                ix, iy = np.clip((ex + dx).astype(int), 0, W_ - 1), np.clip((ey + dy).astype(int), 0, H_ - 1); vis |= ed <= zb[iy, ix] + .12
        i = 0
        while i <= n:
            if vis[i]:
                j = i
                while j < n and vis[j + 1]: j += 1
                if j > i:
                    P = [(at[0] + ex[k] / res, at[1] + ey[k] / res) for k in (i, j)]; sh.ax.plot(*zip(*P), color="#222", lw=.8, zorder=3); sh.layout.add_line(*P, dxfattribs={"layer": "edge"})
                i = j
            i += 1
    sh.ptext(at[0] + size[0] / 2, at[1] - .05, title, .13, ha="center", bold=True)


def block_types(h, proj):
    sh = Sheet("ST-101", "Granite block types", proj); info = {"R1": "Covers most of the roof. 30 in exposed x 54 in (48 in over the great hall).", "R2": "First roof course. Drip groove; a leg at the bottom covers the sandstone plank end. Straight key, set square to the slope.", "R3": "Gable edge, made left and right handed. 3 in raised bar keeps water on the roof; a leg covers the plank end.",
        "R4": "Saddle over the ridge. Laps both slopes 22 in.", "W1": "Covers the walls. 24 in exposed x 54 in.", "W2": "One-piece outside corner. No joint on the arris.", "W3": "Recess sill. 10 deg fall, end dams, rear upstand."}
    for i, (code, name, fam, sp) in enumerate(ST.TYPES):
        m = ST.to_trimesh(ST.make(h, code)); c, r = i % 4, i // 4; x, y = 1.0 + c * 7.7, 13.6 - r * 9.6
        mm = m.copy()
        if code in ("R4", "W3"): mm.vertices = np.c_[m.vertices[:, 2], m.vertices[:, 1], m.vertices[:, 0]]; mm.invert()
        iso(sh, mm, (x, y + 1.0), (7.0, 7.4), f"{code}  {name.upper()}", az=-38 if code != "W2" else 45, el=28)
        w = m.volume / 1728; sh.ptext(x + 3.5, y + .62, f"{info[code]}\nVolume {w:.1f} cu ft, {w * 168.7:,.0f} lb", .105, ha="center")
    sh.ptext(24.2, 12.6, "SHOP NOTES", .16, bold=True)
    sh.ptext(24.2, 12.2, "\n".join(["1. Shapes are drawn from the same solids exported as STL files in out/stl, at true size in inches.", "2. Outer faces honed smooth. Joint faces sawn. Tolerance +/- 1/16 in on lap and key faces. Ease exposed arrises 1/4 in.", "3. All joints are dry, 3/8 in open. Do not fill, caulk or grout. Filling a joint traps water and defeats it.",
        "4. Reject blocks with cracks, mica bands, iron staining or sulphides. Absorption 0.40% maximum.", "5. Different granites may be mixed. Match thermal expansion within about 2 x 10^-6 per C and keep one type per course.", "6. Lift with clamps or the rear key. No lifting holes in the outer face.", "7. Special widths at openings and gable cuts: never less than 24 in, and keep side laps at least 12 in from joints above and below."]), .12, wrap=66)
    return sh


def _course(v, J, k, backing=14.0, cav=1.0, key=True, dx=0, col="granite"):
    """Draw granite course k with its sandstone in world orientation (inches)."""
    W = lambda n, s: J.world(n, s); P = [W(n, s + k * J.course) for n, s in ST.profile(J)]
    rear0 = J.slope * (J.lip + J.gap) + J.lap + J.gap; s0 = rear0 + 1 + J.key_h - J.course
    r = J.slope * (backing - cav) if J.kind == "roof" else 0
    b = sg.Polygon([W(J.t + cav, s0 + k * J.course), W(J.t + backing, s0 + r + k * J.course), W(J.t + backing, s0 + r + (k + 1) * J.course), W(J.t + cav, s0 + (k + 1) * J.course)])
    q = [W(J.t, rear0 + 1 + k * J.course), W(J.t + J.key_d, rear0 + 1 + k * J.course), W(J.t + J.key_d, rear0 + 1 + J.key_h + k * J.course), W(J.t, rear0 + 1 + J.key_h + k * J.course)]
    pk = sg.Polygon(q).buffer(.25, join_style=2); v.poly(b.difference(pk), "sandstone", "edge"); v.poly(unary_union([sg.Polygon(P), sg.Polygon(q).buffer(.01)]), "granite", "cut")


def interlock(h, proj):
    sh = Sheet("ST-102", "Interlock details", proj); W, R = ST.Joint(h, "wall"), ST.Joint(h, "roof")
    s = .125; a = View(sh, "Wall interlock, section", (.9, 11.6), (60 * s * 1.12, 11.0), (-14, -10), s, '1 1/2" = 1\'-0"', unit="in")
    for k in range(-1, 4): _course(a, W, k, cav=.5, backing=30)
    tf = W.lip + W.gap; y = 24 + W.slope * tf
    a.line([(-6, 24.6 + 14), (-.6, 24.6 + 8), (-.6, 24.3), (-2.5, 22)], "water"); a.dim((tf, y), (tf, y + W.lap), -5, "y", h=.1); a.dim((0, 60), (12, 60), 73.5, h=.1); a.dim((12.5, 60), (42, 60), 73.5, h=.1, text="Sandstone 30 in") ; a.dim((0, 24), (0, 48), -9, "y", h=.1)
    a.note((8.2, 25.6), (22, 18.5), "Shoulder falls outward 10 deg", .105); a.note((tf + 1.5, y + 5), (22, 31.5), "Upstand: water must climb 7 in", .105); a.note((14, 45), (22, 44.5), "Flared key drops into pocket and is\nlocked by the sandstone course above", .105)
    b = View(sh, "Roof interlock, section", (9.9, 11.6), (11.4, 11.0), (-30, -24), s, '1 1/2" = 1\'-0"', unit="in")
    for k in range(-2, 4): _course(b, R, k, cav=1.0, backing=15)
    W0 = lambda n, q: R.world(n, q); p0 = W0(0, 32); b.line([W0(-3.5, 52), W0(-2.6, 34), W0(-3.2, 28.5), W0(-1.5, 22), W0(-1.5, 4)], "water")
    b.note(W0(6, 30 + R.slope * 6), (-28, 47), "Shoulder falls outward 10 deg in the real\nworld, not square to the slope", .105); b.note(W0(R.lip + 2, 30 + R.slope * R.lip + 6), (-28, 57), "10 in upstand, 7 5/8 in vertical climb", .105); b.note(W0(-1, 1 - R.slope), (-28, 12), "2 in drip nose", .105)
    b.note(W0(R.t + .5, 2), (26, -21.5), "1 in cavity drains to the eave", .105); b.note(W0(R.t + 9, 14), (36, -13), "14 in sandstone plank", .105); b.note(W0(R.t + 8, 1 + R.slope * (R.lip + R.gap) + R.lap + R.gap + R.key_h + R.slope * 7), (43, -4), "Plank joints also fall outward", .105)
    s2 = .125 * 1.4; c = View(sh, "Roof side joint, section square to slope", (21.9, 16.4), (9.6, 4.8), (24, -24), s2, '2 1/8" = 1\'-0"', unit="in")
    J = R
    def lat(v, J, zz, w=54.0, rng=(20, 90)):
        g, lp, sl = J.gap, J.side_lap, J.side_lip; gx = lp / 2 + g + .5; f = lambda n: -n
        A = sg.box(rng[0], -J.t, w - g, 0).union(sg.box(w - g - .01, -sl, w + lp, 0)).difference(sg.box(w + .75 - g, -sl, w + 1.75 + g, -(sl - J.rib - g)))
        B = sg.box(w, -J.t, rng[1], 0).difference(sg.box(w - 1, -(sl + g), w + lp + g, 1)).union(sg.box(w + .75, -(sl + 1), w + 1.75, -(sl - J.rib))).difference(sg.box(w + gx - J.groove_w / 2, -(sl + g + J.groove_d), w + gx + J.groove_w / 2, -sl))
        v.poly(A, "granite", "cut"); v.poly(B, "granite", "cut"); return gx
    gx = lat(c, R, 0, rng=(26, 76)); c.line([(54 + 8.2, 5), (54 + 8.2, -11.5), (54 + gx, -13.3)], "water"); c.dim((54, 0), (62, 0), 2.2, h=.1, metric=False); c.dim((30, -18), (30, 0), 28.2, "y", h=.1, metric=False); c.dim((34, -12), (34, 0), 37, "y", h=.1, metric=False)
    c.text(34, 1.6, "Outer face", .1); c.note((54 + gx, -13.2), (63, -21.5), "Gutter runs the block length", .1); c.note((55.2, -11.6), (38.5, -20), "Water-stop rib", .1)
    d = View(sh, "Wall side joint, plan section", (21.9, 11.6), (9.6, 3.3), (24, -14.5), s2, '2 1/8" = 1\'-0"', unit="in"); gx = lat(d, W, 0, rng=(26, 76)); d.dim((34, -6.5), (34, 0), 37, "y", h=.1, metric=False)
    v = ST.verify(h, "roof"); ve = ST.verify(h, "roof", 87); w = ST.verify(h, "wall"); we = ST.verify(h, "wall", 87)
    rows = [["Blocks overlap when set", "0 cu in", "0 cu in"], ["Collision while sliding into place", f"{v['assembly_collision_in3']:.0f} cu in", f"{w['assembly_collision_in3']:.0f} cu in"], ["Vertical climb to pass the upstand", f"{v['upstand_mm']:.0f} mm", f"{w['upstand_mm']:.0f} mm"], ["Head from design gust, unvented joint", "143 mm", "143 mm"], ["Side joint water stop, vertical", f"{v['side_barrier_mm']:.0f} mm", "vertical joint, drains down"],
            ["Thinnest lip, new", f"{v['side_lip_left_mm']:.0f} mm", f"{w['side_lip_left_mm']:.0f} mm"], ["Thinnest lip after 10,000 years at 8.7 mm/ka", f"{ve['side_lip_left_mm']:.0f} mm", f"{we['side_lip_left_mm']:.0f} mm"], ["Field block weight", f"{v['weight_lb']:,.0f} lb", f"{w['weight_lb']:,.0f} lb"]]
    sh.table(1.1, 9.6, ["Checked on the 3D solids", "Roof", "Wall"], rows, [4.8, 2.4, 2.8], h=.12, title="JOINT CHECKS", rh=.28)
    sh.ptext(12.2, 9.6, "HOW THE JOINT KEEPS WATER OUT", .16, bold=True)
    sh.ptext(12.2, 9.2, "\n".join(["1. Shed. Most water runs down the face and off the nose. Courses lap like shingles, so it never meets an uphill joint.", "2. Drain. Water that enters a horizontal joint lands on a shoulder that falls outward and runs back out. Water that enters a side joint falls into the gutter, which empties over the course below.",
        "3. Block. To get further, water has to climb the upstand. A 3/8 in gap is too wide for capillary climb (about 2 mm), and the design gust can lift it 143 mm against 178 mm (wall) and 195 mm (roof).", "4. Second line. Anything that still gets through is in a drained cavity on sloping sandstone and leaves at the eave or base weeps.",
        "5. Erosion thins each block from the outer face only. The shoulder, upstand and gutter are inside the stone and keep working until the lip is gone.", "6. Known weak points: ice dams that pond water deeper than the laps, roots or nests blocking gutters, and stone cracked by impact. The cold vented attic, clear site and 168 lb/cu ft blocks reduce these. They do not remove them.",
        "7. Side joints rely on pressure equalization (assumed 75%). Prove this with a spray test of a full-size panel before production."]), .13, wrap=150)
    return sh


def edges(h, proj):
    sh = Sheet("ST-103", "Eave, ridge, base and corner", proj); R, W = ST.Joint(h, "roof"), ST.Joint(h, "wall"); s = .0833
    a = View(sh, "Eave", (.9, 12.6), (9.6, 9.6), (-44, -44), s, '1" = 1\'-0"', unit="in")
    for k in range(1, 5): _course(a, R, k, cav=1.0, backing=15)
    g = R.world; a.poly([g(0, 22), g(0, 30), g(R.lip + R.gap, 30 + R.slope * (R.lip + R.gap)), g(R.lip + R.gap, 30 + R.slope * (R.lip + R.gap) + R.lap), g(R.t, 30 + R.slope * (R.lip + R.gap) + R.lap), g(R.t, 4), g(0, 4)], "granite", "cut")
    a.poly([g(R.t, 4), g(R.t + 15.5, 4), g(R.t + 15.5, 10.4), g(R.t, 10.4)], "granite", "cut"); kk = R.slope * 14; su = R.slope * (R.lip + R.gap) + R.lap + R.gap + 1 + R.key_h; a.poly([g(R.t + 1, 11.2), g(R.t + 15, 11.2), g(R.t + 15, su + kk), g(R.t + 1, su)], "sandstone", "edge"); a.note(g(R.t + 10, 7), (26, -30), "Granite leg covers the plank end", .11); a.line([g(-1, 26), g(-1, 3), (g(0, 4)[0] - 1, -40)], "water"); a.line([g(R.t + .5, 40), g(R.t + .5, 10.8), g(R.t + 15.2, 10.8), (g(R.t + 15.2, 10.8)[0], -42)], "water"); a.note(g(5, 4), (4, -36), "R2 eave block, drip groove", .11); a.note(g(R.t + 12, 10.8), (26, -22), "Cavity drains through 3/4 in gap", .11)
    b = View(sh, "Ridge", (11.4, 12.6), (9.6, 9.6), (-57, -76), s, '1" = 1\'-0"', unit="in"); t = math.tan(h.pitch); c_ = math.cos(h.pitch)
    for sg_ in (1, -1):
        f = lambda d, n: (sg_ * (d * c_ + n * math.sin(h.pitch)), -d * math.sin(h.pitch) + n * c_)
        half = sg.box(.2, -200, 200, 200) if sg_ > 0 else sg.box(-200, -200, -.2, 200)
        b.poly(sg.Polygon([f(3, 0), f(90, 0), f(90, -18), f(-10, -18)]).intersection(half), "granite", "cut"); b.poly(sg.Polygon([f(-10, -19), f(90, -19), f(90, -33), f(-10, -33)]).intersection(half), "sandstone", "cut")
        for d in (34, 64): b.line([f(d, 0), f(d - 3, -13.75)], "edge")
        b.line([f(22, 12), f(26, 2), f(60, 1)], "water")
    T = 11.25; pr = [(0, T / c_)] + [(c_ * 22 + T * math.sin(h.pitch), -22 * math.sin(h.pitch) + T * c_), (c_ * 22 + .5 * math.sin(h.pitch), -22 * math.sin(h.pitch) + .5 * c_), (c_ * 2 + .5 * math.sin(h.pitch), -2 * math.sin(h.pitch) + .5 * c_)]
    b.poly(pr + [(-x, y) for x, y in reversed(pr[1:])], "granite", "cut"); b.note((0, 10), (18, 24), "R4 saddle, 3,200 lb, held by weight", .11); b.poly([(-9, -53), (9, -53), (9, -70), (-9, -70)], "sandstone", "edge"); b.note((0, -60), (20, -71), "Sandstone ridge beam between ribs", .11)
    d = View(sh, "Wall base and footing", (21.9, 12.6), (9.6, 9.6), (-50, -80), s, '1" = 1\'-0"', unit="in")
    d.rect(12.5, -80, 42, 35, "sandstone", "cut"); tf = W.lip + W.gap; zt = W.slope * tf; d.poly([(0, -80), (0, 0), (tf, zt), (tf, zt + W.lap), (12, zt + W.lap), (12, -80)], "granite", "cut"); _course(d, W, 0, cav=.5, backing=30); d.rect(-50, -80, 0, -42, "rock", "light", z=1); d.rect(-50, -42, 0, -18, "gravel", "light", z=1); d.poly([(-50, -21), (0, -16), (0, -22), (-50, -27)], "granite", "edge"); d.rect(50.4, 0, 65, 35, "wood", "edge"); d.rect(42, -2, 65, 0, "granite", "edge")
    d.note((-20, -22), (-46, 4), "Splash apron, 5% fall", .11); d.note((-20, -34), (-46, -62), "Crushed granite drain", .11); d.note((12.2, -1), (-46, 20), "Cavity weeps through side joints at base", .11); d.note((6, -50), (-46, -74), "Granite continues down\nto basement footing", .11)
    e = View(sh, "Outside corner, plan (two courses alternate)", (.9, 2.1), (8.6, 8.2), (-6, -70), s * 1.0, '1" = 1\'-0"', unit="in")
    L_ = sg.box(0, -12, 30, 0).union(sg.box(0, -30, 12, 0)); e.poly(L_, "granite", "cut"); e.rect(30.4, -12, 84, 0, "granite", "cut"); e.rect(0, -84, 12, -30.4, "granite", "cut"); e.poly(sg.box(12.5, -84, 90, -12.5).difference(sg.box(42, -84, 90, -42)), "sandstone", "cut"); e.note((6, -6), (44, -52), "W2 one-piece quoin.\nNext course is 54 in x 30 in legs\nso joints never line up", .11); e.dim((0, 0), (30, 0), 3, h=.1, metric=False)
    f = View(sh, "Setting sequence", (10.4, 2.1), (11.2, 8.2), (-10, -8), .095, None, unit="in")
    for i, (x, kk, lab) in enumerate(((0, 1, "1"), (42, 2, "2"), (84, 2, "3"))):
        Jw = W; off = lambda n, q: (n + x, q)
        for k in range(-1, kk - (0 if i != 1 else 1)):
            P = [(n + x, q + k * 24) for n, q in ST.profile(Jw)]; f.poly(P, "granite", "cut")
        rear0 = W.slope * (W.lip + W.gap) + W.lap + W.gap; s0 = rear0 + 1 + W.key_h - 24
        for k in range(-1, (1, 2, 3)[i]): 
            bb = sg.box(x + 12.5, s0 + k * 24, x + 26, s0 + (k + 1) * 24).difference(sg.box(x + 12, rear0 + .75 + k * 24, x + 16.25, 400 if False else s0 + (k + 1) * 24)); f.poly(bb, "sandstone", "edge")
        if i == 1: f.poly([(n + x, q + 24 + 22) for n, q in ST.profile(Jw)] , "granite", "edge"); f.line([(x + 6, 102), (x + 6, 88)], "red"); f.line([(x + 4, 91), (x + 6, 88), (x + 8, 91)], "red")
        f.text(x + 12, -5.5, ("Set sandstone, pockets up", "Lower granite, key drops in", "Next sandstone locks key")[i], .1, bg=True)
    sh.ptext(22.4, 10.4, "SETTING NOTES", .16, bold=True); sh.ptext(22.4, 10.0, "\n".join(["1. Work in rings: one sandstone course, then the granite course it carries, all around the house. Never run sandstone more than one course ahead.", "2. Lower each granite block straight down (walls) or down the slope (roof). Eave blocks R2 have straight keys and are lowered square to the slope. Every key has 1/4 in play.", "3. Start the roof at both eaves together and finish at the ridge, so ribs load evenly. Keep centering under ribs until the ridge saddles are set and the steel is shimmed.",
        "4. Bed sandstone on thin lime mortar for even bearing only. It is not a water seal and may be lost without harm.", "5. Flush every gutter with water before covering it and confirm it runs out at the nose.", "6. To replace a damaged block, cut its two keys through the side joints and fit a block with stainless spring keys. Plan spares: 2% of each type, stored on site."]), .12, wrap=80)
    return sh


# ------------------------------------------------------------ structure
def framing(h, proj):
    out = []; A, B = h.hall_x; P = h.p["steel_sections"]
    def base(no, title, vt, lv):
        sh = Sheet(no, title, proj); v = View(sh, vt, (.55, 1.35), (125.3 * S14, 82 * S14), (-6.2, -26.5), S14, '1/4" = 1\'-0"'); ss, gr = stone_polys(h, lv); return sh, v, ss, gr
    # foundation
    sh, v, ss, gr = base("S-101", "Foundation plan", "Foundation plan", -10); f = h.p["footing"]; w = f["wall_width"]
    ft = unary_union([sg.box(-3.75, -3.75, 115.75, 39.75).difference(sg.box(1.25, 1.25, 110.75, 34.75)), sg.box(34.5, 0, 39.5, 36), sg.box(72.5, 0, 77.5, 36)]); v.poly(ft, "grey", "hidden"); v.poly(gr, "granite", "edge"); v.poly(ss, "sandstone", "cut")
    for p in h.piers:
        y0, y1 = sorted((p[4], p[5])); e = 1.0; v.rect(p[2] - e, y0 - (e if p[1] == "S" else 0), p[3] + e, y1 + (e if p[1] == "N" else 0), "grey", "hidden"); v.rect(p[2], y0, p[3], y1, "granite", "cut")
    for g in h.frames:
        for y in (-1.25, 37.25): v.rect(g - .75, y - .75, g + .75, y + .75, "steel", "steel")
    grid_lines(h, v, -23.5, 51, 53); v.line([(-5.9, 48.4), (-5.9, -22), (118.6, -22), (118.6, 48.4), (-5.9, 48.4)], "water", ls="--"); v.text(56, -21.2, "PERIMETER DRAIN, 1% TO OUTLET", .1, color="#1668c7", bg=True)
    v.dim((-3.75, 15), (1.25, 15), 16, h=.1); v.dim((34.5, 34.6), (39.5, 34.6), 32.2, h=.1, metric=False); v.dim((52.5 - 5, -19), (52.5, -19), -20, h=.1, text="5'-0\" typ. pier footing", metric=False) if False else None
    v.text(18, 18, "FOOTING UNDERSIDE -18'-0\"\nON SOUND ROCK", .12, bold=True, bg=True); v.text(94, 18, "FOOTING UNDERSIDE -18'-0\"\nON SOUND ROCK", .12, bold=True, bg=True); v.text(56, -10, "PIER FOOTINGS BEAR ON ROCK BENCH AT -4'-6\"", .11, bold=True, bg=True)
    sh.side_notes(["1. Footings: 24 in thick granite blocks, 5'-0\" wide, on sound rock cleaned and levelled with lean mortar.", "2. Pier footings: 5'-0\" wide (7'-0\" at gables and cross walls), project 12 in past the nose.", "3. Pier footings sit beside the basement cut. Keep the rock bench intact. If joints dip toward the cut, take piers down to basement level.", "4. Highest rock pressure with no steel and full snow is about 620 kPa under a wing pier. Assumed capacity is 1,000 kPa.", "5. Steel columns bear on 18 in square duplex plates on sandstone at -14'-0\"."]); out.append(sh)
    def beams(v, code, gs, y0, y1, yt):
        for g in gs: v.line([(g, y0), (g, y1)], "steel", lw=3.2); v.text(g - .55, yt, code, .11, rot=90, color="#0b5c74", bold=True, bg=True)
    def joists(v, x0, x1, y0, y1, t="JOISTS", sp=1.333):
        for k in range(1, int((y1 - y0) / sp)): v.line([(x0, y0 + k * sp), (x1, y0 + k * sp)], "light", lw=.25)
    W1, HL, E1 = [9, 18, 27], h.hall_lines, [85, 94, 103]; st = h.stair
    # main
    sh, v, ss, gr = base("S-102", "Main floor framing", "Main floor framing plan", -10)
    for x0, x1 in ((0, 36), (42.9, 74), (76, 112)): joists(v, x0, x1, 0, 36)
    v.poly(gr, "granite", "edge"); v.poly(ss, "sandstone", "cut"); beams(v, "B2", W1 + HL + E1, -1.25, 37.25, 10); v.line([(42.9, 0), (42.9, 36)], "steel", lw=2.4); v.text(42.2, 3, "B2", .11, rot=90, color="#0b5c74", bold=True, bg=True); v.rect(38.7, 6, 42.7, 31, "white", "hidden"); v.text(40.7, 18, "STAIR OPENING", .09, rot=90); grid_lines(h, v, -23.5, 51, 53)
    sh.side_notes(["1. B2 at every grid line, spanning 36 ft between wall pockets. Ends sit on columns C1.", "2. Deck between beams: 3 in granite flags on duplex trays, or 2x10 joists at 16 in with subfloor where finishes are light.", "3. B2 alone at x = 42'-11\" trims the stair and bears on both walls.", "4. First-mode frequency 4.1 Hz. Check walking vibration with the final deck.", "5. Isolate every steel-to-stone bearing with a 1/8 in duplex shim pack. Leave 1 in expansion gap at beam ends."]); out.append(sh)
    sh, v, ss, gr = base("S-103", "Second floor framing", "Second floor framing plan", 18)
    for x0, x1 in ((0, 36), (76, 112)): joists(v, x0, x1, 0, 36)
    joists(v, 42.9, 74, 26, 36); v.poly(gr, "granite", "edge"); v.poly(ss, "sandstone", "cut"); beams(v, "B1", W1 + E1, -1.25, 37.25, 10); v.line([(37, 26), (75, 26)], "steel", lw=3.2); v.text(58, 25.1, "G1 GALLERY GIRDER", .11, color="#0b5c74", bold=True, bg=True)
    for g in HL: v.line([(g, 26), (g, 37.25)], "steel", lw=2.4); v.text(g - .55, 31, "B1", .11, rot=90, color="#0b5c74", bold=True, bg=True)
    v.line([(42.9, 26), (42.9, 36)], "steel", lw=2); v.text(58, 12, "OPEN", .2, bold=True); v.line([(75, 2.5), (75, 23.5)], "steel", lw=5); v.text(77.6, 13, "L1 PAIR OVER ARCH A01", .1, rot=90, color="#0b5c74", bold=True, bg=True); grid_lines(h, v, -23.5, 51, 53)
    sh.side_notes(["1. B1 at wing grid lines. Bedroom partitions on grids 3 and 10 sit directly over a beam.", "2. G1 spans 36 ft between the cross walls and carries the balcony edge and bannister.", "3. L1 pair supports the stone inside the relieving arch over the kitchen opening.", "4. Joists: 2x10 at 16 in, replaceable, hung between beam flanges.", "5. The south columns at grids 6 and 7 stand clear for 28 ft. They are restrained by stone chases at 7 ft centres."]); out.append(sh)
    sh, v, ss, gr = base("S-104", "Roof and attic framing", "Roof and attic framing plan", 30); v.poly(roof_outline(h), "none", "hidden")
    k = 0; y = -12.5
    while y < 48.5: v.line([(-5.5, y), (117.5, y)], "joint"); y += 2.5 * math.cos(h.pitch)
    y = -12.5 - 2.5 * math.cos(h.pitch)
    while y > h.roof_zones[1][2]: v.line([(34.5, y), (77.5, y)], "joint"); y -= 2.5 * math.cos(h.pitch)
    S_, G_ = stone_polys(h, 30); v.poly(S_, "sandstone", "cut"); 
    for p in h.piers: v.rect(p[2], p[4], p[3], p[5], "granite", "light", hatch=False)
    for g in h.frames: v.rect(g - 1.5, 0, g + 1.5, 36, "sandstone", "edge")
    beams(v, "R1 / T1", W1 + E1, -1.25, 37.25, 9); beams(v, "R2 / T1", HL, -1.25, 37.25, 9); v.line([(-5.5, 18), (117.5, 18)], "cut", lw=1.6); grid_lines(h, v, -23.5, 51, 53)
    sh.side_notes(["1. At every frame: pair of rafters (R), attic tie beam (T1) at 28'-0\" and two 45 mm rafter tie bars (TR) at 34'-6\".", "2. Each steel frame stands in a 10 in slot between two 13 in sandstone rib leaves.", "3. Sandstone roof planks, 14 in thick and 30 in wide up the slope, span rib to rib. Joints break over the slot.", "4. Planks sit on horizontal seats cut in the ribs and on matching rafter shoes, so nothing relies on friction to stay on the slope.", "5. Gables (1, 12) and cross walls (5, 8) carry planks directly."]); out.append(sh)
    return out


def steel(h, proj):
    sh = Sheet("S-201", "Steel schedule and connections", proj); P = h.p["steel_sections"]; L = {"R1": (6 * 2, 30.5), "R2": (2 * 2, 30.5), "T1": (8, 38.5), "B1": (8, 38.5), "B2": (9, 38.5), "G1": (1, 38), "L1": (2, 23), "C1": (16, 48.5)}; rows = []; tot = 0
    for k, v in P.items():
        if k in ("TR", "M1"): continue
        s = checks.section(v); n, l = L[k]; w = s["kg_m"] * l * .3048 * n / 1000; tot += w
        rows.append([k, v["use"], f"{v['d']} x {v['b']} x {v['tf']} x {v['tw']}", f"{s['kg_m']:.0f}", f"{s['I'] * 1e12 / 1e6:.0f}", str(n), ftin(l), f"{w:.1f}"])
    rows += [["TR", P["TR"]["use"], "2 x 45 mm round, upset ends", "25", "-", "8 sets", "38'-0\"", "2.3"], ["M1", P["M1"]["use"], "200 x 75 x 12 x 10", f"{checks.section(P['M1'])['kg_m']:.0f}", f"{checks.section(P['M1'])['I'] * 1e6:.0f}", "6", "22'-6\"", f"{checks.section(P['M1'])['kg_m'] * 6.86 * 6 / 1000:.1f}"]]
    y = sh.table(1.1, 22.8, ["Mark", "Use", "d x b x tf x tw (mm)", "kg/m", "I (10^6 mm4)", "No.", "Length", "Tonnes"], rows, [.8, 4.4, 3.8, .9, 1.6, .9, 1.2, 1.0], h=.12, title="STEEL SCHEDULE (welded duplex 2205 plate sections)", rh=.28)
    sh.ptext(1.1, y - .15, f"Total about {tot + 3.5:.0f} tonnes before connections.", .13, bold=True)
    s = .085
    a = View(sh, "Eave node: rafter, column, tie", (16.9, 12.4), (7.0, 9.6), (-40, -70), s, "about 1\" = 1'-0\"", unit="in"); t = h.tan
    a.poly([(-14, -70), (-5, -70), (-5, -27), (-14, -37.5)], "steel", "steel"); rf = lambda x, d: (x, (x + 9.5) * t - 2 - d / math.cos(h.pitch)); a.poly([rf(-16, 0), rf(34, 0), rf(34, 20), rf(-16, 20)], "steel", "steel"); a.rect(-4, -14, 42, -12.2, "steel", "steel"); a.circle((-9.5, -13), 4.5, "cut", "grey"); a.circle((-9.5, -13), 2, "cut", "white")
    a.poly([(-24, -70), (-15.5, -70), (-15.5, -42), (-24, -52)], "sandstone", "edge"); a.rect(-3.5, -70, 12, -30, "sandstone", "edge"); a.note((-9.5, -13), (-39, 22), "75 mm duplex pin, double gusset", .105); a.note((25, -13), (4, -22), "Rafter tie TR", .105); a.note((-9.5, -50), (14, -50), "Column C1 in chase", .105)
    b = View(sh, "Rib, rafter and plank seat, section along roof", (24.7, 12.4), (6.8, 9.6), (-24, -38), s * 1.55, "about 1 1/2\" = 1'-0\"", unit="in")
    b.rect(-18, -38, -5, 0, "sandstone", "cut"); b.rect(5, -38, 18, 0, "sandstone", "cut"); P1 = P["R1"]; d_, b_ = P1["d"] / 25.4, P1["b"] / 25.4
    b.rect(-b_ / 2, -.4, b_ / 2, .4, "steel", "steel"); b.rect(-b_ / 2, .4 - d_, b_ / 2, 1.2 - d_, "steel", "steel"); b.rect(-.25, 1.2 - d_, .25, -.4, "steel", "steel"); b.rect(-24, .4, -.2, 14.4, "sandstone", "cut"); b.rect(.2, .4, 24, 14.4, "sandstone", "cut"); b.rect(-24, 15.4, 24, 24, "granite", "cut")
    b.dim((-18, -30), (-5, -30), -33, h=.1, metric=False); b.dim((-5, -30), (5, -30), -33, h=.1, metric=False); b.dim((5, -30), (18, -30), -33, h=.1, metric=False); b.note((12, .2), (-23, -26), "10 mm gap: planks rest on steel now,\non stone if the steel is ever lost", .105); 
    c = View(sh, "Floor beam pocket", (1.1, 4.4), (9.0, 7.4), (-34, -40), .11, "about 1 1/4\" = 1'-0\"", unit="in"); c.rect(-30, -40, 0, 14, "sandstone", "cut"); c.rect(-22, -40, -9, 14, "white", "edge"); c.rect(-20, -40, -11, 14, "steel", "steel"); c.rect(-9.5, -23.7, 46, -2, "white", "edge"); c.rect(-10.5, -3, 46, -2, "steel", "steel"); c.rect(-10.5, -23.7, 46, -22.6, "steel", "steel"); c.rect(-11, -20, -3, -5, "grey", "cut")
    for z in (-17, -12.5, -8): c.circle((-7, z), .6, "cut", "white")
    c.rect(0, -2, 46, 0, "wood", "edge"); c.note((-7, -12.5), (6, -33), "Shear tab, three M24 duplex bolts,\nslotted for movement", .11); c.note((-15, -30), (6, -37.5), "C1 continuous", .11)
    sh.ptext(11.3, 11.4, "STEEL NOTES", .16, bold=True); sh.ptext(11.3, 11.0, "\n".join(["1. All plate, bolts, pins, shims and weld metal: duplex 2205 (UNS S32205) or matching 2209 filler. No carbon steel, zinc, aluminium or copper may touch it or the stone.", "2. Fabricate in a shop used only for stainless. Pickle and passivate after welding. Reject any iron contamination.", "3. Chases are drained, ventilated and open to the attic so steel stays dry and can be inspected.", "4. Connections shown are concepts. Engineer to design welds, gussets, bolts and erection bracing.",
        "5. Fire protection: Part 9 houses do not normally need rated steel, but the engineer must confirm. Stone and drywall cover all members except attic steel.", "6. Evidence for stainless in clean rural air covers decades, not millennia. 2205 pitting is negligible at that scale, but the 10,000-year figure is not proven. That is why the ribs exist.", "7. Section sizes are governed by vibration and stiffness, so strength use is mostly below 70%."]), .13, wrap=150)
    return sh


def ribs(h, proj):
    from ..calcs.thrust import Arch
    sh = Sheet("S-301", "Stone rib and pier, steel removed", proj); L = checks.loads(h); s = S316
    for i, (nm, trib, sd, win, x, g) in enumerate((("Wing rib, grids 2-4 and 9-11", 9, 7, .35, 1.0, 9), ("Great hall rib, grids 6 and 7", 12, h.p["pier"]["hall_depth"], .6, 16.4, 50))):
        v = View(sh, nm, (x, 8.9), (76 * s, 73 * s), (-20, -7), s, '3/16" = 1\'-0"')
        n = 48; rib = [(k * .75, h.rib_intrados(k * .75)) for k in range(n + 1)] + [(36, h.z_plank(36)), (18, h.z_plank(18)), (0, h.z_plank(0))]; v.poly(rib, "sandstone", "edge", hatch=False)
        for side, d in (("S", sd), ("N", 7)):
            Y = (lambda q: q) if side == "S" else (lambda q: 36 - q); v.poly([(Y(0), -3.5), (Y(0), h.z_plank(0)), (Y(-2.5), h.z_plank(-2.5)), (Y(-2.5), -3.5)], "sandstone", "edge", hatch=False); v.poly([(Y(-2.5), -3.5), (Y(-2.5), h.z_plank(-2.5)), (Y(-3.5 - d), h.z_plank(-3.5 - d)), (Y(-3.5 - d), -3.5)], "roof", "edge", hatch=False)
        eS, eN = -5.5 - sd, 48.5; v.poly([h.edge(eS, 0, 0), h.edge(eS, h.LEG, 0), (18, h.z_plank(18)), h.edge(eN, h.LEG, 0, False), h.edge(eN, 0, 0, False), (18, h.ridge)], "grey", "edge", hatch=False)
        for kw, col, lab in ((dict(), "#1b7837", "self-weight"), (dict(snow=(L["snow"], 0)), "#2166ac", "snow on south slope only"), (dict(ah=.12), "#c0392b", "0.12 g push to the south")):
            a = Arch(h, trib, sd, 7, win=win, **kw); gf, sol = a.gsf()
            if sol is None: continue
            ln = a.line(sol.x); pts = [(p[0], p[1]) for p in reversed(ln["S"])] + [(36 - p[0], p[1]) for p in ln["N"]]; v.line(pts, "red", color=col, lw=2.0)
            k = ["self-weight", "snow on south slope only", "0.12 g push to the south"].index(lab); sh.ax.plot([x + 10, x + 10.6], [21.9 - k * .3] * 2, color=col, lw=2); sh.ptext(x + 10.7, 21.9 - k * .3, f"{lab}", .1, va="center")
        v.line([(-20, -3.5), (56, -3.5)], "cut", lw=2); v.dim((-3.5 - sd, 0), (0, 0), -6.4, h=.1); v.dim((18, h.rib_intrados(18)), (18, h.z_plank(18)), 22, "y", h=.1)
    from ..calcs.thrust import run as trun
    R = [[d["rib"], d["case"], f"{d['gsf']:.2f}" if d["gsf"] else "no line fits", f"{d['H']:.0f}" if "H" in d else "-", f"{d['Vb']:,.0f}" if "Vb" in d else "-"] for d in trun(h)]
    glim = next(c for c in checks.run(h)[0] if "wing rib alone" in c.item).capacity if isinstance(checks.run(h), tuple) else next(c for c in checks.run(h) if "wing rib alone" in c.item).capacity
    sh.table(1.1, 8.0, ["Rib", "Load case", "Safety factor", "Crown thrust kN", "Base load kN"], R[:9], [1.3, 3.4, 1.5, 1.7, 1.5], h=.105, rh=.235); sh.table(11.0, 8.0, ["Rib", "Load case", "Safety factor", "Crown thrust kN", "Base load kN"], R[9:], [1.3, 3.4, 1.5, 1.7, 1.5], h=.105, rh=.235)
    sh.ptext(1.1, 5.2, "\n".join(["1. Method: thrust line (limit analysis) with no tension and no steel. If one line fits inside the stone, the arch stands. The safety factor is how much every section could shrink before no line fits.", "2. A factor of 2 or more is the usual target for permanent arches. These reach about 1.8. That is stable with margin, and it is the backup state, not the service state. A deeper rib or pier would raise it if the engineer wants more.",
        f"3. Earthquake with no steel: a wing rib standing alone holds up to about {glim:.3f} g and fails at 0.15 g. Demand is taken as {h.p['climate']['Sa02'] / 1.5:.3f} g. Gables and cross walls add resistance that is not counted. Confirm the site value.", "4. Ribs: two 13 in leaves, joints cut square to the thrust line, voussoirs at least 24 in long, no mortar needed for stability.", "5. Planks settle about 10 mm when load transfers from steel to stone. The granite laps allow this movement, but expect some chipped arrises."]), .125, wrap=215)
    return sh


# ------------------------------------------------------------ schedules, services
def schedules(h, proj):
    sh = Sheet("A-601", "Schedules", proj)
    order = {"basement": 0, "main": 1, "second": 2}; R = sorted(h.rooms, key=lambda r: (order[r.level], r.id)); fl = {"Great hall": "Granite flags", "Kitchen": "Granite flags", "Entry": "Granite flags", "Dining": "Oak", "Movie theater": "Carpet", "Ensuite": "Granite tile", "Powder": "Granite tile", "Mudroom": "Granite flags", "Laundry": "Granite tile", "Breakfast room": "Granite flags", "Pantry": "Granite flags"}
    sh.table(.9, 22.9, ["No.", "Room", "Area sf", "Ceiling", "Floor", "Walls"], [[r.id, r.name, f"{r.area:.0f}", ftin(r.ceiling), "Granite flags" if r.finish != "finished" else fl.get(r.name, "Oak"), "Sandstone" if r.finish != "finished" else ("Acoustic panel" if "theater" in r.name.lower() else "Drywall")] for r in R], [.7, 2.5, .95, .95, 1.5, 1.5], h=.125, title="ROOMS", rh=.27)
    O = [o for o in h.openings if o.kind in ("window", "bigwindow")]; grp = {}
    for o in O: grp.setdefault((o.w, o.h, o.kind, round(o.z0 - h.lv[o.level], 2)), []).append(o.id)
    y = sh.table(9.6, 22.9, ["Marks", "Size w x h", "Sill", "Type"], [["\n".join([", ".join(v[i:i + 6]) for i in range(0, len(v), 6)]), f"{ftin(k[0])} x {ftin(k[1])}", ftin(k[3]), "Fixed, between stone piers" if k[2] == "bigwindow" else "Fixed + casement"] for k, v in grp.items()], [4.1, 2.2, .9, 2.9], h=.12, title="WINDOWS (stone opening sizes)", rh=.95)
    D = [o for o in h.openings if o.kind in ("door", "xdoor", "arch")]; kd = {"door": "Exterior, insulated duplex", "xdoor": "Solid oak in stone", "arch": "Stone arch, no door"}
    y = sh.table(9.6, y - .6, ["Mark", "Size w x h", "Type", "Note"], [[o.id, f"{ftin(o.w)} x {ftin(o.h)}", kd[o.kind], o.note] for o in D], [.7, 2.1, 3.1, 4.2], h=.12, title="DOORS AND OPENINGS IN STONE", rh=.27)
    rows = [[d.id, d.level.capitalize(), f"{ftin(d.w)} x {ftin(d.h)}"] for d in h.doors]; n = (len(rows) + 1) // 2
    sh.table(20.4, 22.9, ["Mark", "Level", "Size w x h"], rows[:n], [.9, 1.4, 2.2], h=.12, title="INTERIOR DOORS (solid oak)", rh=.27); sh.table(25.4, 22.9, ["Mark", "Level", "Size w x h"], rows[n:], [.9, 1.4, 2.2], h=.12, title=" ", rh=.27)
    q = checks.quantities(h); R_ = ST.Joint(h, "roof"); Wj = ST.Joint(h, "wall"); rb = q["roof_area"] / (R_.course * R_.width / 144); wa = q["wall_granite"] / h.tg; wb = wa / (Wj.course * Wj.width / 144)
    sh.table(20.4, 15.4, ["Stone", "Quantity", "Weight, tons"], [["Roof granite, about " + f"{rb:,.0f} blocks", f"{q['roof_granite'] / 27:,.0f} cu yd", f"{q['roof_granite'] * 168.7 / 2000:,.0f}"], ["Wall granite, about " + f"{wb:,.0f} blocks", f"{q['wall_granite'] / 27:,.0f} cu yd", f"{q['wall_granite'] * 168.7 / 2000:,.0f}"], ["Pier granite", f"{q['pier_granite'] / 27:,.0f} cu yd", f"{q['pier_granite'] * 168.7 / 2000:,.0f}"], ["Sandstone walls", f"{q['sandstone_walls'] / 27:,.0f} cu yd", f"{q['sandstone_walls'] * 146.4 / 2000:,.0f}"], ["Sandstone ribs", f"{q['ribs'] / 27:,.0f} cu yd", f"{q['ribs'] * 146.4 / 2000:,.0f}"], ["Sandstone roof planks", f"{q['planks'] / 27:,.0f} cu yd", f"{q['planks'] * 146.4 / 2000:,.0f}"]], [4.2, 1.8, 1.9], h=.11, title="STONE QUANTITIES (net, before waste)", rh=.26)
    sh.ptext(20.4, 12.6, "Net quantities for planning only. Add cutting waste, spares, footings and paving.\nFirst-floor wall finish behind cabinets and in wet rooms: cement board.", .11)
    return sh


def services(h, proj):
    sh = Sheet("M-101", "Services concept", proj); v = View(sh, "Main floor services, schematic", (.55, 1.35), (125.3 * S14, 82 * S14), (-6.2, -26.5), S14, '1/4" = 1\'-0"'); draw_walls(h, v, "main", 4.0); grid_lines(h, v, -23.5, 51, 53)
    Y = "#b8860b"
    v.line([(110.3, 13), (106.5, 13), (106.5, 36), (106.5, 41)], "red", lw=2.2); v.note((106.5, 30), (88, 31), "Range hood duct in ceiling, out through north recess", .11); v.line([(3, 28), (3, 41)], "red", lw=1.6); v.line([(22, 28), (22, 41)], "red", lw=1.6); v.line([(90, 30), (90, 41)], "red", lw=1.6); v.note((22, 33), (8, 20), "Bath and dryer exhaust, north recess", .11)
    for p in ([(98.5, 2), (98.5, -0), (108, 5), (108, 24), (95, 24)], [(102.7, 13.4), (95, 13.4), (95, 24), (95, 30)], [(24, 28), (34, 28), (34, 33), (95, 33), (95, 30)], [(5, 28), (24, 28)]): v.line(p, "water", lw=1.6)
    v.rect(90, 28, 100, 34, "none", "hidden"); v.text(95, 32.4, "MECHANICAL ROOM BELOW", .1, bg=True); v.line([(95, 24), (110.3, 13)], "center", color=Y, lw=1.8); v.note((103, 18.2), (80, 18), "Propane to range, sleeve through floor", .11)
    v.rect(60, 33.5, 63, 35.2, "none", "cut"); v.text(64.2, 34.4, "PANEL", .09, ha="left")
    sh.side_notes(["1. Schematic only. Mechanical, plumbing, gas and electrical design by licensed trades and engineers.", "2. Red: exhaust. Blue: water and drains. Dashed gold: gas.", "3. All routes stay inside the framing zone, so no pipe or wire is ever cast or cut into stone. They can be replaced.", "4. Every wall penetration is in a north recess, at least 5 ft below the soffit, sleeved in duplex steel with an outward fall.", "5. Plumbing vents use a north recess outlet. This needs approval as an alternative solution, because codes normally expect vents above the roof.",
        "6. Combustion appliances: sealed, direct-vent only.", "7. Suggested heat source: ground-source heat pump. High thermal mass suits slow, steady heating.", "8. Heat recovery ventilator with humidity control. Keep winter indoor humidity below 35% to protect the cold stone from condensation.", "9. Lightning protection: duplex down conductors at each gable. Stone roofs do get struck."], legend=None); return sh


def all_details(h, proj):
    return {"kitchen": kitchen(h, proj), "stair": stair(h, proj), "windows": windows(h, proj), "types": block_types(h, proj), "interlock": interlock(h, proj), "edges": edges(h, proj), "steel": steel(h, proj), "ribs": ribs(h, proj), "schedules": schedules(h, proj), "services": services(h, proj), "criteria": criteria(h, proj), "framing": framing(h, proj)}
