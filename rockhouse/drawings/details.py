"""Cover, details, stone shop drawings, structure, schedules, services. Every size comes from the model."""
from rockhouse.stonedata import PCF
import math
import numpy as np
import shapely.geometry as sg
from shapely.ops import unary_union
from matplotlib.patches import Polygon as MPoly
from .engine import Sheet, View, ftin, inch, LAYERS
from .arch import (spirals, open_to_below, stone_polys, grid_lines, draw_walls, draw_items, draw_openings, draw_doors, draw_stairs, draw_guards, guard_edges, plan_view, plan_dims,
                   stair_treads, zones, gallery, frame_posts, isec, pier_poly, elev_long, room_tags, area, beam_cut, steel_d,
                   S18, S316, S14, S38, S12, NORTH, LV, legend, roof_outline)
from . import kitdraw as KD
from ..calcs import checks
from .. import stone as ST
from ..model import ROOT

GRAN, SAND = 168.7, PCF          # lb / cu ft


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
        "3. A duplex stainless frame carries the roof in service. Nobody has evidence of stainless performance beyond about a century, so the stone roof and walls are shaped to stand alone if it is lost. The floors are galvanized steel, a replaceable part like the glass; they would not survive losing it.",
        "4. The granite uses no sealant. It keeps water out by lapped joints, upstands and drained gutters. This is verified by geometry and calculation only. Build a full-size wall and roof panel and test it for wind-driven rain before ordering stone.",
        f"5. The stone is a kit of sawn bars: {h.p['stone_unit']['wall']['width']:.0f} and {h.p['stone_unit']['wall']['width'] / 2:.0f} in granite skin bars on a {h.course * 12:.0f} in course, {round(14 / h.course)} courses to a storey, every floor on a joint, every pier and opening on the 18 in lattice. {sum(p.kind != "steel" for p in KD.model(h).P):,} stones of {len({p.code for p in KD.model(h).P if p.kind != "steel"}):,} types; see ST-101 to ST-106.",
        "6. Snow, wind and earthquake values are conservative placeholders. Replace them with the OBC SB-1 values for the actual municipality. Sandstone properties are assumed; quarry testing is required."]), .135, wrap=170)
    return sh


def criteria(h, proj):
    sh = Sheet("G-002", "Design criteria and site", proj); p = h.p; c = p["climate"]; L = checks.loads(h); m = p["materials"]; w = p["weathering"]; from ..calcs.envelope import envelope; EV = envelope(h)
    y = sh.table(1.1, 22.8, ["Item", "Value", "Status / source"], [
        ["Ground snow Ss / Sr", f"{c['Ss']} / {c['Sr']} kPa", "PROVISIONAL, confirm in OBC SB-1"], ["Roof snow, no slope reduction", f"{L['snow']:.1f} kPa", "0.8 Ss + Sr"], ["Wind q 1/50", f"{c['q50']} kPa", "PROVISIONAL, confirm in OBC SB-1"],
        ["Seismic Sa(0.2)", f"{c['Sa02']} g", "NBC hazard tool, Muskoka, hard rock XA; confirm at the lot"], ["Roof dead load, on plan", f"{L['roof_dead']:.1f} kPa", f"Granite {L['granite'] - L['glass']:.1f} + glass {L['glass']:.2f} + sandstone {L['plank']:.1f}"], ["Roof factored load", f"{L['roof_factored']:.1f} kPa", "1.25 D + 1.5 S"],
        ["Floor live load", f"{p['live']['floor']} kPa living, {p['live']['bedroom']} bedrooms, {p['live']['attic']} attic", "At or above OBC residential"], ["Rock bearing", f"{p['rock_bearing_kpa']} kPa", "ASSUMED, geotechnical report required"],
        ["Erosion, design", f"{w['design']} mm per 1,000 years", "Igneous outcrop mean, Portenga & Bierman 2011"], ["Erosion, upper check", f"{w['upper']} mm per 1,000 years", "Temperate outcrop mean, all rocks, same source"]],
        [3.6, 3.9, 4.9], h=.125, title="DESIGN LOADS AND CRITERIA")
    y2 = sh.table(1.1, y - .6, ["Material", "Unit weight", "Strength used", "Basis"], [["Granite", f"{m['granite']['gamma']} kN/m3", f"f'c {m['granite']['fc']} MPa, MOR {m['granite']['mor']} MPa", "ASTM C615 minimum"], ["Sandstone", f"{m['sandstone']['gamma']} kN/m3", f"f'c {m['sandstone']['fc']} MPa, MOR {m['sandstone']['mor']} MPa", "ASSUMED, test quarry stone"], ["Duplex 2205", f"{m['steel']['gamma']:.0f} kN/m3", f"Fy {m['steel']['Fy']} MPa, Fu {m['steel']['Fu']} MPa", "Plate minimums"], ["Stone tension limit", "", f"{m['long_term_stress_ratio'] * 100:.0f}% of MOR", "Long-term crack growth"], ["Cellular glass", "", f"k {h.p['thermal']['cg']['k']} W/mK; carries no load", "ACCEPTED RISK, A-502 note 1"]], [2.4, 2.4, 4.4, 3.2], h=.125, title="MATERIALS")
    s = 1 / 16; T = h.tw; hd, dp = p["pier"]["hall_depth"], p["pier"]["depth"]; L_, D = h.L, h.D
    v = View(sh, "Site concept (no survey available)", (15.6, 8.6), (15.8, 13.6), (-70, -110), s, '1/16" = 1\'-0"')
    v.poly(sg.box(-50, -95, L_ + 50, D + 55), "none", "hidden"); v.poly(sg.box(-T, -T - hd, L_ + T, D + T + dp).buffer(9), "gravel", "light"); v.poly(roof_outline(h), "roof", "cut"); v.line([(-5, D / 2), (L_ + 5, D / 2)], "edge")
    x0, y0, x1, y1 = -T - 12, -T - hd - 5, L_ + T + 12, D + T + dp + 5
    v.line([(x0, y1), (x1, y1), (x1, y0), (x0, y0), (x0, y1)], "water", ls="--"); v.line([(x1, y0), (x1 + 36, y0 - 34)], "water"); v.line([(x0, y0), (x0 - 36, y0 - 34)], "water")
    v.note((x1 + 18, y0 - 17), (L_ / 2 + 20, -80), f"Two gravity drains, each for the whole flow: {p['drain']['size_in']:g} x {p['drain']['size_in']:g} in granite channels with\ncover slabs in stone-filled rock-cut trenches, 1% minimum.\nOutlets apart, below the basement drain, rock-armoured", .11)
    v.note((L_ / 2 - 20, y1 - 2), (L_ / 2 - 70, D + 40), "Granite splash apron over drain, falls 5% away", .11)
    for xx in (L_ / 2 - 6, L_ / 2 + 6): v.line([(xx, D + 55), (xx, y1 + 4)], "light")
    v.text(L_ / 2, D + 40, "DRIVE / WALK", .09, rot=90, bg=True); v.text(L_ / 2, D / 2 - 12, "HOUSE", .16, bold=True, bg=True); v.text(L_ / 2, y0 - 3.5, "PERIMETER DRAIN AT FOOTING", .09, color="#1668c7", bg=True)
    from .arch import north; north(sh, 30.6, 20.8)
    sh.ptext(1.1, y2 - .5, "SITE ASSUMPTIONS", .16, bold=True)
    sh.ptext(1.1, y2 - .85, "\n".join(["1. Flat lot on sound, massive granite or gneiss within 2 ft of grade. Geotechnical engineer to map joints, shear zones and groundwater.",
        f"2. The lot must include a point lower than the basement drain (about {ftin(h.lv['basement'] - p['footing']['thickness'])}), reached by gravity. A flat lot may not have one. This is the largest open question on the site.", "3. Big window faces south, away from the open north-west. The front door is on the north side, between the twin stairs. Adjust for the real exposure.",
        "4. Blast only by controlled perimeter methods. Loose or cracked rock under piers must be removed to sound rock.", "5. Keep trees at least 60 ft away. Over centuries, roots and fallen trunks are a bigger threat to the joints than rain. Keep that strip bare rock or coarse stone, over the drains too: it is also the fire break.",
        "6. Map every joint in the rock ledge between the pier footings (-3'-6\") and the basement cut. Where one dips toward the cut, take those piers down to basement level.",
        "7. The site's official earthquake hazard curve is needed out to 1 in 10,000 years. The stone alone is not yet shown to hold the usual design level (README, calculation review).",
        "8. Designed for Muskoka only. Any other site needs its own loads and a full recheck; in strong earthquake regions (California, Japan, central Italy) the stone is not expected to stand without steel (README, Where this design applies)."]), .13, wrap=100)
    fp = (L_ + 2 * T) * (D + 2 * T)
    sh.ptext(15.6, 7.2, "CODE ITEMS TO RESOLVE", .16, bold=True)
    sh.ptext(15.6, 6.85, "\n".join(["1. Structure is outside Part 9 prescriptive limits, so Part 4 design by a P.Eng. applies.", f"2. Confirm building area and classification with the municipality. Ring-wall footprint is {fp:,.0f} sf ({fp * .0929:,.0f} m2); roof projection is much larger. Four storeys including the finished attic.", "3. Height and zoning variance. Septic, well, gas (propane) and fire access approvals.",
        f"4. Energy compliance (SB-12). Walls U {EV['wall']['U']:.3f} W/m2K meet the prescriptive 0.325 and the roof's {EV['roof']['U']:.3f} the 0.20; the basement floor and walls are insulated, the footings stone on rock. Design-stage trade-off (A-502, calc report 8): {EV['tradeoff']['UA_prop']:.0f} W/K against a reference {EV['tradeoff']['UA_ref']:.0f} W/K, bridges counted; design heat load about {EV['tradeoff']['load']['total'] / 1000:.0f} kW at {EV['tradeoff']['load']['t_heat']} C. Not a certified model: an energy advisor's SB-12 model is needed.", "5. Bedroom egress windows, smoke and CO alarms, radon membrane and fan (A-101 note 7). Exits from the basement theater and from the finished attic.", "6. CSA S16 does not cover stainless design directly. Engineer to select the governing standard, for example AISC 370."]), .13, wrap=100)
    return sh


# ------------------------------------------------------------ kitchen
def kitchen(h, proj):
    sh = Sheet("A-401", "Kitchen and pantry", proj); s = S38; W, a, b, b2 = zones(h); e = h.L - h.fin; wf, wc = h.pantry["walkins"]["walk-in freezer"], h.pantry["walkins"]["walk-in cooler"]
    v = View(sh, "Kitchen, dining and pantry plan", (.9, 9.2), (42 * s, 34.5 * s), (b2 - 1.5, -4.5), s, '3/8" = 1\'-0"')
    draw_walls(h, v, "main", 4.0); draw_items(h, v, "main"); draw_openings(h, v, 4.0); draw_doors(h, v, "main"); draw_stairs(h, v, "main")
    isl, rng, fr, c1, c2 = item(h, "island granite top"), item(h, "double-wide gas range"), item(h, "refrigerator"), item(h, "granite counter E1"), item(h, "granite counter E2")
    v.dim((isl.x0, isl.y0), (isl.x1, isl.y0), isl.y0 - 1.6, h=.1); v.dim((isl.x1, isl.y0 + 2), (c1.x0, isl.y0 + 2), isl.y0 + .8, h=.1); v.dim((isl.x0, isl.y0), (isl.x0, isl.y1), isl.x0 - 2.4, "y", h=.1)
    v.chain([c1.y0, c1.y1, rng.y1, c2.y1, fr.y1], e + 1.0, e, "y", h=.085, metric=False)
    v.text((isl.x0 + isl.x1) / 2, isl.y1 + 1.4, f"ISLAND\n{ftin(isl.x1 - isl.x0)} x {ftin(isl.y1 - isl.y0)}", .11, bold=True, bg=True)
    v.text(84, 22, "DINING", .13, bold=True, bg=True); v.text(90, 27.6, "BREAKFAST / FAMILY", .12, bold=True, bg=True); v.text(102.85, 28.0, "PANTRY (VIEW 4)", .1, bold=True, bg=True)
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
        "3. Range: about 130,000 BTU/h on propane. Gas fitter to design.", f"4. Hood {ftin(hd.y1 - hd.y0)} wide, as deep as the range, on a 12 in duct in its own chimney cover straight out through the sleeve in the east gable. One granite slab covers the wall from the range to the hood. About 1,300 cfm at full speed: the fresh-air unit can replace about 740, so the hood needs its own interlocked, tempered make-up intake (mechanical engineer to design).",
        f"5. Aisle: {ftin(aisle)} from the island to the east counters, {ftin(rng.x0 - isl.x1)} to the range. A dishwasher beside each sink; waste, recycling and compost in a pull-out beside the island sink. Cabinets in light oak. Upper cabinets run to the ceiling: closed doors below, lit glass doors above, with a ladder on a rail and LED strips over the counters.", f"6. Pantry (owner, 2026-12-20): open walk-in pantry off the kitchen through a {ftin(next(d for d in h.doors if d.id == '1-pan').w)} cased opening, with the walk-in cooler and freezer, open shelving, and a granite work counter under W31 whose top stays below the sill: nothing stands in front of the window (views 4 and 5).",
        f"7. Floor beam B2 under the island at grid {gi}. Counter and cabinet load is within the {h.p['dead']['main_floor']} kPa main floor dead load." if gi else "7. Counter and cabinet load is within the main floor dead load.",
        f"8. Walk-ins: factory panels, 5 in foamed polyurethane, brushed stainless outside, white-coated steel inside, insulated floor panels recessed into the slab (freezer: heated sub-floor). Freezer {wf['temp']:g} C, cooler {wc['temp']:g} C. Water-cooled condensing units in the plant room under them reject to the ground loop (M-101); line sets and drains run in the east gable's service layer; circuits on panel EP (E-101).",
        f"9. Walk-in doors: sliding, on a top track along the box face so an open door never narrows the aisle; heated-frame freezer door with a strip curtain and an inside release; alarms on temperature and door-ajar to the house system."]), .125, wrap=68)
    # pantry plan and north wall (owner, 2026-12-20)
    P = h.pantry; s3 = .1875; pr = room(h, "Pantry").rects; yN = h.D - h.fin
    pv = View(sh, "Pantry and walk-ins plan", (1.2, 2.7), (18.5 * s3, 30.5 * s3), (97.5, 24.0), s3, '3/16" = 1\'-0"')
    draw_walls(h, pv, "main", 4.0); draw_items(h, pv, "main"); draw_openings(h, pv, 4.0, tags=True); draw_doors(h, pv, "main")
    cx0, cy0, cx1, cy1 = P["clear"]; pv.rect(cx0, cy0, cx1, cy1, "none", "hidden"); pv.text((cx0 + cx1) / 2, cy0 + 1.0, "KEEP CLEAR TO THE\nWINDOW HEAD", .065, bg=True, color="#1f4e79")
    for n_, q in P["walkins"].items():
        b = q["box"]; y_, w_ = q["door"]; pv.rect(b[0] + .42, b[1] + .42, b[2] - .42, b[3] - .42, "none", "light")
        sg_ = 1 if (b[3] - .42 - (y_ + w_ / 2)) >= w_ else -1; t0, t1 = sorted((y_ - sg_ * w_ / 2, y_ + sg_ * 1.5 * w_))   # sliding leaf on the face, its track to the open side
        pv.line([(b[0] - .2, max(t0, b[1])), (b[0] - .2, min(t1, b[3]))], "light"); pv.rect(b[0] - .3, y_ - w_ / 2 - .04, b[0] - .1, y_ + w_ / 2 + .04, "white", "edge")
        pv.text((b[0] + b[2]) / 2 + .2, (b[1] + b[3]) / 2, f"{q['name'].upper()}\n{ftin(b[2] - b[0])} x {ftin(b[3] - b[1])}\n{q['area']:.0f} SF INSIDE, {q['temp']:g} C", .06, bold=True, bg=True)
    a_ = P["aisles"]["aisle"]; pv.dim((a_[0], 33.0), (a_[2], 33.0), 33.0, h=.06, text=ftin(a_[2] - a_[0])); w_ = P["aisles"]["work aisle"]; pv.dim((107.6, w_[1]), (107.6, w_[3]), 107.6, "y", h=.06, text=ftin(w_[3] - w_[1]))
    from .. import services as SV
    cp = SV.CHASES["CP"]["box"]; pv.rect(*cp, "white", "edge"); pv.text((cp[0] + cp[2]) / 2, (cp[1] + cp[3]) / 2, "CP", .06, bold=True)
    pv.text(100.1, 35.3, "SHELVING", .055, rot=90); pv.text(101.5, 47.8, "NOOK", .06); pv.text(107.4, 48.5, "COUNTER", .06, bg=True)
    pv.text(102.85, 26.5, "FROM KITCHEN", .055, bg=True)
    s5 = .25; ev = View(sh, "Pantry north wall, looking north", (5.6, 2.7), (14.0 * s5, 13.2 * s5), (98.5, -.8), s5, '1/4" = 1\'-0"')
    w31 = next(o for o in h.openings if o.id == P["window"]); ce = room(h, "Pantry").ceiling
    ev.rect(103.0, 0, h.L - h.fin, ce, "grey", "edge"); ev.rect(w31.c - w31.w / 2, w31.z0, w31.c + w31.w / 2, w31.z1, "glass", "glass")
    ev.rect(102.5, 0, 103.0, ce, "wood", "cut"); ev.rect(98.5, -.17, h.L + .2, 0, "granite", "cut"); ev.rect(h.L - h.fin, -.8, h.L + .2, ce + .3, "sandstone", "cut")
    c_ = P["counter"]; ev.rect(c_[0], 0, c_[2], 2.83, "wood", "edge"); ev.rect(c_[0], 2.83, c_[2], 3.0, "counter", "edge")
    for k in range(1, 4): xx = c_[0] + k * (c_[2] - c_[0]) / 4; ev.line([(xx, .33), (xx, 2.83)], "light")
    sn = P["shelving"]["pantry shelving NE"]; ev.rect(sn[0], 0, sn[2], 8.0, "none", "hidden")
    ev.dim((w31.c - w31.w / 2, w31.z1 + .4), (w31.c + w31.w / 2, w31.z1 + .4), w31.z1 + .6, h=.07); ev.dim((c_[0] + .4, 3.0), (c_[0] + .4, w31.z0), c_[0] + .2, "y", h=.06, metric=False)
    ev.dim((h.L - h.fin - .5, 0), (h.L - h.fin - .5, w31.z0), h.L - h.fin - .9, "y", h=.06); ev.text(w31.c, (w31.z0 + w31.z1) / 2, f"{w31.id}\nNOTHING IN FRONT\nABOVE THE SILL", .065, bold=True, bg=True)
    ev.text((c_[0] + c_[2]) / 2 - 2.0, 1.5, "BASE CABINETS,\nGRANITE TOP", .06, bg=True)
    return sh


