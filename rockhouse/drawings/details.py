"""Cover, details, stone shop drawings, structure, schedules, services. Every size comes from the model."""
import math
import numpy as np
import shapely.geometry as sg
from shapely.ops import unary_union
from matplotlib.patches import Polygon as MPoly
from .engine import Sheet, View, ftin, inch, LAYERS
from .arch import (open_to_below, stone_polys, grid_lines, draw_walls, draw_items, draw_openings, draw_doors, draw_stairs, draw_guards, guard_edges, plan_view, plan_dims,
                   stair_treads, zones, gallery, frame_posts, isec, pier_poly, elev_long, room_tags, area, beam_cut, steel_d,
                   S18, S316, S14, S38, S12, NORTH, LV, legend, roof_outline)
from . import kitdraw as KD
from ..calcs import checks
from .. import stone as ST
from ..model import ROOT

GRAN, SAND = 168.7, 146.4          # lb / cu ft


def item(h, name): return next(i for i in h.items if i.name == name)


def room(h, name, level=None): return next(r for r in h.rooms if r.name == name and (level is None or r.level == level))


def stair(h, name): return next(s for s in h.stairs if s["name"] == name)


def cover(h, proj, index, render=None):
    sh = Sheet("G-001", "Cover and index", proj)
    sh.ptext(1.1, 22.9, "ROCKHOUSE", .8, bold=True); sh.ptext(1.15, 21.75, f"A granite, sandstone and stainless steel house designed for a 10,000-year shell. Version {proj.get('version', '')}, revision {proj['rev']}.", .22)
    elev_long(h, sh, "S", (1.1, 11.0), S18, '1/8" = 1\'-0"')
    q = checks.quantities(h); t = lambda f3, g: f"{f3 * g / 2000:,.0f}"
    gr = q["roof_granite"] + q["wall_granite"] + q["pier_granite"]; ss = q["sandstone_walls"] + q["ribs"] + q["planks"]
    bed = room(h, "Primary bedroom"); T = h.tw
    sh.table(21.8, 21.6, ["Sheet", "Title"], index, [1.3, 5.0], h=.11, title="DRAWING INDEX", rh=.215)
    fa = {lv: area(h, lv) for lv in ("basement", "main", "second", "attic")}
    sh.table(21.8, 21.6 - .3 - (len(index) + 1) * .215 - .5, ["Project data", ""], [
        ["Interior, inside stone", f"{ftin(h.L)} x {ftin(h.D)}"], ["Outside, ring wall", f"{ftin(h.L + 2 * T)} x {ftin(h.D + 2 * T)}"],
        ["Finished area, basement / main", f"{fa['basement']:,.0f} sf / {fa['main']:,.0f} sf"], ["Finished area, second / attic", f"{fa['second']:,.0f} sf / {fa['attic']:,.0f} sf"],
        ["Finished area, total", f"{sum(fa.values()):,.0f} sf"], ["Bedrooms", f"4 corner suites, bedrooms {bed.area:.0f} sf net"],
        ["Ridge above grade", ftin(h.ridge_top - h.lv['grade'])], ["Roof pitch", f"{math.degrees(h.pitch):.1f} deg (21 in 18)"], ["Granite", f"{t(gr, GRAN)} tons"], ["Sandstone", f"{t(ss, SAND)} tons"]],
        [2.8, 3.5], h=.11, title="PROJECT DATA", rh=.24)
    sh.ptext(1.1, 9.6, "READ THIS FIRST", .18, bold=True)
    sh.ptext(1.1, 9.2, "\n".join([
        "1. This set is a coordinated design proposal with calculations. It is not sealed and must not be built from until an Ontario professional engineer has verified and sealed the structure, and the code review is complete.",
        "2. The 10,000-year target covers the shell: granite, sandstone, ribs, piers and rock foundations. Glass, framing, drywall, insulation, wiring, plumbing and appliances have ordinary lives. They are replaceable from inside.",
        "3. Duplex stainless steel carries the roof and floors in service. Nobody has evidence of stainless performance beyond about a century, so the stone roof and walls are shaped to stand alone if it is lost. Floors would not survive that loss.",
        "4. The granite uses no sealant. It keeps water out by lapped joints, upstands and drained gutters. This is verified by geometry and calculation only. Build a full-size wall and roof panel and test it for wind-driven rain before ordering stone.",
        f"5. The stone is a kit of sawn bars: {h.p['stone_unit']['wall']['width']:.0f} and {h.p['stone_unit']['wall']['width'] / 2:.0f} in granite skin bars on a {h.course * 12:.0f} in course, {round(14 / h.course)} courses to a storey, every floor on a joint, every pier and opening on the 18 in lattice. {sum(p.kind != "steel" for p in KD.model(h).P):,} stones of {len({p.code for p in KD.model(h).P if p.kind != "steel"}):,} types; see ST-101 to ST-106.",
        "6. Snow, wind and earthquake values are conservative placeholders. Replace them with the OBC SB-1 values for the actual municipality. Sandstone properties are assumed; quarry testing is required."]), .135, wrap=170)
    return sh


def criteria(h, proj):
    sh = Sheet("G-002", "Design criteria and site", proj); p = h.p; c = p["climate"]; L = checks.loads(h); m = p["materials"]; w = p["weathering"]
    y = sh.table(1.1, 22.8, ["Item", "Value", "Status / source"], [
        ["Ground snow Ss / Sr", f"{c['Ss']} / {c['Sr']} kPa", "PROVISIONAL, confirm in OBC SB-1"], ["Roof snow, no slope reduction", f"{L['snow']:.1f} kPa", "0.8 Ss + Sr"], ["Wind q 1/50", f"{c['q50']} kPa", "PROVISIONAL, confirm in OBC SB-1"],
        ["Seismic Sa(0.2)", f"{c['Sa02']} g", "PROVISIONAL, confirm for site"], ["Roof dead load, on plan", f"{L['roof_dead']:.1f} kPa", f"Granite {L['granite']:.1f} + sandstone {L['plank']:.1f}"], ["Roof factored load", f"{L['roof_factored']:.1f} kPa", "1.25 D + 1.5 S"],
        ["Floor live load", f"{p['live']['floor']} kPa living, {p['live']['bedroom']} bedrooms, {p['live']['attic']} attic", "At or above OBC residential"], ["Rock bearing", f"{p['rock_bearing_kpa']} kPa", "ASSUMED, geotechnical report required"],
        ["Erosion, design", f"{w['design']} mm per 1,000 years", "Igneous outcrop mean, Portenga & Bierman 2011"], ["Erosion, upper check", f"{w['upper']} mm per 1,000 years", "Temperate outcrop mean, all rocks, same source"]],
        [3.6, 3.9, 4.9], h=.125, title="DESIGN LOADS AND CRITERIA")
    y2 = sh.table(1.1, y - .6, ["Material", "Unit weight", "Strength used", "Basis"], [["Granite", f"{m['granite']['gamma']} kN/m3", f"f'c {m['granite']['fc']} MPa, MOR {m['granite']['mor']} MPa", "ASTM C615 minimum"], ["Sandstone", f"{m['sandstone']['gamma']} kN/m3", f"f'c {m['sandstone']['fc']} MPa, MOR {m['sandstone']['mor']} MPa", "ASSUMED, test quarry stone"], ["Duplex 2205", f"{m['steel']['gamma']:.0f} kN/m3", f"Fy {m['steel']['Fy']} MPa, Fu {m['steel']['Fu']} MPa", "Plate minimums"], ["Stone tension limit", "", f"{m['long_term_stress_ratio'] * 100:.0f}% of MOR", "Long-term crack growth"]], [2.4, 2.4, 4.4, 3.2], h=.125, title="MATERIALS")
    s = 1 / 16; T = h.tw; hd, dp = p["pier"]["hall_depth"], p["pier"]["depth"]; L_, D = h.L, h.D
    v = View(sh, "Site concept (no survey available)", (15.6, 8.6), (15.8, 13.6), (-70, -110), s, '1/16" = 1\'-0"')
    v.poly(sg.box(-50, -95, L_ + 50, D + 55), "none", "hidden"); v.poly(sg.box(-T, -T - hd, L_ + T, D + T + dp).buffer(9), "gravel", "light"); v.poly(roof_outline(h), "roof", "cut"); v.line([(-5, D / 2), (L_ + 5, D / 2)], "edge")
    x0, y0, x1, y1 = -T - 12, -T - hd - 5, L_ + T + 12, D + T + dp + 5
    v.line([(x0, y1), (x1, y1), (x1, y0), (x0, y0), (x0, y1)], "water", ls="--"); v.line([(x1, y0), (x1 + 36, y0 - 34)], "water")
    v.note((x1 + 18, y0 - 17), (L_ / 2 + 20, -80), "Gravity drain in rock-cut trench, 1% minimum.\nOutlet below the basement drain, screened, rock-armoured", .11)
    v.note((L_ / 2 - 20, y1 - 2), (L_ / 2 - 70, D + 40), "Granite splash apron over drain, falls 5% away", .11)
    for xx in (L_ / 2 - 6, L_ / 2 + 6): v.line([(xx, D + 55), (xx, y1 + 4)], "light")
    v.text(L_ / 2, D + 40, "DRIVE / WALK", .09, rot=90, bg=True); v.text(L_ / 2, D / 2 - 12, "HOUSE", .16, bold=True, bg=True); v.text(L_ / 2, y0 - 3.5, "PERIMETER DRAIN AT FOOTING", .09, color="#1668c7", bg=True)
    from .arch import north; north(sh, 30.6, 20.8)
    sh.ptext(1.1, y2 - .5, "SITE ASSUMPTIONS", .16, bold=True)
    sh.ptext(1.1, y2 - .85, "\n".join(["1. Flat lot on sound, massive granite or gneiss within 2 ft of grade. Geotechnical engineer to map joints, shear zones and groundwater.",
        f"2. The lot must include a point lower than the basement drain (about {ftin(h.lv['basement'] - p['footing']['thickness'])}), reached by gravity. A flat lot may not have one. This is the largest open question on the site.", "3. Big window faces south, away from the open north-west. The front door is on the north side, between the twin stairs. Adjust for the real exposure.",
        "4. Blast only by controlled perimeter methods. Loose or cracked rock under piers must be removed to sound rock.", "5. Keep trees at least 60 ft away. Over centuries, roots and fallen trunks are a bigger threat to the joints than rain."]), .13, wrap=100)
    fp = (L_ + 2 * T) * (D + 2 * T)
    sh.ptext(15.6, 7.2, "CODE ITEMS TO RESOLVE", .16, bold=True)
    sh.ptext(15.6, 6.85, "\n".join(["1. Structure is outside Part 9 prescriptive limits, so Part 4 design by a P.Eng. applies.", f"2. Confirm building area and classification with the municipality. Ring-wall footprint is {fp:,.0f} sf ({fp * .0929:,.0f} m2); roof projection is much larger. Four storeys including the finished attic.", "3. Height and zoning variance. Septic, well, gas (propane) and fire access approvals.",
        "4. Energy compliance (SB-12) by performance path. Large glass area and mass walls need modelling.", "5. Bedroom egress windows, smoke and CO alarms, radon rough-in. Exits from the basement theater and from the finished attic.", "6. CSA S16 does not cover stainless design directly. Engineer to select the governing standard, for example AISC 370."]), .13, wrap=100)
    return sh


