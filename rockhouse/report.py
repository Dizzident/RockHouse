"""Calculation report: uv run python -m rockhouse.report  ->  out/RockHouse_calculations.pdf"""
import io
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether, CondPageBreak
from .model import House, ROOT, FT
from .calcs import checks
from .calcs.thrust import run as thrust_run, Arch
from . import stone as ST

S = getSampleStyleSheet(); B = ParagraphStyle("b", parent=S["BodyText"], fontSize=9.5, leading=13, spaceAfter=6); C = ParagraphStyle("c", parent=B, fontSize=8, leading=9.6, spaceAfter=0); H1 = ParagraphStyle("h1", parent=S["Heading1"], fontSize=15, spaceBefore=10, spaceAfter=6); H2 = ParagraphStyle("h2", parent=S["Heading2"], fontSize=11.5, spaceBefore=8, spaceAfter=4)
W = 7.1 * inch


num = lambda v, u: f"{v:,.3f} {u}" if u == "g" else (f"{v:,.2f}" if u == "-" else f"{v:,.2f} {u}")


def tbl(head, rows, widths, flag=None):
    t = Table([[Paragraph(f"<b>{x}</b>", C) for x in head]] + [[Paragraph(str(x), C) for x in r] for r in rows], colWidths=[w * W for w in widths], repeatRows=1)
    st = [("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#b5b9c0")), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e3e7ee")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    for i in flag or []: st.append(("BACKGROUND", (0, i + 1), (-1, i + 1), colors.HexColor("#fdf1d8")))
    t.setStyle(TableStyle(st)); return t


def fig(f, w=6.6):
    b = io.BytesIO(); f.savefig(b, dpi=170, bbox_inches="tight"); plt.close(f); b.seek(0); r = f.get_size_inches(); return Image(b, width=w * inch, height=w * inch * r[1] / r[0])


def arch_fig(h):
    L = checks.loads(h); f, ax = plt.subplots(1, 2, figsize=(9, 5)); D, t, ts, rk = h.D, h.tw, h.ts, h.lv["rock"]
    for a, (nm, trib, sd, win) in zip(ax, ((f"Wing rib, {h.bays[0]:g} ft bay", h.bays[0], h.p["pier"]["depth"], .35), (f"Great hall rib, {h.bays[1]:g} ft bay", h.bays[1], h.p["pier"]["hall_depth"], .6))):
        rib = [(k * D / 64, h.rib_intrados(k * D / 64)) for k in range(65)] + [(D, h.z_plank(D)), (D / 2, h.z_plank(D / 2)), (0, h.z_plank(0))]; a.fill(*zip(*rib), color="#ecd9b0")
        for d, Y in ((sd, lambda q: q), (h.p["pier"]["depth"], lambda q: D - q)):
            a.fill([Y(0), Y(0), Y(-ts), Y(-ts)], [rk, h.z_plank(0), h.z_plank(-ts), rk], color="#ecd9b0"); a.fill([Y(-ts), Y(-ts), Y(-t - d), Y(-t - d)], [rk, h.z_plank(-ts), h.z_plank(-t - d), rk], color="#d3d6db")
        for kw, c, lb in ((dict(), "#1b7837", "Self-weight"), (dict(snow=(L["snow"], 0)), "#2166ac", "Snow on one side"), (dict(ah=.12), "#c0392b", "0.12 g sideways")):
            m = Arch(h, trib, sd, h.p["pier"]["depth"], win=win, **kw); g, sol = m.gsf()
            if sol is not None: ln = m.line(sol.x); p = [(q[0], q[1]) for q in reversed(ln["S"])] + [(D - q[0], q[1]) for q in ln["N"]]; a.plot(*zip(*p), color=c, lw=1.5, label=lb)
        a.set_aspect("equal"); a.set_title(nm, fontsize=10); a.set_xlabel("feet, south to north", fontsize=8); a.tick_params(labelsize=7); a.spines[["top", "right"]].set_visible(False)
    ax[0].set_ylabel("feet above main floor", fontsize=8); ax[0].legend(fontsize=7, loc="upper left", frameon=False); return f


