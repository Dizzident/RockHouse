"""Calculation report: uv run python -m rockhouse.report  ->  out/RockHouse_calculations.pdf"""
from rockhouse.stonedata import PCF, label as stone_words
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
from .drawings import kitdraw as KD
from .calcs import checks
from . import heater as HT
from .calcs.thrust import run as thrust_run, Arch
from .calcs.envelope import envelope, RISK
from . import stone as ST

S = getSampleStyleSheet(); B = ParagraphStyle("b", parent=S["BodyText"], fontSize=9.5, leading=13, spaceAfter=6); C = ParagraphStyle("c", parent=B, fontSize=8, leading=9.6, spaceAfter=0); H1 = ParagraphStyle("h1", parent=S["Heading1"], fontSize=15, spaceBefore=10, spaceAfter=6); H2 = ParagraphStyle("h2", parent=S["Heading2"], fontSize=11.5, spaceBefore=8, spaceAfter=4)
W = 7.1 * inch


num = lambda v, u: f"{v:,.3f} {u}" if u == "g" else (f"{v:,.2f}" if u == "-" else f"{v:,.2f} {u}")


def tbl(head, rows, widths, flag=None):
    t = Table([[Paragraph(stone_words(f"<b>{x}</b>"), C) for x in head]] + [[Paragraph(stone_words(str(x)), C) for x in r] for r in rows], colWidths=[w * W for w in widths], repeatRows=1)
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
            a.fill([Y(0), Y(0), Y(-ts), Y(-ts)], [rk, h.z_plank(0), h.z_plank(-ts), rk], color="#ecd9b0"); a.fill([Y(-ts), Y(-ts), Y(-t - d), Y(-t - d)], [rk, h.z_plank(-ts), h.z_plank(-t - d), rk], color="#d3d6db"); a.fill([Y(-ts), Y(-ts), Y(-h.pier_back), Y(-h.pier_back)], [rk, h.z_plank(-ts), h.z_plank(-h.pier_back), rk], color="#f3e27a")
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
            ("Faces beyond six, all stones", lambda b: sum(p["count"] * max(0, p["faces"] - 6) for p in b["pieces"] if p["mat"] != "stainless"), 0), ("Stainless steel, tonnes", lambda b: (b["steel_ft3"] - b.get("steel_floor_ft3", 0)) * .02832 * 7.8, 1), ("Galvanized floor steel, tonnes", lambda b: b.get("steel_floor_ft3", 0) * .02832 * 7.8, 1), ("Stone that may come from rejected quarry blocks (odd blocks), % by volume", lambda b: 100 * sum(p["count"] * p["ft3"] for p in b["pieces"] if p.get("reject") is True) / sum(p["count"] * p["ft3"] for p in b["pieces"] if p["mat"] != "stainless"), 0), ("Stone from sound blocks refused for their colour, % by volume", lambda b: 100 * sum(p["count"] * p["ft3"] for p in b["pieces"] if p.get("reject") == "colour") / sum(p["count"] * p["ft3"] for p in b["pieces"] if p["mat"] != "stainless"), 0), ("Rock excavation, cu yd", lambda b: b["rock_ft3"] / 27, 0), ("Interior doors", lambda b: b["int_doors"], 0)]
    out = []
    for nm, f, d in rows:
        V = [f(B[k]) for k in cols]; a, b = V[0], V[-1]
        out.append([nm] + [f"{x:,.{d}f}" for x in V] + [f"{100 * (b - a) / a:+.0f}%" if a else "-"])
    return cols, out