# ------------------------------------------------------------ kitchen
def kitchen(h, proj):
    sh = Sheet("A-401", "Kitchen", proj); s = S38; W, a, b, b2 = zones(h); e = h.L - h.fin
    v = View(sh, "Kitchen, dining and pantry plan", (.9, 9.2), (42 * s, 34.5 * s), (b2 - 1.5, -4.5), s, '3/8" = 1\'-0"')
    draw_walls(h, v, "main", 4.0); draw_items(h, v, "main"); draw_openings(h, v, 4.0); draw_doors(h, v, "main"); draw_stairs(h, v, "main")
    isl, rng, fr, c1, c2 = item(h, "island granite top"), item(h, "double-wide gas range"), item(h, "refrigerator"), item(h, "granite counter E1"), item(h, "granite counter E2")
    v.dim((isl.x0, isl.y0), (isl.x1, isl.y0), isl.y0 - 1.6, h=.1); v.dim((isl.x1, isl.y0 + 2), (c1.x0, isl.y0 + 2), isl.y0 + .8, h=.1); v.dim((isl.x0, isl.y0), (isl.x0, isl.y1), isl.x0 - 2.4, "y", h=.1)
    v.chain([c1.y0, c1.y1, rng.y1, c2.y1, fr.y1], e + 1.0, e, "y", h=.085, metric=False)
    v.text((isl.x0 + isl.x1) / 2, isl.y1 + 1.4, f"ISLAND\n{ftin(isl.x1 - isl.x0)} x {ftin(isl.y1 - isl.y0)}", .11, bold=True, bg=True)
    v.text(84, 22, "DINING", .13, bold=True, bg=True); v.text(90, 27.6, "BREAKFAST / FAMILY", .12, bold=True, bg=True)
    v.text(e - 3.4, (rng.y0 + rng.y1) / 2, f"{ftin(rng.y1 - rng.y0)} gas range", .1, rot=90, bg=True); v.text(e - 3.4, (fr.y0 + fr.y1) / 2, "fridge / freezer", .09, rot=90, bg=True)
    sk = item(h, "integral granite sink (island)"); sm = item(h, "integral granite sink (main)")
    v.note(((sk.x0 + sk.x1) / 2, (sk.y0 + sk.y1) / 2), (88.5, 11.5), "Island sink, cut from the slab", .11); v.note(((sm.x0 + sm.x1) / 2, (sm.y0 + sm.y1) / 2), (84, 4), "Main sink under window, cut from the slab", .11)
    # east wall elevation, looking east: south on the right
    K = 26.0; X = lambda y: K - y
    w = View(sh, "Kitchen east wall elevation", (17.4, 14.6), (29 * s, 14 * s), (-1.5, -1), s, '3/8" = 1\'-0"')
    kr = room(h, "Kitchen").rects[0]; w.rect(X(kr[3]), 0, X(kr[1]), h.lv["ceiling"], "grey", "edge")
    mats = {"cabinet": "wood", "counter": "counter", "steel": "white"}
    for i in sorted((i for i in h.items if i.level == "main" and i.x1 >= e - .01 and i.y1 <= kr[3] + .01), key=lambda i: i.z0):
        w.rect(X(i.y1), i.z0, X(i.y0), i.z1, mats.get(i.mat, "white"), "edge")
    for i in h.items:
        if i.level == "main" and i.x1 >= e - .01 and i.mat == "cabinet":
            n = max(1, round((i.y1 - i.y0) / 2.0))
            for k in range(1, n): yy = i.y0 + k * (i.y1 - i.y0) / n; w.line([(X(yy), i.z0), (X(yy), i.z1)], "light")
    hd = item(h, "range hood")
    w.text(X((rng.y0 + rng.y1) / 2), 1.4, "RANGE", .1, bg=True); w.text(X((hd.y0 + hd.y1) / 2), (hd.z0 + hd.z1) / 2, "HOOD", .1, bg=True); w.text(X((fr.y0 + fr.y1) / 2), 5, "REFRIG.", .1, bg=True)
    w.dim((X(c1.y0), 0), (X(c1.y0), c1.z1), X(c1.y0) + 1.2, "y", h=.09, metric=False); w.dim((X(kr[3]), 0), (X(kr[3]), h.lv["ceiling"]), X(kr[3]) - 1.0, "y", h=.09)
    sx = .25; k = View(sh, "Integral granite sink, section", (17.4, 5.6), (46 * sx / 2 + 1.2, 22 * sx), (-3, -12), sx / 1.35, "about 2 1/4\" = 1'-0\"", unit="in")
    slab = sg.box(0, 0, 26, 2).difference(sg.box(4, -1, 20, 3)); bowl = sg.box(2.5, -10.5, 21.5, 0).difference(sg.box(4, -9, 20, 1)); k.poly(unary_union([slab, bowl]), "granite", "cut"); k.line([(4, -9), (11.5, -9.3), (12.5, -9.3), (20, -9)], "water"); k.dim((4, -9), (20, -9), -11.4, metric=False, h=.1)
    aisle = c1.x0 - isl.x1; gi = next((i + 1 for i, g in enumerate(h.grid) if isl.x0 <= g <= isl.x1), None)
    sh.ptext(23.6, 11.6, "KITCHEN NOTES", .16, bold=True)
    sh.ptext(23.6, 11.2, "\n".join(["1. Counters and sinks: 2 in granite. Sinks are milled from the same block as the counter so there is no seam at the bowl.", f"2. Island slab is {ftin(isl.x1 - isl.x0)} x {ftin(isl.y1 - isl.y0)}. Make it in two pieces with the joint clear of the sink.",
        "3. Range: about 130,000 BTU/h on propane. Provide make-up air sized to the hood. Gas fitter to design.", "4. Hood duct runs north in the ceiling beside the pantry and leaves through a north recess. Nothing goes through the roof.",
        f"5. Aisle between island and the east counters is {ftin(aisle)}.", "6. The pantry opens off the breakfast room; the service stair beside it goes down to the mechanical room and is the basement's second exit.",
        f"7. Floor beam B2 under the island at grid {gi}. Counter and cabinet load is within the {h.p['dead']['main_floor']} kPa main floor dead load." if gi else "7. Counter and cabinet load is within the main floor dead load."]), .125, wrap=68)
    return sh


# ------------------------------------------------------------ stairs
def straight_section(h, v, s, U=lambda u: u):
    """Side view of a straight stair: treads, risers and the plate stringer (horizontal axis = the run direction)."""
    T = stair_treads(s); ax = s["down"][1] == "y"; pts = []
    for poly, zt, mid, nos in T:
        b = poly.bounds; lo, hi = (b[1], b[3]) if ax else (b[0], b[2]); pts.append((lo, hi, zt))
    bot = pts[0]; top = pts[-1]; up = 1 if top[0] > bot[0] else -1
    b0 = bot[0] if up > 0 else bot[1]; t1 = top[1] if up > 0 else top[0]
    v.poly([(U(b0), s["z0"]), (U(b0), s["z0"] + .45), (U(t1), s["z1"] - .2), (U(t1), s["z1"] - .9)], "steel", "steel", lw=.4)
    for lo, hi, zt in pts: v.rect(U(lo), zt - .17, U(hi), zt, "wood", "cut", lw=.6)
    v.poly([(U(b0), s["z0"] + .6), (U(t1), s["z1"] - .05), (U(t1), s["z1"] + s["guard"]), (U(b0), s["z0"] + s["rise"] + s["guard"])], "glass", "glass", lw=.5, z=1)   # glass guard in a raked shoe on the stringer, behind it
    v.line([(U(b0), s["z0"] + s["rise"] + 2.92), (U(t1), s["z1"] + 2.92)], "steel", lw=1.4)
    return b0, t1


