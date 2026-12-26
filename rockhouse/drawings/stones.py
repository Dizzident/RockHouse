"""Stone shop drawings: types, bar joints, roof edges, kit lattice, ribs, piers and heads, and the piece catalogue.

Every detail here is a cut through, or a view of, the stones that pieces.Shell sets: nothing is redrawn by hand. Sizes in
notes come from stone.Joint and the catalogue (stone.Kit); counts come from the placed pieces."""
from rockhouse.stonedata import PCF
import json
import math
from collections import Counter, defaultdict
import numpy as np
import shapely.geometry as sg
from shapely.ops import unary_union
from .engine import Sheet, View, ftin, inch
from . import kitdraw as KD
from .. import stone as ST
from ..calcs import checks
from ..model import ROOT

GRAN, SAND = 168.7, PCF          # lb / cu ft
IN = '1 1/2" = 1\'-0"'


def M12(rows): return np.array(rows, float) * 12.0                  # world feet -> drawing inches


def plane_y(y0, look=1):
    """Section on y = y0 looking north (look 1, u = x) or south (look -1, u = -x), inches."""
    return M12([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, y0]]) if look > 0 else M12([[-1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, -y0]])


def plane_x(x0): return M12([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -x0]])          # on x = x0 looking west, u = y


def plan_gable_w(z0, D): return M12([[0, -1, 0, D], [1, 0, 0, 0], [0, 0, 1, -z0]])     # plan of the west gable: u along it as seen from outside, v inward


def stones(v, h, M, win, sel=lambda p: p.kind != "steel", lw=.5, codes=False, th=.075, beyond=None):
    """Cut the model on M within win (u0, v0, u1, v1): stones beyond within `beyond` (light), then the cut stones."""
    if beyond: KD.draw(v, KD.seen(h, M, beyond[1], win, near=0.0, far=-beyond[0]), "beyond", "light", lw=.3, z=1.5)
    C = KD.cut(h, M, sel, win); KD.draw(v, C, None, "edge", lw=lw)
    if codes:
        for p, g in C:
            q = g.representative_point()
            if win[0] < q.x < win[2] and win[1] < q.y < win[3] and g.area > (th * 4 / v.s) ** 2: v.text(q.x, q.y, p.code, th, bg=True)
    return C


def label_codes(v, items, th=.07, only=None):
    """Catalogue code of each piece, at a point inside the part of it that the view shows."""
    for it in items:
        p, g = it[0], it[1]
        if only and not only(p, g): continue
        g = g.intersection(v.clip) if v.clip is not None else g
        if g.is_empty or g.area < 1e-6: continue
        q = g.representative_point(); v.text(q.x, q.y, p.code, th, bg=True)


def J(h): return ST.Joint(h, "wall"), ST.Joint(h, "roof")


def at(C, pre, clip=None):
    """A point inside the first cut piece whose code starts with `pre` (for leaders)."""
    for p, g in C:
        if p.code and p.code.startswith(pre):
            g = g.intersection(clip) if clip is not None else g
            if not g.is_empty: q = g.representative_point(); return (q.x, q.y)
    raise KeyError(pre)


# ------------------------------------------------------------ ST-101 stone types
def block_types(h, proj):
    from .details import iso
    sh = Sheet("ST-101", "Stone types", proj); W, R = J(h); K = KD.model(h).K; n = KD.counts(h)
    def kit(code): return ST.to_trimesh(K.solid(code).transform(ST.SWAP))
    bay = ST.roof_bars(h) == "bay"; q = max((b for b in K.bay if b["courses"] == 2 and not b["sq"]), key=lambda b: b["n"]) if bay else None
    T = [("W1", "Wall bar WB36", lambda: ST.to_trimesh(ST.make(h, "W1")), f"Sawn granite bar {W.width:.0f} x {W.course:.0f} x {W.t:g} in: wash, level land, upstand, a dovetail kerf along the back for the ties, a baffle kerf in each end. No tail: it stands on its land. Half bar WB18. {n['WB36'] + n['WB18']:,} set.", -38),
         ("WT", "Wall tie WT", lambda: kit("WT"), f"Loose granite, {inch(W.tie)} square, two to a bar: dovetail nose in the bar's kerf, across the {W.drain:g} in gap and {W.cavity - W.drain:g} in of cellular glass, tail and lug in the sandstone bed rebate. {inch(W.play)} play. {n['WT']:,} set.", -38),
         ("BF", "Baffle strip", lambda: kit("BF"), f"Loose granite strip {W.groove_w - .125:g} in thick standing in the kerfs of two bars; it closes the perpend and drains on to the wash below. {n['BF']:,} set.", -38),
         ("W2", "Pier block with baffle kerfs", lambda: ST.to_trimesh(ST.make(h, "W2")), "Plain pier block (36, 24 or 18 in each way, 21 in high), here with the kerfs that take the baffle where a skin panel ends against the pier.", 45),
         ("W3", "Window sill", lambda: ST.to_trimesh(ST.make(h, "W3")), f"One piece through the wall, 72 or 108 in; wash falls out from the glass line, rebate over the course below. {sum(v for k, v in n.items() if k[:2] in ('SL', 'TH'))} set.", -38),
         (q["code"], f"Roof bar {q['code']}", lambda: kit(q["code"]), f"Two courses of the v2 Z section in one stone, {q['n']} in long: the longest field bar; land, level heel, side lap with a gutter slot, two plates at each end. {len(K.bay):,} roof bars of this family set.", -38) if bay else ("R1", "Roof bar RF", lambda: ST.to_trimesh(ST.make(h, "R1")), f"v2 Z section on a {R.course:.2f} in course ({h.course * 12 * 18 / 21:.0f} in on plan): land, level heel in the plank rebate, sawn side lap with a gutter slot. {n['RF']:,} set.", -38),
         ("RE108" if bay else "R2", "Roof eave bar RE108" if bay else "Roof eave bar RE", lambda: ST.to_trimesh(ST.make(h, "R2")), "First course: square nose and drip, two heels, one in the granite eave plank and one in the plank above.", -38),
         ("R4", "Ridge saddle SD", lambda: ST.to_trimesh(ST.make(h, "R4")), "Over both top courses, 36 in long, its outer layer laps the next saddle with a gutter slot under it.", -38),
         ("HVLe", "Flat-arch end voussoir", lambda: kit("HVLe"), "Through the wall, one course deep. Its nose sits in the skewback of the pier; keys HK24 or HK12 close the arch.", -38),
         ("SR36", "Sandstone bar SR36", lambda: kit("SR36"), f"{h.ts * 12:.0f} in deep behind the cellular glass. The rebate in its bed takes the tails and lugs of the ties below. Lengths 36, 24, 18 and 12 in.", -38),
         ("PH144", "Hall plank PH144", lambda: kit("PH144"), f"Sandstone bar {R.plank_hall:g} in thick over the hall ({R.plank_t:g} in in the wings), plumb beds, one rebate for the bar heels, a level sawn seat at each end.", -38),
         ("RTA" if bay else "RTu", f"Leaning plate {'RTA' if bay else 'RTu'}", lambda: kit("RTA" if bay else "RTu"), f"Granite, {inch(R.strut, 16)} x {inch(R.plate_w)}: {'two RTA and two RTB under each bay-long bar' if bay else 'one RTu and one RTd under each roof bar'}, leaning opposite ways. Foot in the plank rebate, head in a slot under the bar, through {R.cg:g} in of cellular glass. {sum(n[c] for c in ('RTu', 'RTd', 'RTA', 'RTB', 'RTr')):,} plates of this family set.", -38)]
    for i, (code, name, mk, txt, az) in enumerate(T):
        m = mk(); c, r = i % 4, i // 4; x, y = .9 + c * 7.6, 17.4 - r * 6.15
        if code in ("WT", "RTu", "RTA"): m.apply_scale(3.0)                     # small pieces drawn three times larger
        if code in ("R4", "W3"): mm = m.copy(); mm.vertices = np.c_[m.vertices[:, 2], m.vertices[:, 1], m.vertices[:, 0]]; mm.invert(); m = mm
        iso(sh, m, (x, y + .9), (7.0, 4.7), f"{code}  {name.upper()}" + ("  (x3)" if code in ("WT", "RTu", "RTA") else ""), az=az, el=28)
        w = abs(m.volume) / 1728 / (27 if code in ("WT", "RTu", "RTA") else 1); g = SAND if code in ("SR36", "PH144", "RW25") else GRAN
        sh.ptext(x + 3.5, y + .55, f"{txt}\nVolume {w:.2f} cu ft, {w * g:,.0f} lb", .1, ha="center", wrap=82)
    sh.ptext(.9, 4.85, "SHOP NOTES", .16, bold=True)
    sh.ptext(.9, 4.5, "\n".join(["1. Drawn from the catalogue solids (rockhouse.stone.Kit) that the model sets and that are exported as STL in out/stl, true size in inches. The full catalogue is on ST-106.",
        "2. Every profile is a bar: sawn to section by full-length passes, then cross-cut to length. Work on a single piece is limited to kerfs, skewbacks, seats and rake cuts (the positioned faces on ST-106).",
        f"3. Outer faces honed. Joint faces sawn. Tolerance +/- 1/16 in on lands, heels, ties and kerfs; ties have {inch(W.play)} play in kerf and rebate, lugs and grooves {W.gap:g} in clearance. Ease exposed arrises 1/4 in.",
        f"4. All granite joints are dry and {W.gap:g} in open. Do not fill, caulk or grout them. Sandstone walls and ribs are bedded on about {h.p['bedding']['bed_mm']} mm of hot-mixed quicklime, metakaolin and crushed sandstone, for even bearing only: weaker than the stone, and the house stands without it. Planks, keys and struts are set dry.",
        "5. Reject stone with cracks, mica bands, iron staining or sulphides. Granite absorption 0.40% maximum. Match thermal expansion within about 2 x 10^-6 per C if granites are mixed. All granite that shows comes from one quarry and matches an approved sample, and so does all sandstone that shows. Stone refused for its colour goes only into the footings. Roof bars: " + KD.TONE + ".",
        "6. Lift with clamps. No lifting holes in an outer face. Spares: 2% of every type, and 5% of baffle strips, stored on site."]), .12, wrap=260)
    return sh