def envelope_section(h, n):
    """Concept A: build-ups, thermal before and after, bridges, ties and struts, drying, with the owner's accepted risk."""
    E_ = envelope(h); w, r, wi, pr, gd, co, ev, tz, sk, rs, st, dr, bs = (E_[k] for k in ("wall", "roof", "window", "pier", "grade", "corner", "eave", "ties", "skin", "roof_struts", "struts", "drying", "base"))
    P = lambda t, s=B: Paragraph(stone_words(t), s); W_ = h.p["stone_unit"]["wall"]; R_ = h.p["roof"]; out = []; bay = ST.roof_bars(h) == "bay"; rp = R_["bay"] if bay else R_
    out += [CondPageBreak(3 * inch), P(f"{n}. Envelope: cellular glass between the leaves", H1),
            P(f"The owner chose concept A of docs/research/insulated_interlock.md on 2026-12-18. The slip lining is gone: the sandstone is the warm inner leaf and stays bare in the great hall, the entry and the rec room; the drywall rooms keep a {h.fin * 12:.1f} in finish. "
              f"Outside it: {W_['cavity'] - W_['drain']:g} in of cellular glass in two dry-laid boards, a {W_['drain']:g} in drained gap and the {W_['t']:g} in granite skin. The skin bars stand on their own land; two loose granite ties a bar hook them to the sandstone. "
              f"On the roof, {R_['cg_in']:g} in of glass lies on the planks; each granite bar stands on {'two granite plates at each end (a ridge stone on one at each)' if bay else 'two granite plates'}, {rp['strut_in']:g} x {rp['strut_w']:g} in, one leaning up the slope and one down, so that it cannot be shaken off them. Windows and doors sit in the plane of the glass with deep sandstone reveals inside. Behind every pier the glass runs on; the rib's thrust crosses it on granite struts."),
            P(f"<b>{RISK.split('. ')[0]}.</b> " + ". ".join(RISK.split(". ")[1:]))]
    out += [KeepTogether([P("Build-ups (room side out)", H2), tbl(["Element", "Layers", "U, W/m2K"], [
        ["Outer wall", f"sandstone {h.ts * 12:g} in | cellular glass {W_['cavity'] - W_['drain']:g} in | drained gap {W_['drain']:g} in | granite skin {W_['t']:g} in, two {W_['tie']:g} in granite ties a bar", f"{w['U']:.3f}"],
        ["Roof", f"sandstone plank {R_['plank_in']:g} in ({R_.get('plank_hall_in', R_['plank_in']):g} hall) | cellular glass {R_['cg_in']:g} in | drained cavity {R_['cavity_in']:g} in | granite {R_['granite_in']:g} in on {f"{r['struts_m2']:.1f} plates a m2, each {rp['strut_in']:g} x {rp['strut_w']:g} in" if bay else f"two {rp['strut_in']:g} x {rp['strut_w']:g} in plates a bar"}", f"{r['U']:.3f}"],
        ["Basement wall", f"sandstone {h.ts * 12:g} in | cellular glass {W_['cavity'] - W_['drain']:g} in from grade to {bs['z_thick']:g} ft, {bs['wall_cg_in']:g} in below it, wrapped on the footing's toe and outer face | the ground; the skin stands on its plinth on the rock", f"{bs['U_bg_thin']:.3f} / {bs['U_bg_thick']:.3f}"],
        ["Basement floor", f"stone bedding and flags {20 - bs['slab_cg_in']:g} in | cellular glass {bs['slab_cg_in']:g} in | drained gravel {h.p['thermal']['base']['gravel_in']:g} in | rock; between the footings, which stay stone on rock", f"{E_['tradeoff']['U_slab']:.3f} (ISO 13370)"],
        ["Eave", f"the warm plank row over each long wall is cut back {ev['break_in']:g} in at the line of the wall glass; the joint is filled with glass", f"psi {ev['psi']:.3f} W/mK"]], [.16, .64, .2])])]
    v2 = dict(wall="0.277 lined (hall, rec room); 2.30 bare cross walls", roof="1.59 bare planks", win="1.85 W/mK, jamb -5.7 C (frame at the inner face)", pier="1.88 W/mK (pier through the glass)", rh="lined wall 88%, bare cross wall past the return 62% (still air), attic planks 57%; set point 35%, cut to 25% at -28 C and below")
    out += [KeepTogether([P("Before and after", H2), tbl(["Quantity", "v2 rev C (slip lining)", "Concept A"], [
        ["Wall U, W/m2K", v2["wall"], f"{w['U']:.3f}: U0 {w['U0']:.3f}, air gaps {w['dU_gaps']:.3f}, ties {w['dU_ties']:.3f} (chi {w['chi_tie']:.4f} W/K, {w['ties_m2']:.1f}/m2)"],
        ["Roof U, W/m2K", v2["roof"], f"{r['U']:.3f}: U0 {r['U0']:.3f}, air gaps {r['dU_gaps']:.3f}, struts {r['dU_struts']:.3f}"],
        ["Window jamb", v2["win"], f"psi {wi['psi']:.3f} W/mK, jamb {wi['t_jamb']:.1f} C (frame in the glass plane)"],
        ["Pier", v2["pier"], f"psi {pr['psi']:.3f} W/mK, face {pr['t_min']:.1f} C; struts {st['per_pier']:.2f} W/K a frame pier"],
        ["Outside corner", "-", f"psi {co['psi']:.3f} W/mK, inside corner {co['t_min']:.1f} C"],
        ["Grade line", "-", f"psi {gd['psi']:.3f} W/mK ({gd['psi_stopped']:.2f} if the glass stopped at grade), face {gd['t_min']:.1f} C"],
        ["Eave", "-", f"psi {ev['psi']:.3f} W/mK, plank soffit {ev['t_min']:.1f} C (planks running on over the wall head: {ev['psi_run_on']:.2f}, {ev['t_min_run_on']:.1f} C)"],
        ["Footings, stone on rock", "-", f"outer wall psi {bs['psi_outer']:.3f} W/mK, floor edge {bs['t_floor_edge']:.1f} C; cross wall {bs['psi_cross']:.3f} W/mK; post pad and stair newel {bs['chi_post']:.2f} W/K each"],
        ["Wall face at the design low", "lined: slip face 19.0 C; bare cross walls 4.3 C", f"{w['t_si']:.1f} C ({w['t_si_still']:.1f} C still air)"],
        ["Indoor RH limits at the design low", v2["rh"], "; ".join(f"{k} {100 * v:.0f}%" for k, v in E_["rh_limits"].items()) + f". Set point {100 * E_['rh_in']:.0f}% all winter; the glass governs."]], [.2, .3, .5])])]
    out += [KeepTogether([P("Ties, struts and the skin", H2), tbl(["Part", "Demand", "Limit", "Note"], [
        ["Wall tie, neck tension", f"{tz['sigma_t']:.2f} MPa ({tz['sigma_t_one']:.2f} with one tie missing)", f"{tz['limit_t']:.2f} MPa", f"{tz['p_design']:.2f} kPa on a bar, {tz['F']:.2f} kN a tie"],
        ["Wall tie, lug on the sandstone nib", f"{tz['lug_bearing']:.2f} MPa ({tz['lug_bearing_one']:.2f} one missing)", f"{tz['limit_lug']:.1f} MPa", "0.2 f'c sandstone"],
        ["Wall tie, nose in the kerf", f"{tz['nose_bearing']:.2f} MPa", f"{tz['limit_nose']:.1f} MPa", "0.2 f'c granite"],
        ["Skin bar on its land", f"weight {sk['cg_n_in']:.2f} in from the face", f"land {sk['land_in']:g} in", f"stands alone to {sk['a_alone_g']:.3f} g; then leans on its ties within {W_['play']:g} in ({1000 * sk['lean_kN']:.0f} N)"],
        ["Roof strut bearing", f"{rs['sigma']:.2f} MPa", f"{rs['limit']:.1f} MPa", f"the most loaded plate, under a {rs['code']}" if bay else f"bar {rs['bar_kN']:.1f} kN + snow {rs['snow_kN']:.1f} kN on two struts"],
        ["Pier struts", "see section 4, Envelope", "0.2 f'c sandstone", f"PS level in courses {', '.join(map(str, h.p['pier']['struts']['PS']))}; PZ climbing ({st['deg_PZ']:.0f} deg) from {', '.join(map(str, h.p['pier']['struts']['PZ']))}. Stone, not load-bearing glass: its creep over centuries is unknown"]], [.2, .27, .13, .4])])]
    to = E_["tradeoff"]; ok_ = to["UA_prop"] <= to["UA_ref"]; A_ = to["areas"]; m2 = lambda k: f"{A_[k]:.0f} m2"; ld = to["load"]
    ak = {"walls above grade": "walls", "roof, wings": "roof", "roof, hall": "roof_hall", "windows": "windows", "doors": "doors", "basement walls": "basement_walls", "basement floor": "slab"}
    B0 = {"walls above grade": 304, "roof, wings": 162, "roof, hall": 103, "windows": 218, "doors": 23, "basement walls": 120, "basement floor": 154, "eave (planks over the wall head)": 49, "heater stack through the roof": 2.8}   # before the package (2026-12-18, with the heater's stack)
    rws = [[k, m2(ak[k]), f"{B0.get(k, '-')}", f"{to['proposed'][k]:.0f}", f"{to['reference'][k]:.0f}"] for k in to["proposed"]]
    rws += [[f"bridge: {k}", "-", f"{B0.get(k, 0 if 'footing' in k or 'pad' in k or 'floor' in k else to['bridges'][k]):.0f}", f"{v:.0f}", "0"] for k, v in to["bridges"].items()] + [["<b>Total UA</b>", "", "<b>1190</b>", f"<b>{to['UA_prop']:.0f}</b>", f"<b>{to['UA_ref']:.0f}</b>"],
            ["Heating through the envelope, MWh a year (UA x HDD x 24, no gains)", f"{to['hdd']} HDD", "137", f"{to['kWh_prop'] / 1000:.0f}", f"{to['kWh_ref'] / 1000:.0f}"]]
    out += [KeepTogether([P("Whole-house heat loss and the heat-loss package (design-stage estimate)", H2),
        P(f"The heat-loss package of 2026-12-19: the roof glass from 5 1/2 to {R_['cg_in']:g} in (U {r['U']:.3f}, now meeting the prescriptive {r['U_nbc']:.2f} outright; 14 in would let 45-degree rain past the hall eave onto the big window), "
          f"{bs['slab_cg_in']:g} in of glass under the basement floor on drained gravel, the basement wall's glass taken down to the footings and thickened to {bs['wall_cg_in']:g} in below {bs['z_thick']:g} ft, and the eave bridge broken (the warm plank row cut back {ev['break_in']:g} in, {ev['break_hall_in']:g} in over the hall, whose longer planks would be overstressed). The heater's nine piers stand on the rock through the floor's glass and its stack crosses the roof: both are counted. "
          f"Every footing stays stone on rock: a high-load glass under the walls would fit short-term, but its creep over 10,000 years is unknown and the accepted risk rests on no load passing through the glass. The footings are counted as bridges. "
          f"The house is checked against a reference house with the prescriptive effective values for the same areas (NBC 9.36.5 in outline; in Ontario, SB-12's performance compliance), with a bare basement floor as NBC allows below the frost line. "
          f"<b>This is a design-stage estimate, not a certified SB-12 energy model</b>: steady-state UA on inner-face areas, no solar or internal gains, reference values ASSUMED for climate zone 6 (params thermal.ref). Glazing is {100 * to['fdwr']:.0f}% of the gross wall, under the 40% cap."),
        tbl(["Element", "Area", "Before, W/K", "Now, W/K", "Reference, W/K"], rws, [.42, .13, .15, .15, .15]),
        P(f"<b>Result: {'PASS' if ok_ else 'FAIL'}.</b> {to['UA_prop']:.0f} W/K against 1190 before the package ({100 * (1 - to['UA_prop'] / 1190):.0f}% less) and {to['UA_ref']:.0f} W/K for the reference ({100 * to['margin'] / to['UA_ref']:.0f}% under it). "
          f"Heating through the envelope about {to['kWh_prop'] / 1000:.0f} MWh a year, plus {to['kWh_air'] / 1000:.0f} MWh for ventilation and air leakage. The 30% aim is missed by a few per cent: "
          f"the walls ({to['proposed']['walls above grade']:.0f} W/K), the U {h.p['thermal']['window']['U']:g} windows ({to['proposed']['windows']:.0f}) and the pier struts ({to['bridges']['pier struts and bond (PS, PZ)']:.0f}) are untouched. "
          f"What would close it: U 0.7 windows (about {0.1 * A_['windows']:.0f} W/K) or 16 in on the roof, which needs a new verge leg at the ridge and a deeper eave nose over the big window.")])]
    out += [KeepTogether([P(f"Design heat load at {ld['t_heat']} C (for sizing the ground-source heat pump)", H2), tbl(["Part", "UA, W/K", "Temperature difference, K", "kW"], [
        ["Envelope above the floor (walls, roof, windows, doors, basement walls, bridges)", f"{to['UA_prop'] - ld['transmission_ground'] / ld['dT_ground']:.0f}", f"{ld['dT_air']:.0f}", f"{ld['transmission_air'] / 1000:.1f}"],
        ["Basement floor and footings (to the deep ground)", f"{ld['transmission_ground'] / ld['dT_ground']:.0f}", f"{ld['dT_ground']:.0f}", f"{ld['transmission_ground'] / 1000:.1f}"],
        [f"Ventilation, {h.p['thermal']['air']['vent_ls']:g} L/s through an HRV at {100 * h.p['thermal']['air']['hrv_eff']:.0f}%", f"{ld['UA_vent']:.0f}", f"{ld['dT_air']:.0f}", f"{ld['ventilation'] / 1000:.1f}"],
        [f"Air leakage, {h.p['thermal']['air']['ach50']:g} ACH50, {ld['volume_m3']:.0f} m3: stack and wind at that temperature, {ld['leak']['ls']:.0f} L/s", f"{ld['UA_inf']:.0f}", f"{ld['dT_air']:.0f}", f"{ld['infiltration'] / 1000:.1f}"],
        ["<b>Design heat load</b>", "", "", f"<b>{ld['total'] / 1000:.1f}</b>"]], [.52, .14, .18, .16]),
        P(f"t_heat {ld['t_heat']} C is ASSUMED (the January 2.5% value for Muskoka; take the official one from NBC Appendix C). No soil credit is taken on the basement walls. The air leakage is not the usual yearly ACH50 / 20: in a warm house 20 m tall at -30 C the stack effect alone pulls several times that in. {h.p['thermal']['air']['ach50']:g} ACH50 ({ld['leak']['q50_m3h_m2']:.1f} m3/h per m2 of envelope at 50 Pa) is a REQUIRED test result: the sandstone leaf is the air barrier, its upright joints and the planks' pointed in the bedding lime from outside before the glass goes on, the frames gasketed to it, and tested while the outside is still bare. "
          "No margin for pick-up after setback is added: the stone's mass makes setback pointless.")])]
    out += [P(f"Drying. The sandstone is laid with about {dr['kg_m2']:.0f} kg/m2 of quarry water and can dry only to the room, because the glass is vapour tight. By vapour alone that takes up to {dr['years_vapour']:.0f} years, {dr['first_year_kg_m2']:.1f} kg/m2 the first year; capillary flow makes it faster. Dehumidify the first winters, or season the bars before laying.")]
    return out