def stairs_sheet(h, proj):
    sh = Sheet("A-402", "Stairs and bannister", proj); W, a, b, b2 = zones(h); D = h.D
    cw, ce, at, ce_, sv = stair(h, "Curved stair west"), stair(h, "Curved stair east"), stair(h, "Attic stair"), stair(h, "Cellar stair"), stair(h, "Service stair")
    s = S38; v = View(sh, "Twin curved stairs, plan at the main floor", (.9, 12.4), (38 * s, 25.5 * s), (a - 1, D / 2 - .5), s, '3/8" = 1\'-0"')
    draw_walls(h, v, "main", 4.0); draw_openings(h, v, 4.0, tags=False); draw_stairs(h, v, "main", labels=False)
    for st in (cw, ce):
        c = st["c"]; v.circle(c, .2, "center"); v.line([(c[0] - 1, c[1]), (c[0] + 1, c[1])], "center"); v.line([(c[0], c[1] - 1), (c[0], c[1] + 1)], "center")
        sgn = -1 if st["turn"] == "ccw" else 1; aa = math.radians(st["a1"] if st["turn"] == "ccw" else st["a0"])
        v.dim((c[0], c[1]), (c[0] + sgn * st["r0"], c[1]), c[1] - 1.2, h=.085, metric=False); v.dim((c[0] + sgn * st["r0"], c[1]), (c[0] + sgn * st["r1"], c[1]), c[1] - 1.2, h=.085, metric=False)
        v.text(c[0] + sgn * .2, c[1] + .9, f"C ({ftin(c[0])}, {ftin(c[1])})", .075, ha="right" if sgn > 0 else "left", bg=True)
    v.text(h.L / 2, D - 6, "ENTRY", .13, bold=True, bg=True)
    v.text(h.L / 2, D / 2 + 1.5, f"LANDINGS AT THE NORTH TIPS OF THE GALLERY, y = {ftin(D / 2 + h.GALLERY_TIP)}", .085, bg=True)
    # development of the curved stair along its walking line
    rm = (cw["r0"] + cw["r1"]) / 2; go = math.radians(abs(cw["a1"] - cw["a0"]) / (cw["n"] - 1)) * rm; nl = cw["r0"] + .984; gn = math.radians(abs(cw["a1"] - cw["a0"]) / (cw["n"] - 1)) * nl
    s2 = S38; d = View(sh, "Curved stair, development along the walking line", (.9, 1.3), (26 * s2, 19.5 * s2), (-3, -1.5), s2, '3/8" = 1\'-0"')
    d.poly([(0, 0), (0, .45), ((cw["n"] - 1) * go, cw["z1"] - .2), ((cw["n"] - 1) * go, cw["z1"] - .9)], "steel", "steel", lw=.4)
    for i in range(cw["n"] - 1):
        zt = cw["z0"] + (i + 1) * cw["rise"]; d.rect(i * go, zt - .17, (i + 1) * go + .1, zt, "wood", "cut", lw=.6)
    d.poly([(0, .02), ((cw["n"] - 1) * go, cw["z1"] - 1), ((cw["n"] - 1) * go, cw["z1"] + cw["guard"]), (0, cw["rise"] + cw["guard"])], "glass", "glass", lw=.5, z=1)   # curved glass on a fitting at each tread end
    d.line([(0, cw["rise"] + 2.92), ((cw["n"] - 1) * go, cw["z1"] + 2.92)], "steel", lw=1.4); d.rect(-2.5, -.17, 0, 0, "granite", "cut"); d.rect((cw["n"] - 1) * go, cw["z1"] - 2, (cw["n"] - 1) * go + 2.5, cw["z1"], "wood", "cut")
    d.dim((-1, 0), (-1, cw["z1"]), -2.2, "y", h=.085); d.dim((0, -.4), (go, -.4), -1.2, h=.08, metric=False, text=inch(go * 12, 2)); d.level((cw["n"] - 1) * go + 2.5, cw["z1"], "GALLERY " + ftin(cw["z1"]))
    # cellar spiral
    s3 = S12; c = ce_["c"]; p = View(sh, "Cellar spiral stair, plan at the main floor", (16.0, 15.0), (12 * s3, 14 * s3), (c[0] - 6, c[1] - 9.5), s3, '1/2" = 1\'-0"')
    draw_walls(h, p, "main", 4.0); draw_doors(h, p, "main"); draw_stairs(h, p, "main", labels=False)
    p.dim((c[0] - ce_["r"], c[1] - ce_["r"] - 1), (c[0] + ce_["r"], c[1] - ce_["r"] - 1), c[1] - ce_["r"] - 1.8, h=.09)
    # straight stairs in section
    s4 = S14; x0, y0, x1, y1 = sv["rect"]
    q = View(sh, "Service stair, section looking east", (11.4, 1.3), (27 * s4, 19 * s4), (y0 - 2.5, h.lv["basement"] - 2.5), s4, '1/4" = 1\'-0"')
    straight_section(h, q, sv); q.rect(y0 - 2.5, -.17, y0, 0, "wood", "cut"); q.rect(y0 - 2.5, -2.0, y0, -.17, "steel", "steel", lw=.4); q.rect(y0, h.lv["basement"] - .35, D, h.lv["basement"], "granite", "cut")
    q.rect(D, h.lv["basement"] - 2, D + h.ts, 2.4, "sandstone", "cut"); q.dim((y0 - 1.5, h.lv["basement"]), (y0 - 1.5, 0), y0 - 1.9, "y", h=.085)
    q.dim((y0, h.lv["basement"] - 1.2), (y1, h.lv["basement"] - 1.2), h.lv["basement"] - 1.9, h=.085); q.level(y0 - 2.4, 0, "MAIN"); q.level(y0 - 2.4, h.lv["basement"], "BASEMENT")
    x0, y0, x1, y1 = at["rect"]
    r = View(sh, "Attic stair, section looking west", (18.9, 1.3), (31 * s4, 19.5 * s4), (y0 - 7.5, h.lv["second"] - 3), s4, '1/4" = 1\'-0"')
    straight_section(h, r, at); hx0, hx1, gw, by0, by1, tip = gallery(h)
    r.rect(by0, 13.83, by1, 14, "wood", "cut"); r.rect(by0, 12.0, by1, 13.83, "white", "edge")
    for yb in (D / 2 - 2.75, D / 2 + 2.75): beam_cut(r, yb, 12.75, h, "G1")
    r.rect(y0 - 7.5, h.lv["attic"] - .17, y0, h.lv["attic"], "wood", "cut"); r.rect(y1, h.lv["attic"] - .17, D, h.lv["attic"], "wood", "cut")
    r.rect(y0 - 7.5, h.lv["hall_ceiling"], y0, h.lv["hall_ceiling"] + .05, "white", "edge"); r.rect(y1, h.lv["hall_ceiling"], D, h.lv["hall_ceiling"] + .05, "white", "edge")
    r.dim((y0, 12.6), (y1, 12.6), 11.8, h=.085); r.level(y0 - 7.4, h.lv["second"], "BRIDGE " + ftin(h.lv["second"])); r.level(y0 - 7.4, h.lv["attic"], "ATTIC " + ftin(h.lv["attic"]))
    r.note((y0 + 6, h.lv["second"] + 6 * at["rise"] / at["run"] - .4), (y0 + 9, 16.5), "Floating flight: two plate stringers,\nno support between bridge and attic", .085)
    # bannister
    g = View(sh, "Gallery glass guard, elevation and section", (22.6, 15.6), (9.0, 6.3), (-.5, -2.6), .75, '3/4" = 1\'-0"')
    g.rect(-.5, -2.0, 7.2, 0, "wood", "edge"); g.rect(-.5, 0, 7.2, .3, "steel", "steel", lw=.4); g.rect(-.5, 3.4, 7.2, 3.5, "steel", "steel", lw=.4)
    for x0, x1 in ((-.5, -.03), (0, 4.5), (4.53, 7.2)): g.rect(x0, .3, x1, 3.4, "glass", "glass", lw=.5)
    g.dim((6.8, 0), (6.8, 3.5), 7.5, "y", h=.1); g.dim((0, 3.5), (4.5, 3.5), 4.2, h=.1, metric=False); g.note((2.2, 1.8), (4.75, 2.6), "Laminated glass panels,\n3/8 in joints", .1)
    g.rect(8.4, -2, 9.2, -.17, "steel", "steel"); g.rect(8.3, -.17, 9.6, 0, "wood", "edge"); g.rect(8.47, 0, 8.65, .3, "steel", "steel"); g.rect(8.533, .03, 8.587, 3.43, "glass", "glass", lw=.5); g.rect(8.505, 3.4, 8.615, 3.5, "steel", "steel")
    g.text(8.8, -1.1, "G1", .12, color="white", bold=True); g.note((8.6, 3.45), (7.6, 4.3), "Bronze cap", .09); g.note((8.65, .15), (9.0, .9), "Bronze\nbase shoe", .09)
    rows = []
    for st in h.stairs:
        lv = f"{LV[st['levels'][0]]} to {LV[st['levels'][1]].lower()}"
        if st["kind"] == "curved": wd, go_ = f"{ftin(st['r1'] - st['r0'])} wide, R {ftin(st['r0'])} to {ftin(st['r1'])}", inch(st["run"] * 12, 4) + " at 1 ft from inside"
        elif st["kind"] == "spiral": wd, go_ = f"{ftin(2 * st['r'])} diameter, {st['per_turn']} treads a turn", inch(math.radians(360 / st['per_turn']) * st['r'] * .62 * 12, 4) + " at walking line"
        else: wd, go_ = ftin(st["rect"][2] - st["rect"][0] if st["down"][1] == "y" else st["rect"][3] - st["rect"][1]) + " wide" + (", floating" if st.get("floating") else ""), inch(st["run"] * 12, 4)
        rows.append([st["name"], st["kind"], lv, str(st["n"]), inch(st["rise"] * 12, 8), go_, wd])
    sh.table(16.0, 13.7, ["Stair", "Type", "Levels", "Risers", "Rise", "Going", "Width"], rows, [1.9, .9, 2.2, .7, .8, 2.0, 2.9], h=.1, title="STAIR SCHEDULE", rh=.26)
    sh.ptext(16.0, 11.4, "NOTES", .14, bold=True)
    sh.ptext(16.0, 11.1, "\n".join([f"1. Every storey is {ftin(h.lv['second'] - h.lv['main'])}. Rises stay under the 200 mm private-stair limit; goings on the curved stairs are measured 300 mm in from the narrow edge.",
        f"2. Curved stairs: open risers, oak treads on a steel spine, {ftin(cw['guard'])} curved glass guards on both sides, on a fitting at each tread end. They rise from either side of the front door and land on the north tips of the H gallery.",
        "3. The attic stair rises from the middle of the bridge over the entry, on two plate stringers only. Glass guard on both stringers; at the attic a 42 in glass guard closes the opening on three sides.",
        "4. The cellar spiral stair turns around a duplex post into the wine cellar. A spiral may not be the only way out of the theater: the service stair is the second exit.",
        "5. All guards are frameless laminated tempered glass, 2 x 10 mm with an SGP interlayer (about 13/16 in), in panels near 4'-6\" with 3/8 in joints. Gallery, bridge and opening guards: 42 in, in a 4 in bronze base shoe bolted through the deck edge to the G1 girders, bronze cap channel on top. Stair guards: 36 in over the nosing line, in a raked shoe on the stringer or on bronze point fittings into the tread ends, with a 1 1/2 in bronze handrail on stand-offs at 35 in. Heights ASSUMED from OBC 9.8.8, to confirm.",
        "6. Guard design loads to OBC 4.1.5.14: 0.75 kN/m on the cap or handrail and a 1.0 kN point load. The glazier's engineer sizes the glass, shoe and fittings; a broken ply must still stand."]), .115, wrap=120)
    return sh