# ------------------------------------------------------------ ST-102 wall and roof bars
def bars(h, proj):
    sh = Sheet("ST-102", "Wall and roof bar joints", proj); W, R = J(h); c = W.course; Mo = KD.model(h); G = {x.item: x for x in checks.run(h)}
    gust = G["Wall joint: water pushed up by gust vs upstand"].demand
    # 1. wall section through the west gable, clear of openings and joints
    y0 = h.D / 2 - 1 + .03; s = .125; w1 = (-43, 44, 36, 130); M = plane_y(y0)
    a = View(sh, "Wall bars, section through the west gable", (.9, 12.6), ((w1[2] - w1[0]) * s, (w1[3] - w1[1]) * s), w1[:2], s, IN, unit="in")
    k = 4; z = 21 * k; x0 = -h.tw * 12; tf = W.lip + W.gap; zl = z + c
    a.rect(x0 + W.t + W.drain, 44, x0 + W.t + W.cavity, 122, "insul", "edge", lw=.3); stones(a, h, M, (-43, 44, 3, 122))
    a.line([(x0 - 6, zl + 16), (x0 - .4, zl + 10), (x0 - .4, zl + 1.2), (x0 + 2.5, zl + .8), (x0 + W.land - 1, zl + .4)], "water")
    a.note((x0 + (W.land + tf) / 2, zl + .1), (7, zl + 14), f"Level land {tf - W.land:.2f} in wide: each bar stands on the bar below", .1)
    a.note((x0 + 3, zl - .2), (7, zl + 6), f"Wash falls out {W.fall_deg:.0f} deg", .1)
    a.note((x0 + W.t - .5, zl + W.lap - 1), (7, zl - 2), f"Upstand {W.lap:g} in: water must climb it", .1)
    a.note((x0 + W.t + W.drain + 2, z + 8), (7, zl - 11), f"{W.cavity - W.drain:g} in cellular glass, laid dry; two {inch(W.tie)} granite ties a bar\ncross it at the sandstone beds (A-502). No tail: the bar carries no tie load in its land", .1)
    a.note((x0 + W.t + W.drain / 2, z + 14), (7, z - 12), f"{W.drain:g} in drained gap behind the bar, open at every perpend;\nit drains out at the plinth", .1)
    top = 122; a.dim((x0, top), (x0 + W.t, top), top + 3, h=.09, metric=False); a.dim((x0 + W.t + W.drain, top), (x0 + W.t + W.cavity, top), top + 3, h=.09, text=f"CG {W.cavity - W.drain:g}"); a.dim((x0 + W.t + W.cavity, top), (0, top), top + 3, h=.09, text=f"Sandstone {h.ts * 12:.0f} in")
    a.dim((x0 - 3, z), (x0 - 3, z + c), x0 - 6, "y", h=.09, metric=False)
    # 2. vertical skin joint, plan, at a baffle in the same gable
    zp = 21 * k + 12; bf = min((p for p in Mo.P if p.kind == "granite_baffle" and p.key[2] == "W" and p.key[0] == k), key=lambda p: abs(np.mean(p.m.bounding_box()[1::3]) - h.D / 2))
    ub = (h.D - np.mean(bf.m.bounding_box()[1::3])) * 12; s2 = .25; w2 = (ub - 12, x0 - 4, ub + 12, x0 + 13)
    b = View(sh, "Perpend with its baffle, plan", (12.0, 18.3), ((w2[2] - w2[0]) * s2, (w2[3] - w2[1]) * s2), w2[:2], s2, '3" = 1\'-0"', unit="in")
    stones(b, h, plan_gable_w(zp / 12, h.D), w2, lw=.6)
    b.note((ub, x0 + W.cover + W.groove_w / 2 + zp % 21 * W.tanf), (ub + 4, x0 - 2.5), f"Baffle {W.groove_w - .125:g} in granite strip in a {W.groove_w:g} x {W.groove_d:g} in kerf in each bar end", .1)
    b.dim((ub - 10, x0), (ub - 10, x0 + W.cover), ub - 12.5, "y", h=.09, text=f"{inch(W.cover)} of stone in front")
    b.text(w2[0] + 1, x0 - 2.2, "OUTSIDE", .09, ha="left", bold=True)
    # 3. roof bar section on x = 14 ft, mid-bar, away from ribs and plank joints
    xr = 14.03; yc = 7.0; zc = h.z_plank(yc) + 1; w3 = (yc * 12 - 40, zc * 12 - 40, yc * 12 + 40, zc * 12 + 40); M3 = plane_x(xr)
    r = View(sh, "Roof bars, section on the slope", (21.6, 12.6), ((w3[2] - w3[0]) * s, (w3[3] - w3[1]) * s), w3[:2], s, IN, unit="in")
    t0, t1 = R.plank_t / math.cos(h.pitch), (R.plank_t + R.cg) / math.cos(h.pitch); Y = np.linspace(w3[0], w3[2], 3)
    r.poly(sg.Polygon([(y, h.z_plank(y / 12) * 12 + t0) for y in Y] + [(y, h.z_plank(y / 12) * 12 + t1) for y in Y[::-1]]).intersection(sg.box(*w3)), "insul", "edge", lw=.3); stones(r, h, M3, w3)
    cs, sn = R.cs, R.sn; zt = lambda y: (h.z_top(y / 12)) * 12; zpk = lambda y: h.z_plank(y / 12) * 12
    yy = yc * 12; zz = zc * 12; r.note((yy - 12, zt(yy - 12) - 4), (w3[0] + 2, zz + 36), f"{R.t:g} in granite bar, {R.course:.2f} in course on the slope,\n{h.course * 12 * 18 / 21:.0f} in on plan and {h.course * 12:.0f} in of rise", .1)
    r.note((yy - 2, zpk(yy - 2) + t1 + .5), (w3[0] + 2, zz + 26), f"The bar bears on the land of the bar below and\non {'pairs of' if ST.roof_bars(h) == 'bay' else 'two'} leaning granite plates through the glass", .1)
    r.note((yy + 16, zpk(yy + 16) - 6), (w3[2] - 2, zz - 30), f"{R.plank_t:g} in sandstone plank, rebated;\n{R.plank_hall:g} in over the hall", .1, ha="right")
    r.note((yy - 14, zpk(yy - 14) + t1 + .5), (w3[2] - 2, zz - 20), f"{R.cavity:g} in cavity drains down the slope\nto the eave", .1, ha="right")
    bay = ST.roof_bars(h) == "bay"
    r.note((yy + 4, zpk(yy + 4) + (t0 + t1) / 2), (w3[2] - 2, zz - 10), f"{R.cg:g} in cellular glass on the planks; {'pairs of' if bay else 'two'} granite plates,\n{inch(R.strut, 16)} x {inch(R.plate_w)}, carry each bar through it (A-502)", .1, ha="right")
    # 4. roof side lap: two field bars from the catalogue, cut square to the slope at mid-course
    K = Mo.K; A = K.solid("RF"); Bm = A.translate((R.width, 0, 0)); zm = R.course / 2 + 2; Mk = np.array([[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, zm]], float)
    s4 = .1875; w4 = (R.width - 22, -R.t - 3, R.width + 26, 4)
    d = View(sh, "Roof side lap, section square to the slope", (12.0, 12.8), ((w4[2] - w4[0]) * s4, (w4[3] - w4[1]) * s4), w4[:2], s4, '2 1/4" = 1\'-0"', unit="in")
    for m in (A, Bm): d.poly(KD.geom(m.transform(Mk).slice(0.0)), "granite", "edge", lw=.7)
    gx = R.side_lap / 2 + R.gap + 1 - R.groove_w / 2; d.note((R.width + gx, -R.side_lip - 1), (R.width + 10, -R.t - 1.5), f"Gutter slot {R.groove_w:g} x {R.groove_d:g} in, sawn, runs the bar length and\nempties over the course below; drip kerf {R.tip_w:g} x {R.tip_d:g} in in the lip over it", .1)
    d.note((R.width + 2, -2), (R.width + 10, 1.5), f"Lip of the left bar laps {R.side_lap:g} in over its neighbour", .1)
    d.dim((R.width - 16, -R.side_lip), (R.width - 16, 0), R.width - 19, "y", h=.09, text=f"{R.side_lip:g} in")
    d.text(R.width - 12, 1.8, "WEATHER FACE", .09, bold=True)
    # 5. checks on the solids and the water notes
    V = [ST.verify(h, kk, e) for kk in ("roof", "wall") for e in (0, h.p["weathering"]["design"] * h.p["weathering"]["years"] / 1000)]; co = ST.verify_corner(h)
    rows = [["Overlap with the four neighbours when set", *[f"{sum(q['overlap_in3'].values()):.0f} cu in" for q in V[::2]]],
            ["Collision while lowered into place", *[f"{q['assembly_collision_in3']:.0f} cu in" for q in V[::2]]],
            ["Heel / lug binds when pulled out 1.5 in", *[f"{q['pullout_bind_in3']:.0f} cu in" for q in V[::2]]],
            ["Vertical climb to pass the upstand", *[f"{q['upstand_mm']:.0f} mm" for q in V[::2]]],
            ["Head from the design gust, unvented joint", f"{gust:.0f} mm", f"{gust:.0f} mm"],
            ["Stone in front of the gutter slot / baffle, new", *[f"{q['side_lip_left_mm']:.0f} mm" for q in V[::2]]],
            [f"Same after 10,000 years at {h.p['weathering']['design']} mm/ka", *[f"{q['side_lip_left_mm']:.0f} mm" for q in V[1::2]]],
            ["Bed falls outward", *[f"{q['shoulder_fall_deg']:.0f} deg" for q in V[::2]]],
            ["Baffle: lowered into its kerfs / under the next course", "-", f"{co['lift_in_in3']:.0f} / {co['baffle_under_next_course_in3']:.0f} cu in"],
            ["Weight of that length" if bay else "Field bar weight", *[f"{q['weight_lb']:,.0f} lb" for q in V[::2]]]]
    sh.table(.9, 10.9, ["Checked on the 3D solids", "Roof, 36 in" if bay else "Roof bar", "Wall bar"], rows, [4.9, 1.7, 1.9], h=.11, title="JOINT CHECKS", rh=.27)
    sh.ptext(10.4, 10.9, "HOW THE JOINTS KEEP WATER OUT", .16, bold=True)
    sh.ptext(10.4, 10.55, "\n".join([
        "1. Shed. Most water runs down the face and off the nose. Courses lap like shingles; no joint faces uphill.",
        f"2. Drain. Water that enters a bed joint lands on a wash or bed that falls outward {W.fall_deg:.0f} deg. Water in a wall perpend runs down the face of the baffle on to the wash of the course below, in front of the land. Water in a roof side joint falls into the sawn gutter slot, which empties over the course below.",
        f"3. Block. Past the wash, water must climb the upstand: {V[2]['upstand_mm']:.0f} mm (wall) and {V[0]['upstand_mm']:.0f} mm vertically (roof) against {gust:.0f} mm from the design gust on an unvented joint. A {W.gap:g} in gap is too wide for capillary rise.",
        f"4. Second line. What still gets past falls in a drained gap: in the wall the {inch(W.drain)} gap in front of the cellular glass, out at the plinth (each tie has a drip notch in the gap); on the roof the cavity over the glass drains down the slope to the eave.",
        "5. Erosion works from the weather face only. Land, upstand, kerf and gutter are inside the stone and keep working until the stone in front of them is gone.",
        "6. Changed from the keyed block (rev B): the keys, pockets and milled side ribs are gone. Each wall bar stands on its land and is tied back by two loose granite ties (concept A, owner 2026-12-18: the tail is gone so the cellular glass can pass). The roof keeps the v2 side lap, cut with saws only. See docs/kit_research.md, sections 3 and 4, and A-502."]), .12, wrap=130)
    sh.ptext(24.6, 10.9, "NOT PROVEN: TEST BEFORE ORDERING STONE", .16, bold=True, color="#b02a1e")
    sh.ptext(24.6, 10.55, "\n".join([
        "1. The wall baffle is a loose part. Open joints with baffles are the usual drained joint of precast cladding, and the baffle is its commonest fault in service. Build a full-size wall mock-up with baffles and spray-test it. Check every baffle at setting: one left out is not seen afterwards.",
        "2. The roof keeps the v2 sawn side lap, not a baffle, for the same reason: a roof perpend carries a stream down the slope, and a loose strip has no upstand. A roof baffle is not to be used without a spray test.",
        "3. If the wall test fails, keep a sawn half-lap on the wall bar instead (about 7 positioned faces): see kit_research section 4.1."]), .12, wrap=62)
    return sh