def services_section(h, n):
    """Building services (rockhouse.calcs.mep, rockhouse.services): loads, the plant, water and septic, power and backup, and what is hidden where."""
    from .calcs.mep import run
    from . import services as SV
    R = run(h); P = lambda t, s=B: Paragraph(stone_words(t), s); hd, c, g, d, el, b, gn, sp = R["heat"], R["cool"], R["gshp"], R["doas"], R["elec"], R["battery"], R["generator"], R["septic"]; M = h.p["mep"]
    out = [CondPageBreak(3 * inch), P(f"{n}. Building services", H1),
           P("The owner's brief of 2026-12-19: full climate control at 22-24 C with the humidity held all year, blended into the building; a ground-source heat pump on vertical bores in the rock; "
             "radiant floors that heat and cool, kept above the dew point; a dedicated outdoor-air unit (an ERV with a dehumidifying coil) bringing dried fresh air through small ducts; concealed fan-coils only where the floor "
             "cannot hold a room; a drilled well and an engineered septic system; grid power with a propane standby generator and a battery for three days. Services never cut into the stone nor cover the bare stone, "
             "and are replaceable from inside: their life is 25-50 years in a 10,000-year house. Drawings M-101 to M-201, P-101, E-101, E-102 and C-101. A design-stage sizing for the engineers."),
           P("Loads", H2),
           P(f"Room heating loads split the envelope calculation's UA (section 8, bridges included) by each room's exposed areas; the room loads with its own 150 L/s ventilation add back to its {hd['tradeoff'] / 1000:.1f} kW. "
             f"With the DOAS flow of {d['Q']:.0f} L/s at {100 * M['doas']['eff_design']:.0f}% recovery the design load is <b>{hd['design'] / 1000:.1f} kW at {hd['t_heat']} C</b>, "
             f"{hd['inf_design'] / 1000:.1f} of it air leakage at {hd['ach50']:g} ACH50 (stack and wind at that temperature), {hd['humid'] / 1000:.1f} to humidify to {100 * R['humid']['rh']:.0f}%, {hd['makeup'] / 1000:.1f} for the hood's make-up air. The plant depends on that blower-door result: at {hd['ach50_fallback']:g} ACH50 it would need {hd['fallback'] / 1000:.0f} kW, and as first drawn (1.5, no named air barrier) {hd['as_drawn'] / 1000:.0f} kW. "
             f"Cooling at 30 C / 22 C wet bulb with 24 C and 50% inside: {c['sens'] / 1000:.1f} kW sensible in the rooms ({M['gains']['occupants']} people at once, equipment diversity {M['gains']['equip_diversity']:g}), {c['lat'] / 1000:.1f} kW latent; "
             f"the stone's mass carries the walls' and roof's daily swing (equivalent temperature differences {M['solar']['dT_wall']:g} and {M['solar']['dT_roof']:g} K). The masonry heater (6.5 kW over 12 h) is a supplementary source, not counted."),
           tbl(["Zone", "m2", "Heat kW", "Floor kW", "Cool kW", "Floor + air kW", "Fan-coil"], [[z["name"] + f" ({z['level']})", f"{z['A']:.0f}", f"{z['heat'] / 1000:.2f}", f"{z['cap_h'] / 1000:.2f}", f"{z['cool_s'] / 1000:.2f}", f"{z['cap_c'] / 1000:.2f}",
                f"{z['fancoil_n']} x {z['fancoil_size']:g} kW" if z["fancoil_kw"] else "-"] for z in R["zones"] if z["heat"] > 200 or z["fancoil_kw"]], [.36, .07, .1, .1, .1, .13, .14], [i for i, z in enumerate([z for z in R["zones"] if z["heat"] > 200 or z["fancoil_kw"]]) if z["fancoil_kw"]]),
           P(f"Radiant floors: EN 1264, q = 8.92 (t<sub>f</sub> - t<sub>i</sub>)<super>1.1</super> at {M['radiant']['tf_max']['default']:g} C ({M['radiant']['tf_max']['bath']:g} C in baths) with a 1 m perimeter strip at {M['radiant']['tf_perim']:g} C, "
             f"on the floor left free by furniture (ASSUMED active shares); cooling {M['radiant']['c_cool']:g} W/m2K down to {c['tf_min']:.0f} C, {c['tf_min'] - c['dp_in']:.1f} K over the room's {c['dp_in']:.1f} C dew point. "
             f"Shortfalls over {M['radiant']['fc_min_w']} W get a concealed fan-coil (shaded): the kitchen, the theater and its lobby, the hall (into its south floor slot), the pantry and the mudroom (the stack draws the cold in low), and a unit heater in the plant room."),
           P("Plant", H2),
           tbl(["Item", "Size", "Basis"], [
               ["Ground-source heat pump", f"{g['modules']} x {g['module_kw']} kW water-to-water modules; {g['cap_design']:.1f} kW at the design fluid", f"design {hd['design'] / 1000:.1f} kW; one module lost: {R['outage']['t_hold']:.0f} C held indoors with the heater and the buffer tank's {M['outage']['backup_kw']:g} kW element"],
               ["Bore field", f"<b>{g['n']} bores x {g['depth']:.0f} m</b>, {g['spacing']:g} m apart", f"ASHRAE three-pulse with finite line sources, hot water counted: {g['L']:.0f} m needed; ground k {M['ground']['k']} W/mK, {M['ground']['t_g']} C (ASSUMED: thermal response test); fluid {M['ground']['t_f_min']} C; interference {g['tp']:.1f} K at {g['years']} years"],
               ["Annual energy", f"heat {g['Q_heat'] / 1000:.0f} MWh, cool {g['Q_cool'] / 1000:.0f} MWh", f"heat pump electricity about {g['elec_kwh'] / 1000:.0f} MWh (SCOP {M['gshp']['scop']}, EER {M['gshp']['eer_cool']})"],
               ["Cooling plant", f"{c['plant'] / 1000:.1f} kW", f"rooms less the DOAS's share, plus its coil ({(c['coil_lat'] + c['coil_sens']) / 1000:.1f} kW)"],
               ["DOAS", f"{d['Q']:.0f} L/s, {d['boost']:.0f} L/s in summer", f"OBC 9.32.3.3 {d['Q_obc']:.0f} L/s; ASHRAE 62.2 {d['Q_622']:.0f} L/s (the larger); supply dew point {c['sup_dp']:.1f} C needs the DX stage (coil alone about 9 C)"],
               ["Humidifier", f"{R['humid']['unit']} kg/h in the DOAS", f"{R['humid']['kg_h']:.1f} kg/h at the design cold; set point reset from {100 * h.p['thermal']['rh_winter']:.0f}% to {100 * R['humid']['rh']:.0f}% in cold snaps"],
               ["Kitchen make-up air", f"{R['hood']['makeup']} L/s, {R['hood']['coil_kw']:.0f} kW coil", "its own unit, interlocked with the hood: neither runs without the other"],
               ["Radon", f"fan {M['radon']['fan_w']} W on the gravel under a membrane", f"the house pulls {R['radon']['house']:.0f} Pa on its basement floor at the design cold, a passive pipe {R['radon']['passive']:.0f}: it needs the fan"],
               ["Hot water", f"{R['dhw']['tanks']} x {R['dhw']['tank_l']} L at 60 C, 8 kW heat pump", f"peak hour {R['dhw']['peak40']:.0f} L at 40 C (tubs and showers ASSUMED)"]], [.2, .35, .45]),
           P("Water, drainage, septic", H2),
           P(f"Drilled well {R['well']['depth']:.0f} m (yield {M['well']['yield_ls']} L/s ASSUMED; pump test it) for {R['well']['day']:.0f} L/day, two 2000 L cisterns, pressure tank and booster, sediment filter, softener and UV. "
             f"{len(R['fixtures']['list'])} fixtures, {R['dfu_total']:g} drainage fixture units: two 4 in stacks in drywall chases, a 4 in building drain at 2% (OBC 7.4, ASSUMED table values). Basement fixtures are pumped: nothing lies under the basement floor's glass. "
             f"Septic design flow <b>{sp['Q']:,.0f} L/day</b> ({R['doas']['beds']} bedrooms {sp['Q_beds']:,} L plus the larger of floor area, {sp['Q_area']:,} L for {sp['area_m2']:.0f} m2, and fixture units, {sp['Q_fu']:,} L): "
             f"{100 * sp['Q'] / sp['limit']:.0f}% of the 10,000 L/day limit for a Part 8 system, with the galleries' floor counted. " + ("<b>It is over, so an Environmental Compliance Approval (ECA) from Ontario's environment ministry is required before construction</b>; the owner will apply for it, and it is priced. " if sp["Q"] > sp["limit"] else "") + f"Tanks {sp['tank']:,.0f} L, a Level IV treatment unit and a raised Type A bed on imported fill on the bare rock "
             f"(stone {sp['stone']:.0f} m2, sand {sp['sand']:.0f} m2, a {M['septic']['mantle_m']:g} m mantle)."),
           P("Power and backup", H2),
           tbl(["Item", "Size", "Basis"], [
               ["Service", f"<b>{el['service']} A</b>, 120/240 V, underground", f"CEC 8-200: {el['calc'] / 1000:.1f} kW = {el['amps']:.0f} A, x {M['elec']['growth']} for growth"],
               ["Generator", f"<b>{gn['kw']} kW</b> propane, auto-start; {gn['tank_usg']} USWG tank", f"design-day peak {el['peak_kw']:.1f} kW plus {M['generator']['charge_kw']:g} kW of charging, x {M['generator']['margin']}; {gn['lpd']:.0f} L/day, {gn['days']:g} days a tank; an electric vaporizer ({R['propane']['vaporizer']} kg/h): the tank gives no useful vapour at -30 C"],
               ["Battery, whole house", f"<b>{b['whole_nominal']:.0f} kWh</b> ({b['whole_modules']} x {M['battery']['module_kwh']:g} kWh), PCS {b['pcs_kw']} kW", f"3 days at a {b['t_snap']:g} C cold snap: {b['day_whole']:.0f} kWh/day ({b['snap_heat']:.1f} kW of heat at COP {M['gshp']['cop_snap']}); usable at end of life {b['whole_usable']:.0f} kWh"],
               ["Battery, essentials only", f"<b>{b['ess_nominal']:.0f} kWh</b> ({b['ess_modules']} modules)", f"well, septic, fridges, lights, network, ERV fans, circulators: {b['day_ess']:.0f} kWh/day; the heater and propane carry the heat"]], [.2, .32, .48]),
           P("Battery prices are CATL's recent cell prices, not residential retail: LFP cells at US$59-65/kWh (CATL Mall, 314 Ah and 587 Ah; carnewschina.com, 2026), or a containerized TENER-class block at US$80-105/kWh (a third-party estimate), "
             "at 1.38 CAD/USD and 0-10% duty (ASSUMED). Round them goes a listed system (UL 9540 / CSA C22.2 No. 340) so ESA can permit it: racks, BMS, thermal and enclosure at $80-200/kWh (ASSUMED), the PCS, the pad and fire separation, and the install. "
             f"The whole-house battery is about $0.39-0.79M; the essentials-only one about $0.09-0.24M. At {b['whole_nominal']:.0f} kWh it is utility-scale for a house: it needs the ESA's and the utility's review."),
           P("What is hidden where", H2),
           P("The plant stands in the unfinished east half of the basement on free-standing frames, 1 ft off the stone. Trunks run in the floor zones (11 in clear under the joists, over the ceiling board), crossing the "
             f"frame beams by designed web openings ({sum(1 for r in SV.RUNS if r['kind'] in ('duct', 'pipe', 'drain'))} trunks). Risers rise in drywall chases with access panels: CW in the study / laundry and CW2 in bedroom 2 above it, CE in bedroom 3, each on the stone between two windows, CP on the pantry's west wall. "
             "The bare-stone rooms (hall, entry, rec room, lobby, lower hall) get only brushed stainless floor slots fed from below; the attic floor's ribs at the frames split the rec room's slots into bays. "
             f"{len(SV.SLEEVES)} sleeve stones, set in their courses when they are laid, are the only services in stone: the ground loop, the service and feeder conduits, the water line, the sewer, the main vent, the DOAS intake and exhaust (granite snorkels at the east gable), the range hood and its make-up air, the propane, the heater's outdoor air (also through the east cross wall and in the threshold of the round room's north arch) and the radon pipe. "
             "<b>No roof penetration</b> but the heater's stack: the stacks end in air admittance valves and the one open vent leaves below grade to a granite vent pillar (an alternative solution, OBC 7.5)."),
           P("Open items: the bore field needs a thermal response test; the well's yield, a pump test; the septic system requires the ministry's approval (ECA) before construction; the sidewall/pillar venting and the AAVs need approval as an alternative solution; "
             "the web openings in the frame beams need the steel designer's check; a mechanical engineer's room-by-room CSA F280 calculation must replace this estimate.")]
    return out