# ------------------------------------------------------------ the basement lounge, bar and wine walls (owner 2026-12-20; H walkway, 2026-12-20)
def bottles(h):
    """Bottles the wine vaults hold: bays between 0.8 ft piers about 4.2 ft apart, a bottle every 0.29 ft along a rail, rails every 0.3 ft up, less the
    eye-level display shelf (as blender/build_scene.py vault draws them)."""
    n = 0
    for v in [i for i in h.items if i.name.startswith("wine vault")]:
        L_ = max(v.x1 - v.x0, v.y1 - v.y0); nb = max(1, round((L_ - .8) / 4.2)); bw = (L_ - (nb + 1) * .8) / nb
        rows = sum(1 for z in np.arange(.77, v.z1 - v.z0 - 1.2, .3) if not 4.1 < z < 5.75); n += nb * int((bw - .2) / .29) * rows
    return n


def bar_wine(h, proj):
    """A-403: the basement's lounge where the spirals land in its north corners: the bar on the east cross wall, the glass wine walls on the north and
    west walls, the seating group between the stairs, the theater lobby's arcade."""
    from .. import services as SV
    sh = Sheet("A-403", "Basement lounge, bar and wine walls", proj); B = h.lv["basement"]; D = h.D; f = h.fin; S1 = 1.0
    R = {r.name: r for r in h.rooms if r.level == "basement"}; I = {i.name: i for i in h.items if i.level == "basement"}; sp = spirals(h, "basement")
    v = View(sh, "Basement lounge, bar, wine walls and lobby, plan", (.9, 1.3), (40 * S14, 52.5 * S14), (36.5, -1.5), S14, '1/4" = 1\'-0"')
    draw_walls(h, v, "basement", -10.0); draw_items(h, v, "basement"); draw_openings(h, v, -10.0); draw_doors(h, v, "basement"); draw_stairs(h, v, "basement"); room_tags(h, v, "basement")
    from ..audit import LANDING
    from .. import heater as HT_
    v.poly(HT_.ring_plan(B + 4.0), "sandstone", "cut"); v.rect(*HT_.HEARTH_PIER, "sandstone", "cut")      # the heater's round wall and hearth pier, on the rock (A-503)
    v.circle(HT_.C, HT_.BASIN["ring"][1] if "ring" in HT_.BASIN else 9.1, "hidden"); v.text(HT_.C[0], HT_.C[1] + 9.6, "RING BEAM OVER", .07, bg=True)
    for st in sp:                                                                # the bottom landing kept clear (audit f)
        c, a = st["c"], math.radians(st["exits"]["basement"]); u, w_ = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)); m = (c[0] + (st["glass_r"] + LANDING / 2) * u[0], c[1] + (st["glass_r"] + LANDING / 2) * u[1])
        v.poly(sg.Polygon([(m[0] + i * LANDING / 2 * u[0] + j * LANDING / 2 * w_[0], m[1] + i * LANDING / 2 * u[1] + j * LANDING / 2 * w_[1]) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), "none", "hidden")
        v.text(m[0] + 2.6 * u[0], m[1] + 2.6 * u[1], "LANDING\nCLEAR", .07, bg=True)
    b = h.hall_x[1] - h.fin_x; d14 = next(o for o in h.openings if o.id == "D14")                 # the 3 ft clear path from the seating to the plant room (test_lounge_paths_3ft)
    v.line([(61.6, 41.0), (62.9, 31.6), (66.6, 27.9), (b, d14.c)], "hidden"); v.text(64.2, 29.0, "3'-0\" CLEAR\nTO D14", .075, bg=True)
    bc, bb, ct = I["bar counter"], I["back bar"], I["soapstone coffee table"]
    v.dim((bc.x0, bc.y0), (bc.x0, bc.y1), bc.x0 - 2.4, "y", h=.08); v.dim((bc.x1, bc.y0), (bb.x0, bc.y0), bc.y0 - 1.2, h=.08); v.dim((bb.x0, bb.y0), (bb.x0, bb.y1), h.hall_x[1] + 1.6, "y", h=.08)
    v.text((bc.x0 + bc.x1) / 2, (bc.y0 + bc.y1) / 2, "BAR", .1, bold=True, rot=90, bg=True)
    v.note(((bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2), (64.0, 46.6), "Back bar on the east wall: onyx,\nfluted soapstone, black granite", .085)
    v.note(((ct.x0 + ct.x1) / 2, (ct.y0 + ct.y1) / 2), (49.2, 33.4), "Seating group: leather sofa,\nclub chairs, soapstone table", .085)
    for k in ("wine vault N", "wine vault W", "wine vault SW"): i = I[k]; v.text((i.x0 + i.x1) / 2, (i.y0 + i.y1) / 2, "VAULT", .075, bold=True, rot=0 if i.x1 - i.x0 > i.y1 - i.y0 else 90, bg=True)
    v.note((47.0, 1.6), (44.0, 6.2), "Four arcade cabinets", .085); pm = I["popcorn machine"]; v.note(((pm.x0 + pm.x1) / 2, (pm.y0 + pm.y1) / 2), (41.6, 9.2), "Popcorn cart", .085)
    for k, u in SV.CELLAR["units"].items():
        q = u["box"]
        if q[0] > 36.5: v.rect(q[0], q[1], q[3], q[4], "none", "hidden"); v.text((q[0] + q[3]) / 2, q[1] - .6, f"{k} over", .07, bg=True)
    # back bar elevation, looking east (horizontal: y, south to north)
    e0 = bb.y0 - 6.0; e = View(sh, "Back bar and bar counter, elevation looking east", (12.0, 16.6), (22 * S38, 13.6 * S38), (e0, -14.8), S38, '3/8" = 1\'-0"')
    e.line([(e0, B), (e0 + 22.0, B)], "cut"); e.line([(e0, B + 12), (e0 + 22.0, B + 12)], "cut"); e.rect(24.75, B, 25.25, B + 12, "sandstone", "cut")
    x0, x1, z, top = bb.y0, bb.y1, B, bb.z1 - B; xm = (x0 + x1) / 2; hd = top - 1.0
    e.rect(x0, z, x1, z + 2.85, "wood", "edge"); e.rect(x0, z + 2.85, x1, z + 3.0, "void", "edge"); e.rect(x0, z + 3.0, x1, z + 3.6, "void", "light")
    for i in [I[k] for k in I if k.startswith(("under-counter", "ice maker"))]: e.rect(i.y0, z, i.y1, z + 2.83, "white", "edge"); e.text((i.y0 + i.y1) / 2, z + 1.4, "ICE" if "ice" in i.name else "FRIDGE", .065, bg=True)
    sk = I["bar sink, integral soapstone"]; e.rect(sk.y0, sk.z0, sk.y1, z + 3.0, "soapstone", "hidden")
    pil = [(x0, x0 + .85), (xm - .42, xm + .42), (x1 - .85, x1)]
    for a, c_ in pil:
        e.rect(a, z + 3.0, c_, z + hd, "soapstone", "edge")
        for xx in np.arange(a + .1, c_, .2): e.line([(xx, z + 3.0), (xx, z + hd)], "light")
    for a, c_ in zip([q[1] for q in pil[:-1]], [q[0] for q in pil[1:]]):
        e.rect(a, z + 3.6, c_, z + hd, "recess", "light")
        for zz in (4.7, 6.0, 7.3, 8.6, 9.85): e.rect(a, z + zz - .15, c_, z + zz, "void", "edge")
        e.text((a + c_) / 2, z + 3.95, "BACKLIT ONYX", .065, bg=True)
    e.rect(x0 - .1, z + hd, x1 + .1, z + top, "soapstone", "edge")
    e.rect(bc.y0, z, bc.y1, z + 3.5, "none", "hidden"); e.text((bc.y0 + bc.y1) / 2, z + 3.75, "BAR COUNTER IN FRONT (DASHED), SEE 4", .06, bg=True)
    e.dim((bc.y0, z), (bc.y0, z + 3.5), bc.y0 - 1.0, "y", h=.075, metric=False); e.dim((x1, z), (x1, z + top), x1 + 1.0, "y", h=.075, metric=False)
    e.text(e0 + .4, z + 1.7, "Bar: fluted oiled soapstone,\nhoned black granite top\nand waterfall ends", .07, ha="left", bg=True)
    # lounge north wall elevation: the wine wall between the stairs
    vn = I["wine vault N"]; n0 = vn.x0 - 2.75; ew = View(sh, "Lounge, north wine wall elevation", (21.0, 16.6), (15.5 * S38, 13.6 * S38), (n0, -14.8), S38, '3/8" = 1\'-0"')
    ew.line([(n0, B), (n0 + 15.5, B)], "cut"); ew.line([(n0, B + 12), (n0 + 15.5, B + 12)], "cut")
    h_ = vn.x1 - vn.x0; nb = max(1, round((h_ - .8) / 4.2)); bw = (h_ - (nb + 1) * .8) / nb; ze = vn.z1
    ew.rect(vn.x0, B, vn.x1, B + .55, "sandstone", "edge"); ew.rect(vn.x0, ze - 1.0, vn.x1, ze, "sandstone", "edge")
    for k in range(nb + 1): xx = vn.x0 + k * (.8 + bw); ew.rect(xx, B + .55, xx + .8, ze - 1.0, "sandstone", "edge")
    for k in range(nb):
        xx = vn.x0 + .8 + k * (.8 + bw); ew.rect(xx, B + .55, xx + bw, ze - 1.0, "glass", "glass"); ew.line([(xx + bw / 2, B + .55), (xx + bw / 2, ze - 1.0)], "steel")
        for zz in np.arange(B + .8, ze - 1.2, .3): ew.line([(xx + .1, zz), (xx + bw - .1, zz)], "light")
        ew.rect(xx, B + 4.35, xx + bw, B + 4.5, "void", "edge")
    ew.dim((vn.x0, B), (vn.x0, ze), vn.x0 - .6, "y", h=.075, metric=False); ew.text((vn.x0 + vn.x1) / 2, B + 2.4, "WINE VAULT: 13 C, 60-70% RH", .075, bold=True, bg=True)
    # bar counter section
    y0, y1 = bc.x0, bc.x1; t = .17; fy = y0 + .8; s0 = y0 - .9                                  # across the counter, west (front) to east
    sx = View(sh, "Bar counter, section looking north", (12.0, 9.4), (6.5, 5.0), (s0, -14.6), S1 * .9, '7/8" = 1\'-0"')
    sx.line([(s0, B), (s0 + 6.9, B)], "cut"); sx.rect(y0, B + 3.33, y1, B + 3.5, "granite", "cut"); sx.rect(fy, B + .4, y1 - .06, B + 3.33, "soapstone", "cut"); sx.rect(fy + .3, B, y1 - .3, B + .4, "void", "edge")
    sx.circle((y0 + .42, B + .62), .06, "steel"); sx.line([(y0 + .42, B + .62), (fy - .1, B + .62)], "steel"); sx.rect(fy - .16, B + 3.27, fy - .1, B + 3.33, "white", "edge")
    sx.dim((y0, B + 3.5), (fy, B + 3.5), B + 4.1, h=.075, metric=False); sx.dim((y0, B + 3.5), (y1, B + 3.5), B + 4.5, h=.075); sx.dim((y1 + .3, B), (y1 + .3, B + 3.5), y1 + .6, "y", h=.075, metric=False)
    sx.note((y0 + .1, B + 3.42), (s0 + .4, B + 4.3), "2 in honed black granite,\nwaterfall ends", .075); sx.note((fy + .05, B + 2.0), (s0 + .4, B + 2.6), "Fluted soapstone, oiled", .075)
    sx.note((fy - .13, B + 3.29), (s0 + 4.8, B + 4.7), "LED line", .07); sx.note((y0 + .42, B + .62), (s0 + .6, B + .2), "Brushed stainless foot rail", .07)
    # vault section
    vs = View(sh, "Wine vault, section", (19.4, 9.0), (4.6, 6.6), (46.7, -14.6), S12, '1/2" = 1\'-0"')
    y0 = vn.y0; yb = D - f; vs.line([(46.7, B), (52.5, B)], "cut"); vs.rect(yb, B - .5, D, B + 12.5, "sandstone", "cut"); vs.line([(46.7, B + 12), (yb, B + 12)], "cut")
    vs.rect(y0, B, yb, B + .55, "sandstone", "edge"); vs.rect(y0, ze - 1.0, yb, ze, "sandstone", "edge"); vs.rect(y0 + .03, B + .55, y0 + .07, ze - 1.0, "glass", "glass")
    for zz in np.arange(B + .8, ze - 1.2, .3): vs.line([(y0 + .3, zz), (yb - .1, zz)], "light")
    q = SV.CELLAR["units"]["WC-1"]["box"]; vs.rect(q[1], q[2], q[4], q[5], "none", "hidden"); vs.text((q[1] + q[4]) / 2 - 1.6, (q[2] + q[5]) / 2, "WC-1", .07, bold=True, bg=True)
    vs.line([(48.8, q[2]), (48.8, ze - .5)], "water"); vs.text(y0 - .5, B + 6.0, "Insulated low-iron\nglass doors", .07, ha="right", bg=True)
    vs.text((y0 + yb) / 2, B + 9.0, "13 C\n60-70% RH", .075, bold=True, bg=True)
    n = h.p["mep"]; cu = next(p_ for p_ in SV.PLANT if p_["id"] == "CU-W")
    rows = [["Bar top, waterfall ends", "Honed black granite, 2 in (50 mm), eased edges"], ["Bar body", "Oiled soapstone, vertical flutes 3 in centres, as the heater's column"],
            ["Back bar", "Backlit onyx between fluted soapstone pilasters, black granite shelves, soapstone cornice"], ["Bar sink", "Integral soapstone, milled from one block, drain pump to the building drain"],
            ["Bar equipment", "Two glass-door under-counter refrigerators, ice maker, stainless foot rail"], ["Wine vaults", "Dressed sandstone frame, stainless rails, insulated low-iron glass doors, LED"],
            ["Wine capacity", f"about {round(bottles(h) / 100) * 100:,} bottles in the vaults, the reserve cellar beyond"],
            ["Seating group", "Leather sofa, two club chairs, fluted soapstone table, on a rug between the stairs"],
            ["Lobby", "Popcorn cart by the theater door, four upright arcade cabinets"], ["Cooling", f"{cu['id']} in the plant room; cellar units WC-1 (north wine wall), WC-3 (west), WC-2 (reserve cellar)"]]
    yt = sh.table(24.6, 15.4, ["Element", "Material / equipment"], rows, [1.6, 5.4], h=.085, title="FINISHES AND EQUIPMENT")
    sh.side_notes(["1. Owner, 2026-12-20 (H walkway): the basement's north half is one lounge, open to the theater lobby. The spirals land in its north corners; the bar stands on the east cross wall, the glass wine walls on the north and west walls.",
                   "2. The room stays at the house's 22-24 C. The wine is kept in the vaults, each one insulated enclosure behind sealed glass doors at 13 C and 60-70% RH.",
                   "3. Ducted cellar units in the floor zone over the north wine wall (WC-1), the west one (WC-3) and the reserve cellar (WC-2) blow into the vault head and draw back from it; humidifier on the cold water; condensate to the drain. CU-W rejects the heat in the plant room.",
                   "4. An 860 mm square at the foot of each spiral stays clear (audit f). Furniture stands clear of doors, the stairs, the heater's round wall and its arches, and the services.",
                   "5. 3 ft clear paths join the seating, the plant room door D14 (past the bar's south end) and the round room's two arches.",
                   "6. Stone: soapstone, black granite and sandstone fit-out pieces are cut from the heater's and the shell's blocks where they can be; quantities in the bill."])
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
    from ..model import spiral_fins
    from .arch import spirals, rod_angles, spiral_elev, sector
    sh = Sheet("A-402", "Stairs, guards and areaway", proj); W, a, b, b2 = zones(h); D = h.D; st = spirals(h)[0]; c = st["c"]; F = spiral_fins(st)
    t = 1 if st["turn"] == "ccw" else -1; th = 360 / st["per_turn"]; mm = lambda ft: ft * 304.8; MM = 1 / 304.8; zl = {lv: st["z0"] + i * st["per_storey"] * st["rise"] for i, lv in enumerate(st["levels"])}
    pol = lambda r, a_: (c[0] + r * math.cos(math.radians(a_)), c[1] + r * math.sin(math.radians(a_)))
    run300 = math.radians(th) * (st["post"] + 300 * MM); runmid = math.radians(th) * (st["post"] + st["r"]) / 2; head = (st["per_turn"] - 1) * st["rise"] - st["fin"]; width = st["rail_r"] - .0625 - st["post"]
    # (a) plan of the west stair at the second floor, with the step-offs of every floor
    s = .75; v = View(sh, f"Spiral stair west (east mirrored), plan at the second floor", (.9, 11.3), (11.4, 11.4), (c[0] - 7.4, c[1] - 9.6), s, '3/4" = 1\'-0"')
    draw_walls(h, v, "second", 18.0); tip = sg.box(*h.gallery_tip(0)[:4]).difference(sg.Point(c).buffer(st["well"], 96)); v.poly(tip, "wood", "edge")
    gal = sg.box(h.hall_x[0] + h.fin, h.fin, h.hall_x[0] + h.fin + 6, D / 2 + 3).difference(sg.Point(c).buffer(st["well"], 96)); v.poly(gal, "wood", "edge")
    v.circle(c, st["well"], "cut"); v.circle(c, st["glass_r"], "glass"); v.circle(c, st["rail_r"], "steel")
    for k in range(31, 44): P = sector(c, st["post"], st["r"] if F[k]["kind"] == "tread" else st["well"] - .09, *sorted((F[k]["a0"], F[k]["a1"] + t * st["lap"]))); v.poly(P, "granite", "edge", z=1.2)
    for a_ in rod_angles(st): v.circle(pol(st["rod_r"], a_), .08, "steel", "steel")
    v.circle(c, st["post"], "edge", "steel"); v.arc(c, st["post"] + 300 * MM, 0, 360, "center")
    for P in h.floor_guards["second"]:
        if sg.LineString(P).distance(sg.Point(c)) < st["well"] + 2: draw_guards(h, v, [P])
    for i, (lv, rr) in enumerate((("main", .45), ("second", .8), ("attic", 1.15))):
        g0, g1 = st["gaps"][lv]; v.arc(c, st["well"] + rr, g0, g1, "cut"); am = (g0 + g1) / 2; k = st["levels"].index(lv) * st["per_storey"]
        v.text(*pol(st["well"] + rr + .55, am), f"{lv.upper()} STEP-OFF\nFIN {k} AT {ftin(zl[lv])}", .07, bold=True, bg=True, color="#1f4e79")
    for k in range(31, 44): v.text(*pol(st["r"] * .78, F[k]["am"]), str(F[k]["k"]), .065, bold=F[k]["kind"] != "tread")
    a0_ = F[37]["a0"]; a1_ = F[37]["a1"]; v.arc(c, st["post"] + 300 * MM, a0_, a1_, "dim"); v.note(pol(st["post"] + 300 * MM, (a0_ + a1_) / 2), (c[0] + 5.7, c[1] - 3.0), f"Run {mm(run300):.0f} mm on the line\n300 mm from the newel face\n({mm(runmid):.0f} mm at mid-width)", .075)
    v.dim((c[0], c[1] + st["r"]), (c[0] + st["r"], c[1] + st["r"]), c[1] + 6.1, h=.075, text=f"R {ftin(st['r'])}"); v.dim((c[0] - st["well"], c[1]), (c[0] + st["well"], c[1]), c[1] + 6.7, h=.075, text=f"WELL {ftin(2 * st['well'])}")
    v.note(pol(st["rod_r"], rod_angles(st)[5]), (c[0] + 5.6, c[1] + 4.6), f"{st['per_turn']} rods, 5/8 in brushed stainless,\non the fin joint lines, R {ftin(st['rod_r'])}", .075)
    v.note(pol(st["glass_r"], 20), (c[0] + 5.6, c[1] + 2.4), f"Glass helix R {ftin(st['glass_r'])}, handrail R {ftin(st['rail_r'])}", .075)
    v.note(pol(st["post"], 200), (c[0] + 5.7, c[1] - 5.2), f"Newel {inch(2 * st['post'] * 12, 4)} brushed stainless", .075)
    v.text(c[0] - 4.0, c[1] - 7.4, "STAIR LANDING\n(cut round the well)", .075, bg=True)
    # (b) section through the newel, looking west
    s2 = .25; z_lo, z_hi = st["z0"] - 2.4, st["ring_z"] + 2.0; ya, yb = c[1] - 12.0, c[1] + 12.4
    q = View(sh, "Spiral stair west, section through the newel (looking west)", (12.9, 8.9), ((yb - ya) * s2, (z_hi - z_lo) * s2), (ya, z_lo), s2, '1/4" = 1\'-0"')
    half = sg.box(-1e3, -1e3, c[0], 1e3); ln = sg.LineString([(c[0], -1e3), (c[0], 1e3)])
    for poly, zt, mid, nos in stair_treads(st):
        vis = poly.intersection(half)
        if vis.is_empty or vis.area < 1e-4: continue
        bb = vis.bounds; cut = poly.intersects(ln); q.rect(bb[1], zt - st["fin"], bb[3], zt, "granite" if cut else "white", "cut" if cut else "light", lw=.5 if cut else .3)
    spiral_elev(q, st, 1, lambda u: u)
    for lv in st["levels"]:
        z = zl[lv]; segs = [(ya, yb)] if lv == "basement" else [(ya, c[1] - st["well"]), (c[1] + st["well"], yb)]
        if lv == "second": segs = [(max(ya, D / 2 + 3), c[1] - st["well"])] if c[1] - st["well"] > D / 2 + 3 else []
        for p0, p1 in segs: q.rect(p0, z - (.35 if lv == "basement" else .17), p1, z, "granite" if lv in ("basement", "main") else "wood", "cut")
        q.level(yb - .3, z, f"{lv.upper()} {ftin(z)}", side=-1)
    for z0_, z1_ in ((-2.0, -.17), (h.lv["hall_ceiling"], h.lv["attic"] - .17)):                       # ceiling and lined well between floors
        for sd in (-1, 1): y_ = c[1] + sd * st["well"]; q.rect(y_, z0_, y_ - sd * .04, z1_, "white", "edge"); q.rect(min(y_, y_ + sd * 3), z0_, max(y_, y_ + sd * 3), z0_ + .1, "white", "edge")
    q.rect(c[1] - st["well"] - 3.5, 12.1, c[1] - st["well"], 13.83, "white", "edge")
    q.dim((c[1] - 1.0, F[40]["z"]), (c[1] - 1.0, F[40]["z"] + head), c[1] - 1.6, "y", h=.075, text=f"{ftin(head)} HEADROOM")
    q.note((c[1], st["ring_z"]), (c[1] + 3.0, st["ring_z"] + 1.3), f"Crown ring at {ftin(st['ring_z'])} on 4 tapered spokes\n(2 1/2 x 6 in at the newel head)", .075)
    q.note((c[1] - st["well"] + .02, 25.5), (ya + .3, 31.5), "Well lined between the hall\nceiling and the attic floor", .075)
    q.note((c[1] - st["well"] + .02, -1.0), (ya + .3, -6.0), "Well lined between the\nlobby ceiling and the\nmain floor", .075)
    q.note((c[1] + st["post"], st["z0"] + .2), (c[1] + 2.2, st["z0"] - 1.7), "Newel on its own granite pad on rock", .075)
    # (c) fin details: development at the rod line, nosing section, newel clamp
    rr = st["rod_r"]; L1 = math.radians(th) * rr; lap = math.radians(st["lap"]) * rr; T = st["fin"]
    d = View(sh, "Fins at the rod line, unrolled (3 deg lap, rod through both fins)", (.9, 6.0), (10.8, 4.0), (-.6, -1.05), 2.0, '2" = 1\'-0"')
    for i in range(2):
        u0 = i * L1; z = i * st["rise"]; d.rect(u0, z - T, u0 + L1 + lap, z, "granite", "cut", lw=.6)
        d.rect(u0 + 32 * MM - 17.5 * MM, z - 4 * MM, u0 + 32 * MM + 17.5 * MM, z + .8 * MM, "steel", "steel", lw=.3); d.rect(u0 + 32 * MM - 4 * MM, z - 2 * MM, u0 + 32 * MM + 4 * MM, z + 1.6 * MM, "void", "edge", lw=.2)
    xr = L1 + lap / 2; d.rect(xr - st["rod"], -T - .22, xr + st["rod"], st["rise"] + .3, "steel", "steel", lw=.3)
    for zz in (-T, st["rise"] - T): d.rect(xr - .07, zz - .04, xr + .07, zz, "steel", "steel", lw=.3)
    d.line([(-.4, -.4 * st["rise"] / L1), (2 * L1 + .1, (2 * L1 + .1) * st["rise"] / L1)], "center"); d.text(1.2, 1.2 * st["rise"] / L1 - .1, "Pitch line through the nosings", .07, ha="left", va="top", bg=True)
    d.dim((L1, 0), (L1, st["rise"]), 2 * L1 + lap + .35, "y", h=.075); d.dim((0, -T - .2), (L1, -T - .2), -T - .45, h=.075, text=f"{ftin(L1)} at the rods"); d.dim((L1 - .5, -T), (L1 - .5, 0), L1 - .7, "y", h=.07)
    d.note((xr, st["rise"] + .3), (xr + .5, st["rise"] + .4), "5/8 in rod through the lapped corners; nut and washer under each fin", .075)
    d.note((32 * MM, 0), (.3, .55), "Anti-slip insert, every fin (detail beside)", .075)
    e = View(sh, "Nosing: anti-slip insert", (.9, 1.2), (4.9, 4.4), (-.15, -.48), 6.0, '6" = 1\'-0"')
    e.rect(-.15, -T, .62, 0, "granite", "cut"); e.rect(32 * MM - 17.5 * MM, -4 * MM, 32 * MM + 17.5 * MM, .8 * MM, "steel", "steel", lw=.4); e.rect(32 * MM - 4 * MM, -2 * MM, 32 * MM + 4 * MM, 1.6 * MM, "void", "edge", lw=.3)
    e.dim((0, 0), (32 * MM, 0), .04, h=.07, text="32 mm", metric=False); e.dim((32 * MM - 17.5 * MM, -.06), (32 * MM + 17.5 * MM, -.06), -.08, h=.07, text="35 mm", metric=False); e.dim((-.05, -T), (-.05, 0), -.1, "y", h=.07, text="120 mm", metric=False)
    e.note((32 * MM + 12 * MM, 0), (.2, .11), "Brushed stainless insert 35 x 4 mm,\nin epoxy, 0.8 mm proud", .07); e.note((32 * MM, 1.6 * MM), (.2, .2), "Carborundum grit line 8 mm, 1.6 mm proud", .07)
    e.text(.25, -.22, "DARK FLAMED GRANITE FIN\n(house granite, flamed finish)", .07, bg=True)
    f_ = View(sh, "Fin at the newel: clamp collar", (6.2, 1.2), (5.5, 3.9), (-.55, -.85), 3.0, '3" = 1\'-0"')
    f_.rect(-st["post"], -.85, st["post"], .4, "steel", "steel", lw=.4); f_.rect(st["post"], -T, 1.25, 0, "granite", "cut"); f_.rect(-st["post"] - .04, -T - .23, st["post"] + .04, -T - .01, "steel", "edge", lw=.4)
    f_.rect(st["post"] + .02, -T - .23, .75, -T - .14, "steel", "steel", lw=.3); f_.rect(.55, -T - .14, .6, 0.0, "steel", "edge", lw=.2)
    f_.note((st["post"] + .04, -T - .12), (.65, -.7), "Split collar clamps each fin; stud through the fin", .07); f_.note((0, .3), (.4, .3), f"Newel {inch(2 * st['post'] * 12, 4)} brushed stainless, solid", .07)
    # the areaway (owner, 2026-12-20: the service stair came out): plan and section
    A = h.areaway; AS = A["stair"]; B_, g_ = A["z"], A["grade"]; s8 = .125; dd = next(o for o in h.openings if o.id == A["door"]); ax0, ay0, ax1, ay1 = A["landing"]
    pa = View(sh, "Areaway, plan", (12.9, 1.2), (15 * s8, 41 * s8), (112.5, 26.0), s8, '1/8" = 1\'-0"')
    draw_walls(h, pa, "basement", h.lv["basement"] + 4.0); draw_openings(h, pa, h.lv["basement"] + 4.0, tags=False)
    from .arch import draw_areaway
    draw_areaway(h, pa, "basement", tags=False); pa.text(ax0 + 4.5, (ay0 + ay1) / 2, "LANDING", .06, rot=90, bg=True); pa.text((AS["rect"][0] + AS["rect"][2]) / 2, AS["rect"][3] - 3, "UP", .06, bg=True)
    pa.dim((ax0, ay0), (ax0, ay1), ax0 - 1.2, "y", h=.06); pa.dim((ax0, ay0 - 2.5), (ax1, ay0 - 2.5), ay0 - 3.2, h=.06)
    sa_ = View(sh, "Areaway, section looking west at the gable", (15.2, 1.2), (43 * s8, 21 * s8), (26.0, -17.5), s8, '1/8" = 1\'-0"')
    sa_.rect(26.0, B_, h.D + h.tw, A["cap"], "granite", "edge"); wW = A["walls"]["W"]["box"]; sa_.rect(wW[1], B_, wW[3], A["cap"], "granite", "edge"); sa_.rect(dd.c - dd.w / 2, dd.z0, dd.c + dd.w / 2, dd.z1, "steel", "steel", lw=.4)
    sa_.line([(dd.c, dd.z0), (dd.c, dd.z1)], "edge")
    sa_.rect(ay0, B_ - .5, ay1, B_, "granite", "cut")
    for a_, b_, t_ in AS["treads"]: sa_.rect(a_, B_ - .5, b_, t_, "granite", "cut", lw=.4)
    sa_.rect(AS["rect"][3], B_ - .5, A["outline"][3], AS["z1"], "granite", "cut", lw=.4)
    for nm_ in ("S",): wb = A["walls"][nm_]["box"]; sa_.rect(wb[1], -15.75, wb[3], A["cap"], "granite", "cut"); sa_.rect(wb[1] - .25, -18.0, wb[3] + .25, -15.75, "granite", "cut", lw=.4)
    sa_.rect(A["walls"]["N"]["box"][1], -15.75, A["walls"]["N"]["box"][3], A["cap"], "granite", "edge")
    sa_.line([(20.0, g_), (ay0 - 2.0, g_)], "cut"); sa_.line([(A["outline"][3], g_), (69.0, g_)], "cut")
    sa_.rect(ay0 - 2.0, A["cap"], ay0, A["rail"], "glass", "glass", lw=.4)
    sa_.level(68.0, g_, f"GRADE {ftin(g_)}", side=-1); sa_.level(68.0, B_, f"BASEMENT {ftin(B_)}", side=-1)
    sa_.dim((dd.c - dd.w / 2, dd.z1 + .6), (dd.c + dd.w / 2, dd.z1 + .6), dd.z1 + 1.0, h=.06); sa_.dim((ay0 + 1.0, B_), (ay0 + 1.0, g_), ay0 + .5, "y", h=.06)
    sa_.text(dd.c, (dd.z0 + dd.z1) / 2, dd.id, .07, bold=True, bg=True); sa_.note((ay1 + 8 * AS["run"], AS["z0"] + 8 * AS["rise"]), (ay1 + 6, -12.5), f"{AS['n']} risers {inch(AS['rise'] * 12, 8)}, treads {inch(AS['run'] * 12, 8)}, {ftin(AS['rect'][2] - AS['rect'][0])} wide, solid granite", .06)
    # floor-edge guard
    g = View(sh, "Gallery glass guard, elevation and section", (21.0, 16.4), (9.0, 6.3), (-.5, -2.6), .75, '3/4" = 1\'-0"')
    g.rect(-.5, -2.0, 7.2, 0, "wood", "edge"); g.rect(-.5, 0, 7.2, .3, "steel", "steel", lw=.4); g.rect(-.5, 3.4, 7.2, 3.5, "steel", "steel", lw=.4)
    for x0, x1 in ((-.5, -.03), (0, 4.5), (4.53, 7.2)): g.rect(x0, .3, x1, 3.4, "glass", "glass", lw=.5)
    g.dim((6.8, 0), (6.8, 3.5), 7.5, "y", h=.1); g.dim((0, 3.5), (4.5, 3.5), 4.2, h=.1, metric=False); g.note((2.2, 1.8), (4.75, 2.6), "Laminated glass panels,\n3/8 in joints", .1)
    g.rect(8.4, -2, 9.2, -.17, "steel", "steel"); g.rect(8.3, -.17, 9.6, 0, "wood", "edge"); g.rect(8.47, 0, 8.65, .3, "steel", "steel"); g.rect(8.533, .03, 8.587, 3.43, "glass", "glass", lw=.5); g.rect(8.505, 3.4, 8.615, 3.5, "steel", "steel")
    g.text(8.8, -1.1, "G1", .12, color="white", bold=True); g.note((8.6, 3.45), (7.4, 4.3), "Brushed stainless cap", .09); g.note((8.65, .15), (9.0, .9), "Brushed stainless\nbase shoe", .09)
    rows = []
    for x in h.stairs:
        lv = f"{LV[x['levels'][0]]} to {LV[x['levels'][-1]].lower()}"
        if x.get("style") == "fins": wd, go_ = f"{ftin(2 * x['r'])} dia., {x['per_turn']} fins a turn", f"{mm(run300):.0f} mm at 300 mm, {mm(runmid):.0f} mid"
        else: wd, go_ = ftin(x["rect"][2] - x["rect"][0] if x["down"][1] == "y" else x["rect"][3] - x["rect"][1]) + " wide", inch(x["run"] * 12, 4)
        rows.append([x["name"], "spiral, fins" if x.get("style") else x["kind"], lv, str(x["n"]), inch(x["rise"] * 12, 8), go_, wd])
    sh.table(20.0, 15.6, ["Stair", "Type", "Levels", "Risers", "Rise", "Going", "Width"], rows, [1.9, 1.0, 2.1, .7, .8, 2.5, 2.4], h=.1, title="STAIR SCHEDULE", rh=.26)
    sh.ptext(20.0, 13.65, "NOTES", .14, bold=True)
    sh.ptext(20.0, 13.35, "\n".join([f"1. Two spiral stairs stand free in the entry hall at the tips of the H gallery, centres ({ftin(c[0])}, {ftin(c[1])}) and ({ftin(h.L - c[0])}, {ftin(c[1])}), mirror images. Each runs basement to attic: {st['n']} risers of {inch(st['rise'] * 12, 8)} ({mm(st['rise']):.0f} mm), {st['per_storey']} a storey, {st['per_turn']} fins a turn, so the exit turns {(st['per_storey'] * th) % 360:.0f} deg a storey: main floor east, second floor south onto the gallery tip, attic north-west (west stair).",
        f"2. OBC 9.8.4.7 spiral stair values, ASSUMED, to confirm: rise {mm(st['rise']):.0f} mm (max 240); run {mm(run300):.0f} mm 300 mm from the narrow edge at the newel face (min 190), {mm(runmid):.0f} mm at mid-width; clear width newel to handrail {mm(width) / 1000:.2f} m (min 0.86); headroom {mm(head) / 1000:.2f} m from the pitch line, 12 risers less one fin (min 1.98).",
        f"3. Fins: 120 mm dark flamed granite, the house granite with a flamed finish, {ftin(st['r'])} long; the fin flush with each floor runs out to the well. Every fin has a brushed-stainless anti-slip insert 35 x 4 mm, 32 mm back from the nosing, with an 8 mm carborundum grit line.",
        f"4. Structure: brushed-stainless newel {inch(2 * st['post'] * 12, 4)} on its own granite pad on rock; split collars clamp every fin. {st['per_turn']} x 5/8 in brushed-stainless rods on the fin joint lines thread the lapped corners and hang the fin tips from a crown ring at {ftin(st['ring_z'])} ({ftin(st['ring_z'] - h.lv['attic'])} over the attic floor), carried on four duplex spokes from the newel head, 2 1/2 in wide, 6 in deep there and 3 in at the ring, flat underneath. Rods stop short of every step-off, but for a short stub under the first fin above each floor. The floor fin and the one before it stand on brackets of the well curb (the landing beam at the second floor) and carry the rods cut there. All checked (calculation report, Stairs); structural engineer to confirm.",
        f"5. Guard: frameless laminated glass helix (2 x 10 mm, SGP interlayer) just outside the fins, {ftin(st['guard'])} over the nosing line (900 mm), on brushed-stainless point fittings into the fin ends; brushed-stainless handrail on pins, 865-965 mm over the nosings. It opens only where you step off at each floor.",
        "6. Floor openings: glass guards 42 in (1070 mm) in brushed-stainless base shoes with cap channels ring the wells at the main floor and the attic and follow the gallery tip, open at the step-off. Every well is lined between the ceiling below and the floor above.",
        "7. All metal on the stairs and on every glass guard in the house is brushed stainless (no bronze or brass).",
        f"8. Areaway (owner, 2026-12-20, in place of the service stair): the basement's second way out and the plant's way in. Landing {ftin(ax1 - ax0)} x {ftin(ay1 - ay0)} at the basement floor, trench drain at the door; {AS['n']}-riser solid granite stair with a 3 ft landing half way, up to a sill 6 in over grade (one step down outside), {ftin(AS['rect'][2] - AS['rect'][0])} wide; lining walls of catalogue blocks on granite footings; glass guard {ftin(A['rail'] - g_)} over grade on the wall tops, its panels over the landing lift out so a boom truck can set a unit on the landing. Door {dd.id}: {ftin(dd.w)} insulated stainless pair, panic hardware, opening out; the gable's skin is carried down round it (flat arch, threshold stone).",
        "9. Guard design loads to OBC 4.1.5.14: 0.75 kN/m on the cap or handrail and a 1.0 kN point load. The glazier's engineer sizes the glass, shoes and fittings; a broken ply must still stand."]), .105, wrap=150)
    return sh


stair_ = stairs_sheet


# ------------------------------------------------------------ windows
def windows(h, proj):
    sh = Sheet("A-501", "Window details", proj); s = S38; g = h.glass; X = lambda x: h.L - x; W, a, b, b2 = zones(h); t, ts = h.tw, h.ts
    v = View(sh, "Two-storey window, interior elevation (looking south)", (.9, 11.9), (37 * s, 26 * s), (X(b) - .5, -1.5), s, '3/8" = 1\'-0"')
    v.rect(X(b), 0, X(a), h.lv["hall_ceiling"], "grey", "edge")
    SPb = {(q[1], q[2]): q[3:] for q in h.spandrels}
    for x0, x1 in h.glass_bays:
        p, q = X(x1), X(x0); v.rect(p, g["z0"], q, g["z1"], "glass", "cut"); sp_ = SPb.get((x0, x1))
        if sp_: v.rect(p, sp_[0], q, sp_[1], "steel", "edge", lw=.5); v.line([(p, h.lv["second"]), (q, h.lv["second"])], "cut", lw=1.6)      # window landing: floor to the glass, spandrel panel
        for k in (1, 2): x = p + (q - p) * k / 3; v.line([(x, g["z0"]), (x, g["z1"])], "cut", lw=1.8)
        for z in ((8,) if sp_ else (8, 15.25)): v.line([(p, z), (q, z)], "edge", lw=1.1)
    sl = next(iter(SPb.items()), None)
    if sl: v.note((X(sum(sl[0]) / 2), sl[1][1] - .1), (X(sum(sl[0]) / 2) + 2.5, sl[1][1] + 3.2), f"Window landing floor at {ftin(h.lv['second'])}; brushed\nstainless spandrel panel to {ftin(h.KICK)} above it", .085)
    for x in h.hall_lines: v.rect(X(x) - 1.5, 0, X(x) + 1.5, h.lv["hall_ceiling"], "sandstone", "cut"); v.text(X(x), 12, "SANDSTONE PIER, BARE (A-502)", .09, rot=90, bg=True)
    for x0, x1 in h.glass_bays: v.dim((X(x1), 0), (X(x0), 0), -.95, h=.1, metric=False)
    v.dim((X(g["x0"]), g["z0"]), (X(g["x0"]), g["z1"]), X(g["x0"]) + 1.0, "y", h=.1)
    o = next(o for o in h.openings if o.id == "W02"); Z, H = o.z0, o.z1; top = H + 2.2; bot = Z - 2.0; i0, i1 = h.ins; wd = h.win_d; sx = o.c - o.w / 2 + .75     # a cut clear of the mullions
    s2 = .75; w = View(sh, f"Sill and head of a wing window ({o.id}), section", (15.4, 12.2), (9.0, 9.6), (-t - 2.6, bot), s2, '3/4" = 1\'-0"'); U1 = -t - 2.6 + 9.0 / s2
    M = KD.view(h, "x", sx); WN = (-t - 2.7, bot, U1, bot + 9.6 / s2)
    for z0_, z1_ in ((bot, Z), (H, bot + 9.6 / s2)): w.rect(-i1, z0_, -i0, z1_, "insul", "edge", lw=.3, z=1)
    KD.draw(w, KD.cut(h, M, win=WN), None, "edge", lw=.5)
    fw, sa, mu, cl = (h.p["windows"][k] for k in ("frame", "sash", "mull", "clad")); zm = Z + 2.5; xc = -wd - .175 + cl      # the cut is through the casement: clad outside, oak inside
    w.rect(-wd - .02, Z + fw, -wd + .124, H - fw, "glass", "glass")
    for z0_, z1_ in ((Z, Z + fw), (zm - mu / 2, zm + mu / 2), (H - fw, H)): w.rect(-wd - .175, z0_, xc, z1_, "steel", "steel", lw=.3); w.rect(xc, z0_, -wd + .175, z1_, "wood", "edge", lw=.3)
    for z0_, z1_ in ((zm + mu / 2, zm + mu / 2 + sa), (H - fw - sa, H - fw)): w.rect(-wd + .015, z0_, -wd + .205, z1_, "wood", "edge", lw=.3); w.rect(-wd - .155, z0_, -wd - .02, z1_, "steel", "steel", lw=.3)      # the sash and its cladding
    w.rect(.0, bot, .21, Z, "wood", "edge"); w.rect(0, H + .05, .21, top, "wood", "edge")
    for zz, lab in ((Z, f"Sill on a course joint, {ftin(Z)}"), (H, f"Head on a course joint, {ftin(H)}")): w.line([(-t - 2.5, zz), (-t - .4, zz)], "dim", lw=.5); w.text(-t - 2.5, zz + .25, lab, .085, ha="left")
    w.note((-wd, (Z + H) / 2), (.6, (Z + H) / 2), "Frame and glazing in the plane of the\ncellular glass; unit removable from inside", .1); w.note((-1.0, Z - .9), (.6, Z - 1.3), "Sandstone sill course: the deep reveal", .1)
    w.note((-t + .5, Z - .4), (.6, Z - 2.0 + .3), "Granite sill, to the frame, 10 deg fall", .1); w.note((-1.0, H + .9), (.6, H + 1.4), "Sandstone lintel (LR)", .1); w.note((-t + .5, H + .5), (.6, H + 2.0), "Granite flat-arch head, drip", .1)
    w.note((-(i0 + i1) / 2, Z - 1.4), (-t - 2.5, Z - 1.6), "Cellular glass, stops at the frame", .1); w.dim((-t, top - .4), (0, top - .4), top - .1, h=.1)
    p = View(sh, "Panel edge at a pier, plan section", (25.2, 13.2), (6.4, 8.0), (h.glass_bays[0][1] - 3.8, -5.2), s2, '3/4" = 1\'-0"'); xg = h.glass_bays[0][1]; zg = (g["z0"] + g["z1"]) / 2
    p.rect(xg - 3.8, -i1, xg + 4.8, -i0, "insul", "edge", lw=.3, z=1); p.rect(xg - 3.8, -i1 - .05, xg + .02, -i0 + .05, "white", "light", lw=0, z=1.2)
    KD.draw(p, KD.cut(h, KD.view(h, "z", zg), win=(xg - 3.9, -5.3, xg + 4.8, 5.4)), None, "edge", lw=.5)
    p.rect(xg - .12, -wd - .17, xg + .02, -wd + .17, "steel", "steel"); p.rect(xg - 3.8, -wd - .05, xg - .12, -wd + .05, "glass", "glass")
    p.note((xg - .05, -wd), (xg - 3.6, 1.6), "Frame in the plane of the cellular glass, behind\nthe pier's back. Inner angle unbolts so the\nglass comes out from inside", .1); p.note((xg + 1.5, -4.0), (xg + 1.0, -4.8), "Granite pier", .1); p.note((xg + 1.5, -1.0), (xg + 1.0, 1.6), "Sandstone: the deep reveal", .1)
    s3 = S316; r = View(sh, "Rain shelter at the big window", (.9, 1.5), (44 * s3 * 1.3, 33 * s3 * 1.3 * .98), (-31, -3.5), s3 * 1.3, None)
    he = h.roof_zones[1][2]; zt = h.z_top(he); c5, s5 = math.cos(h.pitch), math.sin(h.pitch); WW = lambda n, q: (he + q * c5 + n * s5, zt + q * s5 - n * c5); gd = h.lv["grade"]
    r.poly([WW(0, 0), WW(0, 30), WW(1.5, 30), WW(1.5, .53), WW(33.5 / 12, .53), WW(33.5 / 12, 0)], "granite", "cut"); r.poly([WW(19 / 12, .6), WW(19 / 12, 30), WW(33 / 12, 30), WW(33 / 12, .6)], "sandstone", "cut")
    r.rect(he + 2, gd, -t, gd + .1, "granite", "edge"); r.rect(-ts, g["z1"], 0, 35, "sandstone", "cut"); r.rect(-t, g["z1"], -h.ins[1], h.z_plank(-t), "granite", "cut"); r.rect(-h.ins[1], g["z1"], -ts, h.z_plank(-h.ins[1]), "insul", "edge", lw=.3); yg = g["y"]; r.rect(yg - .06, g["z0"], yg + .06, g["z1"], "glass", "glass"); r.line([(-30, gd), (-t, gd)], "cut"); r.rect(-t, -3, 0, g["z0"], "sandstone", "cut")
    for vv, col in ((4, "#9ecae1"), (6, "#6baed6"), (8, "#3182bd"), (10, "#08519c"), (12, "#08306b")):
        zn = min(((zt + (he - yg) / (vv / 6.5)), he, zt), (WW(33.5 / 12, 0)[1] + (WW(33.5 / 12, 0)[0] - yg) / (vv / 6.5), *WW(33.5 / 12, 0))); z1, y1 = zn[0], yg
        if z1 < gd: y1 = zn[1] + (zn[2] - gd) * vv / 6.5; z1 = gd
        r.line([(zn[1], zn[2]), (y1, z1)], "water", color=col, lw=1.2); r.text(y1 + .6 if y1 >= yg else y1, z1 if y1 >= yg else gd - 1.0, f"{vv} m/s", .085, ha="left" if y1 >= yg else "center")
    m1 = next(o for o in h.openings if o.wall == "S" and o.level == "main" and o.kind == "window"); m2 = next(o for o in h.openings if o.wall == "S" and o.level == "second" and o.kind == "window")
    wet = lambda zz, o: "dry" if zz <= o.z0 else ("fully wet" if zz >= o.z1 else f"{ftin(zz - o.z0)} above sill")
    sh.table(12.6, 10.4, ["Wind at wall", "Big window wet up to", f"Wing windows, main floor (sill {ftin(m1.z0)})", f"Wing windows, second floor (sill {ftin(m2.z0)})"],
             [[f"{a_} m/s ({a_ * 3.6:.0f} km/h)", "dry" if b_ <= g["z0"] else f"{ftin(b_ - g['z0'])} above sill", wet(c_, m1), wet(c_, m2)] for a_, b_, c_ in checks.rain_reach(h)], [2.8, 3.2, 3.9, 4.1], h=.12, title="HOW FAR WIND-DRIVEN RAIN REACHES")
    sh.ptext(12.6, 7.2, "\n".join(["1. Table assumes 2 mm drops falling at 6.5 m/s and wind blowing straight at the wall. Side fins shelter the glass from angled wind.", "2. The big window stays dry in ordinary rain and gets wet at the bottom in storms. Wing windows get wet in almost any wind, so their granite sills, end dams and frames are detailed to drain.",
        f"3. Every window and door sits in the plane of the cellular glass, {ftin(h.win_d)} out from the room face, so the glass wraps its frame (psi about 0.01 W/mK); the sandstone inside it is a deep, bare reveal (A-502). A 3/4 in oak board lines the jambs and head for the outer 5 in of the sandstone, over the open ends of the ties' bed slots (a 1/4 in metal return at D22). The big window's panels are let into the piers' backs, up to {ftin(h.tw + h.p['pier']['hall_depth'] - h.win_d)} behind the pier noses.", f"4. Windows and the lights round D01 and D02 come from a maker's range: oak inside (the maker confirms the oak inside face at these widths), aluminium-clad outside, triple glazed, whole window U {h.p['thermal']['window']['U']:g} W/m2K or better, fixed to the stone with duplex anchors. The big window's frames are duplex steel, triple glazed. Outer pane laminated, impact-rated for hail (ASTM E1886 / E1996 large missile): level E in the gables, D elsewhere. Expect to replace sealed units every 25 to 40 years. All are taken out from inside.", f"5. Mullions M1 span floor to head ({ftin(g['z1'] - g['z0'])}). Transoms at 8'-0\" and 15'-3\". Lower panes must be safety glass.",
        f"6. Kit rule: every window fills the skin panel between two granite piers on the 18 in lattice, or stands 6 in in from each pier on granite jamb stubs (WB6, top stub WJ6: the second-floor wing windows, 5 ft wide, owner 2026-12-20, so the drywall casings round the rib haunches stand clear of the glass with 6 in of sandstone between rib and reveal); the sill and the flat-arch head are each one course ({h.course * 12:.0f} in). See ST-104 and ST-105.", "7. One casement per bedroom meets egress size. Big window is fixed; ventilation is mechanical plus casements in the wings."]), .125, wrap=165)
    return sh


def envelope_sheet(h, proj):
    """A-502: concept A (owner, 2026-12-18), the cellular glass between the granite skin and the sandstone. Every stone from the model (rockhouse.pieces):
    a section at a wall tie, a section through a climbing pier strut, a plan at a level strut course through a frame pier and the window jambs beside it,
    the window jamb enlarged, a roof section through its struts, the grade line; build-up, thermal and tie tables; notes with the accepted risk."""
    from ..calcs.envelope import envelope, RISK
    from ..stone import zstrut_tension, Joint as J_
    sh = Sheet("A-502", "Insulated stone envelope", proj); E = envelope(h); zq = zstrut_tension(J_(h, "wall"), h.p["materials"]); to = E["tradeoff"]; w, rf, wi, pr, gd, co, ev, tz, sk, rs, st, dr, bs = (E[k] for k in ("wall", "roof", "window", "pier", "grade", "corner", "eave", "ties", "skin", "roof_struts", "struts", "drying", "base"))
    i0, i1 = h.ins; ts, tw, D, L = h.ts, h.tw, h.D, h.L; W_ = h.p["stone_unit"]["wall"]; R_ = h.p["roof"]; P = KD.model(h).P; cs = math.cos(h.pitch)
    ctr = lambda p: [(p.m.bounding_box()[i] + p.m.bounding_box()[i + 3]) / 2 for i in range(3)]
    ins = lambda v, g: v.poly(g, "insul", "edge", lw=.3, z=1)                                                     # the glass under the stones; ties and struts paint over it
    def cutv(v, kind, at, win, depth=0.0):
        M = KD.view(h, kind, at + 1e-3)
        if depth: KD.draw(v, KD.seen(h, M, lambda p: p.kind in ("granite_pier", "sandstone_rib"), win=win, near=0.0, far=-depth), "beyond", "light", lw=.3, z=1.5)
        KD.draw(v, KD.cut(h, M, win=win), None, "edge", lw=.5)
    # 1. section at a wall tie, west gable, looking north: u = x
    WT = sorted((p for p in P if p.code == "WT" and ctr(p)[0] < -1.5 and 8 < ctr(p)[1] < D - 8 and 3 < ctr(p)[2] < 9), key=lambda p: abs(ctr(p)[1] - D / 3))[0]; yt, zt = ctr(WT)[1], ctr(WT)[2]
    s1 = 1.0; z0 = zt - 4.6; v = View(sh, "Wall section at a tie (west gable)", (.9, 12.6), (7.4, 9.9), (-3.9, z0), s1, '1" = 1\'-0"'); u1 = -3.9 + 7.4 / s1; z1 = z0 + 9.9 / s1
    ins(v, sg.box(-i1, z0, -i0, z1)); cutv(v, "y", yt, (-4.0, z0, u1, z1))
    for tip, at, txt in (((ctr(WT)[0], zt), (.4, zt + 2.6), f"Granite tie WT, {inch(W_['tie'])} square, two a bar:\nnose in the bar's dovetail kerf, lug behind\nthe nib of the sandstone's bed rebate,\nplay {inch(W_['play'])}"),
                         ((-(i0 + i1) / 2, zt - 1.0), (.4, zt - 1.2), f"Cellular glass {W_['cavity'] - W_['drain']:g} in,\ntwo dry-laid boards"), ((-i1 - W_["drain"] / 24, zt - 2.0), (.4, zt - 2.4), f"Drained gap {inch(W_['drain'])}"),
                         ((-tw + .3, zt + 1.4), (.4, zt + 4.2), f"Granite skin bar {W_['t']:g} in, stands on\nits own land; no tail"), ((-.6, zt - 3.4), (.4, zt - 3.4), "Sandstone 24 in, bare inside")):
        v.note(tip, at, txt, .085)
    v.dim((-tw, z1 - .3), (-i1, z1 - .3), z1 - .2, h=.08); v.dim((-i1, z1 - .3), (-i0, z1 - .3), z1 - .2, h=.08)
    # 2. section through a climbing strut (PZ) at a wing frame pier, looking west: u = y
    PZ = min((p for p in P if p.code == "PZ" and p.key[2] == "S" and ctr(p)[0] < h.hall_x[0]), key=lambda p: (ctr(p)[0], ctr(p)[2])); xz = ctr(PZ)[0]; zz = PZ.m.bounding_box()[2]
    s2 = .75; z0 = zz - 1.6; v = View(sh, "Pier: section through a climbing strut (PZ)", (8.9, 12.6), (8.4, 9.9), (-11.4, z0), s2, '3/4" = 1\'-0"'); u1 = -11.4 + 8.4 / s2; z1 = z0 + 9.9 / s2
    ins(v, sg.box(-i1, z0, -i0, z1)); cutv(v, "x", xz, (-11.5, z0, u1, z1))
    for tip, at, txt in (((ctr(PZ)[1], ctr(PZ)[2]), (-11.2, zz + 7.0), f"Climbing strut PZ, {W_['zstrut_w']:g} in wide, {st['deg_PZ']:.0f} deg, {len(h.p['pier']['struts']['PZ'])} courses:\ntoe let into the pier, its foot hooked under the\npier block; stepped head behind the sandstone's\nnib {W_['rise']} courses up. Bonds the leaves: {zq['T']:.0f} kN tension"),
                         ((-h.pier_back - .3, zz + 3.0), (-11.2, zz + 4.4), f"Pier back {inch(W_['pier_back'])} from the skin face:\n{inch(W_['t'] + W_['cavity'] - W_['pier_back'])} of glass runs on behind it"), ((-1.0, zz + 5.5), (.4, zz + 9.0), "Sandstone wall and rib\nspringers: leaf A"), ((-7.0, zz + 1.0), (-11.2, zz - .9), "Granite pier: leaf B"))[:4]:
        v.note(tip, at, txt, .085)
    # 3. plan at a level strut course (PS) through the same frame pier and the window jambs beside it
    PS = min((p for p in P if p.code == "PS" and p.key[2] == "S" and abs(ctr(p)[0] - xz) < 3), key=lambda p: ctr(p)[2]); zp = ctr(PS)[2]; g9 = min(h.frames, key=lambda g: abs(g - xz))
    s3 = .5; v = View(sh, f"Plan at a level strut course (PS), frame pier at grid {h.grid.index(g9) + 1}", (17.6, 12.6), (8.0, 9.9), (g9 - 8.0, -15.8), s3, '1/2" = 1\'-0"'); u1 = g9 - 8.0 + 8.0 / s3; y1 = -15.8 + 9.9 / s3
    ops = unary_union([wall_opening_rect_(h, o) for o in h.openings if o.wall == "S" and o.z0 < zp < o.z1] or [sg.Polygon()])
    ins(v, sg.box(g9 - 8.0, -i1, u1, -i0).difference(ops)); cutv(v, "z", zp, (g9 - 8.1, -15.9, u1, y1))
    for o in h.openings:
        if o.wall == "S" and o.z0 < zp < o.z1 and g9 - 9 < o.c < g9 + 9: v.rect(o.c - o.w / 2, -h.win_d - .175, o.c + o.w / 2, -h.win_d + .175, "steel", "steel", lw=.3); v.line([(o.c - o.w / 2, -h.win_d), (o.c + o.w / 2, -h.win_d)], "glass", lw=1.2)
    v.note((ctr(PS)[0], ctr(PS)[1]), (g9 + 2.2, 1.0), f"Level struts PS, {W_['strut_w']:g} x {W_['tie']:g} in, two a course\n(courses {', '.join(map(str, h.p['pier']['struts']['PS']))})", .085)
    v.note((g9, -8), (g9 + 2.2, -12.5), f"Pier, {h.p['pier']['depth']:g} ft from the skin face", .085); v.note((g9 - 4.5, -h.win_d), (g9 - 7.8, -5.0), "Frame in the glass plane", .085)
    # 4. the window jamb enlarged
    o = min((o for o in h.openings if o.wall == "S" and o.kind == "window" and o.c < g9 and o.level == "second"), key=lambda o: g9 - o.c); xj = o.c + o.w / 2; zp = (o.z0 + o.z1) / 2
    ops = unary_union([wall_opening_rect_(h, q) for q in h.openings if q.wall == "S" and q.z0 < zp < q.z1] or [sg.Polygon()])
    s4 = 1.5; v = View(sh, "Window jamb, plan", (26.0, 16.3), (5.9, 6.2), (xj - 2.0, -3.2), s4, '1 1/2" = 1\'-0"'); u1 = xj - 2.0 + 5.9 / s4; y1 = -3.2 + 6.2 / s4
    ins(v, sg.box(xj - 2.1, -i1, u1, -i0).difference(ops)); cutv(v, "z", zp, (xj - 2.1, -3.3, u1, y1))
    fw, cl = h.p["windows"]["frame"], h.p["windows"]["clad"]; xc = -h.win_d - .175 + cl
    v.rect(xj - fw, -h.win_d - .175, xj, xc, "steel", "steel", lw=.3); v.rect(xj - fw, xc, xj, -h.win_d + .175, "wood", "edge", lw=.3); v.line([(xj - 2.0, -h.win_d), (xj - fw, -h.win_d)], "glass", lw=1.4)
    for tip, at, txt in (((xj - .05, -h.win_d), (xj - 1.9, .9), f"Frame in the plane of the glass, sealed to it:\npsi {wi['psi']:.3f} W/mK, jamb {wi['t_jamb']:.1f} C at {E['t_out']} C"), ((xj + .5, -.9), (xj + .4, .9), "Deep sandstone reveal, bare"),
                         ((xj + .4, -(i0 + i1) / 2), (xj + 1.0, -3.0), "Glass stops at the jamb line")):
        v.note(tip, at, txt, .085)
    # 5. roof section through its struts, mid-slope in a wing
    bay = ST.roof_bars(h) == "bay"; rp = R_["bay"] if bay else R_
    RT = min((p for p in P if p.code == ("RTA" if bay else "RTu") and p.key[2] == "HS" and 12 < ctr(p)[0] < 30 and 6 < ctr(p)[1] < 12), key=lambda p: (abs(ctr(p)[1] - 9), ctr(p)[0])); xr, yr, zr = ctr(RT)
    s5 = .75; v = View(sh, "Roof section through the struts", (.9, 1.5), (8.4, 9.9), (yr - 5.0, zr - 6.0), s5, '3/4" = 1\'-0"'); u1 = yr - 5.0 + 8.4 / s5; z1 = zr - 6.0 + 9.9 / s5
    c0, c1 = R_["plank_in"] / 12 / cs, (R_["plank_in"] + R_["cg_in"]) / 12 / cs; zp_ = h.z_plank
    ins(v, sg.Polygon([(yr - 6, zp_(yr - 6) + c0), (u1 + 1, zp_(u1 + 1) + c0), (u1 + 1, zp_(u1 + 1) + c1), (yr - 6, zp_(yr - 6) + c1)])); cutv(v, "x", xr, (yr - 5.1, zr - 6.1, u1, z1))
    for tip, at, txt in (((yr, zr), (yr - 4.8, zr + 6.0), f"Granite plates {'RTA and RTB' if bay else 'RTu and RTd'}, {inch(rp['strut_in'], 16)} x {inch(rp['strut_w'])}, {'two of each a bay-long bar' if bay else 'one of each a bar'}:\none leans up the slope, one down, from the plank's rebate"), ((yr + 1.2, zp_(yr + 1.2) + (c0 + c1) / 2), (yr + 1.8, zr - 4.0), f"Cellular glass {R_['cg_in']:g} in on the planks"),
                         ((yr - 1.0, zp_(yr - 1.0) + c0 / 2), (yr - 4.8, zr - 4.6), f"Sandstone plank {R_['plank_in']:g} in, bare below"), ((yr + .5, zp_(yr + .5) + c1 + .9), (yr - 4.8, zr + 4.6), f"Granite roof bar {R_['granite_in']:g} in over a {R_['cavity_in']:g} in drained cavity")):
        v.note(tip, at, txt, .085)
    # 6. grade line: the glass runs down to the footing (west gable, looking north)
    yg = D / 2 + 2.0; B = h.lv["basement"]; g_ = h.lv["grade"]; rk = h.lv["rock"]
    s6 = .375; v = View(sh, "Grade line and basement wall", (9.7, 1.5), (6.6, 9.9), (-10.0, B - 5.0), s6, '3/8" = 1\'-0"'); u1 = -10.0 + 6.6 / s6; z1 = B - 5.0 + 9.9 / s6
    v.poly(sg.box(-10.0, B - 5.0, u1, rk).difference(sg.box(-tw - .5, B - 4.0, u1, rk + 1)), "rock", "light", z=.5); v.rect(-10.0, rk, -tw, g_, "gravel", "light", z=.5); v.line([(-10.0, g_), (-tw, g_)], "cut", lw=1.6)
    ins(v, sg.box(-i1, B - h.course, -i0, z1)); BS = h.p["thermal"].get("base"); bs = E["base"]
    if BS:                                                                                      # 2026-12-19: thicker below the rock bench, wrapped on the footing, and under the floor
        it = i0 + BS["wall_cg_in"] / 12; fo = tw + .5; ft = BS["wall_cg_in"] / 12; zg_ = B - 2 + BS["gravel_in"] / 12
        ins(v, sg.box(-it, B - h.course, -i1, BS["thick_below"])); ins(v, sg.box(0, zg_, u1, zg_ + BS["slab_cg_in"] / 12))
        if BS.get("foot_wrap"): ins(v, sg.box(-fo, B - h.course, -it, B - h.course + ft)); ins(v, sg.box(-fo - ft, B - 4.0, -fo, B - h.course + ft))
    cutv(v, "y", yg, (-10.1, B - 5.1, u1, z1))
    for tip, at, txt in (((-(i0 + i1) / 2, B - .5), (-9.8, B + 3.0), f"Glass on down to the footing, {bs['wall_cg_in']:g} in below {bs['z_thick']:g} ft,\nwrapped on the footing's toe: footing psi {bs['psi_outer']:.3f} W/mK\n(grade line {gd['psi']:.3f}; stopped at grade: {gd['psi_stopped']:.2f})"), ((-tw + .2, g_ + .3), (-9.8, g_ + 4.5), "Skin on its plinth course on the rock"),
                         ((4.0, B - 1.4), (3.0, B + 1.6), f"{bs['slab_cg_in']:g} in glass under the floor on drained gravel\nfloor edge {bs['t_floor_edge']:.1f} C; the footing stays stone on rock"),
                         ((.5, B + 2), (1.0, B - 3.0), "Basement wall, sandstone"), ((-6, rk - .8), (-9.8, B - 4.3), "Rock")):
        v.note(tip, at, txt, .085)
    # tables
    U = lambda q: f"{q:.3f}"
    rows = [["Wall", f"sandstone {ts * 12:.0f} in | glass {W_['cavity'] - W_['drain']:g} in | gap {inch(W_['drain'])} | granite {W_['t']:g} in", U(w["U0"]), U(w["dU_gaps"]), U(w["dU_ties"]), U(w["U"])],
            ["Roof", f"plank {R_['plank_in']:g} in | glass {R_['cg_in']:g} in | cavity {R_['cavity_in']:g} in | granite {R_['granite_in']:g} in", U(rf["U0"]), U(rf["dU_gaps"]), U(rf["dU_struts"]), U(rf["U"])]]
    yb = sh.table(17.6, 11.8, ["", "Build-up, room side out", "U0", "air gaps", "ties, struts", "U W/m2K"], rows, [.6, 3.7, .6, .65, .75, .7], h=.095, title="BUILD-UPS (ISO 6946; the granite beyond the drained gap ignored)", rh=.21)
    T = [["Wall field", "-", f"{w['t_si']:.1f} C", f"{100 * w['rh_max_still']:.0f}%"], ["Window jamb (4)", f"{wi['psi']:.3f}", f"{wi['t_jamb']:.1f} C", f"{100 * wi['rh_max']:.0f}%"], ["Window glass, U 0.8", "-", f"{wi['t_glass']:.1f} C", f"{100 * wi['rh_glass_still']:.0f}%"],
         ["Pier (2, 3), without struts", f"{pr['psi']:.3f}", f"{pr['t_min']:.1f} C", f"{100 * pr['rh_max']:.0f}%"], ["Outside corner", f"{co['psi']:.3f}", f"{co['t_min']:.1f} C", f"{100 * co['rh_max']:.0f}%"],
         ["Grade line (6)", f"{gd['psi']:.3f}", f"{gd['t_min']:.1f} C", f"{100 * gd['rh_max']:.0f}%"], [f"Pier struts and bond, a frame pier ({st['total']:.0f} W/K in all)", f"{st['per_pier']:.2f} W/K", "-", "-"], [f"Eave: warm plank row cut back {ev['break_in']:g} in (run on: {ev['psi_run_on']:.2f})", f"{ev['psi']:.3f}", f"{ev['t_min']:.1f} C", f"{100 * ev['rh_max']:.0f}%"],
         [f"Eave over the hall, cut back {ev['break_hall_in']:g} in", f"{ev['psi_hall']:.3f}", f"{ev['t_min_hall']:.1f} C", "-"], ["Outer wall footing, stone on rock", f"{bs['psi_outer']:.3f}", f"{bs['t_floor_edge']:.1f} C", "-"], ["Cross-wall footing (both sides)", f"{bs['psi_cross']:.3f}", f"{bs['t_floor_cross']:.1f} C", "-"], ["Roof planks, still air", "-", f"{rf['t_si_still']:.1f} C", f"{100 * rf['rh_max_still']:.0f}%"]]
    yb = sh.table(17.6, yb - .35, [f"At {E['t_out']} C outdoors, 21 C in", "psi W/mK", "Coldest face", "RH limit"], T, [3.0, 1.0, 1.2, 1.8], h=.095, title=f"BRIDGES AND RH LIMITS (set point {100 * E['rh_in']:.0f}%)", rh=.21)
    T = [["Wall tie WT, neck", f"{tz['sigma_t']:.2f} / {tz['sigma_t_one']:.2f} MPa", f"{tz['limit_t']:.2f} MPa"], ["Wall tie, lug on the nib", f"{tz['lug_bearing']:.2f} / {tz['lug_bearing_one']:.2f} MPa", f"{tz['limit_lug']:.1f} MPa"],
         ["Roof strut RT, bearing", f"{rs['sigma']:.2f} MPa", f"{rs['limit']:.1f} MPa"], ["Climbing strut PZ, hook tension", f"neck {zq['neck']:.0f}, nib {zq['nib']:.0f} kN", f"foot {zq['T']:.1f} kN"], ["Skin bar weight from face / land", f"{sk['cg_n_in']:.2f} in", f"{sk['land_in']:g} in"]]
    sh.table(17.6, yb - .35, ["Part (two ties / one missing)", "Demand", "Limit"], T, [3.0, 2.0, 2.0], h=.095, title="TIES AND STRUTS", rh=.21)
    sh.ptext(26.0, 9.6, "NOTES", .14, bold=True)
    sh.ptext(26.0, 9.3, "\n".join([
        "1. " + RISK,
        f"2. Owner, 2026-12-18 (concept A, docs/research/insulated_interlock.md): no lining. The sandstone is the warm inner leaf, bare in the hall, entry and rec room on every wall; drywall rooms keep a {inch(h.fin * 12)} service layer.",
        f"3. No stone crosses the glass but the wall ties, the pier struts and the roof struts. The pier struts are stone, not load-bearing glass: the glass's creep under load over centuries is unknown. The climbing struts, one pair a course on {len(h.p['pier']['struts']['PZ'])} courses from {min(h.p['pier']['struts']['PZ'])} to {max(h.p['pier']['struts']['PZ'])} (none under a lintel), are hooked at both ends and bond the rib to the pier (S-301); no steel crosses the glass.",
        "4. Windows and doors sit in the plane of the glass; the sandstone inside them is a deep, bare reveal. Granite sills and heads stop in the glass; the sandstone has its own sill course and lintel.",
        f"5. Construction moisture: about {dr['kg_m2']:.0f} kg/m2 in the sandstone dries only to the room. Dehumidify the first winters.",
        f"6. Eave break (2026-12-19): the warm plank row over each long wall is cut back {ev['break_in']:g} in ({ev['break_hall_in']:g} in over the hall) at the line of the wall glass and the joint filled with glass; stone only, the warm row on the sandstone and the ribs, the cold row on the skin and piers. The verges and the 3-D corners stay open items: calculation report, section 8.",
        f"7. Roof U {rf['U']:.3f} meets the prescriptive {rf['U_nbc']:.2f} outright. Whole-house, every bridge counted (footings stone on rock): {to['UA_prop']:.0f} W/K against {to['UA_ref']:.0f} W/K for the prescriptive reference with a bare floor ({'pass' if to['UA_prop'] <= to['UA_ref'] else 'FAIL'}, {100 * to['margin'] / to['UA_ref']:+.1f}%). "
        f"Design heat load about {to['load']['total'] / 1000:.0f} kW at {to['load']['t_heat']} C. A DESIGN-STAGE ESTIMATE, not a certified SB-12 model."]), .1, wrap=70)
    return sh


def wall_opening_rect_(h, o):
    from .arch import wall_opening_rect; return wall_opening_rect(h, o)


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
    from .. import heater as HT_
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
    strips = [sg.box(-3.75, -3.75, L + 3.75, 1.25), sg.box(-3.75, D - 1.25, L + 3.75, D + 3.75)] + [sg.box(p, 1.25, q, D - 1.25) for p, q in ((-3.75, 1.25), (W_ + 1 - f["cross_width"] / 2, W_ + 1 + f["cross_width"] / 2), (b + 1 - f["cross_width"] / 2, b + 1 + f["cross_width"] / 2), (L - 1.25, L + 3.75))]
    v.poly(unary_union(strips), "grey", "hidden"); v.poly(gr, "granite", "edge"); v.poly(ss, "sandstone", "cut")
    from ..pieces import pier_footings
    for p, q in zip(h.piers, pier_footings(h)):
        y0, y1 = sorted((p[4], p[5])); v.rect(q[0] / 12, q[1] / 12, q[2] / 12, q[3] / 12, "grey", "hidden"); v.rect(p[2], y0, p[3], y1, "granite", "cut")
    for g in F:
        if not HT_.under_ring(g, D / 2): v.rect(g - 1.5, D / 2 - 1.5, g + 1.5, D / 2 + 1.5, "grey", "hidden"); post(v, g, D / 2)
    hc = sg.Point(HT_.C)                                                  # the heater: its ring beam (dashed) on the round wall and the hearth pier, all on the rock
    for r_ in (HT_.BASIN["ring"][0], HT_.BASIN["ledge"][1]): v.line(list(hc.buffer(r_, 96).exterior.coords), "hidden", lw=.5)
    v.poly(HT_.ring_plan(HT_.ROUND["floor"] + .5), "sandstone", "cut"); v.rect(*HT_.HEARTH_PIER, "sandstone", "cut")
    v.text(HT_.C[0], HT_.C[1] - HT_.BASIN["ledge"][1] - .9, f"HEATER: RING BEAM ON A ROUND STONE WALL + HEARTH PIER, ON ROCK AT {ftin(HT_.PIER_FOOT)} (A-503)", .085, bold=True, bg=True)
    yd0, yd1 = -21.0, D + 13.0                                            # clear of the pier footings
    v.line([(-5.6, yd1), (-5.6, yd0), (L + 5.6, yd0), (L + 5.6, yd1), (-5.6, yd1)], "water", ls="--"); v.text(L / 2 - 20, yd0 - .9, "PERIMETER DRAIN, 1% TO OUTLET", .1, color="#1668c7", bg=True)
    v.dim((-3.75, D * .3), (1.25, D * .3), D * .3 + 1.6, h=.09, metric=False); v.dim((W_ + 1 - f["cross_width"] / 2, D * .3), (W_ + 1 + f["cross_width"] / 2, D * .3), D * .3 + 1.6, h=.09, metric=False); v.dim((F[0] - 1.5, D / 2 + 2.4), (F[0] + 1.5, D / 2 + 2.4), D / 2 + 3.2, h=.085, metric=False)
    for x in (W_ / 2, L - W_ / 2): v.text(x, D * .72, f"STRIP FOOTING UNDERSIDE {ftin(-18)}\nON SOUND ROCK", .11, bold=True, bg=True)
    hp = [p for p in h.piers if p[1] == "S"]; gx = max(zip(hp[:-1], hp[1:]), key=lambda q: q[1][2] - q[0][3]); v.text((gx[0][3] + gx[1][2]) / 2, -t_(h) - 8, f"PIER FOOTINGS\nON ROCK BENCH\nAT {ftin(-4.5)}", .09, bold=True, bg=True); v.text((F[0] + F[2]) / 2, D / 2 + 3.2, "GRANITE PADS UNDER MID-DEPTH POSTS", .09, bg=True)
    fin(v, False)
    sh.side_notes([f"1. Strip footings: granite blocks {ftin(f['thickness'])} thick, {ftin(f['wall_width'])} wide, underside {ftin(-18)} on sound rock, cleaned and levelled with about {h.p['bedding']['pad_mm']} mm of hot-mixed quicklime, metakaolin and crushed granite (no Portland cement). Two rows under all four outside walls; under the two cross walls single blocks {ftin(f['cross_width'])} long laid ACROSS the wall, so no joint runs under it.",
        f"2. Pier footings: {ftin(-4.5)} to {ftin(-2.52)}, single blocks {ftin(f['pier_width'])} x 2'-6\" laid ACROSS the pier, one to a row, from its back to 1'-6\" past its nose. Never two blocks side by side: the joint would fall under the load.", "3. Pier footings sit beside the basement cut. Keep the rock bench intact. If joints dip toward the cut, take piers down to basement level.",
        "4. No columns in the walls (2026-12-22): the jambs at every frame are solid 36 in stone from the footing to the rib, and the floor beams sit in pockets in them.", f"5. Mid-depth C1 posts (y = {ftin(D / 2)}) bear on 3 ft square granite pads.",
        f"6. ROCK: ASSUMED to carry {h.p['rock_bearing_kpa']} kPa, earthquake included. If the stones' friction proves as low as 0.5 the rock must carry {h.p['rock_quake_poor_kpa']} kPa. Geotechnical engineer to prove both.",
        f"7. Heater (A-503): a {ftin(HT_.HEARTH_PIER[2] - HT_.HEARTH_PIER[0])} square sandstone hearth pier and a round sandstone wall {ftin(HT_.ROUND['r1'] - HT_.ROUND['r0'])} thick ({ftin(2 * HT_.ROUND['r0'])} inside, two {ftin(2 * HT_.ROUND['R'])} voussoir arches), through the basement floor to the rock at {ftin(HT_.PIER_FOOT)}, carry the pit's stone ring beam ({ftin(2 * HT_.BASIN['ring'][0])} to {ftin(2 * HT_.BASIN['ledge'][1])} across, dashed). No C1 post under the pit."]); out.append(sh)
    # ---- S-102 main floor
    sh, v, ss, gr = base("S-102", "Main floor framing", "Main floor framing plan (B2 at -1'-2\")", 4.0)
    SP = [x for x in h.stairs if x.get("style") == "fins"]; WL = lambda: [sg.Point(x["c"]).buffer(x["well"], 64) for x in SP]; HH = unary_union(WL() + [sg.Point(HT_.C).buffer(HT_.PIT["r_rim"], 96)])   # and the heater's pit
    xs = sorted(set([0, W_, a, b, L - W_, L] + F))
    for p, q in zip(xs[:-1], xs[1:]):
        if q - p > 1: joists(v, p, q, h.fin, D - h.fin, "x", hole=HH)
    v.poly(gr, "granite", "edge"); v.poly(ss, "sandstone", "cut")
    for g in F:
        st_ = HT_.beam_stops(g)
        if st_: beam(v, g, -.9, st_[0], "B2", D * .12); v.line([(g, st_[1]), (g, D + .9)], "steel", lw=3.0)      # the hall beams at the pit stop on the ring beam's ledge
        else: beam(v, g, -.9, D + .9, "B2", D * .28)
        if not HT_.under_ring(g, D / 2): post(v, g, D / 2)
    hc = sg.Point(HT_.C); v.poly(hc.buffer(HT_.PIT["r_rim"], 96), "white", "cut", lw=.8); v.line(list(hc.buffer(HT_.BASIN["ledge"][1], 96).exterior.coords), "hidden", lw=.5)
    v.text(HT_.C[0], HT_.C[1], f"HEATER PIT\n{ftin(2 * HT_.PIT['r_rim'])} ACROSS\n(A-503)", .085, bold=True, bg=True)
    for w_ in WL(): hole(v, w_, "SPIRAL\nSTAIR WELL")
    fin(v)
    bs_ = {g: HT_.beam_stops(g) for g in HL if HT_.beam_stops(g)}; ys_ = min(b[0] for b in bs_.values()) if bs_ else 0; yn_ = max(b[1] for b in bs_.values()) if bs_ else 0
    sh.side_notes([f"1. B2 at every frame line, its ends in pockets of the stone jambs, with a C1 post at mid-depth in the basement, so each span is {ftin(D / 2)}. "
        + (f"At the heater's pit (grids {', '.join(str(h.grid.index(g) + 1) for g in bs_)}) the B2 stop on the outer ledge of its stone ring beam ({ftin(HT_.BASIN['ledge'][1] - HT_.BASIN['ring'][1])} wide) at y = {ftin(ys_)} and {ftin(yn_)}, "
           f"on 1/8 in duplex shims, and need no post: wall face to ledge {ftin(ys_)}, ledge to the north wall {ftin(D - yn_)}. The joists stop on the ledge round the pit." if bs_ else ""),
        "2. Deck between beams: 3 in granite flags on duplex trays in the hall, kitchen and wet rooms; joists at 16 in with subfloor elsewhere. Joists span frame to frame (east-west).",
        "3. Ring each spiral stair well with a curved galvanized I curb (B2 section) hung from B2 (at grids 6 and 7 the B2 web runs on past the well, its flange on that side coped to it: never cut the web). The service stair's opening is gone: the floor is whole over the pantry.", f"4. Isolate every steel-to-stone bearing with a 1/8 in duplex shim pack. Leave {h.p['fire']['beam_gap_in']:g} in free behind every beam end, never packed: in a house fire a beam grows about 5 in before it sags, and must not push the wall.",
        "5. Posts and pads are in the basement partitions and the unfinished areas; keep them clear of the theater seating."]); out.append(sh)
    # ---- S-103 second floor
    sh, v, ss, gr = base("S-103", "Second floor framing", "Second floor framing plan (B1 and G1 at 12'-9\")", 18.0)
    for p, q in zip([0] + WG[:3], WG[:3] + [W_]): joists(v, p, q, h.fin, D - h.fin, "x")
    for p, q in zip([L - W_] + WG[3:], WG[3:] + [L]): joists(v, p, q, h.fin, D - h.fin, "x")
    joists(v, hx0, hx0 + gw, h.fin, by0, "x"); joists(v, hx1 - gw, hx1, h.fin, by0, "x"); joists(v, hx0 + gw, hx1 - gw, by0, by1, "y")
    WLs = h.window_landings
    for l in WLs:                                                         # the window landings: joists north-south, header to landing beam, and through the reveal
        x0_, x1_ = sorted((l["leg"], l["rib"])); joists(v, x0_, x1_, l["reveal"][1], l["depth"], "y"); joists(v, *((l["bay"][0], x0_) if l["side"] == 0 else (x1_, l["bay"][1])), l["reveal"][1], 0, "y")
    v.poly(gr, "granite", "edge"); v.poly(ss, "sandstone", "cut")
    for g in WG: beam(v, g, -.9, D + .9, "B1", D * .28); post(v, g, D / 2)
    v.line([(a - .6, by1), (b + .6, by1)], "steel", lw=3.0)
    v.text(L / 2, by1 + .9, "G1 BRIDGE GIRDERS, WALL TO WALL", .1, color=INK, bold=True, bg=True)
    from .. import heater as HTq                                          # the oculus round the heater: the south girder stops on a boxed ring curb; boxed arc, three radials, four ties
    LQ = HTq.LANDING; cq, rq = HTq.C, LQ["well"] + .3; Rq = LQ["r"] - .38; arcq = lambda r_, a0, a1: [(cq[0] + r_ * math.cos(math.radians(a0 + (a1 - a0) * i / 48)), cq[1] + r_ * math.sin(math.radians(a0 + (a1 - a0) * i / 48))) for i in range(49)]
    yq = D / 2 - 2.75; eq_, er_ = (math.sqrt(q_ ** 2 - (yq - cq[1]) ** 2) for q_ in (rq, Rq)); v.poly(sg.Point(cq).buffer(rq - .3, 64), "white", "light"); v.line(arcq(rq, 0, 360), "steel", lw=3.0); a_q = math.degrees(math.asin((yq - cq[1]) / Rq)); v.line(arcq(Rq, 180 - a_q, 360 + a_q), "steel", lw=2.6)
    for x0_, x1_ in ((a - .6, cq[0] - eq_), (cq[0] + eq_, b + .6)): v.line([(x0_, by0), (x1_, by0)], "steel", lw=3.0)
    for tq in (225, 270, 315): v.line([(cq[0] + r_ * math.cos(math.radians(tq)), cq[1] + r_ * math.sin(math.radians(tq))) for r_ in (rq, Rq)], "steel", lw=2.0)
    for x_ in (cq[0] - er_, cq[0] - eq_, cq[0] + eq_, cq[0] + er_): v.line([(x_, yq), (x_, yq + 5.5)], "steel", lw=2.4)
    ge = h.gallery_girder_end; joists(v, hx0, hx0 + gw, by1, tip, "x", hole=unary_union(WL())); joists(v, hx1 - gw, hx1, by1, tip, "x", hole=unary_union(WL()))
    for x, l in zip((hx0 + gw, hx1 - gw), WLs): v.line([(x, l["header"]), (x, ge)], "steel", lw=3.0); v.text(x + (.7 if x < L / 2 else -.7), 12, "G1 GALLERY EDGE GIRDER", .09, rot=90, color=INK, bold=True, bg=True)
    for l in WLs:                                                         # header across the reveal (seat angles on both jambs), landing beam off the cross wall, edge member
        v.line([(l["bay"][0], l["header"]), (l["bay"][1], l["header"])], "steel", lw=2.6); v.line([(l["wall"], l["beam"]), (l["edge"], l["beam"])], "steel", lw=2.6); v.line([(l["edge"], l["header"]), (l["edge"], l["beam"])], "steel", lw=2.6)
        s_ = 1 if l["side"] == 0 else -1; v.text(sum(l["bay"]) / 2, l["header"] - 1.9, "G1 HEADER", .075, color=INK, bold=True, bg=True)
        v.text((l["wall"] + l["edge"]) / 2 + s_ * 1.5, l["beam"] + .75, "G1 LANDING BEAM", .07, color=INK, bold=True, bg=True)
    for l in h.stair_landings:                                            # the stair landings (H walkway, 2026-12-20): two landing beams off the cross wall, over the
        x0_, x1_ = sorted((l["leg"], l["edge"])); joists(v, x0_, x1_, l["y0"], l["meet"], "y", hole=unary_union(WL()))   # girder, cantilevered to the edge member
        for y in l["beams"]: v.line([(l["wall"], y), (l["member"], y)], "steel", lw=2.4)
        v.line([(l["member"], l["beams"][0]), (l["member"], l["beams"][1])], "steel", lw=2.4)
        v.text((l["wall"] + l["member"]) / 2, l["y0"] - .8, "G1 STAIR LANDING BEAMS", .07, color=INK, bold=True, bg=True)
    for w_ in WL(): v.poly(w_, "white", "cut", lw=.8)
    v.poly(open_to_below(h), "open", "light", hatch=True); v.text(L / 2, 12, "OPEN TO HALL BELOW", .14, bold=True, bg=True); v.text(L / 2, by1 + 12, "OPEN TO ENTRY BELOW", .11, bold=True, bg=True)
    for x_ in SP: v.text(*x_["c"], "SPIRAL\nSTAIR WELL", .09, bold=True, color=INK)
    A01 = next(o for o in h.openings if o.id == "A01"); xl = b + 1.0
    for dx in (-.35, .35): v.line([(xl + dx, A01.c - A01.w / 2 - 1.5), (xl + dx, A01.c + A01.w / 2 + 1.5)], "steel", lw=2.2)
    v.text(xl + 1.6, A01.c, "L1 PAIR OVER ARCH A01", .09, rot=90, color=INK, bold=True, bg=True)
    fin(v)
    sh.side_notes([f"1. Wings: B1 at every wing frame line on a C1 post at mid-depth, in the party wall between the north and south suites. Spans {ftin(D / 2)}.",
        f"2. H gallery: two G1 edge girders run from the window-landing headers to the bridge, {ftin(gw)} from the cross walls; two G1 bridge girders span wall to wall at y = {ftin(by0)} and {ftin(by1)}. Galleries and bridge are joisted between girder and wall. The south girder stops at the heater's oculus: its moment goes round a ring curb boxed with {HTq.CURB_BOX:g} mm side plates; the landing's edge girder is boxed too, and four G1 ties, ends welded for full moment, join the two bridge girders beside the ring.",
        f"2a. Window landings ({ftin(h.WINDOW_LANDING)} deep, each the full width of its glass bay, open edge on the face of the rib pier): a G1 header spans the reveal jamb to jamb on the frame line (y = {ftin(WLs[0]['header'])}), on duplex seat angles fixed to the sandstone jambs with two undercut anchors each; it carries the gallery girder and the edge member. "
        f"A G1 landing beam at y = {ftin(WLs[0]['beam'])} runs from a seat angle on the cross wall over the gallery girder (moment splice) and cantilevers {ftin(abs(WLs[0]['edge'] - (hx0 + gw - h.EDGE_IN)))} to the edge member. The steel only bears on the stone; no stone relies on it (calculation report). The big window's glass is the guard where the floor meets it: laminated, designed for guard loads (ASSUMED, to confirm).",
        f"3. H walkway (2026-12-20): the gallery edge girders run on, continuous over the north bridge girder, and cantilever {ftin(h.gallery_girder_end - by1)} to y = {ftin(h.gallery_girder_end)}, clear of the spiral wells. Each stair landing: two G1 landing beams (y = {ftin(h.stair_landings[0]['beams'][0])} and {ftin(h.stair_landings[0]['beams'][1])}) from seat angles on the cross wall over the girder (the north one on its end), cantilevered {ftin(h.stair_landings[0]['member'] - (hx0 + gw - h.EDGE_IN))} to a G1 edge member under the rib-plane edge; the deck round the well and to the leg's tip cantilevers on its joists past the north beam. No post: the view from the front door to the heater stays open. The glass guard shoes bolt through the deck edges (calculation report).", f"4. L1 pair carries the stone over arch A01 ({ftin(A01.w)} wide) between the great hall and the kitchen.",
        "5. Joists at 16 in, replaceable, hung between beam flanges. Each wing and hall floor is strapped to the gables and cross walls it meets (about 72 stainless straps in all, S-106).", "6. Hall frames (grids " + ", ".join(str(h.grid.index(g) + 1) for g in HL) + ") have no second floor beam: the hall is open to " + ftin(h.lv["hall_ceiling"]) + "."]); out.append(sh)
    # ---- S-104 attic floor
    sh, v, ss, gr = base("S-104", "Attic floor framing", "Attic floor framing plan", h.lv["attic"] + 4)
    H3 = unary_union(WL())
    for p, q in zip([0] + WG[:3], WG[:3] + [W_]): joists(v, p, q, h.fin, D - h.fin, "x")
    for p, q in zip([L - W_] + WG[3:], WG[3:] + [L]): joists(v, p, q, h.fin, D - h.fin, "x")
    for p, q in zip([a] + HL, HL + [b]): joists(v, p, q, h.fin, D - h.fin, "x", hole=H3)
    v.poly(gr, "granite", "edge"); v.poly(ss, "sandstone", "cut")
    a_ = ST.attic_seat(h)[1] / 12
    for g in WG: beam(v, g, a_, D - a_, "B1", D * .28); post(v, g, D / 2)
    for g in HL: beam(v, g, a_, D - a_, "T1", D * .28, lw=4.0)
    for w_ in WL(): hole(v, w_, "SPIRAL\nSTAIR WELL")
    fin(v)
    sh.side_notes([f"1. Hall: T1 at grids " + ", ".join(str(h.grid.index(g) + 1) for g in HL) + f", rib to rib ({ftin(D - 2 * a_)}) with no intermediate support, at {ftin(h.lv['attic'] - .9)}, its ends in notches of the rib springers (RS14 to RS16), 1 in clear at the sides, {h.p['fire']['beam_gap_in']:g} in at the end, on duplex seat plates. Round the flue: two T1 trimmers and two G1 headers.",
        f"2. Wings: B1 at {ftin(h.lv['attic'] - 1.25)} on C1 posts at mid-depth, as on the second floor.", "3. Each spiral stair well is ringed by a curved galvanized I curb (T1 section) hung from the hall T1 (the T1 web runs on past the well, one flange coped to it: never cut the web) and from trimmers off the cross wall.",
        "4. No steel above this floor: the rafters, their columns and the tie bars that crossed the attic rooms are gone (owner, 2026-12-22).",
        "5. Rib haunches stand in the attic rooms between floor and roof planks; floor framing stops 1/2 in clear of the rib faces."]); out.append(sh)
    # ---- S-105 roof
    sh, v, ss, gr = base("S-105", "Roof framing", "Roof framing plan: ribs and planks", 30.0); v.poly(roof_outline(h), "none", "hidden")
    plank = lambda p: p.kind in ("sandstone_plank", "granite_plank")      # the planks as the model sets them, seen from above
    KD.draw(v, KD.seen(h, KD.view(h, "z"), plank), "beyond", "joint", lw=.3, z=1, hatch=False)
    S_, G_ = stone_polys(h, 30); v.poly(S_, "sandstone", "cut")
    for p in h.piers: v.rect(p[2], p[4], p[3], p[5], "granite", "light", hatch=False)
    for g in F: v.rect(g - 1.5, 0, g + 1.5, D, "sandstone", "edge"); v.text(g - .3, D * .3, "RIB 36 IN", .08, rot=90, color=INK, bold=True, bg=True)
    v.line([(-5.5, D / 2), (L + 5.5, D / 2)], "cut", lw=1.6); v.text(L / 2, D / 2 + .8, "RIDGE", .1, bold=True, bg=True)
    fin(v)
    sh.side_notes([f"1. At every frame: one solid sandstone rib, {2 * h.p['rib']['leaf_in']:.0f} in wide, a pointed arch from wall to wall. It carries the roof on its own: no rafters, ties or columns (owner, 2026-12-22). How the roof locks together, and the order of work: S-106.",
        f"2. Sandstone roof planks (drawn as set by the model), {h.p['roof']['plank_in']:.0f} in thick ({ST.Joint(h, 'roof').plank_hall:g} in over the hall), one roof course ({ST.Joint(h, 'roof').course:.2f} in) wide up the slope, span rib to rib (wing bays {ftin(h.bays[0])}, hall bays {ftin(h.bays[1])}). The first plank of each bay is granite (eave). Ends meet on the middle of the rib.",
        f"3. Each plank end sits on a level seat sawn in a rib wedge ({ST.Joint(h, 'roof').seat[0]:g} in deep), so nothing relies on friction to stay on the slope. See ST-105.",
        "4. Gables and cross walls carry planks directly.", f"5. Granite roof bars over the planks: {KD.bar_words(h)}; courses of {ST.Joint(h, 'roof').course:.2f} in on the slope, sawn side lap. They are {KD.TONE}. See ST-101 to ST-103."]); out.append(sh)
    out.append(stone_roof(h, proj)); return out


def stone_roof(h, proj):
    """S-106: the parts that lock the stone roof together, from the kit, and the order of building it."""
    sh = Sheet("S-106", "Stone roof: how it locks together", proj); K = KD.model(h).K; R = K.R; n = KD.counts(h); D_ = h.p["deck"]; A = checks.allstone(h); q = R.u["strip"]; bay = ST.roof_bars(h) == "bay"; sk = checks.shake_result(A, bay)
    kit = lambda c: ST.to_trimesh(K.solid(c).transform(ST.SWAP)); c_ = lambda *k: sum(n[i] for i in k if i in n)
    T = [("P108", "Plank with its grooves", 1, f"Two grooves in each bed for the keys, just clear of the ribs where a plank bends least; one in each end for a tongue. All sawn straight through."),
         ("DK", "Deck key", 3, f"Granite dovetail wedge, {D_['key']['end']:g} in at the ends, {D_['key']['waist']:g} at the waist, {D_['key']['z'][1] - D_['key']['z'][0]:g} high. Dropped in from above and driven tight. {c_('DK', 'DK4', 'DK1'):,} set."),
         ("DT", "Deck tongue", 3, f"Level granite wedge in the ends of two planks on one rib, {D_['tongue']['h']:g} in high. Slid in from the uphill side before the next course. {c_('DT'):,} set."),
         ("RTA" if bay else "RTu", f"Leaning plate {'RTA' if bay else 'RTu'}", 2, f"Granite, {inch(R.strut, 16)} x {inch(R.plate_w)}, leaning up the slope. Its partner {'RTB' if bay else 'RTd'} leans down. {'A pair of each under every bay-long bar, one pair at each end' if bay else 'Every bar stands on one of each'}, so no shaking tips both. {c_('RTu', 'RTd', 'RTr', 'RTA', 'RTB'):,} set."),
         ("RB", "Side-joint strip", 2, f"Loose granite, {inch(q['t'])} thick, in a kerf of each bar behind the lap: a second line against rain, and the stop that keeps the bars on their plates. {c_('RB', 'RBr', 'RBD'):,} set."),
         ("RDv54L", "Verge bar, two courses", .6, "Two courses in one stone with its leg over the plank ends, standing on plates like its neighbours.") if bay else ("RJLv", "Verge bar, 54 in", .6, "One and a half bars in one piece with its leg over the plank ends. It replaces the half bar at the gables, which had one plate to stand on.")]
    for i, (code, name, sc, txt) in enumerate(T):
        m = kit(code); m.apply_scale(sc); x, y = .9 + (i % 3) * 6.4, 17.2 - (i // 3) * 6.4; iso(sh, m, (x, y + 1.1), (6.0, 4.6), f"{code}  {name.upper()}" + (f"  (x{sc:g})" if sc > 1 else ""), az=-38, el=28)
        sh.ptext(x + 3.0, y + .75, f"{txt}\n{K.solid(code).volume() * .0254 ** 3 * (2700 if K.types[code]['mat'].startswith('granite') else 2345):,.0f} kg", .13, ha="center", wrap=62)
    w = A["wall"]; g = A["gravity"]; mu = h.p["friction"]["stone_stone"]
    sh.ptext(20.6, 22.9, "HOW IT WORKS", .16, bold=True)
    y = sh.ptext(20.6, 22.5, "\n".join([
        f"1. Gravity needs no key: every plank sits on level seats and every rib is an arch. The stone stands down to a friction of {max(v['friction'] for k in g.values() for v in k.values()):.2f}; {mu:g} is assumed.",
        f"2. In an earthquake along the ribs (north-south) a rib alone would start to rock. The planks, keyed along their beds and tongued at their ends, act as one plate a slope and carry the push, up to {max(q[0] for v in A['rib'].values() for q in v['hand_over'])} kN a rib, to the cross walls and gables.",
        f"3. The weakest wall is the east cross wall pushed south: it stands {min(w['CE']['0.6']['with_pier']):.2f} times the design earthquake, {min(w['CE']['0.5']['with_pier']):.2f} if friction is only 0.5, and both count the granite pier behind it.",
        f"4. The roof bars were shaken with 16 earthquakes" + (", 5 of them over the hall too," if bay else "") + " in a 3-D model: " + (f"no plate fell at the design level or at {2.1:g} times it. They moved {sk['1.0']['max_mm']:.0f} and {sk['2.1']['max_mm']:.0f} mm at most." if all(s in sk and not sk[s]["fallen"] for s in ("1.0", "2.1")) else "NOT SHOWN for these bars (calculation report).")]), .155, wrap=78)
    sh.ptext(20.6, 15.6, "THE STONE DEPENDS ON THESE", .16, bold=True)
    sh.ptext(20.6, 15.2, "\n".join([
        f"A. Friction of the sawn stone MEASURED, wet and dusty, at {mu:g} or more.", "B. Every key and tongue driven tight. Loose ones do nothing until the roof has already moved an inch.",
        "C. Upright joints beside the rib jambs, both long walls, packed solid with lime mortar.", "D. The level pier struts (PS) behind the east cross wall packed tight, so its south pier helps it.",
        "E. Every ring stone sounded for seams before it is set: there is no steel to catch a rib that loses one.", "F. Gables strapped to each floor (S-201). When the straps are gone the gables rock but do not fall.",
        "G. Sprinklers in the attic.", "H. A structural engineer accepts dry stone with no ductility, and the factor of 1.5 on the roof."] + (["J. Every roof plate's foot set in a fresh 4 mm bed of the house's lime mix in the plank's rebate, the bar lowered while it is soft, so that all its plates carry. The head stays dry."] if bay else [])), .155, wrap=78)
    sh.ptext(.9, 9.9, "ORDER OF WORK", .16, bold=True)
    sh.ptext(.9, 9.5, "\n".join([
        "1. Walls, piers and floors up to the attic. Floor beams go into their pockets as the jambs rise. Attic floor boarded: it is the working deck.",
        "2. Springers RS11 to RS19 on every frame. FROM RS14 UP THEY LEAN INTO THE ROOM: prop each stack to the attic floor until its ring is closed.",
        "3. Set the rolling support frame under the first rib, on rails over the hall and wing floor beams. Jack it to line. Brace it to the attic floor, NOT to the gable.",
        "4. Lay the ring stones from both sides at once, crown last. Close the crown, pack the joints, lower the jacks a quarter turn at a time, both sides together. Leave the rib braced sideways.",
        "5. Roll the frame to the next rib. When two ribs stand, lay the planks between them from the eave up: plank, tongue in its end, two keys in its bed, next plank. The planks brace the ribs: only then take the side bracing off.",
        "6. Gables rise with the planks. A free gable has raking shores on both sides: in a strong wind it stands only 15 to 22 ft above its last tie.",
        "7. When all planks of a slope are keyed: glass boards, then from the eave up and from right to left: " + (f"the plates through their slots in the boards, which hold them at their lean, each foot in fresh lime; the bar straight down from the crane while the beds are soft, nobody's hands under it (one wall of each slot is plumb); the strip in its side joint. Beside the hall's low roof the one-course bars' plates stand {h.p['roof']['bay']['step_in']:g} in further in" if bay else "two plates, the bar, the strip in its side joint") + ". Ridge last."]), .155, wrap=190)
    sh.ptext(.9, 3.9, "LATER", .16, bold=True)
    sh.ptext(.9, 3.5, "Re-roof by small patches, never a whole slope at once: with both bays beside a rib stripped on one side the rib is close to falling. A roof bar, plate, strip or glass board can be changed alone; a plank comes out upward after the bars and keys above it.", .155, wrap=190)
    return sh


def t_(h): return h.tw


def steel_rows(h):
    """Members, counts and lengths, laid out as pieces.Shell.steel."""
    P = h.p["steel_sections"]; cs = math.cos(h.pitch); D = h.D; F = h.frames; HL = h.hall_lines; WG = [g for g in F if g not in HL]; a, b = h.hall_x
    hx0, hx1, gw, by0, by1, tip = gallery(h)
    e_ = 2 * (h.p["rib"]["pocket"]["d"] - 1) / 12; a_ = 2 * ST.attic_seat(h)[1] / 12
    A01 = next(o for o in h.openings if o.id == "A01")
    M = {"C1": [(2, 12.3) for g in WG] + [(1, h.lv["basement"] * -1 - 1.6) for g in F],
         "T1": [(len(HL), D - a_)], "B1": [(len(WG), D + e_), (len(WG), D - a_)], "B2": [(len(F), D + e_)],
         "G1": [(2, b - a + 1.2), (2, tip - h.window_landings[0]["header"])] + [(1, l["bay"][1] - l["bay"][0]) for l in h.window_landings] + [(1, abs(l["edge"] - l["wall"])) for l in h.window_landings] + [(1, l["beam"] - l["header"]) for l in h.window_landings], "L1": [(2, A01.w + 3)], "M1": [(2 * len(h.glass_bays), h.glass["z1"] - h.glass["z0"])]}
    rows = []; tot = 0
    for k, lst in M.items():
        v = P[k]; s = checks.section(v); n = sum(q for q, _ in lst); w = sum(q * l for q, l in lst) * .3048 * s["kg_m"] / 1000; tot += w
        ls = sorted(set(round(l, 1) for _, l in lst)); lt = ", ".join(ftin(l) for l in ls[:3]) + (" ..." if len(ls) > 3 else "")
        rows.append([k, v["use"], f"{v['d']} x {v['b']} x {v['tf']} x {v['tw']}", f"{s['kg_m']:.0f}", f"{s['I'] * 1e12 / 1e6:,.0f}", str(n), lt, f"{w:.1f}"])
    return rows, tot


def steel(h, proj):
    sh = Sheet("S-201", "Steel schedule and connections", proj); P = h.p["steel_sections"]
    rows, tot = steel_rows(h)
    y = sh.table(1.1, 22.8, ["Mark", "Use", "d x b x tf x tw (mm)", "kg/m", "I (10^6 mm4)", "No.", "Length", "Tonnes"], rows, [.8, 5.2, 3.2, .8, 1.4, .7, 2.2, 1.0], h=.115, title="STEEL SCHEDULE (floors only since 2026-12-22. Galvanized 350W: T1, B1, B2, G1, C1 at mid-depth; duplex 2205: L1, M1)", rh=.28)
    sh.ptext(1.1, y - .15, f"Total about {tot:.0f} tonnes before connections, stair stringers, guards and trays.", .13, bold=True)
    s = .085
    a = View(sh, "Beam end in its pocket, plan", (16.9, 12.4), (7.0, 7.6), (-14, -28), .2, "about 2 3/8\" = 1'-0\"", unit="in"); k_ = h.p["rib"]["pocket"]; w_ = k_["w"]; bw = P["B1"]["b"] / 25.4
    a.poly([(-14, 0), (-w_ / 2, 0), (-w_ / 2, -k_["d"]), (w_ / 2, -k_["d"]), (w_ / 2, 0), (18, 0), (18, -24), (-14, -24)], "sandstone", "cut"); ge_ = h.p["fire"]["beam_gap_in"]; a.rect(-bw / 2, -k_["d"] + ge_, bw / 2, 9, "steel", "steel"); a.rect(-bw / 2 - .4, -k_["d"] + ge_, bw / 2 + .4, -k_["edge"], "none", "hidden")
    a.dim((-w_ / 2, -k_["d"]), (w_ / 2, -k_["d"]), -k_["d"] - 3, h=.1, metric=False); a.note((bw / 2 + .8, -5), (8, 5), "1 in clear at the sides, 3 in at the end:\nno rust jacks the stone, no hot beam\npushes it", .105); a.note((0, -k_["edge"] - 2), (-13, 6), "Duplex seat plate,\n1/8 in shims", .105); a.note((-10, -12), (-13, -26), "Solid 36 in jamb or rib springer", .105)
    b = View(sh, "Gable strap at a floor, section", (24.7, 12.4), (6.8, 7.6), (-26, -14), .16, "about 1 15/16\" = 1'-0\"", unit="in")
    b.rect(-24, -14, 0, 30, "sandstone", "cut"); b.rect(0, -1, 16, 0, "wood", "cut"); b.rect(0, -9, 1.5, -1, "wood", "edge"); b.rect(-10, -4.3, 16, -3.9, "steel", "steel"); b.circle((-10, -4.1), .8, "steel", "steel"); b.note((-9, -4.1), (-22, 12), "Undercut anchor in the\ngable's sandstone", .105); b.note((10, -4.1), (2, 14), f"Stainless strap to three\njoists, about 72 in the\nhouse, renewable; a weak link breaks\nat {h.p['fire']['strap_kn']:g} kN, before a falling floor\npulls the gable in", .105)
    c = View(sh, "Floor beam on mid-depth post", (1.1, 4.4), (9.0, 7.4), (-34, -40), .11, "about 1 1/4\" = 1'-0\"", unit="in"); pass
    d2 = P["B1"]["d"] / 25.4; c.rect(-34, -2 - d2, 46, -2 - d2 + 1, "steel", "steel"); c.rect(-34, -3, 46, -2, "steel", "steel"); c.rect(-.25, -2 - d2 + 1, .25, -3, "steel", "steel")
    pc = P["C1"]["d"] / 25.4; c.rect(-pc / 2, -40, pc / 2, -2 - d2, "steel", "steel"); c.rect(-6, -2 - d2 - .8, 6, -2 - d2, "steel", "steel"); c.rect(-34, -2, 46, 0, "wood", "edge")
    for xx in (-3.5, 3.5): c.circle((xx, -2 - d2 - .4), .5, "cut", "white")
    c.note((3.5, -2 - d2 - .4), (10, -33), "Cap plate, four M24 galvanized bolts,\nslotted for movement", .11); c.note((0, -36), (10, -38.5), "C1 post at mid-depth", .11); c.text(20, -2 - d2 / 2, "B1 / B2", .12, color=INK2, bold=True)
    sh.ptext(11.3, 11.4, "STEEL NOTES", .16, bold=True); sh.ptext(11.3, 11.0, "\n".join(["1. Every bolt, pin, strap, seat plate and shim that meets stone: duplex 2205 (UNS S32205), 2209 filler. Floors (T1, B1, B2, G1, mid-depth posts, curbs): CSA G40.21 350W, hot-dip galvanized, replaceable. The floor steel never touches stone or duplex: shims and 1 in clear round every beam end, so rust cannot jack a stone (the T1 flanges are cut to 10 in at each end, where they enter the notches of the rib springers); insulating washers and sleeves at every joint to duplex.", "2. Fabricate the duplex in a shop used only for stainless. Pickle and passivate after welding. Reject any iron contamination.", "3. No steel in the roof or inside the walls: everything here can be seen and changed from the rooms.", "4. Connections shown are concepts. Engineer to design welds, gussets, bolts and erection bracing.",
        "5. Fire protection: Part 9 houses do not normally need rated steel, but the engineer must confirm. Stone and drywall cover the members.", "6. Evidence for stainless in clean rural air covers decades, not millennia. 2205 pitting is negligible at that scale, but the 10,000-year figure is not proven. That is why the stone does not need it.",
        "7. Section sizes are governed by vibration and stiffness, so strength use is mostly below 70%. Counts and lengths above are taken from the model; add connections and waste."]), .13, wrap=150)
    return sh


INK2 = "#0b5c74"


def ribs(h, proj):
    from ..calcs.thrust import Arch, run as trun
    sh = Sheet("S-301", "Stone rib and pier", proj); L = checks.loads(h); s = S18; D = h.D; t = h.tw; ts = h.ts; o = h.p["roof"]["overhang"]
    res = trun(h); G = {c.item: c for c in checks.run(h)}
    tw_, th_ = h.bays
    for i, (nm, trib, sd, win, x) in enumerate(((f"Wing rib, grids " + ", ".join(str(h.grid.index(g) + 1) for g in h.frames if g not in h.hall_lines), tw_, h.p["pier"]["depth"], .35, 1.0),
                                                (f"Great hall rib, grids " + ", ".join(str(h.grid.index(g) + 1) for g in h.hall_lines), th_, h.p["pier"]["hall_depth"], .6, 16.4))):
        v = View(sh, nm, (x, 10.2), (100 * s, 84 * s), (-22, -7), s, '1/8" = 1\'-0"')
        rib = [(k * D / 64, h.rib_intrados(k * D / 64)) for k in range(65)] + [(D, h.z_plank(D)), (D / 2, h.z_plank(D / 2)), (0, h.z_plank(0))]; v.poly(rib, "sandstone", "edge", hatch=False)
        for side, d in (("S", sd), ("N", h.p["pier"]["depth"])):
            Y = (lambda q: q) if side == "S" else (lambda q: D - q)
            v.poly([(Y(0), h.lv["rock"]), (Y(0), h.z_plank(0)), (Y(-ts), h.z_plank(-ts)), (Y(-ts), h.lv["rock"])], "sandstone", "edge", hatch=False)
            pb = h.pier_back; v.poly([(Y(-pb), h.lv["rock"]), (Y(-pb), h.z_plank(-pb)), (Y(-t - d), h.z_plank(-t - d)), (Y(-t - d), h.lv["rock"])], "roof", "edge", hatch=False)
            v.poly([(Y(-ts), h.lv["rock"]), (Y(-ts), h.z_plank(-ts)), (Y(-pb), h.z_plank(-pb)), (Y(-pb), h.lv["rock"])], "insul", "edge", lw=.3)          # the cellular glass between the two leaves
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
        f"2. Under self-weight the factors are {sw[0]:.2f} (wing) and {sw[1]:.2f} (hall), above the usual target of 2 for permanent arches. The lowest factor among the cases that fit is {lo:.2f}. This is how the roof works from the first day: there is no steel in it.",
        f"3. Earthquake: a rib alone starts to rock at about {min(min(v['starts']) for k, v in checks.allstone(h)['rib'].items() if '0.6' in k):.3f} g with the roof shaken 1.5 times as hard, against {h.p['climate']['Sa02']:.3f} g asked. The deck, keyed and tongued (S-106), carries the rest to the cross walls and gables, which stand it. Friction 0.6 must be measured on the real stone.",
        f"4. Ribs: one ring, {2 * h.p['rib']['leaf_in']:.0f} in wide, of sandstone wedges with joints sawn square to the soffit, each wedge from course 16 up in two parts (24 and 12 in) with the splits staggered, so that the loss of one part does not drop the ring, on level-bedded springers in the sandstone wall; no mortar needed for stability. The haunches stand in the attic rooms. Stones on ST-105. "
        f"Two leaves (concept A, 2026-12-18): rib and sandstone wall, and the granite pier outside {ftin(h.pier_back - ts)} of cellular glass (pink). The thrust crosses the glass on granite struts at every frame pier (A-502): level struts PS and climbing struts PZ, one pair a course on most courses, hooked at both ends so they bond the leaves in tension too. The glass carries nothing; no steel crosses it.",
        f"5. Drawn thrust lines use the frame spacing of the model ({ftin(tw_)} wing, {ftin(th_)} hall). The table is from the calculation report (thrust.run), which still uses 9 ft and 12 ft; the safety factors differ by less than 0.01.",
        "6. Take the support frame down slowly and evenly: each ring settles a few millimetres as its joints close (S-106)."]), .125, wrap=215)
    return sh


