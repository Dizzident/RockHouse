"""v3 study: quantities and price of a vault-row house from its section (row.py) and its length. Priced by v2's own price book and code (kit/costs.yaml, rockhouse.cost),
plus kit/costs_v3.yaml for what v2 never had. Feet in the inputs. `python concepts/v3/quant.py` prints the design of params `BEST`."""
import copy, math, sys
from pathlib import Path
import numpy as np, yaml
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).parent))
from rockhouse import cost as K
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from row import Section
from plan import Plan, BEST
from blocks import House
F = .3048; F2, F3 = F * F, F ** 3; X3 = yaml.safe_load((ROOT / "kit/costs_v3.yaml").read_text())


def zones(s, wrap=2.5):
    """The fills of the hill across the house, (x, z) polygons in ft: 'flank' rock fill, 'valley' heavy rubble between the vaults, 'light' fill over them, 'wrap' the light fill round the two outer legs."""
    X = np.linspace(s.toe[0], s.toe[1], 1500); lay = s.soil + s.rubble + s.flags; under = np.maximum(s.rock, s.ztop(X) - lay); N = len(s.n); ring = [Point(s.xc[i], s.zc[i]).buffer(s.R + s.t, 128) for i in range(N)]
    body = Polygon([*zip(X, under), (X[-1], s.rock), (X[0], s.rock)]).buffer(0); lev = [s.hs + s.haunch * (c + s.t - s.hs) for c in s.crown]; mid = box(s.xc[0], s.rock, s.xc[-1], 99); solid = unary_union(ring + [box(s.xc[i], s.rock - 1, s.xc[i + 1], s.hs) for i in range(N - 1)])
    out = [box(-999, s.rock, s.xc[0], 999), box(s.xc[-1], s.rock, 999, 999)]; low = [box(-999, s.rock, 999, lev[0]), box(-999, s.rock, 999, lev[-1])]
    near = [ring[k].buffer(wrap, 64).difference(solid).intersection(body).intersection(o) for k, o in zip((0, -1), out)]; over = [body.intersection(o).intersection(box(s.xe[0], lev[k], s.xe[1], 999)).difference(solid) for k, o in zip((0, -1), out)]
    valley = unary_union([box(s.xc[i], s.rock, (s.xc[i] + s.xc[i + 1]) / 2, lev[i]).union(box((s.xc[i] + s.xc[i + 1]) / 2, s.rock, s.xc[i + 1], lev[i + 1])) for i in range(N - 1)]).difference(solid).intersection(body)
    light = unary_union([body.intersection(mid).difference(solid).difference(valley)] + over); w = [a.difference(light) for a in near]
    return dict(wrap=w, light=light, valley=valley, flank=body.difference(unary_union([mid, solid, light] + w)))


def book():
    """v2's prices with the house-size services put in."""
    C = copy.deepcopy(K.COST)
    for k, e in X3["services"].items(): C["services"][k] = e
    for k, e in X3["battery"].items(): C["services"]["battery"][k] = e
    return C