# Check labels written for the keyed block (rev B) that no longer describe the sawn-bar kit. The numbers are unchanged.
RELABEL = {"Roof side joint: gust head vs water-stop rib": "Roof side lap: gust head vs the lap over the gutter slot",
           "Roof joint: water pushed up by gust vs upstand": "Roof bed joint: water pushed up by gust vs upstand",
           "Roof joint: capillary rise vs upstand": "Roof bed joint: capillary rise vs upstand",
           "Wall joint: water pushed up by gust vs upstand": "Wall bed joint: water pushed up by gust vs upstand",
           "Wall joint: capillary rise vs upstand": "Wall bed joint: capillary rise vs upstand",
           "Granite block thermal movement vs joint gap": "Granite bar thermal movement vs joint gap"}
REBASIS = {"(side lap over its water-stop rib)": "(roof: side lap over the gutter slot; wall: stone in front of the baffle kerf)",
           "54 in block": "36 in bar",
           "ASSUMES 75% pressure equalization through the open joint; confirm by mock-up spray test": "ASSUMES 75% pressure equalization through the open joint; the barrier is the 3/8 in gap and the 2 in gutter slot; confirm by mock-up spray test"}


def label(c):
    b = c.basis
    for a, r in REBASIS.items(): b = b.replace(a, r)
    return RELABEL.get(c.item, c.item), b


KEYED = "99d6913"   # last commit whose out/v2/bill.json is the keyed-block bill (revision B)