stair_ = stairs_sheet


# ------------------------------------------------------------ windows
def windows(h, proj):
    sh = Sheet("A-501", "Window details", proj); s = S38; g = h.glass; X = lambda x: h.L - x; W, a, b, b2 = zones(h); t, ts = h.tw, h.ts
    v = View(sh, "Two-storey window, interior elevation (looking south)", (.9, 11.9), (37 * s, 26 * s), (X(b) - .5, -1.5), s, '3/8" = 1\'-0"')
    v.rect(X(b), 0, X(a), h.lv["hall_ceiling"], "grey", "edge")
    for x0, x1 in h.glass_bays:
        p, q = X(x1), X(x0); v.rect(p, g["z0"], q, g["z1"], "glass", "cut")
        for k in (1, 2): x = p + (q - p) * k / 3; v.line([(x, g["z0"]), (x, g["z1"])], "cut", lw=1.8)
        for z in (8, 15.25): v.line([(p, z), (q, z)], "edge", lw=1.1)
    for x in h.hall_lines: v.rect(X(x) - 1.5, 0, X(x) + 1.5, h.lv["hall_ceiling"], "sandstone", "cut"); v.text(X(x), 12, "SANDSTONE PIER, EXPOSED", .09, rot=90, bg=True)
    for x0, x1 in h.glass_bays: v.dim((X(x1), 0), (X(x0), 0), -.95, h=.1, metric=False)
    v.dim((X(g["x0"]), g["z0"]), (X(g["x0"]), g["z1"]), X(g["x0"]) + 1.0, "y", h=.1)
    o = next(o for o in h.openings if o.id == "W01"); Z, H = o.z0, o.z1; f = math.tan(math.radians(10)); top = H + 2.2; bot = Z - 2.0
    s2 = .75; w = View(sh, f"Sill and head of a wing window ({o.id}), section", (15.4, 12.2), (9.0, 9.6), (-t - 2.6, bot), s2, '3/4" = 1\'-0"')
    w.rect(-ts, bot, 0, Z - .6, "sandstone", "cut"); w.rect(-t, bot, -ts, Z - .75, "granite", "cut")
    w.poly([(-t - .3, Z - .75), (-ts, Z - .75), (-ts, Z - .6), (0, Z - .6), (0, Z + .25), (-.4, Z + .25), (-.4, Z), (-t - .3, Z - (t - .1) * f)], "granite", "cut"); w.rect(-t - .22, Z - .78, -t - .12, Z - .68, "white", "edge")
    w.rect(.02, Z, .42, Z + .22, "steel", "steel"); w.rect(.17, Z + .22, .27, H - .22, "glass", "glass"); w.rect(.02, H - .22, .42, H, "steel", "steel")
    w.rect(-ts, H, 0, top, "sandstone", "cut"); w.poly([(-t, H - .25), (-ts, H - .25), (-ts, top), (-t, top)], "granite", "cut"); w.rect(-t + .15, H - .27, -t + .25, H - .17, "white", "edge")
    w.rect(.17, bot, .7, Z, "wood", "edge"); w.rect(.17, H + .05, .7, top, "wood", "edge"); w.line([(-t + .2, Z - (t - .3) * f + .12), (-t - 1.5, Z - (t - .2) * f - .5)], "water")
    for zz, lab in ((Z, f"Sill on a course joint, {ftin(Z)}"), (H, f"Head on a course joint, {ftin(H)}")): w.line([(-t - 2.5, zz), (-t - .4, zz)], "dim", lw=.5); w.text(-t - 2.5, zz + .25, lab, .085, ha="left")
    w.note((.22, (Z + H) / 2), (1.3, (Z + H) / 2), "Glazing unit, removable\nfrom inside", .1); w.note((-.2, Z + .25), (1.3, Z + 1.0), "3 in rear upstand in sill", .1); w.note((-ts / 2, Z - .3), (1.3, Z - 1.2), "One-piece granite sill W3,\n10 deg fall, end dams", .1)
    w.note((-ts / 2, H + .8), (1.3, H + .9), "Sandstone lintel course", .1); w.note((-t + .5, H - .1), (1.3, H - 1.4), "Granite head, drip groove", .1); w.note((.4, H + 1.6), (1.3, H + 1.8), "Air gap, insulated framing", .1); w.dim((-t, top - .4), (0, top - .4), top - .1, h=.1)
    p = View(sh, "Panel edge at pier, plan section", (25.2, 13.2), (6.4, 8.0), (-4.6, -5.2), s2, '3/4" = 1\'-0"')
    p.rect(-4.6, -ts, -1.2, 0, "sandstone", "cut"); p.rect(-4.6, -5.2, -1.2, -ts, "granite", "cut")
    p.rect(-1.24, -.38, -1.06, -.04, "steel", "steel"); p.rect(-1.06, -.27, 3.9, -.17, "glass", "glass"); p.note((-1.15, -.2), (-.6, 1.8), "Frame sits in a 1/2 in rebate cut\nin the pier. Inner angle unbolts\nso glass comes out from inside", .1); p.rect(-1.06, -.16, -.94, -.04, "steel", "steel"); p.note((-2.5, -3.6), (-.7, -4.2), "Granite pier", .1); p.note((-2.5, -1.0), (-.7, -1.4), "Sandstone jamb", .1)
    s3 = S316; r = View(sh, "Rain shelter at the big window", (.9, 1.5), (44 * s3 * 1.3, 33 * s3 * 1.3 * .98), (-31, -3.5), s3 * 1.3, None)
    he = h.roof_zones[1][2]; zt = h.z_top(he); c5, s5 = math.cos(h.pitch), math.sin(h.pitch); WW = lambda n, q: (he + q * c5 + n * s5, zt + q * s5 - n * c5); gd = h.lv["grade"]
    r.poly([WW(0, 0), WW(0, 30), WW(1.5, 30), WW(1.5, .53), WW(33.5 / 12, .53), WW(33.5 / 12, 0)], "granite", "cut"); r.poly([WW(19 / 12, .6), WW(19 / 12, 30), WW(33 / 12, 30), WW(33 / 12, .6)], "sandstone", "cut")
    r.rect(he + 2, gd, -t, gd + .1, "granite", "edge"); r.rect(-ts, g["z1"], 0, 35, "sandstone", "cut"); r.rect(-t, g["z1"], -ts, h.z_plank(-t), "granite", "cut"); r.rect(0, g["z0"], .4, g["z1"], "glass", "glass"); r.line([(-30, gd), (-t, gd)], "cut"); r.rect(-t, -3, 0, g["z0"], "sandstone", "cut")
    for vv, col in ((4, "#9ecae1"), (6, "#6baed6"), (8, "#3182bd"), (10, "#08519c"), (12, "#08306b")):
        zn = min(((zt + he / (vv / 6.5)), he, zt), (WW(33.5 / 12, 0)[1] + WW(33.5 / 12, 0)[0] / (vv / 6.5), *WW(33.5 / 12, 0))); z1, y1 = zn[0], 0
        if z1 < gd: y1 = zn[1] + (zn[2] - gd) * vv / 6.5; z1 = gd
        r.line([(zn[1], zn[2]), (y1, z1)], "water", color=col, lw=1.2); r.text(y1 + .6 if y1 >= 0 else y1, z1 if y1 >= 0 else gd - 1.0, f"{vv} m/s", .085, ha="left" if y1 >= 0 else "center")
    m1 = next(o for o in h.openings if o.wall == "S" and o.level == "main" and o.kind == "window"); m2 = next(o for o in h.openings if o.wall == "S" and o.level == "second" and o.kind == "window")
    wet = lambda zz, o: "dry" if zz <= o.z0 else ("fully wet" if zz >= o.z1 else f"{ftin(zz - o.z0)} above sill")
    sh.table(12.6, 10.4, ["Wind at wall", "Big window wet up to", f"Wing windows, main floor (sill {ftin(m1.z0)})", f"Wing windows, second floor (sill {ftin(m2.z0)})"],
             [[f"{a_} m/s ({a_ * 3.6:.0f} km/h)", "dry" if b_ <= g["z0"] else f"{ftin(b_ - g['z0'])} above sill", wet(c_, m1), wet(c_, m2)] for a_, b_, c_ in checks.rain_reach(h)], [2.8, 3.2, 3.9, 4.1], h=.12, title="HOW FAR WIND-DRIVEN RAIN REACHES")
    sh.ptext(12.6, 7.2, "\n".join(["1. Table assumes 2 mm drops falling at 6.5 m/s and wind blowing straight at the wall. Side fins shelter the glass from angled wind.", "2. The big window stays dry in ordinary rain and gets wet at the bottom in storms. Wing windows get wet in almost any wind, so their granite sills, end dams and frames are detailed to drain.",
        f"3. Each panel meets the stone piers at both sides, at the inner face of the sandstone, {ftin(t)} behind the granite face and up to {ftin(t + h.p['pier']['hall_depth'])} behind the pier noses.", "4. Frames are duplex steel with triple glazing. Expect to replace sealed units every 25 to 40 years. All are removed from inside.", f"5. Mullions M1 span floor to head ({ftin(g['z1'] - g['z0'])}). Transoms at 8'-0\" and 15'-3\". Lower panes must be safety glass.",
        f"6. Kit rule: every window fills the skin panel between two granite piers on the 18 in lattice; the sill and the flat-arch head are each one course ({h.course * 12:.0f} in). See ST-104 and ST-105.", "7. One casement per bedroom meets egress size. Big window is fixed; ventilation is mechanical plus casements in the wings."]), .125, wrap=165)
    return sh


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