# ------------------------------------------------------------ ST-103 roof edges and wall base
def edges(h, proj):
    sh = Sheet("ST-103", "Eave, ridge, verge and base", proj); W, R = J(h); s = 1 / 12
    xr = 14.03; xe = h.frames[1] + .03; ye = h.roof_zones[0][2] * 12; ze = h.eave_low(h.roof_zones[0][2]) * 12
    w = (ye - 10, ze - 40, ye + 98, ze + 68); a = View(sh, f"Wing eave over the pier at grid {h.grid.index(h.frames[1]) + 1}, section", (.9, 12.4), ((w[2] - w[0]) * s, (w[3] - w[1]) * s), w[:2], s, '1" = 1\'-0"', unit="in")
    C = stones(a, h, plane_x(xe), w, codes=True)
    a.note(at(C, "RE", a.clip), (w[0] + 4, ze - 20), "Eave bar RE: square nose and drip; its two heels sit in the\ngranite eave plank and the plank above", .1)
    a.note((ye + 60, ze - 20), (ye + 40, ze - 34), "Pier blocks step back with the roof to seat the planks", .1)
    zm = h.ridge * 12; ym = h.D * 6
    w = (ym - 54, zm - 82, ym + 54, zm + 26); b = View(sh, "Ridge, section", (11.0, 12.4), ((w[2] - w[0]) * s, (w[3] - w[1]) * s), w[:2], s, '1" = 1\'-0"', unit="in")
    stones(b, h, plane_x(xr), w, codes=True, beyond=(13, lambda p: p.kind == "sandstone_rib"))
    b.note((ym, zm + 6), (ym + 18, zm + 22), "Saddle SD laps both top courses; held by its weight", .1)
    b.note((ym, zm - 30), (ym + 22, zm - 70), "Ridge plank RP on the rib crown blocks (beyond):\na level channel takes the short heels of both top courses", .1)
    # verge, section on y through the west gable
    yv = 8.03; zv = h.z_top(yv) * 12; xv = h.roof_zones[0][0] * 12
    w = (xv - 10, zv - 70, xv + 98, zv + 38); c = View(sh, "Verge at the west gable, section", (21.1, 12.4), ((w[2] - w[0]) * s, (w[3] - w[1]) * s), w[:2], s, '1" = 1\'-0"', unit="in")
    stones(c, h, plane_y(yv), w, codes=True)
    c.note((xv + 3, zv - 30), (w[0] + 3, zv - 62), f"Verge bar leg covers the plank ends; verge {ftin(h.p['roof']['verge'])}\npast the gable face", .1)
    c.note((xv + 60, zv - 50), (xv + 40, zv + 30), "End-bay plank runs over the gable in one piece (stopped seat)", .1)
    # wall base, section through the west gable
    yb = h.D / 2 - 1 + .03; w = (-74, -96, 38, 12)
    d = View(sh, "Wall base at the west gable, section", (.9, 1.6), ((w[2] - w[0]) * s, (w[3] - w[1]) * s), w[:2], s, '1" = 1\'-0"', unit="in")
    g, rk = h.lv["grade"] * 12, h.lv["rock"] * 12; xo = -h.tw * 12
    d.rect(w[0], w[1], -h.ts * 12, rk, "rock", "light", z=1); d.rect(w[0], rk, xo, g - 3, "gravel", "light", z=1); d.poly([(w[0], g - 6), (xo, g), (xo, g - 6), (w[0], g - 12)], "granite", "edge")
    stones(d, h, plane_y(yb), w, codes=True)
    d.note((w[0] + 30, g - 8), (w[0] + 4, g + 20), "Splash apron, 5% fall", .1); d.note((xo + 18, -42 + 10), (xo + 40, g + 4), "Plinth block G36x36 through the wall at course -2", .1)
    d.note((w[0] + 40, rk + 10), (w[0] + 4, rk - 30), "Crushed granite drain over sound rock", .1)
    sh.ptext(13.0, 10.6, "NOTES", .16, bold=True)
    sh.ptext(13.0, 10.25, "\n".join([
        f"1. Details 1 to 4 are cuts through the stones the model sets: x = {ftin(xe)} for the eave, {ftin(xr)} for the ridge, y = {ftin(yv)} for the verge and y = {ftin(yb)} for the base. Codes are the catalogue types of ST-106.",
        f"2. Eave: the first plank of every bay is granite (E types), because it is the eave soffit. The eave bar RE lies on it and drips {ftin(h.p['roof']['overhang'])} past the pier noses.",
        f"3. Verge: the roof runs {ftin(h.p['roof']['verge'])} past the gable face; " + (f"each row ends in a verge bar {' or '.join(str(n) for n in sorted({q['n'] for q in KD.model(h).K.bay if 'v' in q['code']}))} in long, so that the joints of one row do not stand over the next. " if ST.roof_bars(h) == "bay" else f"every course is {int((h.roof_zones[-1][1] - h.roof_zones[0][0]) * 12 // 36)} bars and one half bar, the half at alternate ends. ") + "The leg of the verge bar covers the plank end.",
        "4. The end-bay plank runs over the gable on to the verge in one piece. A separate verge plank would need its joint over the gable and was checked at 1.4 against overturning; the one-piece plank is checked in bending (calculation report).",
        "5. Ridge: the saddles sit on the faces of both top courses. The ridge plank on the rib crown blocks gives the top courses a level bed for their heels.",
        "6. Base: the skin starts on a granite plinth block on the rock outside the cellular glass, below grade. The sandstone wall continues down to the strip footing on rock; the drained gap weeps through the perpends at the plinth. These sheets show stone only: the cellular glass between skin and sandstone is on A-502.",
        "7. Setting: work in rings, one sandstone course, then its pier blocks and granite course, then the baffles, all round the house. Roof: planks first, then bars from both eaves to the ridge; each course is laid from its right-hand end so every lip comes down on its neighbour."]), .12, wrap=150)
    # roof side joint, cut across the slope: the real bar, sliced
    e = View(sh, "Roof side joint, across the slope", (13.0, 1.9), (22 * .22, 20 * .22), (R.width - 8, -19), .22, '2 5/8" = 1\'-0"', unit="in"); clip = sg.box(R.width - 8, -19, R.width + 14, 1); sec = ST.roof_bar(R).slice(R.course * .62)
    for k in (0, 1):
        for q in [sg.Polygon([(x + k * R.width, -n) for x, n in r]) for r in sec.to_polygons() if len(r) > 2]:
            for r in getattr(q.buffer(0).intersection(clip), "geoms", [q.buffer(0).intersection(clip)]):
                if not r.is_empty: e.poly(list(r.exterior.coords), "granite", "edge")
    gx = R.width + R.side_lap / 2 + R.gap + 1 - R.groove_w / 2
    e.note((gx, -R.side_lip - R.gap - R.groove_d / 2), (R.width - 7.5, -16), f"Gutter {R.groove_w:g} x {R.groove_d:g}", .09); e.note((gx + R.groove_w / 2 - R.tip_w / 2, -R.side_lip + R.tip_d / 2), (R.width + 6, -4), f"Drip kerf {R.tip_w:g} x {R.tip_d:g}", .09)
    # the lapped outer layer of glass boards
    b_ = h.p["roof"]["boards"]; tp, k = b_["top"], R.slope; c_ = R.course; cg = h.p["roof"]["cg_in"]
    f = View(sh, "Outer glass board, from above", (19.3, 1.9), (41 * .11, 40 * .11), (-2, -6), .11, '1 5/16" = 1\'-0"', unit="in"); f.rect(0, 0, 36, c_, "glass", "edge")
    f.line([(36 - b_["side"], 0), (36 - b_["side"], c_)], "dim"); f.line([(0, b_["lap"]), (36, b_["lap"])], "dim"); bay = ST.roof_bars(h) == "bay"; rp = h.p["roof"]["bay"] if bay else h.p["roof"]; a_ = rp["strut_in"] / 2; q_ = rp["strut_w"] / 2; w_ = q_ + 3.25
    for x in ([v + q_ for v in rp["lanes"]] if bay else (9, 27)): f.rect(x - q_, c_ / 2 - a_, x + q_, c_ / 2 + a_, "granite", "edge"); f.line([(x - w_, c_ / 2 + 1), (x, c_ / 2 + w_ + 1), (x + w_, c_ / 2 + 1)], "cut", lw=4.0)
    f.note((29, c_ / 2 + 3), (12, c_ + 3.5), f"Channel {b_['chan']:g} wide x {b_['chan_d']:g} deep round the uphill side of each strut", .09); f.text(18, -3, "DOWN THE SLOPE", .08); f.text(18, 5.6, "LAP LINES (HIDDEN)", .07)
    q = View(sh, "Board laps: side (left), up the slope (right)", (25.2, 1.9), (36 * .16, 18 * .16), (-7, -15), .16, '1 15/16" = 1\'-0"', unit="in"); m_ = tp / 2; sd, sl = b_["side"], b_["slot"]; g_ = .15
    q.poly([(-6, 0), (-g_, 0), (-g_, -m_ + g_), (-sd - g_, -m_ + g_), (-sd - g_, -tp), (-6, -tp)], "glass", "edge"); q.poly([(0, 0), (6, 0), (6, -tp), (-sd, -tp), (-sd, -m_), (-sd / 2 - sl / 2, -m_), (-sd / 2 - sl / 2, -m_ - sl), (-sd / 2 + sl / 2, -m_ - sl), (-sd / 2 + sl / 2, -m_), (0, -m_)], "glass", "edge")
    q.rect(-6, -cg, 6, -tp - g_, "glass", "edge"); o = 12; L_ = b_["lap"]; at_ = lambda s, n: (o + s, -n)
    q.poly([at_(-4, 0), at_(-g_, 0), at_(k * m_ - g_, m_), at_(k * m_ + L_ - g_, m_), at_(k * tp + L_ - g_, tp), at_(-4, tp)] if k * tp + L_ > -4 else [at_(-4, 0), at_(-g_, 0), at_(-g_, tp), at_(-4, tp)], "glass", "edge"); q.poly([at_(0, 0), at_(16, 0), at_(16, tp), at_(k * tp + L_, tp), at_(k * m_ + L_, m_ - g_), at_(k * m_, m_ - g_)], "glass", "edge")
    q.rect(o - 4, -cg, o + 16, -tp - g_, "glass", "edge"); q.note((-sd / 2, -m_ - sl / 2), (-5, 1.6), f"Side lap {sd:g}, gutter {sl:g} x {sl:g}", .09); q.note((o + k * m_ + L_ / 2, -m_), (o - 1, 1.6), f"Lap {L_:g} up the slope", .09)
    sh.ptext(19.3, 7.4, "Glass boards: outer layer " + f"{tp:g} in, lapped; inner layer square edged, joints staggered. Loose boards, no adhesive. A second line only: some water can still pass at the struts. Sizes in inches.", .1, wrap=100)
    return sh