# ------------------------------------------------------------ schedules, services
def schedules(h, proj):
    sh = Sheet("A-601", "Schedules", proj)
    order = {"basement": 0, "main": 1, "second": 2, "attic": 3}; R = sorted(h.rooms, key=lambda r: (order[r.level], r.id))
    from ..scene import Scene
    def floor(r):                                                            # as the scene lays them (rockhouse.scene: FLAGS)
        if r.name in ("Movie theater", "Attic bath", "Gym"): return {"Movie theater": "Carpet", "Attic bath": "Porcelain tile", "Gym": "Rubber on oak"}[r.name]
        if r.finish != "finished" or r.name in Scene.FLAGS: return "Granite flags" if r.level in ("basement", "main") or r.finish != "finished" else "Granite tile"
        return "Oak" if r.level in ("main", "second") else "Oak, engineered"
    wl = lambda r: "Sandstone" if r.finish != "finished" else ("Painted drywall" if r.name == "Movie theater" else ("Sandstone, exposed" if r.name in ("Great hall", "Entry", "Rec room", "Tasting room") else
        "W stone, drywall" if r.name == "Theater lobby" else "E and W stone, drywall" if r.name == h.LOUNGE else "Drywall, tiled shower" if r.name == "Attic bath" else "Drywall"))
    yr = sh.table(.9, 22.9, ["No.", "Room", "Area sf", "Ceiling", "Floor", "Walls"], [[r.id, r.name, f"{r.area:.0f}", ftin(r.ceiling), floor(r), wl(r)] for r in R], [.7, 2.7, .85, .95, 1.5, 1.6], h=.115, title="ROOMS", rh=.235)
    from ..calcs.envelope import envelope; xs = envelope(h)
    sh.ptext(.9, yr - .25, "EXPOSED SANDSTONE (owner, 2026-12-18). Great hall and entry (floor to the 24 ft ceiling, gallery walls included), attic rec room (to the roof), "
             "the west cross wall of the theater lobby and the lounge and the lounge's east cross wall behind the bar: dressed sandstone left bare, one colour matched to an approved sample, no drywall, paint or trim, on every wall, the outer walls included: the cellular glass "
             "is outside the sandstone, behind the granite skin (A-502). Joints follow the stone kit (21 in courses, 36/24/18/12 in stones in running bond), raked back in lime mortar. Every outer "
             "opening has a deep sandstone reveal to its frame. No switch, outlet, box or fixing in these faces: keypads by the doors (wires in the bed joints), floor boxes, ceiling and stair lighting only; "
             f"art hangs on stainless pins in the bed joints. Outer walls: U {xs['wall']['U']:.2f} W/m2K, stone face {xs['wall']['t_si']:.0f} C at {xs['t_out']} C; see the calculation report (section 8) and M-101 note 8.\n"
             "Attic and basement (owner, 2026-12-25): plainer finish: engineered oak, painted base, solid-core doors, stock vanities, bought racks.", .1, wrap=125)
    O = [o for o in h.openings if o.kind in ("window", "bigwindow")]; grp = {}
    for o in O: grp.setdefault((o.w, o.h, o.kind, round(o.z0 - h.lv[o.level], 2)), []).append(o.id)
    y = sh.table(9.6, 22.9, ["Marks", "Size w x h", "Sill above floor", "Type"], [["\n".join([", ".join(v[i:i + 6]) for i in range(0, len(v), 6)]), f"{ftin(k[0])} x {ftin(k[1])}", ftin(k[3]), "Fixed, between stone piers" if k[2] == "bigwindow" else ("Fixed + casement, 6 in jamb stubs" + (", obscured" if k[3] > 3 else "") if k[0] == 5 else "Fixed + casement")] for k, v in grp.items()], [4.1, 2.2, 1.3, 2.5], h=.12, title="WINDOWS (stone opening sizes, on the kit grid)", rh=.72)
    D = [o for o in h.openings if o.kind in ("door", "xdoor", "arch")]; kd = {"door": "Exterior, insulated duplex", "xdoor": "Solid oak in stone", "arch": "Stone arch, no door"}
    km = {"D02": "Insulated, oak-faced, from a maker's range", "D22": "Insulated steel pair, from a maker's range"}      # (owner, 2026-12-25: windows from a maker's range)
    y = sh.table(9.6, y - .5, ["Mark", "Size w x h", "Type", "Note"], [[o.id, f"{ftin(o.w)} x {ftin(o.h)}", km.get(o.id, "Solid core, oak faced, in stone" if o.kind == "xdoor" and o.level in ("attic", "basement") else kd[o.kind]), o.note] for o in D], [.7, 2.1, 3.1, 4.2], h=.115, title="DOORS AND OPENINGS IN STONE", rh=.25)
    WF = [["Great hall, entry", "Outer walls, S and N", "Sandstone, exposed; deep reveals", "A-502"], ["", "Cross walls, E and W", "Sandstone, exposed", ""],
          ["Rec room", "Outer walls, S and N, to the roof", "Sandstone, exposed; deep reveals", "A-502"], ["", "Cross walls, E and W", "Sandstone, exposed", ""],
          ["", "Roof planks and ribs overhead", f"Sandstone, exposed; {h.p['roof']['cg_in']:g} in cellular glass above the planks", "A-502"], ["Lobby, lounge", "West cross wall", "Sandstone, exposed; wine vaults stand on it", "A-403"], ["Lounge", "East cross wall", "Sandstone, exposed; the back bar stands on it", "A-403"],
          ["Other finished rooms", "Outer walls", f"{inch(h.fin * 12)} service layer, drywall", "A-302"]]
    sh.table(9.6, y - .5, ["Room", "Wall", "Finish", "Detail"], WF, [1.9, 2.8, 4.6, .8], h=.11, title="WALL FINISHES (owner, 2026-12-18)", rh=.24)
    rows = [[d.id + (" (cased)" if d.cased else ""), LV[d.level], f"{ftin(d.w)} x {ftin(d.h)}"] for d in h.doors]; n = (len(rows) + 1) // 2
    sh.table(20.4, 22.9, ["Mark", "Level", "Size w x h"], rows[:n], [.9, 1.6, 2.0], h=.115, title="INTERIOR DOORS (main and second floor solid oak; attic and basement solid core, oak faced)", rh=.25); sh.table(25.4, 22.9, ["Mark", "Level", "Size w x h"], rows[n:], [.9, 1.6, 2.0], h=.115, title=" ", rh=.25)
    G = {}                                                               # stones set by the model, by group: count, cu ft
    grp = {"granite_roof": "Roof granite bars", "granite_eave": "Roof granite bars", "granite_verge": "Roof granite bars", "granite_ridge": "Roof granite bars", "granite_plank": "Granite eave planks",
           "granite_wall": "Wall granite skin bars, heads, sills", "granite_head": "Wall granite skin bars, heads, sills", "granite_sill": "Wall granite skin bars, heads, sills", "granite_baffle": "Granite baffle strips",
           "granite_pier": "Granite pier and plinth blocks", "footing": "Granite footing blocks", "granite_tie": "Granite wall ties and pier struts", "granite_strut": "Granite roof plates", "granite_key": "Granite deck keys and tongues", "granite_strip": "Granite strips in the roof side joints", "sandstone_wall": "Sandstone walls", "sandstone_rib": "Sandstone ribs", "sandstone_plank": "Sandstone roof planks"}
    for p in KD.model(h).P:
        if p.kind in grp: c_, v_ = G.get(grp[p.kind], (0, 0.0)); G[grp[p.kind]] = (c_ + 1, v_ + p.m.volume())
    yq = 22.9 - .3 - (n + 1) * .25 - .8
    rows = [[k, f"{c:,}", f"{v_ / 27:,.0f}", f"{v_ * (SAND if k.startswith('Sandstone') else GRAN) / 2000:,.0f}"] for k, (c, v_) in G.items()]
    sh.table(20.4, yq, ["Stone", "Stones", "cu yd", "Tons"], rows, [4.2, 1.2, 1.1, 1.4], h=.11, title="STONE QUANTITIES (as set by the model, net)", rh=.26)
    sh.ptext(20.4, yq - .3 - (len(rows) + 1) * .26 - .2, f"Counts and volumes of the stones the model sets ({sum(c for c, _ in G.values()):,} in all); the catalogue is on ST-106.\nAdd spares and paving. Wall finish behind cabinets and in wet rooms: cement board.", .11)
    return sh


def all_details(h, proj):
    return {"kitchen": kitchen(h, proj), "stair": stairs_sheet(h, proj), "windows": windows(h, proj), 
            "steel": steel(h, proj), "ribs": ribs(h, proj), "schedules": schedules(h, proj), "criteria": criteria(h, proj), "framing": framing(h, proj)}