# ------------------------------------------------------------ structure
def framing(h, proj):
    out = []; a, b = h.hall_x; D, L = h.D, h.L; W_ = h.p["plan"]["wing"]; F = h.frames; HL = h.hall_lines; WG = [g for g in F if g not in HL]
    hx0, hx1, gw, by0, by1, tip = gallery(h); S = {s["name"]: s for s in h.stairs}; f = h.p["footing"]; INK = "#0b5c74"
    def base(no, title, vt, zc):
        sh = Sheet(no, title, proj); v = plan_view(h, sh, vt); ss, gr = stone_polys(h, zc); return sh, v, ss, gr
    def beam(v, x, y0, y1, code, yt, lw=3.0):
        v.line([(x, y0), (x, y1)], "steel", lw=lw); v.text(x - .6, yt, code, .1, rot=90, color=INK, bold=True, bg=True)
    def post(v, x, y): isec(v, x, y)
    def joists(v, x0, x1, y0, y1, along="x", sp=1.333, hole=None):
        L_ = []
        if along == "x": L_ = [sg.LineString([(x0, y0 + k * sp), (x1, y0 + k * sp)]) for k in range(1, int((y1 - y0) / sp) + 1) if y0 + k * sp < y1 - .2]
        else: L_ = [sg.LineString([(x0 + k * sp, y0), (x0 + k * sp, y1)]) for k in range(1, int((x1 - x0) / sp) + 1) if x0 + k * sp < x1 - .2]
        for q in L_:
            q = q.difference(hole) if hole is not None else q
            for e in getattr(q, "geoms", [q]):
                if not e.is_empty: v.line(list(e.coords), "light", lw=.25)
    def hole(v, poly, label, at=None):
        v.poly(poly, "white", "cut", lw=.8); c = poly.centroid; v.line([poly.bounds[:2], poly.bounds[2:]], "light", lw=.4); v.line([(poly.bounds[0], poly.bounds[3]), (poly.bounds[2], poly.bounds[1])], "light", lw=.4)
        v.text(*(at or (c.x, c.y)), label, .085, bg=True)
    def fin(v, chain=True):
        if chain: v.chain(h.grid, D + 10.7, D + 10.2, metric=False, h=.095)
        grid_lines(h, v, -19.8, D + 11.2, D + 13.0)
    bays = [(0, W_)] + [(a, b)] + [(L - W_, L)]
    # ---- S-101 foundation
    sh, v, ss, gr = base("S-101", "Foundation plan", "Foundation plan", h.lv["basement"] + 4)
    strips = [sg.box(-3.75, -3.75, L + 3.75, 1.25), sg.box(-3.75, D - 1.25, L + 3.75, D + 3.75)] + [sg.box(p, 1.25, q, D - 1.25) for p, q in ((-3.75, 1.25), (W_ - 1.5, W_ + 3.5), (b - 1.5, b + 3.5), (L - 1.25, L + 3.75))]
    v.poly(unary_union(strips), "grey", "hidden"); v.poly(gr, "granite", "edge"); v.poly(ss, "sandstone", "cut")
    for p in h.piers:
        y0, y1 = sorted((p[4], p[5])); v.rect(p[2] - 1, y0 - (1 if p[1] == "S" else 0), p[3] + 1, y1 + (1 if p[1] == "N" else 0), "grey", "hidden"); v.rect(p[2], y0, p[3], y1, "granite", "cut")
    for g in F:
        v.rect(g - 1.5, D / 2 - 1.5, g + 1.5, D / 2 + 1.5, "grey", "hidden"); post(v, g, D / 2)
        for y in (-1.29, D + 1.29): v.rect(g - .75, y - .75, g + .75, y + .75, "steel", "steel")
    yd0, yd1 = -19.0, D + 11.6
    v.line([(-5.6, yd1), (-5.6, yd0), (L + 5.6, yd0), (L + 5.6, yd1), (-5.6, yd1)], "water", ls="--"); v.text(L / 2 - 20, yd0 - .9, "PERIMETER DRAIN, 1% TO OUTLET", .1, color="#1668c7", bg=True)
    v.dim((-3.75, D * .3), (1.25, D * .3), D * .3 + 1.6, h=.09, metric=False); v.dim((W_ - 1.5, D * .3), (W_ + 3.5, D * .3), D * .3 + 1.6, h=.09, metric=False); v.dim((F[0] - 1.5, D / 2 + 2.4), (F[0] + 1.5, D / 2 + 2.4), D / 2 + 3.2, h=.085, metric=False)
    for x in (W_ / 2, L - W_ / 2): v.text(x, D * .72, f"STRIP FOOTING UNDERSIDE {ftin(-18)}\nON SOUND ROCK", .11, bold=True, bg=True)
    hp = [p for p in h.piers if p[1] == "S"]; gx = max(zip(hp[:-1], hp[1:]), key=lambda q: q[1][2] - q[0][3]); v.text((gx[0][3] + gx[1][2]) / 2, -t_(h) - 8, f"PIER FOOTINGS\nON ROCK BENCH\nAT {ftin(-4.5)}", .09, bold=True, bg=True); v.text(L / 2, D / 2 + 4.5, "GRANITE PADS UNDER MID-DEPTH POSTS", .09, bg=True)
    fin(v, False)
    sh.side_notes([f"1. Strip footings: granite blocks {ftin(f['thickness'])} thick, {ftin(f['wall_width'])} wide, underside {ftin(-18)} on sound rock cleaned and levelled with lean mortar. They run under all four outside walls and both cross walls.",
        f"2. Pier footings: {ftin(-4.5)} to {ftin(-2.52)}, 1 ft wider than the pier each side and 1 ft past the nose.", "3. Pier footings sit beside the basement cut. Keep the rock bench intact. If joints dip toward the cut, take piers down to basement level.",
        f"4. Frame columns C1 stand in the wall chases at y = {ftin(-1.29)} and {ftin(D + 1.29)} and bear on duplex plates on the strip footing at {ftin(-16)}.", f"5. Mid-depth C1 posts (y = {ftin(D / 2)}) bear on 3 ft square granite pads.",
        f"6. Highest rock pressure with no steel is under a wing pier; see the calculation report. Assumed capacity {h.p['rock_bearing_kpa']} kPa."]); out.append(sh)
    # ---- S-102 main floor
    sh, v, ss, gr = base("S-102", "Main floor framing", "Main floor framing plan (B2 at -1'-2\")", 4.0)
    cel, ser = S["Cellar stair"], S["Service stair"]; H1 = sg.Point(cel["c"]).buffer(cel["r"] + .25, 32); H2 = sg.box(*ser["rect"]); HH = unary_union([H1, H2])
    xs = sorted(set([0, W_, a, b, L - W_, L] + F))
    for p, q in zip(xs[:-1], xs[1:]):
        if q - p > 1: joists(v, p, q, h.fin, D - h.fin, "x", hole=HH)
    v.poly(gr, "granite", "edge"); v.poly(ss, "sandstone", "cut")
    for g in F: beam(v, g, -.9, D + .9, "B2", D * .28); post(v, g, D / 2)
    hole(v, H1, "CELLAR\nSTAIR"); hole(v, H2, "SERVICE\nSTAIR", ((ser["rect"][0] + ser["rect"][2]) / 2, ser["rect"][1] + 4))
    fin(v)
    sh.side_notes([f"1. B2 at every frame line, spanning wall to wall ({ftin(D + 1.8)}) with a C1 post at mid-depth in the basement, so each span is {ftin(D / 2)}.",
        "2. Deck between beams: 3 in granite flags on duplex trays in the hall, kitchen and wet rooms; joists at 16 in with subfloor elsewhere. Joists span frame to frame (east-west).",
        "3. Trim the cellar spiral and service stair openings with duplex angles hung from B2.", "4. Isolate every steel-to-stone bearing with a 1/8 in duplex shim pack. Leave 1 in expansion gap at beam ends.",
        "5. Posts and pads are in the basement partitions and the unfinished areas; keep them clear of the theater seating."]); out.append(sh)
    # ---- S-103 second floor
    sh, v, ss, gr = base("S-103", "Second floor framing", "Second floor framing plan (B1 and G1 at 12'-9\")", 18.0)
    for p, q in zip([0] + WG[:3], WG[:3] + [W_]): joists(v, p, q, h.fin, D - h.fin, "x")
    for p, q in zip([L - W_] + WG[3:], WG[3:] + [L]): joists(v, p, q, h.fin, D - h.fin, "x")
    joists(v, hx0, hx0 + gw, h.fin, by0, "x"); joists(v, hx1 - gw, hx1, h.fin, by0, "x"); joists(v, hx0 + gw, hx1 - gw, by0, by1, "y")
    v.poly(gr, "granite", "edge"); v.poly(ss, "sandstone", "cut")
    for g in WG: beam(v, g, -.9, D + .9, "B1", D * .28); post(v, g, D / 2)
    for y in (by0, by1): v.line([(a - .6, y), (b + .6, y)], "steel", lw=3.0)
    v.text(L / 2, by1 + .9, "G1 BRIDGE GIRDERS, WALL TO WALL", .1, color=INK, bold=True, bg=True)
    for x in (hx0 + gw, hx1 - gw): v.line([(x, -.9), (x, tip)], "steel", lw=3.0); v.text(x + (.7 if x < L / 2 else -.7), 8, "G1 GALLERY EDGE GIRDER", .09, rot=90, color=INK, bold=True, bg=True)
    v.poly(open_to_below(h), "open", "light", hatch=True); v.text(L / 2, 12, "OPEN TO HALL BELOW", .14, bold=True, bg=True); v.text(L / 2 - 8, by1 + 6.5, "OPEN TO ENTRY BELOW", .11, bold=True, bg=True)
    A01 = next(o for o in h.openings if o.id == "A01"); xl = b + 1.0
    for dx in (-.35, .35): v.line([(xl + dx, A01.c - A01.w / 2 - 1.5), (xl + dx, A01.c + A01.w / 2 + 1.5)], "steel", lw=2.2)
    v.text(xl + 1.6, A01.c, "L1 PAIR OVER ARCH A01", .09, rot=90, color=INK, bold=True, bg=True)
    fin(v)
    sh.side_notes([f"1. Wings: B1 at every wing frame line on a C1 post at mid-depth, in the party wall between the north and south suites. Spans {ftin(D / 2)}.",
        f"2. H gallery: two G1 edge girders run from the south wall to the bridge, {ftin(gw)} from the cross walls; two G1 bridge girders span wall to wall at y = {ftin(by0)} and {ftin(by1)}. Galleries and bridge are joisted between girder and wall.",
        "3. The glass guard shoe bolts through the deck edge to the G1 girders. The attic stair stringers bear on the bridge girders.", f"4. L1 pair carries the stone over arch A01 ({ftin(A01.w)} wide) between the great hall and the kitchen.",
        "5. Joists at 16 in, replaceable, hung between beam flanges.", "6. Hall frames (grids " + ", ".join(str(h.grid.index(g) + 1) for g in HL) + ") have no second floor beam: the hall is open to " + ftin(h.lv["hall_ceiling"]) + "."]); out.append(sh)
    # ---- S-104 attic floor
    sh, v, ss, gr = base("S-104", "Attic floor framing", "Attic floor framing plan", h.lv["attic"] + 4)
    at = S["Attic stair"]; H3 = sg.box(*at["rect"])
    for p, q in zip([0] + WG[:3], WG[:3] + [W_]): joists(v, p, q, h.fin, D - h.fin, "x")
    for p, q in zip([L - W_] + WG[3:], WG[3:] + [L]): joists(v, p, q, h.fin, D - h.fin, "x")
    for p, q in zip([a] + HL, HL + [b]): joists(v, p, q, h.fin, D - h.fin, "x", hole=H3)
    v.poly(gr, "granite", "edge"); v.poly(ss, "sandstone", "cut")
    for g in WG: beam(v, g, -.9, D + .9, "B1", D * .28); post(v, g, D / 2)
    for g in HL: beam(v, g, -.9, D + .9, "T1", D * .28, lw=4.0)
    hole(v, H3, "ATTIC\nSTAIR")
    for g in F: v.line([(g, -1.9), (g, D + 1.9)], "hidden", lw=.4)
    v.text(F[0] + .7, D * .75, f"TR TIE BARS AT {ftin(h.p['steel_tie_z'])}", .075, rot=90, color=INK, bg=True)
    fin(v)
    sh.side_notes([f"1. Hall: T1 at grids " + ", ".join(str(h.grid.index(g) + 1) for g in HL) + f", full depth ({ftin(D + 1.8)}) with no intermediate support, at {ftin(h.lv['attic'] - .9)}.",
        f"2. Wings: B1 at {ftin(h.lv['attic'] - 1.25)} on C1 posts at mid-depth, as on the second floor.", "3. The attic stair opening is trimmed between the hall T1 beams with duplex angles.",
        f"4. TR: two {h.p['steel_sections']['TR']['bar_d']} mm duplex tie bars at each frame, at {ftin(h.p['steel_tie_z'])}, tie the rafter feet. They cross the attic rooms {ftin(h.p['steel_tie_z'] - h.lv['attic'])} above the floor.",
        "5. Rib haunches stand in the attic rooms between floor and roof planks; floor framing stops 1/2 in clear of the rib faces."]); out.append(sh)
    # ---- S-105 roof
    sh, v, ss, gr = base("S-105", "Roof framing", "Roof framing plan: ribs, rafters and planks", 30.0); v.poly(roof_outline(h), "none", "hidden")
    plank = lambda p: p.kind in ("sandstone_plank", "granite_plank")      # the planks as the model sets them, seen from above
    KD.draw(v, KD.seen(h, KD.view(h, "z"), plank), "beyond", "joint", lw=.3, z=1, hatch=False)
    S_, G_ = stone_polys(h, 30); v.poly(S_, "sandstone", "cut")
    for p in h.piers: v.rect(p[2], p[4], p[3], p[5], "granite", "light", hatch=False)
    for g in F: v.rect(g - 1.5, 0, g + 1.5, D, "sandstone", "edge"); v.line([(g, -1.89), (g, D + 1.89)], "steel", lw=2.6); v.text(g - .6, D * .3, "R2" if g in HL else "R1", .1, rot=90, color=INK, bold=True, bg=True)
    v.line([(-5.5, D / 2), (L + 5.5, D / 2)], "cut", lw=1.6); v.text(L / 2, D / 2 + .8, "RIDGE", .1, bold=True, bg=True)
    fin(v)
    sh.side_notes([f"1. At every frame: a pair of rafters (R1 in the wings, R2 in the hall) from the column cap to the ridge, in a {h.p['rib']['slot_in']:.0f} in slot between two {h.p['rib']['leaf_in']:.0f} in sandstone rib leaves.",
        f"2. Sandstone roof planks (drawn as set by the model), {h.p['roof']['plank_in']:.0f} in thick ({ST.Joint(h, 'roof').plank_hall:g} in over the hall), one roof course ({ST.Joint(h, 'roof').course:.2f} in) wide up the slope, span rib to rib (wing bays {ftin(h.bays[0])}, hall bays {ftin(h.bays[1])}). The first plank of each bay is granite (eave). Joints break over the slot.",
        f"3. Each plank end sits on a level seat sawn in a rib wedge ({ST.Joint(h, 'roof').seat[0]:g} in deep), so nothing relies on friction to stay on the slope. See ST-105.",
        "4. Gables and cross walls carry planks directly.", f"5. Granite roof bars over the planks: {Rj_w(h)} in long, {ST.Joint(h, 'roof').course:.2f} in courses on the slope, sawn side lap. See ST-101 to ST-103."]); out.append(sh)
    return out