class Quant:
    """s: Section. L: inside length, glass to glass. south, north: depth of the open porch in front of the glass. closed: vaults whose north end is a stone wall under the hill.
    doors: openings 5 ft wide and 7 ft high through the inner walls, each under a flat arch of five wedges in the saddle course. loft: finished ft2 on an oak floor over the windowless core of the tall vault. ell: length of a stone along the vault. unfinished: plant and store, ft2. part: share of the floor under partitions. plan: a Plan of the same length, which then gives the rooms, doors and fixtures. house: the same house stone by stone (blocks.House), which then gives every piece."""
    def __init__(q, s: Section, L=51.75, south=5., north=5., brk=.6, ell=4.5, glass_s=.8, glass_n=.36, closed=(), beds=5, baths=5.5, doors=4, int_doors=20, ext_doors=2, plan=None, house=None, front=1.5, tf=2., terrace=1400., wrap=2.5, part=.045, unfinished=300., loft=0., drains=40., skin="grey_granite", backing="quartz_sandstone", heater=1.):
        q.__dict__.update({k: v for k, v in locals().items() if k != "q"}); q.run()

    def run(q):
        if q.plan: p = q.plan; q.L = p.L; q.beds, q.baths, q.loft, q.unfinished = p.beds, p.baths, p.area("Library loft") if p.loft else 0., p.unfinished; q.doors, q.int_doors, q.ext_doors = p.count("stone"), p.count("leaf"), p.count("front") + p.count("outer")
        s, P = q.s, []; R, t, T, L = s.R, s.t, s.T, q.L; N = len(s.n); q.P = P
        def piece(kind, name, n, a, b, c, faces=6, passes=6, positioned=0, split=0., reject=True):
            if n > 0: P.append(dict(kind=kind, name=name, count=n, ft3=a * b * c, ft2=2 * (a * b + b * c + a * c), faces=faces, passes=passes, positioned=positioned, split_ft2=split, reject=reject, chiral=False))
        cb = s.chord * (1 + t / R / 2); inner = sum(s.n); legs = sum(s.no); thick = min(legs, 2 * s.na) if s.end == "rock" else 0; thin = inner + legs - thick; h = s.hs - s.course - s.rock; nw = max(1, round(h / s.course)); hc = h / nw; hs_ = s.course + .6 * t; nl = L / q.ell
        op = [i for i in range(N) if i not in q.closed]; arch = lambda i: 2 * s.half[i] * s.hs + R * R / 2 * (2 * s.th[i] - math.sin(2 * s.th[i])); area = [arch(i) for i in range(N)]
        if s.end == "rock":
            for i in (0, -1): a = s.th[i]; b = math.acos(max(-1, min(1, (0 - s.zc[i]) / R))); area[i] = area[i] / 2 + R * R / 2 * b + (0 - s.zc[i]) * -1 * R * math.sin(b) / 2
        q.area = area
        # 1. the warm vaults: whole stones ell long, every second course begins and ends with a half. Backs split; ends split but for a sawn margin
        vo = lambda n, w, tk, nm: piece("sandstone_wall", nm, n, w, cb if tk == t else s.chord * (1 + tk / R / 2), tk, split=w * cb + .8 * 2 * cb * tk)
        vo(thin * (nl - .5), q.ell, t, "voussoir"); vo(thin, q.ell / 2, t, "voussoir, half"); vo(thick * (nl - .5), q.ell, s.ta, "leg voussoir"); vo(thick, q.ell / 2, s.ta, "leg voussoir, half")
        # 2. inner walls: one stone thick, both faces seen
        door = q.doors * 5 * (h - s.rock - 2.); wall = max(0, (N - 1) * L * h - door); sp = .8 * 2 * T * hc
        piece("sandstone_wall", "wall block", wall / (q.ell * hc) * .9, q.ell, T, hc, split=sp); piece("sandstone_wall", "wall block, half", wall / (q.ell * hc) * .2, q.ell / 2, T, hc, split=sp); piece("sandstone_wall", "saddle", (N - 1) * nl, q.ell, T, hs_, faces=8, passes=9, split=.8 * 2 * T * hs_)
        piece("sandstone_wall", "door wedge", q.doors * 5, 1.15, T, hs_ + .3, faces=8, passes=8); piece("sandstone_wall", "door shoulder", q.doors * 2, 3.2, T, hs_, faces=9, passes=9, positioned=1, split=.8 * T * hs_); piece("sandstone_wall", "door jamb", q.doors * 2 * nw * .8, 2.6, T, hc, split=.8 * T * hc)
        beds = ((thin * t + thick * s.ta) * L + (N - 1) * L * T * (nw + 1)) * F2; rough = 0.; Wt = L + q.south + (q.north if op else 0) + 2 * q.brk; q.W = Wt
        if s.end == "wall":
            piece("sandstone_wall", "end wall block", 2 * L * h / (q.ell * hc), q.ell, s.Te, hc, split=q.ell * hc + .8 * 2 * s.Te * hc); piece("sandstone_wall", "end saddle", 2 * nl, q.ell, s.Te, s.course + .9, faces=7, passes=7, split=q.ell * s.course + .8 * 2 * s.Te * s.course)
            beds += 2 * L * s.Te * (nw + 1) * F2; hr = s.hs + t * math.cos(s.th[0]) - s.rock + s.course; rough = 2 * (s.butt * hr - .25 * hr * hr) * Wt * .85
        # 3. closed north ends: a wall under the hill
        for i in q.closed: a = area[i] + (2 * s.half[i]) * -s.rock; piece("sandstone_wall", "north wall block", a * .8 / (q.ell * 2.), q.ell, 2.6, 2., split=q.ell * 2 + .8 * 2 * 2.6 * 2); piece("sandstone_wall", "north wall stone cut to the vault", a * .2 / 6., 3., 2.6, 2., faces=7, positioned=1, split=6 + .8 * 2.6 * 2); beds += a / 2 * 2.6 * F2
        # 4. the porches, apart from the warm vault: the same voussoirs, walls and saddles in granite, and the front wall over them
        eq = lambda i: s.n[i] + (s.no[0] if i == 0 else 0) + (s.no[1] if i == N - 1 else 0); sides = [(q.south, range(N))] + ([(q.north, op)] if op else []); tm = (thin * t + thick * s.ta) / (thin + thick); q.front_ft2 = 0.
        for dep, vs in sides:
            vs = list(vs); k = sum(eq(i) for i in vs); nb = max(1, round(dep / 3.2)); lp = dep / nb; piece("granite_wall", "porch voussoir", k * nb, lp, cb, tm, split=lp * cb)
            pw = sum(1 for i in range(N - 1) if i in vs or i + 1 in vs); piece("granite_pier", "porch pier", pw * dep * h / (lp * hc), lp, T, hc, split=.4 * 2 * T * hc); piece("granite_wall", "porch saddle", pw * nb, lp, T, hs_, faces=8, passes=9)
            if s.end == "wall": piece("granite_pier", "porch end pier", 2 * dep * (h + s.course) / (lp * hc), lp, s.Te, hc, split=lp * hc)
            xs = np.linspace(s.xe[0], s.xe[1], 8000); dx = xs[1] - xs[0]; ext = q.back(xs); par = q.parapet(xs); m = np.zeros_like(xs, bool)
            for i in vs: m |= np.abs(xs - s.xc[i]) <= s.half[i] + (T if 0 < i < N - 1 else R + s.ta if (i in (0, N - 1)) else T) * 1.
            a = np.maximum(0, par - ext)[m].sum() * dx; q.front_ft2 += a; piece("granite_wall", "front wall block", .7 * a / 6.3, 3.6, q.tf, 1.75, split=6.3 + .8 * 2 * q.tf * 1.75); piece("granite_wall", "front wall stone cut to the arch", .3 * a / 6.3, 3.6, q.tf, 1.75, faces=7, positioned=1, split=6.3 + .8 * q.tf * 1.75)
            piece("granite_sill", "coping", m.sum() * dx * 1.05 / 4.5, 4.5, q.tf + .5, .7, faces=8, passes=8, reject=False)
        q.trims = 0; q.backing_ft3 = 0.
        if q.house: beds, rough = q.counted(P)
        # 5. the hill
        xs = np.linspace(s.toe[0], s.toe[1], 9000); dx = xs[1] - xs[0]; zt = s.ztop(xs); inn = (xs >= s.xe[0]) & (xs <= s.xe[1]); ext = q.back(xs); d = np.where(inn, np.maximum(0, zt - ext), 0); lay = s.soil + s.rubble + s.flags; e = np.maximum(0, d - lay); lev = q.level(xs); hv = np.where(inn, np.minimum(e, np.maximum(0, lev - ext)), 0); Wh = L + 2 * q.brk
        q.top_ft2 = (s.xe[1] - s.xe[0]) * Wt * math.hypot(1, s.slope); q.light_ft3 = (e - hv).sum() * dx * Wh; q.haunch_ft3 = hv.sum() * dx * Wh; q.light_mean = float((e - hv)[inn].mean()); porch = (e.sum() * dx) * (Wt - Wh) * .6
        fl = np.maximum(0, zt - s.rock)[~inn].sum() * dx; nside = sum(2 * s.half[i] + T for i in q.closed) * .5 * (s.crown[0] + t + 2 - s.rock) ** 2 / s.berm; q.flank_ft3 = max(0, fl * (Wt + 10) + nside - rough); q.flank_ft2 = (s.toe[1] - s.toe[0] - (s.xe[1] - s.xe[0])) * 1.08 * (Wt + 10) + nside / 6
        q.wrap_ft3 = sum(z.area for z in zones(s, q.wrap)["wrap"]) * Wh; q.light_ft3 += q.wrap_ft3; q.flank_ft3 = max(0., q.flank_ft3 - q.wrap_ft3)                      # light fill round the outer legs, in place of so much of the flanks (hill.py heat)
        q.rubble_ft3 = q.top_ft2 * s.rubble + q.haunch_ft3 + max(0., porch - q.backing_ft3); q.soil_ft3 = (q.top_ft2 + q.flank_ft2) * s.soil; q.flags_m2 = q.top_ft2 * F2; q.seal_m2 = (thin * cb + thick * cb) * L * 1.05 * F2; q.rough_t = rough * F3 * 2.65 + (q.rough_t0 if q.house else 0); q.valley_m = (N - 1 + 2 * (s.end == "wall")) * Wt * F
        # 6. rooms, light, heat
        w = s.widths(); q.inside = sum(w) * L; q.gross = (s.xe[1] - s.xe[0]) * Wt; q.fin = q.plan.fin if q.plan else q.inside * (1 - q.part) - q.unfinished + q.loft; fm = q.inside * F2; an = sum(area[i] for i in op); q.glass = sum(area) * q.glass_s + an * q.glass_n; q.panel = sum(area) + an - q.glass
        dd = np.maximum(.01, (e - hv)[inn]) * F; U = 1 / (.1 + t * F / 2.3 + dd / .14 + hv[inn] * F / 1.5 + .4); br = (sum(eq(i) for i in range(N)) + sum(eq(i) for i in op)) * s.chord * F; q.arc_ft = br / F
        q.UA = dict(roof=float(U.sum() * dx * F * L * F * 1.02), glass=q.glass * F2 * .8, panels=q.panel * F2 * .2, breaks=br * .18 + (N - 1 + 2) * (1 + bool(op)) * (s.hs + 2) * F * .4, flanks=2 * L * F * (s.hs + 2) * F * .25, closed=sum(area[i] for i in q.closed) * F2 * .2, doors=3 * 2.2 * 1.6)
        q.vol = sum(area) * F2 * L * F; ground = fm / (.15 + .4 / .11 + 1.); q.ground_wk = ground; inf = q.vol * .6 / 25 / 3600 * 1300; vent = 110 * 1.25 * .28; q.kw = (sum(q.UA.values()) * 51 + ground * 15 + inf * 51 + vent * 51) / 1000 + 2.0 + 1.2      # + humidifying, hood air
        q.fixtures = q.plan.fixtures if q.plan else round(q.baths * 3.4 + 8); q.gshp = next(z for z in (8, 10, 12, 14, 17, 22, 26, 33, 40, 45, 60, 90) if z >= q.kw * 1.05); bores = math.ceil(q.gshp * (1 - 1 / 3.7) / 5.25)                                                               # 35 W per m of bore; v2's 25 bores work at 17 because they chill each other
        m2 = q.fin * F2; b5 = {3: 1600, 4: 2000, 5: 2500}.get(q.beds, 2500 + 500 * (q.beds - 5)); q.lpd = b5 + 100 * (min(400, m2) - 200) / 10 + 75 * max(0, min(600, m2) - 400) / 10 + 50 * max(0, m2 - 600) / 10; q.lpd = max(q.lpd, b5 + 50 * max(0, q.fixtures * 1.4 - 20)); ess = 100
        q.services = dict(air_barrier_m2=round(q.seal_m2 * .25 + (q.glass + q.panel) * F2), humidifier_kg_h=5, makeup_ls=400, co_alarms=8, radon_m2=round(fm), liner_m=8.5, septic_eca=int(q.lpd > 10000), gshp_kw=q.gshp, bore_m=bores * 150, bores=bores, radiant_m2=round(fm * .7), doas_ls=130, fancoils=2, duct_m=70, trunk_m=140, slot_m=14,
                          fixtures=q.fixtures, dhw_tanks=1, well_m=120, septic_lpd=round(q.lpd), bed_fill_m2=round(474.9 * q.lpd / 10400), service_a=200, gen_kw=20, propane_usg=500, ess_kwh=ess, ess_kwh_essentials=ess, pcs_kw=12, sleeves=6, chases=3)
        q.stones = sum(p["count"] for p in P); q.stone_ft3 = sum(p["count"] * p["ft3"] for p in P); pads = ((N - 1) * T + 2 * (s.Te if s.end == "wall" else s.ta)) * Wt
        q.bill = dict(version="v3 study", pieces=P, lime_bed_m2=beds, footing_pad_m3=pads * F2 * .075, steel_ft3=0, steel_floor_ft3=0, stone_roof=dict(frame=0, gable_ties=0), floor_ft2={"main:finished": q.fin, "main:unfinished": q.unfinished}, services=q.services, glazing_ft2=q.glass, ext_doors=q.ext_doors, int_doors=q.int_doors,
                      outlet_drain_m=q.drains, soil_ft3=q.gross * 1.2 * 2.0, rock_ft3=q.gross * .4 + pads * .5)

    def counted(q, P):
        """Every stone of the block model, by shape. Hidden faces are split: the backs of the vaults, the ends but for a sawn margin (0.2). Front and head walls are quarry blocks with sawn beds and natural faces;
        those that meet the arch are cut to it on site by hand (`trims`). Returns the bedded area, m2."""
        import geometry as g
        from collections import defaultdict
        P.clear(); T = defaultdict(lambda: dict(n=0)); bed = rough = 0.; h = q.house; nm = {"vault": "sandstone_wall", "wall": "sandstone_wall", "saddle": "sandstone_wall", "wedge": "sandstone_wall", "porch vault": "granite_wall", "pier": "granite_pier", "porch saddle": "granite_wall", "front wall": "granite_wall", "head wall": "granite_wall"}
        for p in h.S:
            FC = g.faces(p["m"]); A = sum(f.area for _, _, f, _, _ in FC); v = p["m"].volume(); ends = sum(f.area for n, _, f, _, _ in FC if abs(n[1]) > .95); big = max(f.area for n, _, f, _, _ in FC if abs(n[1]) < .9); lev = sum(f.area for n, _, f, _, _ in FC if abs(n[2]) > .9); wallk = p["kind"] in ("front wall", "head wall")
            if p["kind"] in ("head wall", "backing"): rough += v * F3 * 2.7; q.backing_ft3 += v * (p["kind"] == "backing"); continue                             # retaining walls of rough quarry blocks, coursed by an excavator, no saw
            if wallk:
                q.trims += p["cut"]; key = (p["kind"], "", 0); d = T[key]; d.update(n=d["n"] + 1, v=d.get("v", 0) + v, A=d.get("A", 0) + A, split=d.get("split", 0) + A - lev, f=6); bed += lev / 2; continue
            key = (p["kind"], round(v + 1e-3, 1), round(A + 1e-3, 1)); d = T[key]; back = big if "vault" in p["kind"] else 0; d.update(n=d["n"] + 1, v=d.get("v", 0) + v, A=d.get("A", 0) + A, split=d.get("split", 0) + back + .8 * ends * (p["kind"] not in ("wedge", "pier")), f=len(FC)); bed += (A - ends - 2 * back) / 2 if "vault" in p["kind"] else lev / 2
        warm = {(a, b) for k, a, b in T if k in ("vault", "wall", "saddle", "wedge")}
        for (k, a, b), d in sorted(T.items()): n = d["n"]; P.append(dict(kind=nm[k], name=k, count=n, ft3=d["v"] / n, ft2=d["A"] / n, faces=max(6, d["f"]), passes=max(6, d["f"]), positioned=int(k == "wedge"), split_ft2=d["split"] / n, reject=True, chiral=False, **({"shape_of": "warm"} if (a, b) in warm and k not in ("vault", "wall", "saddle", "wedge") else {})))      # the same shape in the other stone: one program
        W = q.L + q.south + q.north + 2 * q.brk; n = 2 * W / 4.5; P.append(dict(kind="sandstone_wall", name="foot stone on the rock", count=n, ft3=2.2 * 1.5 * 4.5, ft2=2 * (2.2 * 1.5 + 2.2 * 4.5 + 1.5 * 4.5), faces=6, passes=6, positioned=0, split_ft2=2 * (2.2 * 1.5 + 1.5 * 4.5), reject=True, chiral=False))
        q.rough_t0 = rough; return bed * F2, 0.

    def back(q, x):
        """Top of the stone (backs of the vaults, saddles) at x, ft."""
        s = q.s; z = np.full_like(np.asarray(x, float), s.hs + .5)
        for i in range(len(s.n)):
            r = s.R + s.t; m = np.abs(x - s.xc[i]) < r * (math.sin(s.th[i]) if s.end == "wall" or 0 < i < len(s.n) - 1 else 1); z[m] = np.maximum(z[m], s.zc[i] + np.sqrt(np.maximum(0, r * r - (x[m] - s.xc[i]) ** 2)))
        return z

    def level(q, x): s = q.s; return np.array([s.hs + s.haunch * (s.crown[k] + s.t - s.hs) for k in np.argmin(np.abs(np.asarray(x)[:, None] - np.array(s.xc)[None]), axis=1)])

    def parapet(q, x):
        """Top of the front wall: `front` ft over each crown, straight between, falling with the flanks at the ends."""
        s = q.s; X = [s.xe[0]] + s.xc + [s.xe[1]]; c = [k + s.t + q.front for k in s.crown]; return np.interp(x, X, [c[0] - .45 * (s.xc[0] - s.xe[0])] + c + [c[-1] - .45 * (s.xe[1] - s.xc[-1])])

    def extras(q, X, v):
        f = (q.inside + 2 * (math.sqrt(q.s.R ** 2 - q.s.zc[2] ** 2) - math.sqrt(q.s.R ** 2 - (6.67 - q.s.zc[2]) ** 2)) * q.L) * F2             # with the low strips
        return {"hill": {"light mineral fill": q.light_ft3 * F3 * v(X["light_fill_m3"]), "lapped granite flags": q.flags_m2 * v(X["flags_m2"]), "puddled clay under the flags": q.flags_m2 * .076 * v(X["clay_m3"]), "rubble": q.rubble_ft3 * F3 * v(X["rubble_m3"]), "topsoil and meadow": q.soil_ft3 * F3 * v(X["hill_soil_m3"]), "flanks": q.flank_ft3 * F3 * v(X["hill_fill_m3"]),
                         "rough block abutments": q.rough_t * v(X["rough_t"]), "lime render on the vaults": q.seal_m2 * v(X["seal_m2"]), "valley drains": q.valley_m * v(X["valley_drain_m"])},
                "floor": {"glass gravel, 16 in": f * .41 * v(X["light_fill_m3"]), "stone terraces": q.terrace * F2 * .127 * v(X["floor_flags_m3"])}, "openings": {"panel walls in the arches": q.panel * v(X["panel_ft2"])}, "heater": {"masonry heater and chimney": q.heater * v(X["heater"])}, "stone: temporary works": {"rolling centres": v(X["centering"]), "struts and props": v(X["struts"])}, "stone: skin (grey_granite_reclaimed)": {"front-wall stones split to the arch": q.trims * v(X["trim"])},
                "porches and roof edge": {"cold joint": (q.arc_ft + 8 * q.s.hs) * v(X["cold_joint_ft"]), "fence and hedge along the edges": 4 * q.s.xk[1] * 1.35 * v(X["edge_ft"])}}

    def fitout(q, X, v):
        """The fit-out counted from the plan, $ by line."""
        c, p = X["fitout"], q.plan; A, l = p.partitions(); u = [r["use"] for r in p.rooms.values()]; fl = (p.fin + p.unfinished - q.loft) * F2; w = lambda n: (lambda b: 2 * (b[2] - b[0] + b[3] - b[1]) - 6)(p.rooms[n]["box"])
        return {"partitions": A * v(c["partition_ft2"]), "stone floor, honed": fl * (.127 * v(c["floor_m3"]) + v(c["floor_hone_m2"])), "stone pointed and brushed inside": p.stone_m2() * v(c["stone_inside_m2"]), "kitchen": v(c["kitchen"]), "pantry": v(c["pantry"]), "primary bath": v(c["bath_primary"]),
                "other baths": (u.count("bath") - 1) * v(c["bath"]) + u.count("wc") * v(c["powder"]), "closets": (w("Primary closet") + 8 * (p.beds - 1) + w("Linen") * .5 + 8) * v(c["closet_ft"]), "low strip in the wings": 2 * p.L * v(c["low_strip_ft"]), "laundry, mudroom": v(c["laundry_mud"]), "office, library": v(c["office_loft"]),
                "loft and its stair": q.loft * v(c["loft_ft2"]) + (v(c["loft_stair"]) if q.loft else 0), "sound": v(c["quiet"]), "cleaning": q.fin * v(c["clean_ft2"])}

    def price(q, scenario="mid", counted=False):
        """counted: the fit-out item by item from the plan, in place of the book's flat rate a square foot."""
        C = book(); X = copy.deepcopy(X3); r = K.price(q.bill, scenario, dict(skin=q.skin, backing=q.backing), C); i = K.SC[scenario]; v = lambda e: e["v"][i]
        if scenario == "mid": C, X = K.mean(C), K.mean(X)
        g = r["groups"]; g.pop("markups"); [d.pop("honed face", 0) for k, d in g.items() if k.startswith("stone: skin")]                  # the granite of the porches is left as sawn or split
        for k, d in q.extras(X, v).items(): g.setdefault(k, {}).update(d)
        if counted: g["interior"] = {**{k: x for k, x in g["interior"].items() if k.startswith("unf")}, **q.fitout(X, v)}
        direct = tot = sum(sum(x.values()) for x in g.values()); m = {}
        for k, e in C["markups"].items(): m[k] = tot * v(e); tot += m[k]
        g["markups"] = m; return dict(groups=g, direct=direct, total=tot, fin=q.fin, per_ft2=tot / q.fin, types=sum("shape_of" not in p for p in q.P), pieces=q.stones)