# ------------------------------------------------------------ ST-104 kit lattice
def kitgrid(h, proj):
    bay = ST.roof_bars(h) == "bay"
    sh = Sheet("ST-104", "Stone kit lattice", proj); W, R = J(h); c = h.course; Mo = KD.model(h); s = 3 / 8; g = h.lv["grade"]
    x1 = h.p["plan"]["wing"]; ze = h.eave_low(h.roof_zones[0][2]); win = (-10, -4.5)
    v = View(sh, "Kit lattice on the south face of the west wing", (.9, 7.4), (51 * s, 40 * s), win, s, '3/8" = 1\'-0"')
    M = KD.view(h, "S"); items = [q for q in KD.seen(h, M, lambda p: KD.GROUP.get(p.kind, 0) in (1, 2) and p.key[2] == "S", (-6, g, x1 + 1, 40)) if q[2][0] < x1 + .5]
    items.sort(key=KD.elevation_key); fill = lambda p: "pier" if p.kind == "granite_pier" else "granite"
    for o in h.openings:
        if o.wall == "S" and o.c < x1: v.rect(o.c - o.w / 2, o.z0, o.c + o.w / 2, o.z1, "glass", "glass")
    KD.draw(v, items, fill, "edge", lw=.45, hatch=False, clip=sg.box(-1e3, g, x1 + .02, 1e3))
    for p, gm, b in items:
        if p.kind != "granite_pier" or (b[4] - b[1]) > 1.6: q = gm.representative_point(); v.text(q.x, q.y, p.code, .06, bg=True)
    zt = 17 * c + c + .6; k = 0
    while k * 1.5 <= x1 + .01:
        v.line([(k * 1.5, zt), (k * 1.5, zt + (1.0 if k % 2 == 0 else .55))], "dim", lw=.6); k += 1
    for k in range(0, int(x1 // 6) + 1): v.text(k * 6, zt + 1.6, ftin(k * 6), .075)
    v.text(x1 / 2, zt + 2.7, f"LATTICE {W.width / 2:.0f} in ALONG, FROM THE INNER FACE OF THE WEST GABLE (x = 0)", .1, bold=True)
    for k in range(-1, 18): v.text(-6.6, k * c + c / 2, str(k), .075, ha="right")
    v.text(-6.4, 18 * c + .4, "COURSE", .08, ha="right")
    for z, lab in ((h.lv["main"], "MAIN 0'-0\""), (h.lv["second"], "SECOND " + ftin(h.lv["second"])), (g, "GRADE " + ftin(g))):
        v.line([(x1 + .2, z), (x1 + 1.6, z)], "cut", lw=1.2); v.text(x1 + 1.8, z, lab, .08, ha="left")
    v.dim((-5, 0), (-5, h.lv["second"]), -5.6, "y", h=.09, text=f"{round(14 / c)} COURSES = {ftin(h.lv['second'])}")
    # lattice faces
    s2 = .075; b = View(sh, "Stock lengths, face view", (21.4, 12.6), (9.6, 9.0), (-6, -70), s2, '7/8" = 1\'-0"', unit="in")
    x = 0
    for L in (36, 18): b.rect(x, 0, x + L, W.course, "granite", "edge"); b.text(x + L / 2, W.course / 2, f"WB{L}", .1, bold=True, bg=True); b.dim((x, 0), (x + L, 0), -3, h=.08, metric=False); x += L + 3
    b.dim((x + 1, 0), (x + 1, W.course), x + 4, "y", h=.08, metric=False); b.text(-2, W.course + 4, "GRANITE SKIN BARS, 21 in COURSE", .08, ha="left", bold=True)
    y = -36; b.rect(0, y, R.width, y + R.course, "roof", "edge"); b.text(R.width / 2, y + R.course / 2, "ROOF" if bay else "RF", .1, bold=True); b.dim((-1, y), (-1, y + R.course), -4, "y", h=.08, text=f"{R.course:.2f} in")
    b.text(-2, y + R.course + 3, "ONE ROOF COURSE" if bay else "ROOF BAR, ON THE SLOPE", .08, ha="left", bold=True); x = R.width + 10
    for L in (36, 24, 18): b.rect(x, y, x + L, y + W.course, "pier", "edge"); b.text(x + L / 2, y + W.course / 2, f"G{L}", .09, bold=True); x += L + 2
    b.text(R.width + 10, y + R.course + 3, "PIER BLOCKS, 36 / 24 / 18 EACH WAY", .08, ha="left", bold=True); x = 0; y = -68
    for L in (54, 36, 30, 24, 18, 12): b.rect(x, y, x + L, y + W.course, "sandstone", "edge"); b.text(x + L / 2, y + W.course / 2, str(L), .1, bold=True, bg=True); x += L + 2
    b.text(-2, y + W.course + 3, "SANDSTONE: 54, 36, 24 AND 18 in; CLOSERS 12 AND 30 in", .08, ha="left", bold=True)
    # stock counts from the model
    n = KD.counts(h); fam = [("Granite skin bars", "WB", (36, 18)), ("Sandstone bars behind the skin", "SR", (54, 36, 24, 18, 12)), ("Sandstone blocks", "SC", (54, 36, 30, 24, 18, 12))]
    rows = [[nm] + [f"{sum(v for k, v in n.items() if k.startswith(pre) and k[len(pre):].rstrip('sLR').isdigit() and int(k[len(pre):].rstrip('sLR')) == L):,}" if L in Ls else "-" for L in (54, 36, 30, 24, 18, 12)] for nm, pre, Ls in fam]
    pb = Counter()
    for k, q in n.items():
        if k[:1] == "G" and "x" in k: a_, b_ = k[1:].split("x"); pb[int(a_)] += q
    rows.append(["Pier blocks, by width along the wall"] + [f"{pb[L]:,}" if L in pb else "-" for L in (54, 36, 30, 24, 18, 12)])
    y = sh.table(21.4, 11.3, ["Stones set, by length (in)", "54", "36", "30", "24", "18", "12"], rows, [3.9, .95, .95, .95, .95, .95, .95], h=.1, title="STOCK LENGTHS IN THE MODEL", rh=.26)
    sh.ptext(.9, 6.4, "KIT RULES", .16, bold=True)
    sh.ptext(.9, 6.05, "\n".join([
        f"1. Lattice: {W.width / 2:.0f} in along every wall from the inner face of the west gable (south and north walls) or of the south wall (gables), and {c * 12:.0f} in courses up from the first joint at {ftin(h.wall_z0)}. {round(14 / c)} courses to a {ftin(14)} storey; every floor is a course joint.",
        f"2. The roof is on the same lattice: one roof course of {R.course:.2f} in on the slope is {h.course * 12 * 18 / 21:.0f} in on plan and {c * 12:.0f} in of rise, so a gable rake steps one half bar per course and every rake stone is the same (WRL, WRR).",
        f"3. Stock lengths only. Granite skin: {W.width:.0f} and {W.width / 2:.0f} in. Sandstone: 54 and 36 in, closers 24 and 18 in; the cross walls also need a 30 in closer where a door jamb is off the half-bar lattice. Pier blocks: 36, 24 or 18 in each way." + (" Roof bars are cut to the bay, not to stock lengths (ST-106)." if bay else ""),
        "4. Every pier, jamb and opening falls on the lattice; each window fills the skin panel between two piers. Sills and heads sit on course joints. Cross-wall door jambs are on the 6 in module with heads 8'-9\" above the floor, so each lintel is one of two lengths. All sandstone lintels are two courses deep.",
        f"5. Cross-line piers are {ftin(h.p['pier'].get('cross_width', 5))} wide so the skin panels beside them are whole bars; the hall roof runs {inch(h.p['roof'].get('hall_past', 0) * 12)} past them. plank_z0 {ftin(h.p['roof']['plank_z0'])} puts the roof line through the lattice.",
        "6. Running bond: perpends of one course stand at least 9 in from those below; the model fills every run from stock with no cut piece."]), .12, wrap=160)
    return sh


# ------------------------------------------------------------ ST-105 ribs, piers and heads
def rib_pier_head(h, proj):
    sh = Sheet("ST-105", "Rib, plank seats, piers and heads", proj); W, R = J(h); Mo = KD.model(h); K = Mo.K; s = 3 / 16; D = h.D
    gf = h.hall_lines[0]; x0 = gf - .45; M = KD.view(h, "x", x0); rib = lambda p: p.kind in ("sandstone_rib", "granite_pier")
    w = (-18, 14, D / 2 + 1, 71); v = View(sh, f"Hall rib at grid {h.grid.index(gf) + 1}, in elevation", (.9, 9.2), ((w[2] - w[0]) * s, (w[3] - w[1]) * s), w[:2], s, '3/16" = 1\'-0"')
    B = KD.seen(h, M, rib, w, near=0.0, far=-1.2); KD.draw(v, B, lambda p: "sandstone" if p.kind == "sandstone_rib" else "granite", "edge", lw=.4)
    KD.draw(v, KD.cut(h, M, win=w), None, "edge", lw=.5)
    label_codes(v, B, .065, only=lambda p, g: p.kind == "sandstone_rib" and g.area > 2.2)
    v.note((0, h.p["rib"]["spring_z"] + 1), (-17, 24), f"Springers RS: level courses of the\nsandstone wall", .085)
    v.note((14, h.rib_intrados(14) + 2), (2, 60), "One ring of wedges RW on the v2 soffit, each in two\nparts (L, R), splits staggered, with a level plank seat", .085)
    v.note((D / 2 - 2, 58), (8, 68), "Level crown courses RL24 + RL12 over the key", .085)
    # springers and seats, larger
    s2 = .5; w2 = (-8.5, 27.5, 9.5, 42.5); b = View(sh, "Springers and plank seats", (9.4, 14.6), ((w2[2] - w2[0]) * s2, (w2[3] - w2[1]) * s2), w2[:2], s2, '1/2" = 1\'-0"')
    B2 = KD.seen(h, M, rib, w2, near=0.0, far=-1.2); KD.draw(v=b, items=B2, fill=lambda p: "sandstone" if p.kind == "sandstone_rib" else "granite", layer="edge", lw=.5)
    C2 = KD.cut(h, M, win=w2); KD.draw(b, C2, None, "edge", lw=.6); label_codes(b, B2, .075, only=lambda p, g: g.area > .6 and p.kind == "sandstone_rib")
    zs = R.seat[1] / 12; b.note((1.1, 36.7), (3.5, 29), f"Each plank end sits on a level sawn seat\n{R.seat[0]:g} in deep, {h.p['roof']['seat_rise_in']:g} in rise per step: no load relies on friction", .09)
    b.note((-3.5, 30.5), (-8, 41.5), "Pier blocks step back with the roof to seat the planks", .09)
    # pier bonding: plans at a head course and the course above, at the SW corner and the pier at grid 2
    ow = next(o for o in h.openings if o.id == "W01"); kh = round(ow.z1 * 12 / 21); s3 = 3 / 8; w3 = (-4.2, -11, 12.2, 1)
    for i, k in enumerate((kh, kh + 1)):
        vv = View(sh, f"Corner and pier, plan at course {k}" + (" (flat-arch heads)" if i == 0 else " (wall bars)"), (19.0, 18.2 - i * 5.0), ((w3[2] - w3[0]) * s3, (w3[3] - w3[1]) * s3), w3[:2], s3, '3/8" = 1\'-0"')
        Mz = KD.view(h, "z", (21 * k + 12) / 12); Cz = KD.cut(h, Mz, win=w3); KD.draw(vv, Cz, None, "edge", lw=.45)
        label_codes(vv, Cz, .06, only=lambda p, g: p.kind in ("granite_pier", "granite_head", "granite_wall") and g.area > .25)
    # flat arches in the plane of the skin: a 6 ft and a 9 ft opening
    s4 = 3 / 8
    for i, (oid, side) in enumerate((("W01", "S"), ("W71", "N"))):
        o = next(q for q in h.openings if q.id == oid); kh = round(o.z1 * 12 / 21); zh = kh * 21 / 12; m = 1 if side == "S" else -1
        yk = -h.tw + .5 if side == "S" else D + h.tw - .5; Mf = plane_y(yk, m) / 12; u0 = (o.c if m > 0 else -o.c) - o.w / 2 - 3.6
        w4 = (u0, zh - 2.6, u0 + o.w + 7.2, zh + 3.4); vv = View(sh, f"Flat arch over {oid} ({ftin(o.w)}), in the plane of the skin", (.9 + i * 9.0, 1.7), ((w4[2] - w4[0]) * s4, (w4[3] - w4[1]) * s4), w4[:2], s4, '3/8" = 1\'-0"')
        Cf = KD.cut(h, Mf, win=w4); KD.draw(vv, Cf, lambda p: "pier" if p.kind == "granite_pier" else "granite", "edge", lw=.5, hatch=False)
        label_codes(vv, Cf, .06, only=lambda p, g: p.kind in ("granite_head", "granite_pier", "granite_sill") and g.area > .3)
    G = {x.item: x for x in checks.run(h)}; fa = [x for x in G.values() if "lat arch" in x.item]
    sh.ptext(19.0, 8.0, "NOTES", .16, bold=True)
    sh.ptext(19.0, 7.65, "\n".join([
        f"1. Rib: sandstone {2 * h.p['rib']['leaf_in']:.0f} in wide, each stone from course 16 up in two parts (24 and 12 in, splits staggered), one ring of {sum(1 for d in K.rib if d['code'].startswith('RW')) + 1} wedges and {sum(1 for d in K.rib if d['code'].startswith('RC'))} crown pieces per half on the v2 soffit, joints square to it. Below plank level the rib is {sum(1 for d in K.rib if d['code'].startswith('RS'))} level-bedded springers in the sandstone wall (tas-de-charge). Springers are assumed, not designed: structural engineer to confirm.",
        f"2. Rib, wall and pier stand with stone sliding on stone down to a friction of {max(v['friction'] for k in checks.allstone(h)['gravity'].values() for v in k.values()):.2f} (0.6 assumed; to be measured). The springer courses are what make it work.",
        f"3. Planks: {R.plank_t:g} in in the wings, {R.plank_hall:g} in over the hall, plumb beds, one rebate, two key grooves in each bed and a tongue groove in each end (S-106). Each end sits on a level seat cut in the rib wedge, wall or pier step below it.",
        f"4. Piers are plain granite blocks standing outside the cellular glass, their backs {inch(h.p['stone_unit']['wall']['pier_back'])} from the skin face; the glass runs on behind them. The end pier forms the corner: there are no corner stones. Where a skin panel ends against a pier, the pier block carries the baffle kerfs (a, b); at a corner the gable skin meets its back face (ca, cb).",
        "5. Pier and sandstone wall are two leaves with the cellular glass between them. A frame pier takes the rib's thrust on granite struts across the glass (level PS and climbing PZ, A-502); the climbing struts, on most courses and hooked at both ends, bond the two leaves in tension as well. Engineer to confirm. These sheets show stone only: the glass is on A-502.",
        f"6. Heads: a flat arch one course deep through the wall over every opening, 3 pieces over 6 ft and 5 over 9 ft. The end voussoirs sit in skewbacks cut in the pier blocks (na, nb), inside the piers. Over a 5 ft second-floor wing window the 6 ft arch still runs pier to pier: its end voussoirs also bear on the level tops of the 6 in granite jamb stubs (WJ6, on WB6 stubs) that stand between the piers and the window. Worst use in the flat-arch checks: {max(x.ratio for x in fa):.2f}.",
        "7. Sills stay one piece through the wall (SL60 between the jamb stubs, SL72, SL108, thresholds TH), so no joint is under a window. Beside a rib springer a 6 in sandstone bar (SR6, or SB18 where a strut climbs) runs the leaf on to an inset window's jamb; its lintel (LR96) bears 18 in each side in the short springers' place."]), .115, wrap=105)
    return sh


# ------------------------------------------------------------ ST-106 piece catalogue
KINDS = [("granite_wall", "Granite wall skin"), ("granite_baffle", "Baffles"), ("granite_head", "Flat-arch heads"), ("granite_sill", "Sills and thresholds"), ("granite_pier", "Granite pier and plinth blocks"),
         ("footing", "Footings"), ("granite_roof", "Roof bars"), ("granite_eave", "Eave bars"), ("granite_verge", "Verge bars"), ("granite_ridge", "Ridge saddles"), ("granite_plank", "Granite planks"),
         ("sandstone_wall", "Sandstone walls"), ("sandstone_plank", "Sandstone planks"), ("sandstone_rib", "Sandstone ribs"), ("granite_stack", "Heater stack (A-503)")]


def catalogue(h, proj):
    sh = Sheet("ST-106", "Stone piece catalogue", proj)
    f = ROOT / "out" / (h.p["project"].get("version", "v2")) / "bill.json"; B = json.loads(f.read_text()); P = [p for p in B["pieces"] if p["mat"] != "stainless"]
    by = defaultdict(list)
    for p in P: by[p["kind"]].append(p)
    rows = []
    for k, nm in KINDS + [(k, k) for k in by if k not in dict(KINDS)]:
        if k not in by: continue
        L = sorted(by[k], key=lambda p: (-p["count"], p["code"])); rows.append(["", f"{nm.upper()}  ({len(L)} types)", f"{sum(p['count'] for p in L):,}", "", "", "", "", ""])
        for p in L:
            nmx = p["name"].replace("Granite ", "").replace("Sandstone ", "")
            rows.append([p["code"], nmx if len(nmx) < 52 else nmx[:50] + "..", f"{p['count']:,}", str(p["faces"]), str(p.get("positioned", "")), f"{p['ft3']:.1f}", "colour" if p.get("reject") == "colour" else "reject" if p.get("reject") else "prime", ("cut by " + p["shape_of"]) if p.get("shape_of") else ("mirror " + p["mirror"]) if p.get("mirror") else ""])
    n = len(rows); per = math.ceil(n / 3); cols = ["Code", "Name", "Set", "Faces", "Posn", "cu ft", "Block", "Program"]; wd = [1.1, 4.3, .7, .6, .6, .7, .6, 1.3]
    for i in range(3):
        part = rows[i * per:(i + 1) * per]
        sh.table(.8 + i * 10.35, 23.1, cols, part, wd, h=.095, rh=min(.34, 21.2 / (per + 1)), hl=lambda r: r[0] == "")
    st = sum(p["count"] for p in P); prog = sum("shape_of" not in p for p in P); pairs = sum("mirror" in p for p in P) // 2; ft3 = sum(p["count"] * p["ft3"] for p in P)
    sh.ptext(.8, 23.45, f"{st:,} STONES OF {len(P)} TYPES, {prog} PROGRAMS ({pairs} LEFT AND RIGHT PAIRS), {ft3:,.0f} CU FT, FROM {f.relative_to(ROOT)}", .15, bold=True)
    sh.ptext(.8, 1.05, "Set: pieces in the model. Faces: plane faces of the solid. Posn: faces that need a positioned cut (kerf, skewback, seat, notch); the rest are through saw passes. "
             "Block, the quarry block a stone may come from: reject = an odd block (stone only squeezed, fits 1.5 x 1.0 x 0.8 m, sounded for cracks); colour = a sound block refused for its colour alone (up to 10 ft 8 in long, sounded; footings only, which nobody sees); prime = the rest, first choice. "
             "Program: a type cut by another type's program (same shape), or the other hand of a left/right pair. Shaded rows are group totals. Sizes are in rockhouse.stone.Kit, the main types also in out/stl.", .1, wrap=300)
    return sh