def t_(h): return h.tw


def Rj_w(h): return f"{h.p['stone_unit']['roof']['width']:.0f}"


def steel_rows(h):
    """Members, counts and lengths, laid out as pieces.Shell.steel."""
    P = h.p["steel_sections"]; cs = math.cos(h.pitch); D = h.D; F = h.frames; HL = h.hall_lines; WG = [g for g in F if g not in HL]; a, b = h.hall_x
    hx0, hx1, gw, by0, by1, tip = gallery(h)
    def col(g):
        R = "R2" if g in HL else "R1"; rd = P[R]["d"] / 304.8 / 2 + .04; z = h.z_plank(-1.29) - rd / cs - .9; return z + 16
    rl = lambda: (D / 2 - .03 + 1.89) / cs
    A01 = next(o for o in h.openings if o.id == "A01")
    M = {"C1": [(2, col(g)) for g in F] + [(2, 12.3) for g in WG] + [(1, h.lv["basement"] * -1 - 1.6) for g in F],
         "R1": [(2 * len(WG), rl())], "R2": [(2 * len(HL), rl())], "T1": [(len(HL), D + 1.8)], "B1": [(2 * len(WG), D + 1.8)], "B2": [(len(F), D + 1.8)],
         "G1": [(2, b - a + 1.2), (2, tip + .9)], "L1": [(2, A01.w + 3)], "M1": [(2 * len(h.glass_bays), h.glass["z1"] - h.glass["z0"])]}
    rows = []; tot = 0
    for k, lst in M.items():
        v = P[k]; s = checks.section(v); n = sum(q for q, _ in lst); w = sum(q * l for q, l in lst) * .3048 * s["kg_m"] / 1000; tot += w
        ls = sorted(set(round(l, 1) for _, l in lst)); lt = ", ".join(ftin(l) for l in ls[:3]) + (" ..." if len(ls) > 3 else "")
        rows.append([k, v["use"], f"{v['d']} x {v['b']} x {v['tf']} x {v['tw']}", f"{s['kg_m']:.0f}", f"{s['I'] * 1e12 / 1e6:,.0f}", str(n), lt, f"{w:.1f}"])
    tr = P["TR"]; kg = math.pi / 4 * (tr["bar_d"] / 1000) ** 2 * 7800; n = tr["n"] * len(F); w = n * (D + 1.6) * .3048 * kg / 1000; tot += w
    rows.append(["TR", tr["use"].replace("34.5", f"{h.p['steel_tie_z']:g}"), f"{tr['n']} x {tr['bar_d']} mm round, upset ends", f"{kg:.0f}", "-", str(n), ftin(D + 1.6), f"{w:.1f}"])
    return rows, tot