def show(r, det=True):
    print(f"${r['total'] / 1e6:.2f}M, direct {r['direct'] / 1e6:.2f}, {r['fin']:,.0f} ft2 finished, ${r['per_ft2']:,.0f}/ft2, {r['pieces']:,.0f} stones of {r['types']} types")
    if det:
        for k, g in r["groups"].items():
            if sum(g.values()): print(f"  {k:46s} {sum(g.values()) / 1e3:7.0f}k  " + ", ".join(f"{a} {b / 1e3:.0f}" for a, b in g.items() if b > 500))


def line(q):
    r = q.price(); s = q.s; return f"${r['total'] / 1e6:.2f}M {q.fin:,.0f} ft2 ${r['per_ft2']:,.0f}/ft2 stone {q.stone_ft3:,.0f} ft3 {q.stones:,.0f} pcs, {q.kw:.0f} kW, light fill {q.light_mean:.1f} ft"


def design(L=51.75, sec={}, hk={}, pk={}):
    """The whole design at one length: section, plan, stones, quantities."""
    S = Section(**{**BEST, **sec}); H = House(S, L=L, **hk); return Quant(S, plan=Plan(S, L, **pk), house=H, south=H.south, north=H.north, brk=H.brk, tf=H.tf)


if __name__ == "__main__":
    for L in (51.75, 54., 60.75, 67.5):
        q = design(L); r, c = q.price(), q.price(counted=True); print(f"{L} ft: {q.fin:,.0f} ft2; v2's flat fit-out ${r['total'] / 1e6:.2f}M; counted ${c['total'] / 1e6:.2f}M (fit-out ${sum(c['groups']['interior'].values()) / q.fin:,.0f}/ft2); {q.stones:,.0f} stones of {len(q.P)} shapes, {q.trims} split to the arch, {q.rough_t0:.0f} t of rough blocks, {q.stone_ft3:,.0f} ft3; {q.kw:.0f} kW", flush=True)
    q = design(); r = q.price(); c = q.price(counted=True); print({k: round(v) for k, v in q.UA.items()}, "ground", round(q.ground_wk), "septic", round(q.lpd)); [print(k, f"${q.price(k)['total'] / 1e6:.2f}M flat, ${q.price(k, True)['total'] / 1e6:.2f}M counted") for k in ("low", "high")]
    show(r); print("rules broken:", q.plan.check() or "none")
    for p in q.P: print(f"   {p['kind']:15s} {p['name']:24s} {p['count']:6.0f} x {p['ft3']:6.1f} ft3, {p['ft2']:5.0f} ft2, split {p['split_ft2']:4.0f}, faces {p['faces']}")