def build():
    h = House(); p = h.p; L = checks.loads(h); CK = checks.run(h); q = checks.quantities(h); T = thrust_run(h); P = lambda t, s=B: Paragraph(stone_words(t), s); E = []; gw = ST.granite_weights(h)
    n_bad = sum(not c.ok for c in CK); tight = sorted((c for c in CK if c.ratio <= 1), key=lambda c: -c.ratio)[:8]; AS = checks.allstone(h); g0 = min(min(v["starts"]) for k, v in AS["rib"].items() if "0.6" in k); g5 = min(min(v["starts"]) for k, v in AS["rib"].items() if "0.5" in k); W5 = min(q for v in AS["wall"].values() for q in v["0.5"].get("with_pier", v["0.5"]["alone"]))
    pj = p["project"]; ver, rev = pj.get("version", ""), pj["rev"]
    E += [P("RockHouse calculation report", S["Title"]), P(f"Version {ver}, revision {rev}, {pj['date']}. Plan {h.L:g} ft x {h.D:g} ft inside the stone, roof pitch {math.degrees(h.pitch):.1f} deg, frame bays {h.bays[0]:g} ft (wings) and {h.bays[1]:g} ft (great hall)."), P("<b>Issued for engineering review. Not for construction.</b> These are unsealed design calculations. An Ontario professional engineer must check and seal the structure, with site-specific climate, ground and stone test data, before anything is built.")]
    E += [P("1. Result", H1), P(f"{len(CK)} checks were run and {'all pass' if not n_bad else str(n_bad) + ' FAIL'} with the assumptions in section 2. The closest to their limits are below. A use of 1.00 means no reserve.")]
    bad = [c for c in CK if not c.ok]
    if bad: E += [P("<b>Failing:</b> " + "; ".join(f"{c.group}: {label(c)[0]}, use {c.ratio:.2f}" for c in bad) + ". Each is an open item at the end of this report, with its fix.")]
    E += [tbl(["Check", "Demand", "Limit", "Use"], [[f"{c.group}: {label(c)[0]}", num(c.demand, c.unit), num(c.capacity, c.unit), f"{c.ratio:.2f}"] for c in tight], [.58, .16, .16, .1])]
    E += [P("What the numbers do not prove", H2), P(f"1. <b>Earthquake.</b> There is no steel in the roof or walls since 2026-12-22. A rib standing alone starts to rock at {g0:.3f} g ({g5:.3f} g if friction is 0.5), and {p['climate']['Sa02']:.3f} g is asked of it, taken 1.5 times stronger at the roof: ribs alone do not pass. The planks, keyed and tongued into one plate a slope (sheet S-106), carry the rest to the cross walls and gables, and every one of those stands it (the worst {W5:.2f} times over at friction 0.5, with its granite pier helping). All of this rests on <b>measured friction, keys and tongues driven tight, and packed joints</b>; a structural engineer must accept dry stone with no ductility and the factor of 1.5. The bars on their plates were shaken in 3-D with 16 records, {'in all three directions at once' if ST.roof_bars(h) == 'bay' else 'along one line at a time and with no vertical shaking'}: none fell at the design level or at 2.1 times it (about 1 in 10,000 years, an estimate)."),
          P(f"2. <b>Arch reserve.</b> The usual target for a permanent stone arch is a geometric factor of 2. Under self-weight these ribs reach {min(d['gsf'] for d in T if d['case'] == 'Self-weight'):.2f} to {max(d['gsf'] for d in T if d['case'] == 'Self-weight'):.2f} without steel; the lowest factor in any case that stands is {min(d['gsf'] for d in T if d['gsf']):.2f}."), P("3. <b>Water tightness.</b> The joints are checked by geometry and pressure head only. The roof side lap assumes 75% pressure equalization, and the loose granite baffle in every wall perpend is unproven (see the stone kit section). Build and spray-test a full-size wall and roof panel before ordering stone."),
          P(f"<b>Two leaves, bonded by stone.</b> The cellular glass runs between the sandstone and the pier, so the rib's thrust reaches the pier only through granite struts (section 8). Since 2026-12-19 a pair of climbing struts crosses on {len(p['pier']['struts']['PZ'])} courses from {min(p['pier']['struts']['PZ'])} to {max(p['pier']['struts']['PZ'])} (not where a lintel sits over the course above), each hooked at both ends (a foot under the pier block, a head behind the sandstone's nib), so they carry tension as well as thrust: about {ST.zstrut_tension(ST.Joint(h, 'wall'), p['materials'])['T']:.0f} kN each, set by the foot. No steel crosses the glass."),
          P("<b>" + RISK.split(". ")[0] + ".</b> " + ". ".join(RISK.split(". ")[1:])),
          P("4. <b>Life of the steel.</b> There is no evidence for stainless steel beyond about a century. That is why no stone relies on it. The floors are galvanized steel (owner, 2026-12-22): a replaceable part, kept 1 in clear of the stone and on duplex shims so rust cannot jack a joint. The stone does not need them."), P("5. <b>10,000 years</b> applies to the granite, sandstone and footings. Glass, framing, drywall and equipment are replaceable parts with ordinary lives.")]
    E += [P("2. Assumptions and sources", H1)]; c = p["climate"]; m = p["materials"]; w = p["weathering"]
    rows = [["Ground snow Ss / Sr", f"{c['Ss']} / {c['Sr']} kPa", "PLACEHOLDER. Official OBC SB-1 value not obtained"], ["Wind q(1/50)", f"{c['q50']} kPa", "PLACEHOLDER"], ["Earthquake Sa(0.2)", f"{c['Sa02']} g", "NBC hazard tool, Muskoka, hard rock XA, 2% in 50 years; elastic, RdRo = 1.0. Confirm at the lot"], ["Snow on roof", f"{L['snow']:.1f} kPa", f"0.8 Ss + Sr. No reduction taken for the {math.degrees(h.pitch):.0f} degree slope"],
            ["Rock bearing", f"{p['rock_bearing_kpa']:.0f} kPa", "ASSUMED for sound Shield rock. Geotechnical report needed"], ["Stone friction", "0.6", "ASSUMED"], ["Granite", f"{m['granite']['gamma']} kN/m3, f'c {m['granite']['fc']} MPa", "ASTM C615 minimum values"], ["Sandstone", f"{m['sandstone']['gamma']} kN/m3, f'c {m['sandstone']['fc']} MPa, rupture {m['sandstone']['mor']} MPa", "ASSUMED. Test the actual quarry stone"],
            ["Long-term stone tension", "20% of rupture strength", "ASSUMED limit for slow crack growth"], ["Duplex 2205 (straps, seats, mullions)", "Fy 450 MPa, Fu 620 MPa", "Plate minimums"], ["Floor steel, 350W galvanized", f"Fy {m['steel_floor']['Fy']} MPa", "CSA G40.21; replaceable"], ["Rejected quarry blocks", "same strengths as prime stone", "ASSUMED once every piece is sounded (ultrasonic) and graded. Odd blocks: used only in compression. Footing blocks too long for one: sound blocks refused for their colour, which may bend; nobody sees them. Stone that shows is first choice, of one colour. No accept / reject threshold was found: the quarry trial must set one"], ["Granite surface loss, design", f"{w['design']} mm per 1,000 years", "Mean for igneous outcrops, Portenga and Bierman 2011, GSA Today 21(8)"], ["Surface loss, upper", f"{w['upper']} mm per 1,000 years", "Mean for temperate outcrops of all rock types, same source"], ["Sheltered walls", "half the upper rate", "ASSUMED"], ["Rain", "2 mm drops falling at 6.5 m/s", "ASSUMED typical drop"],
            ["Thermal: cellular glass between the leaves", f"k sandstone {p['thermal']['k_sandstone']}, granite {p['thermal']['k_granite']}, cellular glass {p['thermal']['cg']['k']} W/mK (sd {p['thermal']['cg']['sd_m']} m), ground {p['thermal']['k_ground']}; "
             f"Rsi {p['thermal']['Rsi']} ({p['thermal']['Rsi_still']} still air, {p['thermal']['Rsi_up']} roof), drained gap R {p['thermal']['R_vent']}; indoor {p['thermal']['t_in']} C, RH {100 * p['thermal']['rh_winter']:.0f}% all winter; outdoor {p['climate']['t_min']} C", "ASSUMED handbook values; cellular glass design value. Test the quarry stone"]]
    E += [tbl(["Item", "Value", "Basis"], rows, [.24, .3, .46], [i for i, r in enumerate(rows) if "PLACEHOLDER" in r[2] or "ASSUMED" in r[2]]), P("Shaded rows are placeholders or assumptions to confirm.", C)]
    E += [P("3. Loads and weight", H1), P(f"Roof dead load is {L['roof_dead']:.1f} kPa on plan: granite {L['granite'] - L['glass']:.1f}, cellular glass {L['glass']:.2f} and sandstone {L['plank']:.1f}. The granite figure uses the true bar solids, including lands, heels, tails and noses, which weigh {100 * (gw['roof_factor'] - 1):.1f}% more than a flat slab. Ridge saddles add {L['ridge_line']:.1f} kN/m and eave blocks {L['eave_line']:.1f} kN/m. Factored roof load is {L['roof_factored']:.1f} kPa (1.25 dead + 1.5 snow).")]
    gr = [("Roof granite", "roof_granite", 168.7), ("Wall granite", "wall_granite", 168.7), ("Pier granite", "pier_granite", 168.7), ("Sandstone walls", "sandstone_walls", PCF), ("Sandstone ribs", "ribs", PCF), ("Sandstone planks", "planks", PCF)]
    E += [tbl(["Stone", "Cubic feet", "Short tons"], [[a, f"{q[k]:,.0f}", f"{q[k] * g / 2000:,.0f}"] for a, k, g in gr] + [["<b>Total</b>", f"{sum(q[k] for _, k, _ in gr):,.0f}", f"{sum(q[k] * g / 2000 for _, k, g in gr):,.0f}"]], [.5, .25, .25])]
    E += [P("4. Member and envelope checks", H1), P("Use = demand divided by limit. Steel follows the CSA S16 / AISC 370 form with a resistance factor of 0.9.")]
    for g in dict.fromkeys(x.group for x in CK): E += [P(g, H2), tbl(["Item", "Demand", "Limit", "Use", "Basis"], [[label(x)[0], num(x.demand, x.unit), ("at least " if x.kind == "min" else "") + num(x.capacity, x.unit), f"{x.ratio:.2f}" if x.ratio > 0 else "clear", label(x)[1]] for x in CK if x.group == g], [.3, .15, .16, .07, .32])]
    E += [PageBreak(), P("5. The stone roof", H1), P("Method: limit analysis with no tension in any joint. If one line of thrust fits inside the stone, the arch stands. The geometric factor is how far every section could shrink toward its middle before no line fits."), fig(arch_fig(h)), P(f"The figure uses the model's frame bays ({h.bays[0]:g} ft and {h.bays[1]:g} ft). The table below comes from calcs.thrust.run, which still uses tributary widths of 9 ft and 12 ft; with the model's bays the factors change by less than 0.01.", C)]
    E += [tbl(["Rib", "Load case", "Factor", "Crown thrust", "Base load"], [[d["rib"], d["case"], f"{d['gsf']:.2f}" if d["gsf"] else "<b>no line fits</b>", f"{d['H']:.0f} kN" if "H" in d else "-", f"{d['Vb']:,.0f} kN" if "Vb" in d else "-"] for d in T], [.16, .4, .16, .14, .14], [i for i, d in enumerate(T) if not d["gsf"]])]
    E += [CondPageBreak(2.5 * inch), P("6. Sawn bar joints", H1), P("These come from Boolean operations on the same 3D solids that are exported as STL files: a field bar (on the roof a 36 in, one-course length of the section) set among its four neighbours, then lowered in, then pulled out. The 10,000-year columns repeat the test with the weather face worn back by the upper rate (87 mm).")]; V = [ST.verify(h, k, e) for k in ("roof", "wall") for e in (0, 87)]; ed = ST.verify_edges(h); co = ST.verify_corner(h)
    E += [tbl(["Test", "Roof bar, new", "Roof bar, 10,000 yr", "Wall bar, new", "Wall bar, 10,000 yr"], [["Overlap with neighbours (cu in)"] + [f"{sum(v['overlap_in3'].values()):.1f}" for v in V], ["Collision while lowered into place (cu in)"] + [f"{v['assembly_collision_in3']:.1f}" for v in V], ["Pulled out: roof heel binds within 1.5 in (cu in); wall moves until its ties bind (in)"] + [f"{v['pullout_bind_in3']:.1f}" if "pullout_travel_in" not in v else f"{v['pullout_travel_in']:.2f} in" for v in V], ["Vertical climb over the upstand (mm)"] + [f"{v['upstand_mm']:.0f}" for v in V], ["Stone in front of the gutter slot (roof) or baffle (wall) (mm)"] + [f"{v['side_lip_left_mm']:.0f}" for v in V], ["Bed falls outward (deg)"] + [f"{v['shoulder_fall_deg']:.0f}" for v in V], ["Weight (lb)"] + [f"{v['weight_lb']:,.0f}" for v in V]], [.36, .16, .16, .16, .16]),
          Spacer(1, 6), P(f"Eave, verge, ridge and corner stones, and the baffle lowered into its kerfs and under the next course: the largest overlap in any position or while being set is {max(list(ed.values()) + list(co.values())):.1f} cu in. Drawings ST-101 to ST-106.")]
    E += [P("7. Rain reaching the glass", H1), P("Straight-line rain past both the eave nose and the granite leg below it. Gusts, splash and eddies are not modelled.")]
    g = h.glass; hgt = lambda z, s0, s1: "dry" if z <= s0 else ("fully wet" if z >= s1 else f"wet {z - s0:.1f} ft above sill"); z2 = next(o for o in h.openings if o.wall == "S" and o.level == "second" and o.kind == "window"); z1 = next(o for o in h.openings if o.wall == "S" and o.level == "main" and o.kind == "window")
    E += [tbl(["Wind at wall", "Two-storey window", "Wing windows, main floor", "Wing windows, second floor"], [[f"{r[0]} m/s ({r[0] * 3.6:.0f} km/h)", hgt(r[1], g["z0"], g["z1"]), hgt(r[2], z1.z0, z1.z1), hgt(r[2], z2.z0, z2.z1)] for r in checks.rain_reach(h)], [.22, .26, .26, .26])]
    n = 8; E += envelope_section(h, n); n += 1
    cmp = bill_compare()
    if cmp:
        cols, rows = cmp; hd = {"v1": "v1", "keyed": "v2 rev B, keyed block", "v2": f"v2 rev {rev}, stone kit"}
        E += [CondPageBreak(3 * inch), P(f"{n}. Version 1 to version 2", H1), P(f"From the bills of quantities in out/v1 and out/v2" + (f", and the revision B bill (git {KEYED})" if "keyed" in cols else "") + f". Version 2 is {h.D:g} ft deep instead of 36 ft, with a finished attic, corner suites and an H gallery. Revision B built it from keyed blocks; revision {rev} builds it from the sawn-bar stone kit (section {n + 1}). Change is v1 to revision {rev}."),
              tbl(["Quantity"] + [hd[k] for k in cols] + ["Change"], rows, [.4] + [.45 / len(cols)] * len(cols) + [.15])]; n += 1
    W_, R_ = ST.Joint(h, "wall"), ST.Joint(h, "roof")
    E += [P(f"{n}. Stone kit: what changed from the keyed block, and why", H1),
          P(f"Revision B cut every wall and roof stone as a keyed block: dovetail keys in pockets in the sandstone, a half-lap, gutter and water-stop rib at every perpend, and shapes that a saw cannot reach. That gave hundreds of shapes, most made only a few times, and most of the machining was positioned work on single pieces. The research in docs/kit_research.md measured where the types and the machining come from, and revision {rev} adopts its recommendations:"),
          P(f"1. <b>Wall skin as a sawn bar</b> ({W_.width:g} and {W_.width / 2:g} in, {W_.course:g} in course, {W_.t:g} in thick). The v2 wash, upstand and drip stay. Since the owner's decision of 2026-12-18 the bar has no tail: it stands on a level land, and two loose granite ties (WT) hook a dovetail kerf in its back to a rebate in the sandstone, across the drained gap and the cellular glass (section 8). Each end has one saw kerf for a loose granite baffle strip in place of the half-lap, gutter and rib (kit_research 4.1)."),
          P(f"2. <b>Everything on an 18 x 21 in lattice, from stock lengths</b>: 36 and 18 in granite; 36, 18 and 24 in sandstone with 12 and 30 in closers. Every pier and opening lands on the lattice, so no run needs a cut-to-fit piece (4.2)."),
          P(f"3. <b>Roof bar on a {R_.course:.2f} in course</b> (18 in on plan, one wall course of rise), planks as plain bars with one rebate, level sawn seats and straight sawn grooves for the loose keys and tongues (4.3)." + (f" Since 2026-12-25 the roof bars are {KD.bar_words(h)}, of {KD.TONE}." if ST.roof_bars(h) == "bay" else "")),
          P("4. <b>Rib as one ring of wedges</b> on the v2 soffit, on level-bedded springers in the sandstone wall (4.4). <b>Piers of plain blocks, and a flat-arch head and a sill for every opening</b>, because v2 had no head pieces (4.5). Since concept A the piers stand outside the cellular glass and take the thrust on granite struts (section 8)."),
          P("<b>Two items are not proven.</b> (a) The <b>wall baffle</b> is a loose part. Open joints with baffles are the usual drained joint of precast cladding, and it is equal to v2 by this report's criteria (cover, upstand, drainage to the wash), but a baffle left out is not seen afterwards. It needs a <b>spray test on a full-size wall mock-up</b> before stone is ordered (kit_research 5.4). (b) The <b>roof keeps the v2 sawn side lap</b> over a gutter slot. Behind it stands a loose granite strip (2026-12-22), a second line that also stops the bars sliding off their plates; the lap does not rely on it. Spray-test the joint with the strip in and out. If the wall test fails, the fallback is a sawn half-lap on the wall bar (4.1).")]
    if cmp:
        get = lambda nm: [r for r in rows if r[0].startswith(nm)][0]
        t, pr, pc = get("Stone types"), get("Machining programs"), get("Stone pieces")
        E += [P(f"Result: {pc[-2]} stones of {t[-2]} types and {pr[-2]} programs" + (f", against {pc[2]} stones of {t[2]} types in revision B" if "keyed" in cols else "") + ". The kit holds more stone because it adds heads, through-wall sills and bonded piers that revision B did not have.")]
    from .calcs import heater as CH; HR = CH.run(h); o, b_, y_, st_, bs_ = HR["output"], HR["bearing"], HR["yoke"], HR["stack"], HR["basin"]; n += 1
    E += [CondPageBreak(3 * inch), P(f"{n}. The masonry heater", H1),
          P(f"The owner's choice of 2026-12-19: one oiled soapstone column with 24 twisting flutes in the middle of the great hall, in a sunken pit of four quadrant sofas; "
            f"see A-503. The pit is {2 * HT.PIT['r_rim']:.1f} ft across (owner 2026-12-20: the sofas 1 ft farther from the heater, the pit 2 ft wider, {HT.seats()['seats']} seats at {HT.SEAT_W * 12:.0f} in "
            f"along the cushions' mid-depth instead of 12), its stone ring beam on a round sandstone wall, rock to beam, round the tasting room 0H5 under the pit (owner 2026-12-20: {HT.round_room_area():.0f} sq ft, a round table round the hearth pier), with two {2 * HT.ROUND['R']:g} ft voussoir arches that stand by thrust in stone alone. The firebox ({HT.FB['w']:g} x {HT.FB['d']:g} x {HT.FB['h']:g} ft) is glazed on all four faces (owner 2026-12-20), a light of {HT.FB['door'][0]:g} x {HT.FB['door'][1]:g} ft looking down each aisle, "
            f"between four soapstone corner posts under a lintel course; N and S are the loading doors. With glass all round, the smoke can no longer run down beside the firebox, so it is a bell heater: "
            f"two throat slots into a bell filling the flare, the gas falling along its 6 in soapstone walls to ports at the foot of a firebrick riser, a 12 x 16 in flue with an 8 in insulated stainless liner in it (replaceable) up the column, the rec-room shell and a granite stack on the ridge. "
            f"Every light has a black granite hearth {HR['hearth_ext']['front_mm']} mm in front and {HR['hearth_ext']['side_mm']} mm each side (OBC 9.22.5.1 with its raised-firebox increase; CSA B365; MFeuV), "
            f"48 in clear of upholstery in front of the glass (CSA B365) and {min(c['upholstery_ft'] for c in HR['clearances'].values()) * 12:.0f} in to the nearest sofa in any direction (IRC R1002.5: 36 in). "
            f"No listed four-sided heater core exists: this is an engineered, unlisted design for the heater mason and the building official (ASTM E1602 / CSA B365)."),
          tbl(["Quantity", "Value", "Basis"], [["Fuel a firing", f"{o['fuel_kg']} kg (firebox allows {o['fuel_max_kg']})", "900 cm2 of firebox surface a kg"], ["Heat a firing", f"{o['heat_kwh']} kWh: {o['kw_12h']} kW over 12 h, {o['kw_24h']} kW over 24 h", "78 %, 4.16 kWh/kg"],
                   ["Bell", f"{o['bell_m2']} m2 inside, flue gas out {o['t_flue']} C, efficiency {o['eta']:.0%}", "NTU model, ASSUMED coefficients"], ["Flue and draft", f"gas {HR['flue']['t_top']} C at the top, liner wall {HR['flue']['t_wall']} C (dew point {HR['flue']['dew']:.0f}); draft {HR['flue']['draft']:.0f} Pa against {HR['flue']['loss']:.0f}", f"bare stone flue: about {HR['flue']['t_bare']} C, wet; {HR['flue']['air_ls']:.0f} L/s of outdoor air by its own duct, damper by the wall"], ["Through the glass", f"{o['glass_kwh']} kWh a firing while it burns ({o['glass_m2']} m2 of glass)", "4 kW/m2 over 2 h, ASSUMED"],
                   ["Corner posts, lintels", f"{HR['posts']['stress_MPa']:.2f} MPa (limit {HR['posts']['limit_MPa']:.1f}); lintel {HR['lintel']['arching_MPa']:.2f} MPa arching, {HR['lintel']['stress_MPa']:.1f} MPa with none", f"soapstone f'c {CH.SOAP['fc']:g}, MOR {CH.SOAP['mor']:g} MPa, ASSUMED"],
                   ["Active mass", f"{o['active_t']} t of soapstone and firebrick, mean rise {o['mean_rise_K']} K a firing", "lower body, FL to the flare's top"],
                   ["Surface, peak", f"body {o['t_body']:.0f} C, light surrounds {o['t_hot']:.0f} C, column {o['t_column']:.0f} C (room 20 C)", f"peak release {o['peak_kw']} kW, h 9 W/m2K"],
                   ["Weight", f"soapstone {HR['soapstone_t']} t ({HR['soapstone_ft3']} ft3); all heater stone {HR['mass_t']} t", "pit, basin, ring beam, round wall, core, shell, yoke, stack"],
                   ["Hearth pier on rock", f"{b_['hearth_pier_kPa']} kPa ({b_['hearth_pier_kN']} kN factored)", f"limit {b_['rock_kPa']} kPa"], ["Round wall on rock", f"{b_['round_wall_kPa']} kPa ({b_['round_wall_kN']} kN factored)", f"pit live load {CH.LIVE_PIT} kPa, ASSUMED; the hall beams and joists round the pit"],
                   ["Round wall in compression", f"{HR['round_wall']['min_course_MPa']:.2f} MPa at its narrowest course, {HR['round_wall']['springer_MPa']:.2f} MPa under a springer (limit {HR['round_wall']['limit_MPa']:g})", "factored, 0.2 f'c"],
                   ["Round room arches", f"geometric safety {HR['round_arches']['balanced']['gsf']:.2f} balanced, {HR['round_arches']['unbalanced']['gsf']:.2f} with one half unloaded (2.0 wanted)", f"stone only: thrust line in the {HR['round_arches']['ring_ft'] * 12:.0f} in ring, no sliding at friction {CH.MU:.2f}"],
                   ["Ring beam", f"{HR['ring_beam']['stress_MPa']:.2f} MPa (limit {HR['ring_beam']['limit_MPa']:.1f}) over each {HR['ring_beam']['clear_ft']:g} ft arch", "stone, simple span, all of the pit on the ring; the wall carries it elsewhere"],
                   ["Hall beams at the pit", f"B2 stop on the ring's ledge: spans {', '.join(f'{L_:.1f}' for g_, sd, L_ in HR['floor_beams']['spans_ft'][:2])} ft", "wall to ledge; ledge to the spiral's curb"],
                   ["Column, no steel", f"{HR['column_stone_only']['capacity_g']:.2f} g against {HR['column_stone_only']['demand_g']:.3f} g", "three-hinge rocking, flare to yoke"],
                   ["Raked flue and stack, no steel", f"{HR['flue_line']['need']['dead']:.0%} of the stone's half-width used at rest, {max(HR['flue_line']['need'].values()):.0%} in the design earthquake", "no-tension line of force, lights to cap"],
                   ["Stone yoke", f"{y_['stress_MPa']:.2f} MPa (limit {y_['limit_MPa']:.1f}); lean {y_['lean_thrust_kN']} kN + seismic {y_['seismic_kN']} kN", "bending both ways, one beam"],
                   ["Stack", f"rocking {st_['capacity_g']:.2f} g against {st_['demand_g']:.2f} g; top z {st_['top_z']:g}", "stone only, 3 ft above the ridge"],
                   ["Basin slab", f"{bs_['stress_MPa']:.2f} MPa (limit {bs_['limit_MPa']:.1f})", f"{bs_['span_m']} m radial span"]], [.2, .5, .3]),
          P("<b>No steel holds stone.</b> The attic floor's steel frame round the core gives lateral bearing only; without it the column and flue still stand between the flare and the stone yoke on the rib leaves. "
            "The stack bears on the flue shell and laps the roof with two courses of its own stones, no flashing and no sealant. The 22 roof stones it touches are trimmed on site. "
            "<b>Risks:</b> (1) the stack is a stone thermal bridge through the roof's cellular glass, about 2.8 W/K; (2) a firing heats the soapstone 35-40 K, so its joints are dry and its courses free to move "
            "(no mortar in the soapstone); (3) the surface temperatures use a simple release curve and a 9 W/m2K coefficient: a heater mason's own sizing must confirm them; (4) the pit's live load and the rock under the piers need the geotechnical report.")]
    n += 1; E += services_section(h, n)
    E += [P(f"{n + 1}. Open items for the professionals", H1)] + [P(f"{i}. {t}") for i, t in enumerate(["Replace the placeholder snow, wind and earthquake values with the official ones for the site.", "Geotechnical report: rock quality, the bench between pier footings and the basement cut, groundwater, and a gravity outlet for the drain.", "Quarry tests: strength, absorption, freeze-thaw and thermal expansion for both stones.", "Full-size wall and roof mock-up with a wind-driven rain spray test before ordering stone: above all the loose baffle in the wall perpends, and the roof side lap. Check every baffle at setting.", "Connection design, erection bracing and centering under the ribs.", RISK, "Two leaves: check the granite struts across the glass behind the frame piers (PS level, PZ climbing), their seating in the pier and the sandstone's bed rebate, and the wing ribs' earthquake reserve with the leaves apart.",
                  "Skin: the bar's weight lies only " + f"{ST.verify(h, 'wall')['cg_n_in'] - ST.Joint(h, 'wall').land:.2f}" + " in inside the front edge of its land; any push leans it on its ties. Confirm the 2 kPa tie load (cladding Sp, corner wind) and test the ties' necks and lugs.",
                  "Energy: the whole-house trade-off and the design heat load in section 8 are design-stage estimates. An energy advisor's certified SB-12 model is needed, and a blower-door target agreed with the heat-pump designer.",
                  f"Services (section {n}): a mechanical engineer's CSA F280 room loads and the radiant and DOAS design; a thermal response test before the bore field is fixed; a pump test of the well; the septic designer's work (the flow is over the Part 8 limit: an ECA is required); "
                  "approval of the AAVs and the below-grade vent to the pillar as an alternative solution; the steel designer's check of the beam web openings; the ESA's and the utility's review of the battery.",
                  "Eave and footings: the eave break (the warm plank row cut back at the wall line) and the footings through the floor's glass are 2-D results (section 8). A 3-D model at the corners and the verges, where the planks still run out over the gable heads.",
                  "Construction moisture: the sandstone dries only to the room. Dehumidify the first winters or season the bars; monitor.", "Zoning: the ridge is about " + f"{h.ridge_top - h.lv['grade']:.0f} ft above grade, so a variance is likely."], 1)]
    out = ROOT / "out" / "RockHouse_calculations.pdf"; foot = lambda cv, d: (cv.setFont("Helvetica", 7.5), cv.drawString(.7 * inch, .45 * inch, f"RockHouse calculations, version {ver}, revision {rev}. Unsealed, for engineering review."), cv.drawRightString(7.8 * inch, .45 * inch, f"Page {d.page}"))
    SimpleDocTemplate(str(out), pagesize=letter, leftMargin=.7 * inch, rightMargin=.7 * inch, topMargin=.65 * inch, bottomMargin=.75 * inch, title=f"RockHouse calculation report, {ver} rev {rev}", author="RockHouse").build(E, onFirstPage=foot, onLaterPages=foot); return out


if __name__ == "__main__": print(build())