def steel(h, proj):
    sh = Sheet("S-201", "Steel schedule and connections", proj); P = h.p["steel_sections"]
    rows, tot = steel_rows(h)
    y = sh.table(1.1, 22.8, ["Mark", "Use", "d x b x tf x tw (mm)", "kg/m", "I (10^6 mm4)", "No.", "Length", "Tonnes"], rows, [.8, 5.2, 3.2, .8, 1.4, .7, 2.2, 1.0], h=.115, title="STEEL SCHEDULE (welded duplex 2205 plate sections, counted from the model)", rh=.28)
    sh.ptext(1.1, y - .15, f"Total about {tot:.0f} tonnes before connections, stair stringers, guards and trays.", .13, bold=True)
    s = .085
    a = View(sh, "Eave node: rafter, column, tie", (16.9, 12.4), (7.0, 9.6), (-40, -70), s, "about 1\" = 1'-0\"", unit="in"); t = h.tan
    a.poly([(-14, -70), (-5, -70), (-5, -27), (-14, -37.5)], "steel", "steel"); rf = lambda x, d: (x, (x + 9.5) * t - 2 - d / math.cos(h.pitch)); a.poly([rf(-16, 0), rf(34, 0), rf(34, 20), rf(-16, 20)], "steel", "steel"); a.rect(-4, -14, 42, -12.2, "steel", "steel"); a.circle((-9.5, -13), 4.5, "cut", "grey"); a.circle((-9.5, -13), 2, "cut", "white")
    a.poly([(-24, -70), (-15.5, -70), (-15.5, -42), (-24, -52)], "sandstone", "edge"); a.rect(-3.5, -70, 12, -30, "sandstone", "edge"); a.note((-9.5, -13), (-39, 22), "75 mm duplex pin, double gusset", .105); a.note((25, -13), (4, -22), "Rafter tie TR", .105); a.note((-9.5, -50), (14, -50), "Column C1 in chase", .105)
    b = View(sh, "Rib, rafter and plank seat, section along roof", (24.7, 12.4), (6.8, 9.6), (-24, -38), s * 1.55, "about 1 1/2\" = 1'-0\"", unit="in")
    lf, sl = h.p["rib"]["leaf_in"], h.p["rib"]["slot_in"] / 2
    b.rect(-sl - lf, -38, -sl, 0, "sandstone", "cut"); b.rect(sl, -38, sl + lf, 0, "sandstone", "cut"); P1 = P["R1"]; d_, b_ = P1["d"] / 25.4, P1["b"] / 25.4
    b.rect(-b_ / 2, -.4, b_ / 2, .4, "steel", "steel"); b.rect(-b_ / 2, .4 - d_, b_ / 2, 1.2 - d_, "steel", "steel"); b.rect(-.25, 1.2 - d_, .25, -.4, "steel", "steel"); b.rect(-24, .4, -.2, 14.4, "sandstone", "cut"); b.rect(.2, .4, 24, 14.4, "sandstone", "cut"); b.rect(-24, 15.4, 24, 24, "granite", "cut")
    b.dim((-sl - lf, -30), (-sl, -30), -33, h=.1, metric=False); b.dim((-sl, -30), (sl, -30), -33, h=.1, metric=False); b.dim((sl, -30), (sl + lf, -30), -33, h=.1, metric=False); b.note((12, .2), (-23, -26), "10 mm gap: planks rest on steel now,\non stone if the steel is ever lost", .105)
    c = View(sh, "Floor beam on mid-depth post", (1.1, 4.4), (9.0, 7.4), (-34, -40), .11, "about 1 1/4\" = 1'-0\"", unit="in"); pass
    d2 = P["B1"]["d"] / 25.4; c.rect(-34, -2 - d2, 46, -2 - d2 + 1, "steel", "steel"); c.rect(-34, -3, 46, -2, "steel", "steel"); c.rect(-.25, -2 - d2 + 1, .25, -3, "steel", "steel")
    pc = P["C1"]["d"] / 25.4; c.rect(-pc / 2, -40, pc / 2, -2 - d2, "steel", "steel"); c.rect(-6, -2 - d2 - .8, 6, -2 - d2, "steel", "steel"); c.rect(-34, -2, 46, 0, "wood", "edge")
    for xx in (-3.5, 3.5): c.circle((xx, -2 - d2 - .4), .5, "cut", "white")
    c.note((3.5, -2 - d2 - .4), (10, -33), "Cap plate, four M24 duplex bolts,\nslotted for movement", .11); c.note((0, -36), (10, -38.5), "C1 post at mid-depth", .11); c.text(20, -2 - d2 / 2, "B1 / B2", .12, color=INK2, bold=True)
    sh.ptext(11.3, 11.4, "STEEL NOTES", .16, bold=True); sh.ptext(11.3, 11.0, "\n".join(["1. All plate, bolts, pins, shims and weld metal: duplex 2205 (UNS S32205) or matching 2209 filler. No carbon steel, zinc, aluminium or copper may touch it or the stone.", "2. Fabricate in a shop used only for stainless. Pickle and passivate after welding. Reject any iron contamination.", "3. Chases are drained, ventilated and open to the attic so steel stays dry and can be inspected.", "4. Connections shown are concepts. Engineer to design welds, gussets, bolts and erection bracing.",
        "5. Fire protection: Part 9 houses do not normally need rated steel, but the engineer must confirm. Stone and drywall cover all members except attic steel.", "6. Evidence for stainless in clean rural air covers decades, not millennia. 2205 pitting is negligible at that scale, but the 10,000-year figure is not proven. That is why the ribs exist.",
        "7. Section sizes are governed by vibration and stiffness, so strength use is mostly below 70%. Counts and lengths above are taken from the model; add connections and waste."]), .13, wrap=150)
    return sh


INK2 = "#0b5c74"


def ribs(h, proj):
    from ..calcs.thrust import Arch, run as trun
    sh = Sheet("S-301", "Stone rib and pier, steel removed", proj); L = checks.loads(h); s = S18; D = h.D; t = h.tw; ts = h.ts; o = h.p["roof"]["overhang"]
    res = trun(h); G = {c.item: c for c in checks.run(h)}; glim = next(c for c in G.values() if "wing rib alone" in c.item).capacity
    tw_, th_ = h.bays
    for i, (nm, trib, sd, win, x) in enumerate(((f"Wing rib, grids " + ", ".join(str(h.grid.index(g) + 1) for g in h.frames if g not in h.hall_lines), tw_, h.p["pier"]["depth"], .35, 1.0),
                                                (f"Great hall rib, grids " + ", ".join(str(h.grid.index(g) + 1) for g in h.hall_lines), th_, h.p["pier"]["hall_depth"], .6, 16.4))):
        v = View(sh, nm, (x, 10.2), (100 * s, 84 * s), (-22, -7), s, '1/8" = 1\'-0"')
        rib = [(k * D / 64, h.rib_intrados(k * D / 64)) for k in range(65)] + [(D, h.z_plank(D)), (D / 2, h.z_plank(D / 2)), (0, h.z_plank(0))]; v.poly(rib, "sandstone", "edge", hatch=False)
        for side, d in (("S", sd), ("N", h.p["pier"]["depth"])):
            Y = (lambda q: q) if side == "S" else (lambda q: D - q)
            v.poly([(Y(0), h.lv["rock"]), (Y(0), h.z_plank(0)), (Y(-ts), h.z_plank(-ts)), (Y(-ts), h.lv["rock"])], "sandstone", "edge", hatch=False)
            v.poly([(Y(-ts), h.lv["rock"]), (Y(-ts), h.z_plank(-ts)), (Y(-t - d), h.z_plank(-t - d)), (Y(-t - d), h.lv["rock"])], "roof", "edge", hatch=False)
        eS, eN = -t - sd - o, D + t + h.p["pier"]["depth"] + o
        v.poly([h.edge(eS, 0, 0), h.edge(eS, h.LEG, 0), (D / 2, h.z_plank(D / 2)), h.edge(eN, h.LEG, 0, False), h.edge(eN, 0, 0, False), (D / 2, h.ridge)], "grey", "edge", hatch=False)
        for k, (kw, col, lab) in enumerate(((dict(), "#1b7837", "self-weight"), (dict(snow=(L["snow"], 0)), "#2166ac", "snow on south slope only"), (dict(ah=.12), "#c0392b", "0.12 g push to the south"))):
            a = Arch(h, trib, sd, h.p["pier"]["depth"], win=win, **kw); gf, sol = a.gsf()
            sh.ax.plot([x + 8.6, x + 9.2], [22.3 - k * .3] * 2, color=col, lw=2); sh.ptext(x + 9.3, 22.3 - k * .3, lab + ("" if sol is not None else ": no line fits"), .1, va="center")
            if sol is None: continue
            ln = a.line(sol.x); pts = [(p[0], p[1]) for p in reversed(ln["S"])] + [(D - p[0], p[1]) for p in ln["N"]]; v.line(pts, "red", color=col, lw=2.0)
        v.line([(-22, h.lv["rock"]), (D + 28, h.lv["rock"])], "cut", lw=2); v.dim((-t - sd, 0), (0, 0), -6.4, h=.1); v.dim((D / 2, h.rib_intrados(D / 2)), (D / 2, h.z_plank(D / 2)), D / 2 + 4, "y", h=.1)
        v.dim((0, h.lv["rock"] - 1), (D, h.lv["rock"] - 1), h.lv["rock"] - 3.5, h=.1); v.text(D / 2, h.rib_intrados(D / 2) - 2, f"TRIBUTARY {ftin(trib)}", .09, bg=True)
    R = [[d["rib"], d["case"], f"{d['gsf']:.2f}" if d["gsf"] else "no line fits", f"{d['H']:.0f}" if "H" in d else "-", f"{d['Vb']:,.0f}" if "Vb" in d else "-"] for d in res]
    n = len(R) // 2
    sh.table(1.1, 9.3, ["Rib", "Load case", "Safety factor", "Crown thrust kN", "Base load kN"], R[:n], [1.3, 3.4, 1.5, 1.7, 1.5], h=.105, rh=.235); sh.table(11.0, 9.3, ["Rib", "Load case", "Safety factor", "Crown thrust kN", "Base load kN"], R[n:], [1.3, 3.4, 1.5, 1.7, 1.5], h=.105, rh=.235)
    sw = [d["gsf"] for d in res if d["case"] == "Self-weight"]; lo = min(d["gsf"] for d in res if d["gsf"])
    sh.ptext(1.1, 6.6, "\n".join(["1. Method: thrust line (limit analysis) with no tension and no steel. If one line fits inside the stone, the arch stands. The safety factor is how much every section could shrink before no line fits.",
        f"2. Under self-weight the factors are {sw[0]:.2f} (wing) and {sw[1]:.2f} (hall), above the usual target of 2 for permanent arches. The lowest factor among the cases that fit is {lo:.2f}. This is the backup state, not the service state.",
        f"3. Earthquake with no steel: a wing rib standing alone holds up to about {glim:.3f} g and has no thrust line at 0.15 g. Demand is taken as {h.p['climate']['Sa02'] / 1.5:.3f} g. Gables and cross walls add resistance that is not counted. Confirm the site value.",
        f"4. Ribs: two {h.p['rib']['leaf_in']:.0f} in leaves, each a ring of sandstone wedges with joints sawn square to the soffit, on level-bedded springers bonded into wall and pier; no mortar needed for stability. The haunches stand in the attic rooms. Stones on ST-105.",
        f"5. Drawn thrust lines use the frame spacing of the model ({ftin(tw_)} wing, {ftin(th_)} hall). The table is from the calculation report (thrust.run), which still uses 9 ft and 12 ft; the safety factors differ by less than 0.01.",
        "6. Planks settle about 10 mm when load transfers from steel to stone. The granite laps allow this movement, but expect some chipped arrises."]), .125, wrap=215)
    return sh