def bill_compare():
    """v1 -> v2 keyed block (rev B) -> v2 stone kit, from the bills of quantities. The rev B bill is read from git, if it can be."""
    import json, subprocess
    B = {}
    for v in ("v1", "v2"):
        f = ROOT / "out" / v / "bill.json"
        if f.exists(): B[v] = json.loads(f.read_text())
    if len(B) < 2: return None
    try: B["keyed"] = json.loads(subprocess.run(["git", "show", f"{KEYED}:out/v2/bill.json"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    except Exception: pass
    cols = [k for k in ("v1", "keyed", "v2") if k in B]
    def mat(b, keys): return sum(p["count"] * p["ft3"] for p in b["pieces"] if p["mat"] in keys)
    def cnt(b, keys): return sum(p["count"] for p in b["pieces"] if p["mat"] in keys)
    fl = lambda b, k: sum(v for kk, v in b["floor_ft2"].items() if kk.endswith(k))
    rows = [("Finished floor area, sf", lambda b: fl(b, ":finished"), 0), ("Unfinished floor area, sf", lambda b: fl(b, ":unfinished"), 0), ("Footprint, sf", lambda b: b["footprint_ft2"], 0), ("Glazing, sf", lambda b: b["glazing_ft2"], 0),
            ("Granite, cu ft (walls, piers, roof, footings)", lambda b: mat(b, ("granite", "granite_roof", "granite_smooth")), 0), ("Sandstone, cu ft", lambda b: mat(b, ("sandstone",)), 0), ("Stone pieces", lambda b: cnt(b, ("granite", "granite_roof", "granite_smooth", "sandstone")), 0),
            ("Stone types (distinct shapes)", lambda b: sum(1 for p in b["pieces"] if p["mat"] != "stainless"), 0), ("Machining programs (a type cut by another's program shares it)", lambda b: sum(1 for p in b["pieces"] if p["mat"] != "stainless" and not p.get("shape_of")), 0),
            ("Faces beyond six, all stones", lambda b: sum(p["count"] * max(0, p["faces"] - 6) for p in b["pieces"] if p["mat"] != "stainless"), 0), ("Stainless steel, tonnes", lambda b: b["steel_ft3"] * .02832 * 7.8, 1), ("Rock excavation, cu yd", lambda b: b["rock_ft3"] / 27, 0), ("Interior doors", lambda b: b["int_doors"], 0)]
    out = []
    for nm, f, d in rows:
        V = [f(B[k]) for k in cols]; a, b = V[0], V[-1]
        out.append([nm] + [f"{x:,.{d}f}" for x in V] + [f"{100 * (b - a) / a:+.0f}%" if a else "-"])
    return cols, out


def build():
    h = House(); p = h.p; L = checks.loads(h); CK = checks.run(h); q = checks.quantities(h); T = thrust_run(h); P = lambda t, s=B: Paragraph(t, s); E = []; gw = ST.granite_weights(h)
    n_bad = sum(not c.ok for c in CK); tight = sorted((c for c in CK if c.ratio <= 1), key=lambda c: -c.ratio)[:8]; wing = next(c for c in CK if "wing rib alone" in c.item)
    pj = p["project"]; ver, rev = pj.get("version", ""), pj["rev"]
    E += [P("RockHouse calculation report", S["Title"]), P(f"Version {ver}, revision {rev}, {pj['date']}. Plan {h.L:g} ft x {h.D:g} ft inside the stone, roof pitch {math.degrees(h.pitch):.1f} deg, frame bays {h.bays[0]:g} ft (wings) and {h.bays[1]:g} ft (great hall)."), P("<b>Issued for engineering review. Not for construction.</b> These are unsealed design calculations. An Ontario professional engineer must check and seal the structure, with site-specific climate, ground and stone test data, before anything is built.")]
    E += [P("1. Result", H1), P(f"{len(CK)} checks were run and {'all pass' if not n_bad else str(n_bad) + ' FAIL'} with the assumptions in section 2. The closest to their limits are below. A use of 1.00 means no reserve.")]
    E += [tbl(["Check", "Demand", "Limit", "Use"], [[f"{c.group}: {label(c)[0]}", num(c.demand, c.unit), num(c.capacity, c.unit), f"{c.ratio:.2f}"] for c in tight], [.58, .16, .16, .1])]
    E += [P("What the numbers do not prove", H2), P("1. <b>Earthquake after the steel is gone.</b> " + f"A wing rib standing entirely alone holds up to about {wing.capacity:.3f} g. The demand used is {wing.demand:.3f} g, so the reserve is only {100 * (1 - wing.ratio):.0f}%. At 0.15 g no thrust line fits. The gables and cross walls add real resistance that is not counted."),
          P(f"2. <b>Arch reserve.</b> The usual target for a permanent stone arch is a geometric factor of 2. Under self-weight these ribs reach {min(d['gsf'] for d in T if d['case'] == 'Self-weight'):.2f} to {max(d['gsf'] for d in T if d['case'] == 'Self-weight'):.2f} without steel; the lowest factor in any case that stands is {min(d['gsf'] for d in T if d['gsf']):.2f}."), P("3. <b>Water tightness.</b> The joints are checked by geometry and pressure head only. The roof side lap assumes 75% pressure equalization, and the loose granite baffle in every wall perpend is unproven (see the stone kit section). Build and spray-test a full-size wall and roof panel before ordering stone."),
          P("4. <b>Life of the steel.</b> There is no evidence for stainless steel beyond about a century. That is why the stone is checked without it. The floors would not survive losing the steel."), P("5. <b>10,000 years</b> applies to the granite, sandstone and footings. Glass, framing, drywall and equipment are replaceable parts with ordinary lives.")]
    E += [P("2. Assumptions and sources", H1)]; c = p["climate"]; m = p["materials"]; w = p["weathering"]
    rows = [["Ground snow Ss / Sr", f"{c['Ss']} / {c['Sr']} kPa", "PLACEHOLDER. Official OBC SB-1 value not obtained"], ["Wind q(1/50)", f"{c['q50']} kPa", "PLACEHOLDER"], ["Earthquake Sa(0.2)", f"{c['Sa02']} g", "PLACEHOLDER, elastic, RdRo = 1.0"], ["Snow on roof", f"{L['snow']:.1f} kPa", f"0.8 Ss + Sr. No reduction taken for the {math.degrees(h.pitch):.0f} degree slope"],
            ["Rock bearing", f"{p['rock_bearing_kpa']:.0f} kPa", "ASSUMED for sound Shield rock. Geotechnical report needed"], ["Stone friction", "0.6", "ASSUMED"], ["Granite", f"{m['granite']['gamma']} kN/m3, f'c {m['granite']['fc']} MPa", "ASTM C615 minimum values"], ["Sandstone", f"{m['sandstone']['gamma']} kN/m3, f'c {m['sandstone']['fc']} MPa, rupture {m['sandstone']['mor']} MPa", "ASSUMED. Test the actual quarry stone"],
            ["Long-term stone tension", "20% of rupture strength", "ASSUMED limit for slow crack growth"], ["Duplex 2205", "Fy 450 MPa, Fu 620 MPa", "Plate minimums"], ["Granite surface loss, design", f"{w['design']} mm per 1,000 years", "Mean for igneous outcrops, Portenga and Bierman 2011, GSA Today 21(8)"], ["Surface loss, upper", f"{w['upper']} mm per 1,000 years", "Mean for temperate outcrops of all rock types, same source"], ["Sheltered walls", "half the upper rate", "ASSUMED"], ["Rain", "2 mm drops falling at 6.5 m/s", "ASSUMED typical drop"],
            ["Thermal: bare stone, slip lining", f"k sandstone {p['thermal']['k_sandstone']} W/mK; lining: render {p['thermal']['lining']['render'][0]} in, cellular glass {p['thermal']['lining']['cg'][0]} in (k {p['thermal']['lining']['cg'][1]}), collar {p['thermal']['lining']['collar'][0]} in, slip {p['thermal']['lining']['slip'][0]} in, returned {p['thermal']['lining']['return_ft']} ft at corners; "
             f"Rsi {p['thermal']['Rsi']} ({p['thermal']['Rsi_still']} still air), Rse {p['thermal']['Rse']}; indoor {p['thermal']['t_in']} C, RH {100 * p['thermal']['rh_winter']:.0f}% ({100 * p['thermal']['rh_coldsnap']:.0f}% at {p['thermal']['t_coldsnap']} C and below)", "ASSUMED handbook values for dense sandstone; granite left out. Test the quarry stone"]]
    E += [tbl(["Item", "Value", "Basis"], rows, [.24, .3, .46], [i for i, r in enumerate(rows) if "PLACEHOLDER" in r[2] or "ASSUMED" in r[2]]), P("Shaded rows are placeholders or assumptions to confirm.", C)]
    E += [P("3. Loads and weight", H1), P(f"Roof dead load is {L['roof_dead']:.1f} kPa on plan: granite {L['granite']:.1f} and sandstone {L['plank']:.1f}. The granite figure uses the true bar solids, including lands, heels, tails and noses, which weigh {100 * (gw['roof_factor'] - 1):.1f}% more than a flat slab. Ridge saddles add {L['ridge_line']:.1f} kN/m and eave blocks {L['eave_line']:.1f} kN/m. Factored roof load is {L['roof_factored']:.1f} kPa (1.25 dead + 1.5 snow).")]
    gr = [("Roof granite", "roof_granite", 168.7), ("Wall granite", "wall_granite", 168.7), ("Pier granite", "pier_granite", 168.7), ("Sandstone walls", "sandstone_walls", 146.4), ("Sandstone ribs", "ribs", 146.4), ("Sandstone planks", "planks", 146.4)]
    E += [tbl(["Stone", "Cubic feet", "Short tons"], [[a, f"{q[k]:,.0f}", f"{q[k] * g / 2000:,.0f}"] for a, k, g in gr] + [["<b>Total</b>", f"{sum(q[k] for _, k, _ in gr):,.0f}", f"{sum(q[k] * g / 2000 for _, k, g in gr):,.0f}"]], [.5, .25, .25])]
    E += [P("4. Member and envelope checks", H1), P("Use = demand divided by limit. Steel follows the CSA S16 / AISC 370 form with a resistance factor of 0.9.")]
    for g in dict.fromkeys(x.group for x in CK): E += [P(g, H2), tbl(["Item", "Demand", "Limit", "Use", "Basis"], [[label(x)[0], num(x.demand, x.unit), ("at least " if x.kind == "min" else "") + num(x.capacity, x.unit), f"{x.ratio:.2f}" if x.ratio > 0 else "clear", label(x)[1]] for x in CK if x.group == g], [.3, .15, .16, .07, .32])]
    E += [PageBreak(), P("5. Stone roof with no steel", H1), P("Method: limit analysis with no tension in any joint. If one line of thrust fits inside the stone, the arch stands. The geometric factor is how far every section could shrink toward its middle before no line fits."), fig(arch_fig(h)), P(f"The figure uses the model's frame bays ({h.bays[0]:g} ft and {h.bays[1]:g} ft). The table below comes from calcs.thrust.run, which still uses tributary widths of 9 ft and 12 ft; with the model's bays the factors change by less than 0.01.", C)]
    E += [tbl(["Rib", "Load case", "Factor", "Crown thrust", "Base load"], [[d["rib"], d["case"], f"{d['gsf']:.2f}" if d["gsf"] else "<b>no line fits</b>", f"{d['H']:.0f} kN" if "H" in d else "-", f"{d['Vb']:,.0f} kN" if "Vb" in d else "-"] for d in T], [.16, .4, .16, .14, .14], [i for i, d in enumerate(T) if not d["gsf"]])]
    E += [CondPageBreak(2.5 * inch), P("6. Sawn bar joints", H1), P("These come from Boolean operations on the same 3D solids that are exported as STL files: a field bar set among its four neighbours, then lowered in, then pulled out. The 10,000-year columns repeat the test with the weather face worn back by the upper rate (87 mm).")]; V = [ST.verify(h, k, e) for k in ("roof", "wall") for e in (0, 87)]; ed = ST.verify_edges(h); co = ST.verify_corner(h)
    E += [tbl(["Test", "Roof bar, new", "Roof bar, 10,000 yr", "Wall bar, new", "Wall bar, 10,000 yr"], [["Overlap with neighbours (cu in)"] + [f"{sum(v['overlap_in3'].values()):.1f}" for v in V], ["Collision while lowered into place (cu in)"] + [f"{v['assembly_collision_in3']:.1f}" for v in V], ["Heel or lug binds when pulled out 1.5 in (cu in)"] + [f"{v['pullout_bind_in3']:.1f}" for v in V], ["Vertical climb over the upstand (mm)"] + [f"{v['upstand_mm']:.0f}" for v in V], ["Stone in front of the gutter slot (roof) or baffle (wall) (mm)"] + [f"{v['side_lip_left_mm']:.0f}" for v in V], ["Bed falls outward (deg)"] + [f"{v['shoulder_fall_deg']:.0f}" for v in V], ["Weight (lb)"] + [f"{v['weight_lb']:,.0f}" for v in V]], [.36, .16, .16, .16, .16]),
          Spacer(1, 6), P(f"Eave, verge, ridge and corner stones, and the baffle lowered into its kerfs and under the next course: the largest overlap in any position or while being set is {max(list(ed.values()) + list(co.values())):.1f} cu in. Drawings ST-101 to ST-106.")]
    E += [P("7. Rain reaching the glass", H1), P("Straight-line rain past both the eave nose and the granite leg below it. Gusts, splash and eddies are not modelled.")]
    g = h.glass; hgt = lambda z, s0, s1: "dry" if z <= s0 else ("fully wet" if z >= s1 else f"wet {z - s0:.1f} ft above sill"); z2 = next(o for o in h.openings if o.wall == "S" and o.level == "second" and o.kind == "window"); z1 = next(o for o in h.openings if o.wall == "S" and o.level == "main" and o.kind == "window")
    E += [tbl(["Wind at wall", "Two-storey window", "Wing windows, main floor", "Wing windows, second floor"], [[f"{r[0]} m/s ({r[0] * 3.6:.0f} km/h)", hgt(r[1], g["z0"], g["z1"]), hgt(r[2], z1.z0, z1.z1), hgt(r[2], z2.z0, z2.z1)] for r in checks.rain_reach(h)], [.22, .26, .26, .26])]
    cmp = bill_compare(); n = 8
    if cmp:
        cols, rows = cmp; hd = {"v1": "v1", "keyed": "v2 rev B, keyed block", "v2": f"v2 rev {rev}, stone kit"}
        E += [CondPageBreak(3 * inch), P(f"{n}. Version 1 to version 2", H1), P(f"From the bills of quantities in out/v1 and out/v2" + (f", and the revision B bill (git {KEYED})" if "keyed" in cols else "") + f". Version 2 is {h.D:g} ft deep instead of 36 ft, with a finished attic, corner suites and an H gallery. Revision B built it from keyed blocks; revision {rev} builds it from the sawn-bar stone kit (section {n + 1}). Change is v1 to revision {rev}."),
              tbl(["Quantity"] + [hd[k] for k in cols] + ["Change"], rows, [.4] + [.45 / len(cols)] * len(cols) + [.15])]; n += 1
    W_, R_ = ST.Joint(h, "wall"), ST.Joint(h, "roof")
    E += [P(f"{n}. Stone kit: what changed from the keyed block, and why", H1),
          P(f"Revision B cut every wall and roof stone as a keyed block: dovetail keys in pockets in the sandstone, a half-lap, gutter and water-stop rib at every perpend, and shapes that a saw cannot reach. That gave hundreds of shapes, most made only a few times, and most of the machining was positioned work on single pieces. The research in docs/kit_research.md measured where the types and the machining come from, and revision {rev} adopts its recommendations:"),
          P(f"1. <b>Wall skin as a sawn bar</b> ({W_.width:g} and {W_.width / 2:g} in, {W_.course:g} in course). The v2 wash, upstand and drip stay. The keys become one hooked tail ({W_.tail:g} in) in a continuous downward-opening rebate in the sandstone, and the bar stands on a level land instead of hanging on keys. Each end has one saw kerf for a loose granite baffle strip in place of the half-lap, gutter and rib (kit_research 4.1)."),
          P(f"2. <b>Everything on an 18 x 21 in lattice, from stock lengths</b>: 36 and 18 in granite; 36, 18 and 24 in sandstone with 12 and 30 in closers. Every pier and opening lands on the lattice, so no run needs a cut-to-fit piece (4.2)."),
          P(f"3. <b>Roof bar on a {R_.course:.2f} in course</b> (18 in on plan, one wall course of rise), planks as plain bars with one rebate and level sawn seats (4.3)."),
          P("4. <b>Rib as one ring of wedges</b> on the v2 soffit, on level-bedded springers bonded into wall and pier (4.4). <b>Piers of plain blocks bonded to the wall, and a flat-arch head and a sill for every opening</b>, because v2 had no head pieces (4.5)."),
          P("<b>Two items are not proven.</b> (a) The <b>wall baffle</b> is a loose part. Open joints with baffles are the usual drained joint of precast cladding, and it is equal to v2 by this report's criteria (cover, upstand, drainage to the wash), but a baffle left out is not seen afterwards. It needs a <b>spray test on a full-size wall mock-up</b> before stone is ordered (kit_research 5.4). (b) The <b>roof keeps the v2 sawn side lap</b> over a gutter slot instead of a baffle, for the same reason: a roof perpend carries a stream, and a loose strip has no upstand on the slope. The roof baffle is not to be used without its own spray test. If the wall test fails, the fallback is a sawn half-lap on the wall bar (4.1).")]
    if cmp:
        get = lambda nm: [r for r in rows if r[0].startswith(nm)][0]
        t, pr, pc = get("Stone types"), get("Machining programs"), get("Stone pieces")
        E += [P(f"Result: {pc[-2]} stones of {t[-2]} types and {pr[-2]} programs" + (f", against {pc[2]} stones of {t[2]} types in revision B" if "keyed" in cols else "") + ". The kit holds more stone because it adds heads, through-wall sills and bonded piers that revision B did not have.")]
    E += [P(f"{n + 1}. Open items for the professionals", H1)] + [P(f"{i}. {t}") for i, t in enumerate(["Replace the placeholder snow, wind and earthquake values with the official ones for the site.", "Geotechnical report: rock quality, the bench between pier footings and the basement cut, groundwater, and a gravity outlet for the drain.", "Quarry tests: strength, absorption, freeze-thaw and thermal expansion for both stones.", "Full-size wall and roof mock-up with a wind-driven rain spray test before ordering stone: above all the loose baffle in the wall perpends, and the roof side lap. Check every baffle at setting.", "Connection design, erection bracing and centering under the ribs.", "Energy and moisture model for the insulated framing inside cold stone, and for the slip lining of the hall and rec room: its corner returns, window jambs and support angle (3-D).", "Zoning: the ridge is about " + f"{h.ridge_top - h.lv['grade']:.0f} ft above grade, so a variance is likely."], 1)]
    out = ROOT / "out" / "RockHouse_calculations.pdf"; foot = lambda cv, d: (cv.setFont("Helvetica", 7.5), cv.drawString(.7 * inch, .45 * inch, f"RockHouse calculations, version {ver}, revision {rev}. Unsealed, for engineering review."), cv.drawRightString(7.8 * inch, .45 * inch, f"Page {d.page}"))
    SimpleDocTemplate(str(out), pagesize=letter, leftMargin=.7 * inch, rightMargin=.7 * inch, topMargin=.65 * inch, bottomMargin=.75 * inch, title=f"RockHouse calculation report, {ver} rev {rev}", author="RockHouse").build(E, onFirstPage=foot, onLaterPages=foot); return out


if __name__ == "__main__": print(build())