# ------------------------------------------------------------ schedules, services
def schedules(h, proj):
    sh = Sheet("A-601", "Schedules", proj)
    order = {"basement": 0, "main": 1, "second": 2, "attic": 3}; R = sorted(h.rooms, key=lambda r: (order[r.level], r.id))
    fl = {"Great hall": "Granite flags", "Kitchen": "Granite flags", "Entry": "Granite flags", "Dining": "Oak", "Movie theater": "Carpet", "Ensuite": "Granite tile", "Powder": "Granite tile", "Mudroom": "Granite flags", "Laundry": "Granite tile", "Breakfast / family room": "Oak", "Pantry": "Granite flags", "Attic bath": "Granite tile", "Wine cellar": "Granite flags", "Gym": "Rubber on oak"}
    wl = lambda r: "Sandstone" if r.finish != "finished" else ("Acoustic panel" if "theater" in r.name.lower() else ("Sandstone, exposed" if r.name in ("Great hall", "Entry") else "Drywall"))
    sh.table(.9, 22.9, ["No.", "Room", "Area sf", "Ceiling", "Floor", "Walls"], [[r.id, r.name, f"{r.area:.0f}", ftin(r.ceiling), "Granite flags" if r.finish != "finished" else fl.get(r.name, "Oak"), wl(r)] for r in R], [.7, 2.7, .85, .95, 1.5, 1.6], h=.115, title="ROOMS", rh=.235)
    O = [o for o in h.openings if o.kind in ("window", "bigwindow")]; grp = {}
    for o in O: grp.setdefault((o.w, o.h, o.kind, round(o.z0 - h.lv[o.level], 2)), []).append(o.id)
    y = sh.table(9.6, 22.9, ["Marks", "Size w x h", "Sill above floor", "Type"], [["\n".join([", ".join(v[i:i + 6]) for i in range(0, len(v), 6)]), f"{ftin(k[0])} x {ftin(k[1])}", ftin(k[3]), "Fixed, between stone piers" if k[2] == "bigwindow" else "Fixed + casement"] for k, v in grp.items()], [4.1, 2.2, 1.3, 2.5], h=.12, title="WINDOWS (stone opening sizes, on the kit grid)", rh=.72)
    D = [o for o in h.openings if o.kind in ("door", "xdoor", "arch")]; kd = {"door": "Exterior, insulated duplex", "xdoor": "Solid oak in stone", "arch": "Stone arch, no door"}
    y = sh.table(9.6, y - .5, ["Mark", "Size w x h", "Type", "Note"], [[o.id, f"{ftin(o.w)} x {ftin(o.h)}", kd[o.kind], o.note] for o in D], [.7, 2.1, 3.1, 4.2], h=.115, title="DOORS AND OPENINGS IN STONE", rh=.25)
    rows = [[d.id, LV[d.level], f"{ftin(d.w)} x {ftin(d.h)}"] for d in h.doors]; n = (len(rows) + 1) // 2
    sh.table(20.4, 22.9, ["Mark", "Level", "Size w x h"], rows[:n], [.9, 1.6, 2.0], h=.115, title="INTERIOR DOORS (solid oak)", rh=.25); sh.table(25.4, 22.9, ["Mark", "Level", "Size w x h"], rows[n:], [.9, 1.6, 2.0], h=.115, title=" ", rh=.25)
    G = {}                                                               # stones set by the model, by group: count, cu ft
    grp = {"granite_roof": "Roof granite bars", "granite_eave": "Roof granite bars", "granite_verge": "Roof granite bars", "granite_ridge": "Roof granite bars", "granite_plank": "Granite eave planks",
           "granite_wall": "Wall granite skin bars, heads, sills", "granite_head": "Wall granite skin bars, heads, sills", "granite_sill": "Wall granite skin bars, heads, sills", "granite_baffle": "Granite baffle strips",
           "granite_pier": "Granite pier and plinth blocks", "footing": "Granite footing blocks", "sandstone_wall": "Sandstone walls", "sandstone_rib": "Sandstone ribs", "sandstone_plank": "Sandstone roof planks"}
    for p in KD.model(h).P:
        if p.kind in grp: c_, v_ = G.get(grp[p.kind], (0, 0.0)); G[grp[p.kind]] = (c_ + 1, v_ + p.m.volume())
    yq = 22.9 - .3 - (n + 1) * .25 - .8
    rows = [[k, f"{c:,}", f"{v_ / 27:,.0f}", f"{v_ * (SAND if k.startswith('Sandstone') else GRAN) / 2000:,.0f}"] for k, (c, v_) in G.items()]
    sh.table(20.4, yq, ["Stone", "Stones", "cu yd", "Tons"], rows, [4.2, 1.2, 1.1, 1.4], h=.11, title="STONE QUANTITIES (as set by the model, net)", rh=.26)
    sh.ptext(20.4, yq - .3 - (len(rows) + 1) * .26 - .2, f"Counts and volumes of the stones the model sets ({sum(c for c, _ in G.values()):,} in all); the catalogue is on ST-106.\nAdd spares and paving. Wall finish behind cabinets and in wet rooms: cement board.", .11)
    return sh


def services(h, proj):
    sh = Sheet("M-101", "Services concept", proj); v = plan_view(h, sh, "Main floor services, schematic"); draw_walls(h, v, "main", 4.0); draw_items(h, v, "main"); D = h.D; L = h.L
    plan_dims(h, v, "none"); Y = "#b8860b"
    hd = item(h, "range hood"); hx = (hd.x0 + hd.x1) / 2; hy = (hd.y0 + hd.y1) / 2; pr = next(r for r in h.rooms if r.name == "Pantry").rects[0]; dx = (pr[0] + pr[2]) / 2
    v.line([(hx, hy), (dx, hy), (dx, D + h.tw)], "red", lw=2.2); v.note((dx, 40), (dx - 22, 40), "Range hood duct in ceiling, out through a north recess", .1)
    wd = item(h, "washer dryer"); pw = item(h, "powder vanity")
    for x, y0, lab in (((wd.x0 + wd.x1) / 2, (wd.y0 + wd.y1) / 2, "Dryer exhaust"), ((pw.x0 + pw.x1) / 2 + 1.5, (pw.y0 + pw.y1) / 2, None), (22.5, 40, None), (89.5, 40, None)):
        v.line([(x, y0), (x, D + h.tw)], "red", lw=1.4)
    v.note((22.5, 44), (28, D - 3.5), "Exhaust from ensuites above, north recess", .09)
    sm, si = item(h, "integral granite sink (main)"), item(h, "integral granite sink (island)")
    mech = next(r for r in h.rooms if r.level == "basement" and r.name.startswith("Mechanical")).rects[0]; mx, my = (mech[0] + mech[2]) / 2 + 4, D * .7
    v.poly(sg.box(*mech), "none", "hidden"); v.text(mx, my + 1.2, "MECHANICAL ROOM BELOW", .1, bg=True)
    for p in ([((sm.x0 + sm.x1) / 2, (sm.y0 + sm.y1) / 2), ((sm.x0 + sm.x1) / 2, 4), (mx - 6, 4), (mx - 6, my)], [((si.x0 + si.x1) / 2, (si.y0 + si.y1) / 2), (mx - 6, (si.y0 + si.y1) / 2)],
              [((wd.x0 + wd.x1) / 2, 44), (14, 27.2), (mx - 6, 27.2)], [((pw.x0 + pw.x1) / 2, 32), (16, 27.2)]):
        v.line(p, "water", lw=1.5)
    v.text(56, 26.4, "DRAINS IN BASEMENT CEILING TO MECHANICAL ROOM", .085, color="#1668c7", bg=True)
    rg = item(h, "double-wide gas range"); v.line([(mx + 6, D + h.tw), (mx + 6, my - 3), ((rg.x0 + rg.x1) / 2, my - 3), ((rg.x0 + rg.x1) / 2, (rg.y0 + rg.y1) / 2)], "center", color=Y, lw=1.8)
    v.note((mx + 6, D - 4), (mx - 24, D + 9.2), "Propane enters below grade, sleeved, up to the range", .1)
    v.rect(mx - 1.5, my - 1.0, mx + 1.5, my, "none", "cut"); v.text(mx, my - 1.8, "PANEL (BELOW)", .08)
    sh.side_notes(["1. Schematic only. Mechanical, plumbing, gas and electrical design by licensed trades and engineers.", "2. Red: exhaust. Blue: water and drains. Dashed gold: gas.", "3. All routes stay inside the framing zone, so no pipe or wire is ever cast or cut into stone. They can be replaced.",
        "4. Every wall penetration is in a north recess, at least 5 ft below the soffit, sleeved in duplex steel with an outward fall.", "5. Plumbing vents use a north recess outlet. This needs approval as an alternative solution, because codes normally expect vents above the roof.",
        "6. The mechanical room is the unfinished east half of the basement, reached by the service stair. Combustion appliances: sealed, direct-vent only.", "7. Suggested heat source: ground-source heat pump. High thermal mass suits slow, steady heating.",
        "8. Heat recovery ventilator with humidity control. Keep winter indoor humidity below 35% to protect the cold stone from condensation.", "9. Lightning protection: duplex down conductors at each gable. Stone roofs do get struck."], legend=None); return sh


def all_details(h, proj):
    return {"kitchen": kitchen(h, proj), "stair": stairs_sheet(h, proj), "windows": windows(h, proj), 
            "steel": steel(h, proj), "ribs": ribs(h, proj), "schedules": schedules(h, proj), "services": services(h, proj), "criteria": criteria(h, proj), "framing": framing(h, proj)}
