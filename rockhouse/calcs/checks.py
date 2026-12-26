"""Member, envelope, foundation and durability checks. Each returns rows: demand vs capacity with its basis."""
from rockhouse.stonedata import GAMMA as GS
import json
from pathlib import Path
import math
import numpy as np
from dataclasses import dataclass
from ..model import House, FT, ROOT
import yaml
from ..stone import granite_weights, roof_bars, Joint, plank_section, wall_section, pier_edge, SKEW, zstrut_tension
from .envelope import envelope, es

IN = 0.0254


@dataclass
class Check:
    group: str; item: str; demand: float; capacity: float; unit: str; basis: str; kind: str = "max"   # max: demand<=capacity
    @property
    def ratio(self): return self.demand / self.capacity if self.kind == "max" else self.capacity / self.demand
    @property
    def ok(self): return self.ratio <= 1.0


def section(s):
    d, b, tf, tw = (s[k] / 1000 for k in ("d", "b", "tf", "tw")); hw = d - 2 * tf
    A = 2 * b * tf + hw * tw
    I = (b * d ** 3 - (b - tw) * hw ** 3) / 12
    Z = b * tf * (d - tf) + tw * hw ** 2 / 4
    Iy = (2 * tf * b ** 3 + hw * tw ** 3) / 12
    return dict(A=A, I=I, Z=Z, Iy=Iy, hw=hw, tw=tw, kg_m=A * 7850, rx=math.sqrt(I / A), ry=math.sqrt(Iy / A))


def loads(h):
    m, r, c = h.p["materials"], h.p["roof"], h.p["climate"]
    cs = math.cos(h.pitch); gw = granite_weights(h); line = lambda cuft_ft: cuft_ft * FT ** 2 * m["granite"]["gamma"]           # kN per metre run
    plank = r["plank_in"] * IN * m["sandstone"]["gamma"] / cs * gw["plank_factor"]                       # true bars: rebates, laps, lands and heels included
    gran = r["granite_in"] * IN * m["granite"]["gamma"] / cs * gw["roof_factor"]
    glass = r.get("cg_in", 0) * IN * h.p["thermal"]["cg"].get("gamma", 0) / cs                                 # cellular glass on the planks (2026-12-19: 14 in)
    S = 0.8 * c["Ss"] + c["Sr"]                  # Cb 0.8; slope reduction conservatively ignored (Cs = 1)
    return dict(plank=plank, granite=gran + glass, glass=glass, roof_dead=plank + gran + glass, snow=S, roof_factored=1.25 * (plank + gran + glass) + 1.5 * S,
                ridge_line=line(gw["ridge"]), eave_line=line(gw["eave"]), gust=1.4 * c["q50"] * 2.0)


def quantities(h):
    """Stone volumes (ft3) by the rules of the kit, net of openings; footings are not included.
    Walls: sandstone from the footings to the roof steps, less the chases at the frames and the openings (concept A: the sandstone keeps its own
    sill course and lintel; the granite sills and heads stop in the cellular glass). Granite: bars in front of the sandstone, sills and heads
    (the skin's plinth is counted with the footings).
    Ribs: everything between the soffit and the hall planks, out to the outer sandstone face from the springing course up."""
    L, D, s, t = h.L, h.D, h.ts, h.tw; cs = math.cos(h.pitch); r = h.p["roof"]; c = h.course; gw = granite_weights(h); rb = h.p["rib"]
    base = h.lv["basement"] - c; g0 = h.lv["rock"]; z0 = r["plank_z0"]; step = c / 4                    # stepped tops lie about a quarter course under the plank line
    hole = lambda o: o.w * o.h
    area = {k: sum(hole(o) for o in h.openings if o.wall == k) for k in "SNWE"}; glass = {k: sum(o.w * o.h for o in h.openings if o.wall == k) for k in "SNWE"}
    panels = {k: sum(b[2] - a[3] for a, b in zip(P, P[1:])) for k in "SN" for P in [sorted(q for q in h.piers if q[1] == k)]}
    zs = math.floor(rb["spring_z"] / c) * c; top = h.z_plank(-s); nf = len(h.frames); slot = rb["slot_in"] / 12; pw = h.p["pier"]["width"]
    chase = nf * (slot * (zs - base) + pw * (top - zs))
    long_s = sum(((L + 2 * s) * (top - base) - area[k] - chase) * s for k in "SN")
    gable_poly = D * (z0 - step - base) + D * D / 4 * h.tan; gable_s = sum((gable_poly - area[k]) * s for k in "WE")
    cw = h.p["plan"]["cross_wall"]; arch = next(o for o in h.openings if o.kind == "arch")
    cross = 2 * cw * gable_poly - cw * arch.w * arch.h * .9 - sum(cw * o.w * o.h for o in h.openings if o.kind == "xdoor")
    n = 400; zp = lambda y: z0 - (r.get("plank_hall_in", r["plank_in"]) - r["plank_in"]) / 12 / cs + h.tan * y; rib = (zp(-s / 2) - zs) * s        # springers stand in the wall
    for i in range(n): y = (i + .5) * D / 2 / n; rib += (zp(y) - h.rib_intrados(y)) * D / 2 / n
    ribs = rib * 2 * 2 * rb["leaf_in"] / 12 * nf
    # roof: planks from the second course to the ridge, short of the verge legs; the first plank of each slope is granite
    Z = h.roof_zones; ph = r.get("plank_hall_in", r["plank_in"]); x0, x1 = h.cross_lines; pc = 1.5; pl = pc / cs * gw["plank_factor"]; planks = eave_pl = 0
    for a, b, ys, yn in Z:
        w = b - a - (.5 if a == Z[0][0] else 0) - (.5 if b == Z[-1][1] else 0)
        for run_ in (D / 2 - ys, yn - D / 2):
            nc = round((run_ - 1.0) / pc); eave_pl += w * pl * r["plank_in"] / 12; planks += w * (nc - 1) * pl * (ph if x0 <= a and b <= x1 else r["plank_in"]) / 12
    planks += (Z[-1][1] - Z[0][0] - 1) * gw["ridge_plank"]
    roofA = sum((b - a) * ((D / 2 - ys) + (yn - D / 2)) / cs for a, b, ys, yn in Z); run_ = sum(b - a for a, b, *_ in Z)
    rg = roofA * r["granite_in"] / 12 * gw["roof_factor"] + run_ * (gw["ridge"] + 2 * gw["eave"]) + 4 * (D / 2 - Z[0][2]) / cs * gw["verge"] + eave_pl
    W = h.p["stone_unit"]["wall"]; skin = W["t"] / 12 * gw["wall_factor"]; zk = 18 * c                                       # the skin stops under the eave planks, 18 courses up
    hole_g = {k: sum(o.w * (o.h + c) + (o.w + 2 * o.inset) * c for o in h.openings if o.wall == k) for k in "SNWE"}       # the head spans pier to pier over an inset window's stubs
    wall_g = sum(((L + 2 * t) - sum(q[3] - q[2] for q in h.piers if q[1] == k)) * (zk + c) * skin - hole_g[k] * skin for k in "SN")
    wall_g += sum((D + 2 * s) * (z0 - step + c) + (D + 2 * s) ** 2 / 4 * h.tan - hole_g[k] for k in "WE") * skin
    wall_g += sum(((o.w + 2 * o.inset) * 1.0 + o.w * 1.25) * c for o in h.openings if o.wall in "SNWE")      # heads 12 in and sills 15 in deep, to the frame in the glass
    pier = 0
    for g, side, a, b, yi, yo in h.piers:
        o = abs(yo - yi); pier += (b - a) * ((o + h.tg) * (h.z_plank(-(t + o)) - g0) + (o + h.tg) ** 2 / 2 * h.tan - (o + h.tg) * step)
    return dict(sandstone_walls=long_s + gable_s + cross, ribs=ribs, planks=planks, roof_granite=rg, wall_granite=wall_g, pier_granite=pier, roof_area=roofA)


def props(P):
    """Area, centroid and second moments about the centroid of a polygon (x, y): A, cx, cy, Ixx (about the x axis), Iyy, Ixy."""
    x, y = [q[0] for q in P], [q[1] for q in P]; n = len(P); x1, y1 = x[1:] + x[:1], y[1:] + y[:1]; c = [x[i] * y1[i] - x1[i] * y[i] for i in range(n)]; A = sum(c) / 2
    if A < 0: return props(P[::-1])
    cx = sum((x[i] + x1[i]) * c[i] for i in range(n)) / (6 * A); cy = sum((y[i] + y1[i]) * c[i] for i in range(n)) / (6 * A)
    Ixx = sum((y[i] ** 2 + y[i] * y1[i] + y1[i] ** 2) * c[i] for i in range(n)) / 12 - A * cy * cy; Iyy = sum((x[i] ** 2 + x[i] * x1[i] + x1[i] ** 2) * c[i] for i in range(n)) / 12 - A * cx * cx
    Ixy = sum((x[i] * y1[i] + 2 * x[i] * y[i] + 2 * x1[i] * y1[i] + x1[i] * y[i]) * c[i] for i in range(n)) / 24 - A * cx * cy
    return A, cx, cy, Ixx, Iyy, Ixy


def bend(P, M):
    """Largest tension (MPa) in a bar of section P (y, z in inches) under a moment M (kNm, sagging positive) from plumb load.
    The section is a leaning parallelogram, so a free bar also bends sideways; the larger of free and held straight is returned."""
    A, cy, cz, Iy, Iz, Iyz = props(P); f = 25.4 ** 4; Iy, Iz, Iyz = Iy * f, Iz * f, Iyz * f; M = M * 1e6; den = Iy * Iz - Iyz ** 2
    held = max(-M * (z - cz) * 25.4 / Iy for y, z in P); free = max(-M * (Iz * (z - cz) - Iyz * (y - cy)) * 25.4 / den for y, z in P)
    return max(held, free)


def stone_stamp(h):
    """Fingerprint of everything the stone-only results (concepts/allstone/results.json) depend on in params.yaml."""
    import hashlib
    p = h.p; pick = {k: p.get(k) for k in ("plan", "wall", "levels", "rib", "roof", "pier", "deck", "stone_unit", "openings", "footing", "materials")}; pick["roof"] = {k: v for k, v in p["roof"].items() if k not in ("bars", "bay")}; return hashlib.sha1(json.dumps(pick, sort_keys=True, default=str).encode()).hexdigest()[:12]      # the bars' size: the rigid-block and fire results are of ribs, walls and planks


def allstone(h):
    """Results of concepts/allstone/calc.py (rigid blocks, no steel); refuses another geometry."""
    A = json.loads((Path(__file__).resolve().parents[2] / "concepts/allstone/results.json").read_text()); assert A["stamp"] == stone_stamp(h), "concepts/allstone/results.json is for another geometry: rerun concepts/allstone/calc.py"; return A


def grooved(P, d):
    """A plank's section cut by the grooves of the deck keys, d deep in both beds."""
    import shapely.geometry as sg
    Q = sg.Polygon(P).buffer(0).intersection(sg.box(d, -100, max(q[0] for q in P) - d, 100)); Q = max(getattr(Q, "geoms", [Q]), key=lambda q: q.area); return [tuple(q) for q in Q.exterior.coords[:-1]]


def groove_at(p):
    """The keys' grooves, m from a plank's bearing centre: a plank that also serves beside a cross wall clears its 5 ft pier."""
    return (max(p["pier"]["cross_width"] * 6 - 6, p["rib"]["leaf_in"] / 2) + p["deck"]["key"]["clear"]) * IN


def shake_result(AS, bay):
    """The stored shake run of the roof that is built: 'shake' (36 in bars, filled by hand) or 'shake_bay' (written by concepts/v2_roof/shake_all.py): '1.0' and
    '2.1' (runs, fallen, max_mm), note, and for the bay-long bars lean_g (direction -> g at which plates move and fall), the worse of a plain slope and the slope over the hall.
    {} if it is missing."""
    r = AS.get("shake_bay" if bay else "shake") or {}; g = r.get("lean_g") or {}; hall = r.get("hall") or {}      # its "now" entries are today's roof, run beside it
    both = {s: dict(r[s], runs=r[s]["runs"] + q["runs"], fallen=r[s]["fallen"] + q["fallen"], max_mm=max(r[s]["max_mm"], q["max_mm"])) for s, q in hall.items() if s in r}
    return dict(r, **both, lean_g={d: min((g[k][d] for k in ("bay", "hall") if d in g.get(k, {})), key=lambda v: v.get("falls", 9)) for d in g.get("bay", {})})


def bay_checks(h, add, L, rs, own, PL):
    """What bay-long roof bars ask for beyond the checks of the short ones (calcs.bayroof)."""
    from . import bayroof as BR
    p = h.p; ss, gr = p["materials"]["sandstone"], p["materials"]["granite"]; lt = p["materials"]["long_term_stress_ratio"]; R = Joint(h, "roof")
    rare = BR.one_heavy(BR.planks(h, BR.SNOW_10K, 1.0), BR.PEAK)
    for nm, t, hall in (("wings", R.plank_t, False), ("hall", R.plank_hall, True)):
        P = plank_section(R, t); A = props(P)[0] * IN ** 2
        for lab, Q, lim_b, k in (("", PL, lt, "20% of MOR, the lasting limit (also for shear: no shear strength is given, the principal tension is what cracks)"), (", 1-in-10,000-year snow, sandstone 20% weaker", rare, .8 * .5, "half the MOR, a short load, on stone 20% weaker")):
            mine = [q for q in Q if q["hall"] == hall]
            V = max(BR.shear(q, own(P), q["face"][e], e) for q in mine for e in (0, 1))
            add("Stone", f"Roof plank at the rib's face, {nm}{lab}: shear", 1.5 * V / A / 1000, lim_b * ss["mor"], "MPa", f"{V:.0f} kN just inside the face, plates near it and beyond included, 1.5 V/A on the rebated section; {k}")
            if lab:
                M = max(BR.moment(q, own(P), v) for q in mine for v in np.linspace(0, q["span"], 121))
                add("Stone", f"Roof plank at its rebate, {nm}{lab}: bending", bend(P, M), lim_b * ss["mor"], "MPa", f"{M:.1f} kNm, {BR.SNOW_10K} kPa of snow on the bars; {k}")
    # bed gone or badly set under one plate: rare and local, a plank beside it helps
    gone = BR.one_heavy(BR.planks(h, L["snow"], 1.0), BR.BED); N = BR.BED * max(BR.loads(h, L["snow"], 1.0)); how = f"one plate at {BR.BED:g} times the mean, {N:.0f} kN, with snow; the others on that plank at the mean"
    rp = p["roof"]["bay"]; Pcr = math.pi ** 2 * gr["E"] * 1000 * rp["strut_w"] * rp["strut_in"] ** 3 * IN ** 4 / 12 / rs["length_m"] ** 2
    add("Envelope", "Plate bed gone or badly set: buckling", N, Pcr / 2, "kN", f"One plate at {BR.BED:g} times the mean, with snow; Euler over 2, not 3")
    add("Envelope", "Plate bed gone or badly set: bearing on the sandstone", N / (rp["strut_w"] * rp["strut_in"] * IN ** 2) / 1000, .3 * ss["fc"], "MPa", f"{N:.0f} kN on the level end; 0.3 f'c, not 0.2")
    for nm, t, hall in (("wings", R.plank_t, False), ("hall", R.plank_hall, True)):
        P = plank_section(R, t); Pk = grooved(P, p["deck"]["key"]["d"]); x_ = groove_at(p); mine = [q for q in gone if q["hall"] == hall]; lim = .5 * ss["mor"]
        add("Stone", f"Plate bed gone or badly set, {nm} plank at its rebate: bending", bend(P, max(BR.moment(q, own(P), x) for q in mine for x in np.linspace(0, q["span"], 61))), lim, "MPa", how + "; half the MOR")
        add("Stone", f"Plate bed gone or badly set, {nm} plank at the grooves of the deck keys", bend(Pk, max(BR.moment(q, own(P), x) for q in mine for x in (x_, q["span"] - x_))), lim, "MPa", how + "; half the MOR")
        add("Stone", f"Plate bed gone or badly set, {nm} plank at the rib's face: shear", 1.5 * max(BR.shear(q, own(P), q["face"][e], e) for q in mine for e in (0, 1)) / (props(P)[0] * IN ** 2) / 1000, lim, "MPa", how + "; half the MOR")
    Rm = BR.lower_room(h); add("Envelope", "A roof bar lowered straight down: least room between its slots and its plates", min(Rm.values()) * 25.4, 25.4 / 8, "mm", "The bar raised 0 to 3 in above its seats, level, to the nearer wall: " + ", ".join(f"{k} {v * 25.4:.1f}" for k, v in Rm.items()) + " mm", kind="min")
    B = BR.bar(h); how = f"{B['code']}, {B['n']} in, on the outer plates {B['span']:.2f} m apart, land below ignored: own {B['weight']:.0f} kN and {B['above']:.0f} kN of the row above on its land"
    add("Stone", "Roof bar as a beam, lasting load", B["lasting"], lt * gr["mor"], "MPa", how + "; true section with slot and weep, free to bend sideways; 20% of MOR")
    add("Stone", "Roof bar as a beam, 1-in-10,000-year snow and a hail layer", B["total"], .5 * gr["mor"], "MPa", how + f", {B['snow']:.0f} kN of snow and hail; of it {B['across']:.2f} MPa from the part across the slope and {B['along']:.2f} from the part along it (not at the same fibre); half the MOR for a short load")
    for lab in ("design", "upper"):
        add("Durability", f"Roof bar as a beam after 10,000 years' weathering on its face, {lab} rate ({B[f'worn_{lab}_mm']:.0f} mm), with that snow", B["worn_" + lab], .5 * gr["mor"], "MPa", "The same bar and load with the face worn away; half the MOR")
    add("Stone", "Roof bar lifted at two points (its own weight, twice)", B["lift"], .5 * gr["mor"], "MPa", f"{B['weight']:.0f} kN slung at its very ends, the worst way up it can lie; half the MOR")
    add("Envelope", "Roof plate heads and feet: friction the lean asks for on the level ends", rs["lean"], .6 / 1.5, "-", f"The most leaning plate, {math.degrees(math.atan(rs['lean'])):.1f} degrees; friction 0.6, factor 1.5. The corner of the slot only catches a plate unloaded for a moment")
    dT = p["climate"]["t_max"] + 30 - p["climate"]["t_min"]; n = max(q["n"] for q in BR.facts(h)["bars"])
    add("Durability", "Longest roof bar's thermal movement vs its side joint", gr["alpha"] * n * 25.4 * dT, R.gap * 25.4, "mm", f"{n} in bar, {dT} C range including sun heating")


def fire_checks(h, add):
    """What is left after a fire that burns everything and that nobody fights: concepts/fire/fire.py works out the depths, the numbers are read from its
    results.json. Not here because it cannot be shown to pass: the roof planks may crack through from the heat (README there)."""
    R = json.loads((Path(__file__).resolve().parents[2] / "concepts/fire/results.json").read_text()); assert R["stamp"] == json.loads(json.dumps(stone_stamp(h))), "concepts/fire/results.json is for another geometry: rerun concepts/fire/fire.py"
    g = h.p["fire"]["beam_gap_in"]; e, s = R["loss_mm"]["expected"], R["loss_mm"]["severe"]; lim = .2 * h.p["materials"]["sandstone"]["mor"]
    for nm, b in R["beams"].items():
        if "gain_600C_mm" in b: add("Fire", f"Hot floor beam, {nm}: growth before it sags (600 C), against its free end gaps", b["gain_600C_mm"], 2 * (4.8 if "bridge" in nm else g) * 25.4, "mm", f"{b['length_m']} m of bare steel; at 600 C it keeps 47% of its strength and is failing under the floor. Past the gaps it would push the wall")
    for nm in ("wing", "hall"):
        add("Fire", f"{nm.capitalize()} rib burnt {e} mm deep on its soffit: geometric safety factor, friction 0.6", R["ribs"]["expected"][f"{nm} 0.6"][1], 1.5, "-", "Snow on one side; stone that passed 573 C is taken as gone", kind="min")
        add("Fire", f"{nm.capitalize()} rib burnt {s} mm deep: stands at friction 0.4", R["ribs"]["severe"][f"{nm} 0.4"][1], 1.0, "-", "Severe case: stone that passed 460 C gone, no fall of conductivity with heat; snow on one side", kind="min")
    for nm in ("wings", "hall"): add("Fire", f"Roof plank burnt {e} mm deep, {nm}, if it has not cracked: bending", R["planks"]["expected"][f"{nm} snow"], lim, "MPa", "Dead load and snow on the thinner plank; 20% of MOR")
    add("Fire", f"9 ft lintel burnt {s} mm deep below and inside: bending", R["sections"]["severe"]["lintel_MPa"], lim, "MPa", "The wall above arches; 20% of MOR")
    w = R["gable"]; add("Fire", f"Gable burnt {e} mm deep, floors gone, in 1/50 wind", w["wind_kNm_m"], w["resist"]["expected"], "kNm/m", f"Overturning factor 1.5. After the severe loss it resists {w['resist']['severe']:.0f}: shore the gables before the next winter")
    add("Fire", "Falling floors pulling a gable in by its straps, three floors at once", w["strap_pull_kNm_m"], w["resist"]["expected"], "kNm/m", f"Straps with a weak link at {h.p['fire']['strap_kn']:g} kN cold, 40% of it at about 700 C (ASSUMED), {w['strap_ft']:g} ft apart")
    add("Fire", "Cross wall burnt on both faces, no floors: load against buckling over its full height", w["wall_load_kN_m"], w["wall_buckling_kN_m"]["severe"] / 2, "kN/m", "Pinned at rock and roof, wall stiffness 5 GPa (ASSUMED), severe loss on each face, factor 2")


def plank_spans(h):
    """Largest plank span, centre to centre of its bearings (ft), in the wings and in the hall. A plank ends on a frame line
    and bears on the rib leaf beside it; at a cross wall it bears on half the wall; in the end bay on the gable's sandstone."""
    rb = h.p["rib"]; e = (rb["slot_in"] + rb["leaf_in"]) / 24; cw = h.p["plan"]["cross_wall"] / 4; x0, x1 = h.cross_lines
    S = [(0.0, -h.ts / 2)] + sorted([(g, e) for g in h.frames] + [(g, cw) for g in h.cross_lines]) + [(h.L, -h.ts / 2)]
    sp = [(b - eb - a - ea, x0 <= a and b <= x1) for (a, ea), (b, eb) in zip(S, S[1:])]
    return max(v for v, hall in sp if not hall), max(v for v, hall in sp if hall)


def flat_arches(h):
    """The flat arch over every outer opening: one course deep, through the wall, carrying itself and the 60 degree triangle
    of wall over it. Lever arm 0.8 of the course. Its thrust leaves through the skewback in the granite zone into the pier.
    Returns the arches (dicts, kN and m) and, for the south and north walls, the worst pier (ratio, where) in sliding on the
    bed under the heads and in overturning along the wall. Equal arches either side of a pier balance; the last pier of a
    row and a pier between unequal arches take the difference. Between two rows of windows the wall is solid from pier to
    pier, so a pier can only turn over the height of the openings beside it. An inset window's arch springs from the pier faces, over its stubs."""
    m = h.p["materials"]; gs, gg = m["sandstone"]["gamma"], m["granite"]["gamma"]; W = h.p["stone_unit"]["wall"]; gw = granite_weights(h); mu = h.p["friction"]["stone_stone"]
    c = h.course * FT; face = h.ts * FT * gs + W["t"] * IN * gw["wall_factor"] * gg; t60 = math.tan(math.radians(60)); al = math.atan(SKEW / W["course"]); A = []
    for o in h.openings:
        if o.wall not in "SNWE": continue
        L = (o.w + 2 * o.inset) * FT; top = (18.5 * h.course if o.wall in "SN" else h.z_plank(min(o.c, h.D - o.c)) - h.course / 2) * FT; hf = L / 2 * t60; ht = max(min(hf, top - o.z1 * FT - c), 0.0)
        Wf = L * hf / 2 * face; cut = hf - ht; W2 = cut * cut / t60 * face; b2 = 2 * cut / t60; Wh = L * c * h.tw * FT * gg
        M0 = Wf * L / 6 - W2 * (L / 4 - b2 / 12) + Wh * L / 8; H = M0 / (.8 * c); V = (Wf - W2 + Wh) / 2; N = H * math.cos(al) + V * math.sin(al); S = abs(V * math.cos(al) - H * math.sin(al))
        nose = h.tg * FT * (W["course"] - W["lap"] - W["gap"]) * IN / math.cos(al)                    # skewback: the granite zone, above the upstand of the course below
        A.append(dict(o=o, H=H, V=V, k=round(o.z1 / h.course), n=round(o.h / h.course), stress=N / nose / 1000, slide=S / N))
    slide = over = (0.0, "")
    j0, j1 = (lambda o: o.c - o.w / 2 - o.inset), (lambda o: o.c + o.w / 2 + o.inset)                 # the arch's springings: the pier faces (an inset window's stubs stand under it)
    for wall in "SN":
        for g, _, x0, x1, yi, yo in sorted(q for q in h.piers if q[1] == wall):
            ev = [(a["k"], -a["H"] if abs(j0(a["o"]) - x1) < .01 else a["H"], a["V"], a["n"]) for a in A if a["o"].wall == wall and (abs(j0(a["o"]) - x1) < .01 or abs(j1(a["o"]) - x0) < .01)]
            nose = -(h.tw + abs(yo - yi)) * 12; wt = lambda k: sum((x1 - x0) * (-h.ts * 12 - pier_edge(nose, q)) / 12 * h.course for q in range(k, 18)) * FT ** 3 * gg
            for k in sorted({e[0] for e in ev}, reverse=True):                  # heads within one course of each other act together
                grp = [e for e in ev if abs(e[0] - k) <= 1]; up = [e for e in ev if e[0] >= k - 1]; kb = k - max(e[3] for e in grp); nm = f"{'south' if wall == 'S' else 'north'} pier at {g:g} ft, heads at course {k}"
                slide = max(slide, (abs(sum(e[1] for e in grp)) / (mu * (wt(k - 1) + sum(e[2] for e in up)) / 1.5), nm))
                Mo = abs(sum(e[1] * ((e[0] - kb) * c + .1 * c) for e in grp)); over = max(over, (Mo / ((wt(kb) + sum(e[2] for e in up)) * (x1 - x0) * FT / 2 / 1.5), nm))
    return A, slide, over


# seat angles on stone (window landings, tip trimmers): two M16 duplex undercut anchors each. ASSUMED factored resistances in the sandstone, to be
# confirmed by pull-out and shear tests on the quarry's stone (the anchors are replaceable from inside; the stone never relies on them)
ANCHOR = dict(n=2, V=18.0, T=12.0, src="two M16 duplex undercut anchors, ASSUMED factored resistance 18 kN shear and 12 kN tension each in the sandstone, to confirm by tests")


def cbeam(L, sup, P=(), U=(), EI=1.0, n=240):
    """A straight beam 0..L (m) on pinned supports at the positions sup, under point loads P [(x, kN)] and uniform loads U [(x0, x1, kN/m)], downward
    positive: Hermite cubic elements. Returns the support reactions (upward, kN, in the order of sup), a moment function M(x) (kNm, sagging positive)
    and the deflections v at the mesh points x (m, downward), all from the one stiffness solve."""
    import numpy as np
    xs = sorted(set([round(v, 9) for v in np.linspace(0, L, n)] + [round(v, 9) for v in sup] + [round(x, 9) for x, _ in P] + [round(v, 9) for a, b, _ in U for v in (a, b)]))
    xs = np.array([x for x in xs if 0 <= x <= L]); N = len(xs); K = np.zeros((2 * N, 2 * N)); f = np.zeros(2 * N)
    for e in range(N - 1):
        l = xs[e + 1] - xs[e]; k = EI / l ** 3 * np.array([[12, 6 * l, -12, 6 * l], [6 * l, 4 * l * l, -6 * l, 2 * l * l], [-12, -6 * l, 12, -6 * l], [6 * l, 2 * l * l, -6 * l, 4 * l * l]])
        ix = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]; K[np.ix_(ix, ix)] += k; xm = (xs[e] + xs[e + 1]) / 2
        w = sum(q for a, b, q in U if a <= xm <= b); f[ix] += w * np.array([l / 2, l * l / 12, l / 2, -l * l / 12])
    for x, q in P: f[2 * int(np.argmin(abs(xs - x)))] += q
    fix = [2 * int(np.argmin(abs(xs - x))) for x in sup]; free = [i for i in range(2 * N) if i not in fix]; u = np.zeros(2 * N)
    u[free] = np.linalg.solve(K[np.ix_(free, free)], f[free]); R = [-(K[i] @ u - f[i]) for i in fix]
    def M(x):
        return (sum(r * (x - xs[i // 2]) for r, i in zip(R, fix) if xs[i // 2] < x) - sum(q * (x - p) for p, q in P if p < x)
                - sum(q * (min(x, b) - a) * (x - (a + min(x, b)) / 2) for a, b, q in U if a < x))
    return dict(R=R, M=M, x=xs, v=u[0::2])


def stair_landing(h, p=1.0, g=0.0, sw=0.0, EI=1.0, seat=0.0):
    """A stair landing (model.stair_landings, the west one; the east is its mirror), under a floor load p (kPa), a glass guard g (kN/m) along its open
    edges and the beams' self-weight sw (kN/m). Two landing beams, each seated on the cross wall, over the gallery girder (the north one at the girder's
    end) and cantilevered to the edge member under the rib-plane edge. The deck from y0 to the midline between the beams goes to the south beam, the rest
    (round the well to the leg's tip, and on to the rib edge) to the north one; deck past the edge member reaches the beams' tips by it. Lengths in m.
    Returns per beam: back span, cantilever, the cbeam result (seat, girder) and the tributary area (ft2)."""
    import shapely.geometry as sg, shapely.ops as so
    l = h.stair_landings[0]; gx = h.hall_x[0] + h.fin + 6; w0, m_ = l["wall"], l["member"]; (cx, cy), wr = l["c"], l["well"]
    deck = so.unary_union([sg.box(w0, l["y0"], l["leg"], l["tip"]), sg.box(l["leg"], l["y0"], l["edge"], cy)]).difference(sg.Point(cx, cy).buffer(wr, 128))
    ym = sum(l["beams"]) / 2; bands = (sg.box(0, l["y0"], 1e3, ym), sg.box(0, ym, 1e3, 1e3)); dx = .25; out = []
    G = [sg.LineString(q) for q in h.floor_guards["second"] if len(q) >= 2]
    for i, (y, band) in enumerate(zip(l["beams"], bands)):
        T = deck.intersection(band); U = []; P = []
        for k in range(int(math.ceil((m_ - w0) / dx))):
            a = w0 + k * dx; b = min(a + dx, m_); A = T.intersection(sg.box(a, 0, b, 1e3)).area
            if A > 0: U.append(((a - w0) * FT, (b - w0) * FT, p * A * FT ** 2 / ((b - a) * FT)))
        past = T.intersection(sg.box(m_, 0, 1e3, 1e3)).area; P.append(((m_ - w0) * FT, p * past * FT ** 2))
        for q in G:                                                                                 # glass guards on the landing's edges (the rim's included)
            seg = q.intersection(band).intersection(sg.box(w0 - .1, l["y0"] - .05, l["edge"] + .1, cy))
            for s_ in getattr(seg, "geoms", [seg]):
                if s_.length > 0: P.append(((min(max(s_.centroid.x, w0), m_) - w0) * FT, g * s_.length * FT))
        U.append((0, (m_ - w0) * FT, sw))
        if i == 1 and seat: P += [((min(max(x, w0), m_) - w0) * FT, seat / 2) for x in (cx, cx + 2.2)]      # kN: the spiral's approach and floor fins stand on brackets of the north beam (calcs.stairs)
        r = cbeam((m_ - w0) * FT, [0, (gx - w0) * FT], P, U, EI)
        out.append(dict(y=y, L1=(gx - w0) * FT, L2=(m_ - gx) * FT, area=T.area, r=r))
    return out


def gallery_girder(h, p=1.0, g=0.0, sw=0.0, RB=None, EI=1.0, seat=0.0):
    """The west gallery girder (pieces.Shell.steel (1, 91)): continuous from the window landing's header over the two bridge girders and cantilevered
    to the stair landing's north beam. Loads: the leg's deck (3.5 ft of it), the window landing beam's reaction RB (ft2 of deck at p) and the two stair
    landing beams' girder reactions, the leg's inner-edge guard (g) and its self-weight (sw). Supports: header, bridge girder south, bridge girder north."""
    l = h.window_landings[0]; y0 = l["header"]; by = (h.D / 2 - 2.75, h.D / 2 + 2.75); ye = h.gallery_girder_end; z = lambda y: (y - y0) * FT
    RB = window_landing(h)["RB"] if RB is None else RB; SL = stair_landing(h, p, g, sw, EI, seat)
    P = [(z(l["beam"]), p * RB * FT ** 2)] + [(z(s_["y"]), s_["r"]["R"][1]) for s_ in SL]
    U = [(0, z(ye), p * 3.5 * FT + sw), (z(h.D / 2 + 3), z(h.stair_landings[0]["y0"]), g)]
    r = cbeam(z(ye), [0, z(by[0]), z(by[1])], P, U, EI); r.update(L=z(ye), ov=(ye - by[1]) * FT, SL=SL); return r


def window_landing(h):
    """Statics of a window landing (model.window_landings, the west one; the east is its mirror), in tributary floor area (ft2) and lever arms (ft):
    the landing beam (seat on the cross wall A, over the gallery girder B, cantilevered to the edge member), the edge member (header to the
    cantilever's tip), the gallery girder (header to the bridge girder, past it to the spiral well) and the header (jamb to jamb across the reveal).
    Multiply an area by a floor load (kPa) and FT**2 for kN."""
    l = h.window_landings[0]; gx = h.hall_x[0] + h.fin + 6; jb = 16 / 12                     # gallery girder line (pieces.Shell.steel), joist spacing
    jl = l["beam"] - l["header"]; L1, L2 = gx - l["wall"], l["edge"] - gx                     # landing joists (north-south, header to beam); back span, cantilever
    te = h.EDGE_IN + jb / 2; Ae = te * jl / 2                                                  # edge member: the deck past it and half a joist bay; each end
    tc = jl / 2 + (l["depth"] - l["beam"]); Ac = tc * L2; Ab = jb / 2 * L1                     # cantilever: the joists' north halves and the deck past the beam; back span: one joist strip
    RA = (Ab * L1 / 2 - Ac * L2 / 2 - Ae * L2) / L1; RB = Ab + Ac + Ae - RA                   # seat on the cross wall (negative: uplift), the gallery girder
    Mc = Ac * L2 / 2 + Ae * L2                                                                 # cantilever moment at B (ft2 x ft)
    by = h.D / 2 - 2.75; gl = by - l["header"]; ov = h.gallery_girder_end - by; a_b = l["beam"] - l["header"]
    Rg = gallery_girder(h, p=1.0, RB=RB)["R"][0] / FT ** 2                                       # gallery girder's reaction on the header (ft2, continuous girder)
    Lh = l["bay"][1] - l["bay"][0]; th = -l["reveal"][1] + jl / 2 * L2 / Lh                    # header: the reveal strip, and the landing joists' south halves spread over the bay
    xg, xe = gx - l["bay"][0], l["edge"] - l["bay"][0]
    Rw = th * Lh / 2 + Rg * (Lh - xg) / Lh + Ae * (Lh - xe) / Lh; Re = th * Lh + Rg + Ae - Rw  # header seats: west jamb, east jamb (the rib pier)
    M = max(Rw * x - th * x * x / 2 - (Rg * (x - xg) if x > xg else 0) - (Ae * (x - xe) if x > xe else 0) for x in [i * Lh / 200 for i in range(201)])
    return dict(L1=L1, L2=L2, jl=jl, Lh=Lh, gl=gl, a_b=a_b, Ac=Ac, Ae=Ae, Ab=Ab, tc=tc, te=te, th=th, RA=RA, RB=RB, Mc=Mc, Rg=Rg, Rw=Rw, Re=Re, Mh=M, xg=xg, xe=xe, ov=ov)


def run(h=None):
    h = h or House(); p = h.p; C = []
    add = lambda *a, **k: C.append(Check(*a, **k))
    L = loads(h); st = p["steel_sections"]; mt = p["materials"]["steel"]; Fy, E = mt["Fy"] * 1e3, mt["E"] * 1e3; phi = 0.9   # kPa
    cb = "CSA S16 / AISC 370 form, 2205, phi 0.9, laterally restrained"
    wb, hb = h.bays; wd = nd = p["pier"]["depth"]                              # no steel in the roof or the walls (owner, 2026-12-22): the floors' steel only
    Fyf = p["materials"]["steel_floor"]["Fy"] * 1e3; cbf = cb.replace("2205", "350W galvanized")      # the floors are ordinary galvanized steel (owner, 2026-12-22)
    c = section(st["C1"]); lam = 14 * FT / c["ry"] * math.sqrt(Fyf / (math.pi ** 2 * E)); q_ = p["dead"], p["live"]
    Pp = ((1.25 * (q_[0]["floor"] + q_[0]["partitions"]) + 1.5 * q_[1]["bedroom"]) + (1.25 * (q_[0]["floor"] + q_[0]["partitions"]) + 1.5 * q_[1]["floor"]) + (1.25 * q_[0]["main_floor"] + 1.5 * q_[1]["floor"])) * wb * FT * (h.D + 1) / 2 * FT * 1.25
    add("Steel", "Wing mid-depth post C1, basement", Pp, phi * c["A"] * Fyf * (1 + lam ** (2 * 1.34)) ** (-1 / 1.34), "kN", "Second, attic and main floors on half the depth, x 1.25 for the two-span beam's middle reaction; KL = one storey; " + cbf)
    # ---- floor beams. Wing floors and the main floor have a line of posts at mid-depth (inside the partition between
    # the north and south suites, and in the basement); the attic floor spans the full depth over the great hall.
    span = (h.D + 1) * FT; half = (h.D / 2 + .5) * FT
    def beam(nm, sec, trib, dead, live, sp=span, n=1):
        s = section(st[sec]); w = (1.25 * dead + 1.5 * live) * trib + 1.25 * s["kg_m"] * 9.81 / 1000 * n; M = w * sp ** 2 / 8
        add("Steel", f"{nm} {sec}: bending", M, n * phi * s["Z"] * Fyf, "kNm", cbf)
        add("Steel", f"{nm} {sec}: live deflection", 5 * live * trib * sp ** 4 / (384 * E * n * s["I"]) * 1000, sp / 480 * 1000, "mm", "L/480")
        f = 18 / math.sqrt(5 * (dead + .2 * live) * trib * sp ** 4 / (384 * E * n * s["I"]) * 1000)
        add("Steel", f"{nm} {sec}: vibration", f, 4.0, "Hz", "First mode, 4 Hz minimum", kind="min")
    d, l = p["dead"], p["live"]
    beam("Second floor beam", "B1", wb * FT, d["floor"] + d["partitions"], l["bedroom"], sp=half)
    beam("Attic floor beam", "T1", hb * FT, d["floor"] + d["partitions"], l["floor"])
    # the hall T1 pass the spiral wells with one flange coped to the well: numerical deflection and bending at the cope
    sT = st["T1"]; b_, d_, tf_, tw_ = (sT[q] / 1000 for q in ("b", "d", "tf", "tw")); IT = section(sT)["I"]; wl = next(q for q in h.stairs if q.get("style") == "fins"); g_ = min(h.hall_lines, key=lambda g: abs(g - wl["c"][0])); off = abs(g_ - wl["c"][0]) * FT
    def I_at(y):
        e = y - (wl["c"][1] + .5) * FT; r = wl["well"] * FT; cut = min(max(b_ / 2 - (off - math.sqrt(r * r - e * e)), 0), b_ / 2 - tw_ / 2) if abs(e) < r else 0
        if min(y, span - y) < 7.0 * FT: cut = max(cut, b_ - 10 * .0254)                      # flanges cut to 10 in in the notches of the rib springers (pieces.HAUNCH)
        return (2 * (b_ - cut) * tf_ * ((d_ - tf_) / 2) ** 2 + tw_ * (d_ - 2 * tf_) ** 3 / 12) / (2 * b_ * tf_ * ((d_ - tf_) / 2) ** 2 + tw_ * (d_ - 2 * tf_) ** 3 / 12)
    Y = [(i_ + .5) * span / 2000 for i_ in range(2000)]; mm = lambda y: y * (span - y) / 2 * min(y, span - y); kd = sum(mm(y) / I_at(y) for y in Y) / sum(map(mm, Y)); dt = d["floor"] + d["partitions"]; tb = hb * FT
    add("Steel", "Attic floor beam T1, coped at the stair well: vibration", 18 / math.sqrt(5 * (dt + .2 * l["floor"]) * tb * span ** 4 / (384 * E * IT) * 1000 * kd), 4.0, "Hz", f"One flange coped to the well over about {2 * math.sqrt(max(wl['well'] ** 2 - (off / FT - b_ / 2 / FT) ** 2, 0)):.1f} ft; both cut to 10 in between the rib leaves; the web runs on; deflection x {kd:.3f}", kind="min")
    ws_ = (1.25 * dt + 1.5 * l["floor"]) * tb + 1.25 * section(sT)["kg_m"] * 9.81 / 1000
    add("Steel", "Attic floor beam T1, coped at the stair well: bending", max(ws_ * y * (span - y) / 2 / I_at(y) for y in Y), phi * section(sT)["Z"] * Fyf, "kNm", "Moment over the section left at each point, as an equivalent on the full section; " + cbf)
    # the curved curbs (pieces.ring_beam) round the stair wells: half a ring between two supports, built in by the
    # other half (end moment w a2 for a semicircle); its twist as sideways bending of the flanges, V-load method (AISI), unbraced over a quarter ring
    for nm, sec, a_, dd in (("Stair well curb, attic", "T1", wl["well"] + .3, d["floor"]), ("Stair well curb, main floor", "B2", wl["well"] + .3, d["main_floor"])):
        q_ = st[sec]; s_ = section(q_); r_ = a_ * FT; w_ = (1.25 * (dd + d["partitions"]) + 1.5 * l["floor"]) * 6 * FT + 1.25 * s_["kg_m"] * 9.81 / 1000; M_ = w_ * r_ * r_; hf = (q_["d"] - q_["tf"]) / 1000
        lat = M_ * (math.pi * r_ / 2) ** 2 / (12 * r_ * hf); add("Steel", f"{nm} {sec}: bending and twist", M_ / (phi * s_["Z"] * Fyf) + lat / (phi * q_["tf"] * q_["b"] ** 2 / 4e9 * Fyf), 1.0, "-", f"Radius {a_:.1f} ft, 6 ft of floor on it, {w_:.0f} kN/m: M {M_:.0f} kNm, {lat:.0f} kNm sideways in each flange; no help from the joists")
    pk = p["rib"]["pocket"]; dt_ = d["floor"] + d["partitions"]
    for nm_, sec_, q_, sp_, tr_ in (("attic floor over the hall (T1)", "T1", 1.25 * dt_ + 1.5 * l["floor"], span, hb), ("second floor, wings (B1)", "B1", 1.25 * dt_ + 1.5 * l["bedroom"], half, wb), ("attic floor, wings (B1)", "B1", 1.25 * dt_ + 1.5 * l["floor"], half, wb), ("main floor, hall (B2)", "B2", 1.25 * d["main_floor"] + 1.5 * l["floor"], half, hb)):
        s_ = st[sec_]; R_ = (q_ * tr_ * FT + 1.25 * section(s_)["kg_m"] * 9.81 / 1000) * sp_ / 2; bw_ = min(s_["b"] / 1000, (pk["w"] - 1) * IN); A_ = bw_ * (pk["d"] - pk["edge"] - p["fire"]["beam_gap_in"]) * IN
        add("Steel", f"Beam end in its pocket, {nm_}: bearing on the stone", R_ / A_ / 1000, 0.25 * p["materials"]["sandstone"]["fc"], "MPa", f"{R_:.0f} kN on {bw_ * 1000:.0f} x {A_ / bw_ * 1000:.0f} mm of the pocket's sill, set {pk['edge']:g} in back from the face; no wall columns (2026-12-22). 0.25 f'c")
    beam("Attic floor beam, wings", "B1", wb * FT, d["floor"] + d["partitions"], l["floor"], sp=half)
    beam("Main floor beam (hall)", "B2", hb * FT, d["main_floor"], l["floor"], sp=half)
    # H gallery: edge girders run from the south wall to the bridge and cantilever past it to the spiral wells; a trimmer from the cross wall to each
    # girder end carries the deck tip cut round the well (taken here as a point load of half the tip at the girder end, as extra cantilever length).
    # The two bridge girders span wall to wall across the hall and pick the gallery girders up 6.7 ft in from each cross wall.
    # H walkway (2026-12-20): the girder runs on past the bridge to the stair landing's north beam, 7.2 ft past the north bridge girder; two landing
    # beams per side carry the stair landing (seat on the cross wall, over the girder, cantilevered to the edge member). Continuous-beam analysis (cbeam).
    WLc = window_landing(h); sG = section(st["G1"]); EI = E * sG["I"]; wf = 1.25 * d["floor"] + 1.5 * l["floor"]; sw = 1.25 * sG["kg_m"] * 9.81 / 1000; gd = 1.25 * .4
    from .stairs import run as stair_run
    SQ = stair_run(h)["cap"]["second"]; sq_f = 1.25 * SQ[0] + 1.5 * SQ[1]                  # the spirals' seats at the second floor, kN dead and live
    GF = gallery_girder(h, wf, gd, sw, EI=EI, seat=sq_f); GL = gallery_girder(h, l["floor"], EI=EI, seat=SQ[1]); GV = gallery_girder(h, d["floor"] + .2 * l["floor"], .4, sG["kg_m"] * 9.81 / 1000, EI=EI, seat=SQ[0] + .2 * SQ[1])
    Mg = max(abs(GF["M"](x)) for x in GF["x"]); ovm = GF["ov"]; tipv = GL["v"][-1]
    add("Steel", "Gallery girder G1: bending (continuous, over the north bridge girder)", Mg, phi * sG["Z"] * Fyf, "kNm", f"Header to the stair landing's north beam, {GF['L'] / FT:.1f} ft over the two bridge girders, {ovm / FT:.1f} ft cantilever; " + cbf)
    add("Steel", "Gallery girder G1: live deflection at the cantilever's tip", tipv * 1000, 2 * ovm / 480 * 1000, "mm", "Cantilever with the rotation over the back span (continuous-beam solve); 2L/480")
    add("Steel", "Gallery girder G1: vibration of the cantilever", 18 / math.sqrt(max(GV["v"][-1] * 1000, 1e-6)), 4.0, "Hz", "First mode from the tip deflection under dead + 0.2 live, 4 Hz minimum", kind="min")
    SLF = GF["SL"]; SLL = GL["SL"]
    for i, (sf, sl_) in enumerate(zip(SLF, SLL)):
        nm = ("south", "north")[i]; r = sf["r"]; Ms = max(abs(r["M"](x)) for x in r["x"]); sl2 = sl_["r"]
        add("Steel", f"Stair landing beam G1 ({nm}): bending", Ms, phi * sG["Z"] * Fyf, "kNm", f"{sf['L1'] / FT:.1f} ft wall seat to the gallery girder, {sf['L2'] / FT:.1f} ft cantilever to the edge member; {sf['area']:.0f} ft2 of deck; " + cbf)
        add("Steel", f"Stair landing beam G1 ({nm}): live deflection at the tip", max(abs(v) for v in sl2["v"]) * 1000, 2 * sf["L2"] / 480 * 1000, "mm", "Cantilever plus the rotation over the back span; 2L/480")
        lo = stair_landing(h, wf, gd, sw, seat=sq_f)[i]["r"]; dl = stair_landing(h, .9 * d["floor"], .9 * .4, .9 * sG["kg_m"] * 9.81 / 1000)[i]["r"]
        up = max(-lo["R"][0], 0.0)
        add("Steel", f"Stair landing beam ({nm}): uplift at the cross-wall seat", up, ANCHOR["n"] * ANCHOR["T"], "kN", "Full factored load (the cantilever's deck carries most of it); seat angle held down by its anchors; " + ANCHOR["src"])
        add("Steel", f"Stair landing beam ({nm}): seat on the cross wall in shear", max(lo["R"][0], dl["R"][0], 0.0), ANCHOR["n"] * ANCHOR["V"], "kN", "Seat angle in shear on its anchors; " + ANCHOR["src"])
    Le = (h.stair_landings[0]["beams"][1] - h.stair_landings[0]["beams"][0]) * FT; we = wf * (h.stair_landings[0]["edge"] - h.stair_landings[0]["member"] + .67) * FT + gd + sw
    add("Steel", "Stair landing edge member G1: bending", we * Le ** 2 / 8, phi * sG["Z"] * Fyf, "kNm", f"{Le / FT:.1f} ft, beam tip to beam tip under the rib-plane edge; deck edge and glass guard; " + cbf)
    R = max(GF["R"][1], GF["R"][2]) / wf / FT ** 2; sp = h.hall_x[1] - h.hall_x[0] + 1; a = h.hall_x[0] + h.fin + 6 - h.hall_x[0] + .5     # the worse bridge girder: the north one (the cantilever's back span)
    eq = 3.0 + 8 * R * a / sp ** 2                                       # two symmetric point loads as the UDL with the same mid-span moment
    beam("Bridge girder, north", "G1", eq * FT, d["floor"], l["floor"], sp=sp * FT)
    # the south girder is cut at the chimney's oculus: its moment goes round the ring curb, and the landing hangs on it (until 2026-12-23 it was checked as straight)
    from .grillage import bridge
    from ..heater import CURB_BOX
    a_ = dict(ties=2, box_t=CURB_BOX); BF = bridge(h, wf, 1.25 * .5, tuple(GF["R"][1:3]), self_kN_m=sw, **a_); BL = bridge(h, l["floor"], 0, tuple(GL["R"][1:3]), **a_); BV = bridge(h, d["floor"] + .2 * l["floor"], .5, tuple(GV["R"][1:3]), self_kN_m=sG["kg_m"] * 9.81 / 1000, **a_); BM = BF["members"]
    add("Steel", "Bridge round the oculus: worst bending in a girder, tie or radial", max(BM[k][0] for k in ("north", "south", "tie", "radial")), phi * sG["Z"] * Fyf, "kNm", "Grillage of both girders, the ring, the landing's arc, three radials and four ties, " + f"{BF['total']:.0f} kN on it; " + cbf)
    for nm, k in (("Oculus ring curb", "ring"), ("Landing edge girder", "arc")):
        q_ = dict(st["G1"], b=.6 * 304.8); Mr = phi * section(q_)["Z"] * Fyf; Am = (q_["b"] - CURB_BOX) * (q_["d"] - q_["tf"]) / 1e6; tau = BM[k][1] / (2 * Am * CURB_BOX / 1000); lat = BM[k][0] * (math.pi / 8 * (3.05 if k == "ring" else 5.37) * FT) ** 2 / (12 * (3.05 if k == "ring" else 5.37) * FT * (q_["d"] - q_["tf"]) / 1000)
        add("Steel", f"{nm} G1, boxed: bending and twist", BM[k][0] / Mr + (tau / (.6 * phi * Fyf)) ** 2 + lat / (phi * q_["tf"] * q_["b"] ** 2 / 4e9 * Fyf), 1.0, "-", f"{BM[k][0]:.0f} kNm bending, {BM[k][1]:.0f} kNm twist on a closed box with {CURB_BOX:g} mm side plates ({tau / 1000:.0f} MPa shear)")
    add("Steel", "Bridge landing: live deflection at its tip", BL["sag"] * 1000, (sp / 480 + 2 * (h.D / 2 - 2.75 - 14.63) / 480) * FT * 1000, "mm", f"Girder L/480 with the landing's 2L/480; {BL['stub'] * 1000:.1f} mm of it is the girder's")
    add("Steel", "Bridge and landing: vibration", BV["hz"], 4.0, "Hz", "First mode of the grillage (Rayleigh) under dead + 0.2 live", kind="min")
    # attic floor round the flue: two trimmers and two headers
    from .. import heater as HTa
    q_ = 1.25 * dt_ + 1.5 * l["floor"]; Lh_ = 2 * HTa.ATTIC_HOLE + 1.1; Lt_ = (h.frames[4] - h.frames[3]) * FT; Ph_ = q_ * Lh_ * FT / 2 * (Lt_ / 2 - HTa.ATTIC_HOLE * FT) / 2
    add("Steel", "Attic floor trimmer T1 beside the flue: bending", q_ * 2.67 * FT * Lt_ ** 2 / 8 + Ph_ * Lt_ / 2, phi * section(st["T1"])["Z"] * Fyf, "kNm", "12 ft between hall beams; both headers' loads taken at mid-span; " + cbf)
    # window landings (owner, 2026-12-20; model.window_landings, S-103 note 2a): the landing beam cantilevers past the gallery girder to the edge member,
    # which spans from the header; the header spans the reveal jamb to jamb on anchored seat angles. The steel bears on the stone; no stone relies on it.
    W_ = WLc; sG = section(st["G1"]); EI = E * sG["I"]; wf = 1.25 * d["floor"] + 1.5 * l["floor"]; f2 = FT ** 2; sw = 1.25 * sG["kg_m"] * 9.81 / 1000
    Mc = wf * W_["Mc"] * f2 * FT + sw * (W_["L2"] * FT) ** 2 / 2 + 1.25 * .4 * W_["jl"] * FT / 2 * W_["L2"] * FT      # with the glass guard on the edge (0.4 kN/m, ASSUMED)
    add("Steel", "Window landing beam G1: cantilever bending", Mc, phi * sG["Z"] * Fyf, "kNm", f"{W_['L2']:.1f} ft past the gallery girder, {W_['Ac']:.0f} ft2 of deck and the edge member's end; " + cbf)
    a1, a2 = W_["L1"] * FT, W_["L2"] * FT; Ml = l["floor"] * W_["Mc"] * f2 * FT; wl = l["floor"] * W_["tc"] * FT; Pl = l["floor"] * W_["Ae"] * f2
    add("Steel", "Window landing beam G1: live deflection at the tip", ((wl * a2 ** 4 / 8 + Pl * a2 ** 3 / 3) + Ml * a1 * a2 / 3) / EI * 1000, 2 * a2 / 480 * 1000, "mm", "Cantilever plus the rotation over the back span; 2L/480")
    up = -(.9 * d["floor"] * W_["Ab"] * W_["L1"] / 2 - wf * W_["Mc"]) * f2 / W_["L1"]      # least dead load on the back span, full load on the cantilever
    add("Steel", "Window landing beam: uplift at the cross-wall seat", max(up, 0.0), ANCHOR["n"] * ANCHOR["T"], "kN", "Seat angle held down by its anchors; " + ANCHOR["src"])
    Le = W_["jl"] * FT; we = wf * W_["te"] * FT + 1.25 * .4 + sw
    add("Steel", "Window landing edge member G1: bending", we * Le ** 2 / 8, phi * sG["Z"] * Fyf, "kNm", f"{W_['jl']:.1f} ft, header to the landing beam's tip; deck edge and glass guard; " + cbf)
    add("Steel", "Window landing edge member G1: live deflection", 5 * l["floor"] * W_["te"] * FT * Le ** 4 / (384 * EI) * 1000, Le / 480 * 1000, "mm", "L/480")
    Lh = W_["Lh"] * FT; Mh = wf * W_["Mh"] * f2 * FT + sw * Lh ** 2 / 8
    add("Steel", "Window landing header G1: bending", Mh, phi * sG["Z"] * Fyf, "kNm", f"{W_['Lh']:g} ft jamb to jamb; the gallery girder ({W_['Rg']:.0f} ft2) and the edge member as point loads; " + cbf)
    ws = d["floor"] + .2 * l["floor"]; Dh = 5 * ws * W_["th"] * FT * Lh ** 4 / (384 * EI) + ws * W_["Rg"] * f2 * Lh ** 3 / (48 * EI)
    add("Steel", "Window landing header G1: vibration", 18 / math.sqrt(Dh * 1000), 4.0, "Hz", "First mode, 4 Hz minimum (girder reaction taken at mid-span)", kind="min")
    for nm, R in (("west jamb", W_["Rw"]), ("east jamb, the rib pier", W_["Re"])):
        add("Steel", f"Window landing header: seat on the {nm}", wf * R * f2 + sw * Lh / 2, ANCHOR["n"] * ANCHOR["V"], "kN", "Seat angle in shear on its anchors; the bearing stress on the stone is negligible; " + ANCHOR["src"])
    # kitchen arch lintel: 60 degree triangle of wall
    b = (next(o.w for o in h.openings if o.id == "A01") + 1) * FT; tri = 2 * FT * GS * (b / 2 * math.tan(math.radians(60))); s = section(st["L1"]); M = 1.25 * tri * b ** 2 / 12
    add("Steel", "Kitchen arch lintel L1 pair", M, 2 * phi * s["Z"] * Fy, "kNm", "Triangular load inside 60 deg relieving arch")
    s = section(st["M1"]); lm = 22.5 * FT; w = L["gust"] * 3.0 * FT
    add("Steel", "Window mullion M1: wind bending", w * lm ** 2 / 8, phi * s["Z"] * Fy, "kNm", "9 ft panel between piers, 3 lights")
    add("Steel", "Window mullion M1: wind deflection", 5 * (w / 1.4 * .75) * lm ** 4 / (384 * E * s["I"]) * 1000, lm / 175 * 1000, "mm", "L/175, service wind")
    # ---- stone
    lt = p["materials"]["long_term_stress_ratio"]; ss, gr = p["materials"]["sandstone"], p["materials"]["granite"]
    bay = roof_bars(h) == "bay"
    if bay:                                                      # bay-long bars: the skin comes down on the planks at the plates, near their ends (calcs.bayroof)
        from . import bayroof as BR
        PL = BR.one_heavy(BR.planks(h, L["snow"], 1.0), BR.PEAK); own = lambda P: props(P)[0] * IN ** 2 * ss["gamma"] + L["glass"] * 18 * IN      # a plank and its glass, kN/m
        worst = lambda f, hall, warm=None: max(f(q) for q in PL if q["hall"] == hall and (warm is None or q["warm"] == warm))
    # roof planks: real section with the rebate for the bar heels; the plank carries itself, one course of granite and its snow
    R = Joint(h, "roof"); gw = granite_weights(h); Kp = h.tan; strip = 18 * IN; lim = lt * ss["mor"]; cs_ = math.cos(h.pitch); spans = plank_spans(h); rb = p["rib"]
    def plank_w(t): P = plank_section(R, t); return P, props(P)[0] * IN ** 2 * ss["gamma"] + (L["granite"] + L["snow"]) * strip      # kN/m, service
    for nm, t, sp in (("wings", R.plank_t, spans[0]), ("hall", R.plank_hall, spans[1])):
        P, w = plank_w(t); M_ = w * (sp * FT) ** 2 / 8; said = f"{w:.1f} kN/m"
        if bay: M_ = worst(lambda q: max(BR.moment(q, own(P), x) for x in np.linspace(0, q["span"], 121)), nm == "hall"); said = f"own weight and glass {own(P):.1f} kN/m, the bars' weight and snow at their plates, the most loaded plank; {w * (sp * FT) ** 2 / 8:.1f} kNm if spread, {M_:.1f} here"
        add("Stone", f"Roof plank at its rebate, {nm}: bending over {sp:g} ft", bend(P, M_), lim, "MPa",
            f"{t:g} in bar less the rebate for the bar heels, {said}, simple span between bearing centres; tension limited to 20% of MOR for long-term crack growth")
    bk = p["roof"].get("eave_break_hall_in", p["roof"].get("eave_break_in", 0))
    if bk:                                                                       # the warm row over a long wall, its lower bed cut back for the eave break: the hall's span is the longest
        import shapely.geometry as sg_
        Pc = [tuple(q) for q in sg_.Polygon(plank_section(R, R.plank_hall)).intersection(sg_.box(bk, -100, 100, 100)).exterior.coords[:-1]]; wc = props(Pc)[0] * IN ** 2 * ss["gamma"] + (L["granite"] + L["snow"]) * strip
        Mc = worst(lambda q: max(BR.moment(q, own(Pc), x) for x in np.linspace(0, q["span"], 121)), True, True) if bay else wc * (spans[1] * FT) ** 2 / 8
        add("Stone", f"Roof plank cut back {bk:g} in for the eave break, hall: bending over {spans[1]:g} ft", bend(Pc, Mc), lim, "MPa", f"{R.plank_hall:g} in plank less the rebate and the {bk:g} in cut at its lower bed, carrying a full course of granite and snow, {wc:.1f} kN/m")
    D_ = p["deck"]["key"]
    for nm, t, sp in (("wings", R.plank_t, spans[0]), ("hall", R.plank_hall, spans[1])):      # at the grooves of the deck keys, both beds cut
        P, w = plank_w(t); Pk = grooved(P, D_["d"]); x_ = groove_at(p)      # 27 in from the bearing's centre
        Mk = worst(lambda q: max(BR.moment(q, own(P), x) for x in (x_, q["span"] - x_)), nm == "hall") if bay else w * x_ * (sp * FT - x_) / 2
        add("Stone", f"Roof plank at the grooves of the deck keys, {nm}", bend(Pk, Mk), lim, "MPa", f"Both beds grooved {D_['d']:g} in deep, {x_ / IN:.0f} in from the bearing's centre, where the plank bends least; 20% of MOR")
    P, w = plank_w(R.plank_hall); Lp = (h.bay("hall") * 12 - R.gap) * IN; Rr = w * Lp / 2; Rr = worst(lambda q: max(BR.reaction(q, own(P), e_) for e_ in (0, 1)), True) if bay else Rr; sw = (R.seat[1] + R.drop) / Kp - R.seat[0]; A_, cy = props(P)[:2]
    add("Stone", "Plank seat on a rib, hall: bearing", Rr / (rb["leaf_in"] * IN * sw * IN) / 1000, 0.25 * ss["fc"], "MPa", f"Half a {h.bay('hall'):g} ft plank with granite and snow, {Rr:.0f} kN, on a level sawn seat {sw:.1f} x {rb['leaf_in']:g} in; 0.25 f'c")
    yr = (A_ * IN ** 2 * ss["gamma"] * cy + (L["granite"] + L["snow"]) * strip * (R.seat[0] + R.heel / 2)) / w                                      # line of the load: own weight at the centroid, the granite on the heel
    add("Stone", "Plank seat, hall: line of load from the middle of the seat", abs(yr - R.seat[0] - sw / 2), sw / 2, "in", "Level seat with a plumb stop: the plank neither slides nor tips; no load on its neighbours")
    # end-bay plank: runs over the gable to the verge in one piece. Hogging over the gable puts the rebate in tension
    Z = h.roof_zones; a1 = -h.ts - (Z[0][0] + .5); a2 = -h.ts - Z[0][0]; P, w = plank_w(R.plank_t); wp = props(P)[0] * IN ** 2 * ss["gamma"]; leg = gw["verge"] * R.course / 12 * FT ** 3 * gr["gamma"]
    Mh = wp * (a1 * FT) ** 2 / 2 + (w - wp) * (a2 * FT) ** 2 / 2 + leg * a2 * FT
    if bay: Mh = own(P) * (a1 * FT) ** 2 / 2 + max(sum(N * max(o - (q["s0"] * IN + a), q["s0"] * IN + a - (h.L * 12 * IN - o), 0) for a, N in q["at"]) for q in PL for o in [-h.ts * 12 * IN])      # the plates that stand outboard of the sandstone
    add("Stone", "End-bay plank: bending over the gable, verge side", bend(P, -Mh), lim, "MPa", f"Cantilever {a1 * 12:.0f} in past the sandstone with the verge bar and its leg; rebate on the tension side")
    # flat arches over the outer openings
    FA, sl, ov = flat_arches(h); mu = p["friction"]["stone_stone"]; big = max(FA, key=lambda q: q["H"]); steep = max(FA, key=lambda q: q["slide"])
    add("Stone", f"Flat arch over a {big['o'].w:g} ft opening: compression on the skewback", big["stress"], 0.1 * gr["fc"], "MPa", f"Thrust {big['H']:.0f} kN from the head and the 60 degree triangle of wall, lever 0.8 of the course; nose in the granite zone; limit 10% of f'c")
    add("Stone", f"Flat arch over a {steep['o'].w:g} ft opening: sliding on the skewback", steep["slide"], mu / 1.5, "-", f"Shear over normal force on a joint leaning {SKEW:g} in in one course; friction {mu}, factor 1.5")
    add("Stone", "Flat-arch thrust on a pier: sliding on the bed under the heads", sl[0], 1.0, "-", f"Worst: {sl[1]}. Unequal arches either side, or the last bay of a row; weight of the pier above and of the arches; friction {mu}, factor 1.5")
    add("Stone", "Flat-arch thrust on a pier: overturning along the wall", ov[0], 1.0, "-", f"Worst: {ov[1]}. Pier free over the height of the openings beside it, solid wall above and below; factor 1.5")
    og = max((q for q in FA if q["o"].wall in "WE"), key=lambda q: q["o"].z1); o = og["o"]; u0 = min(o.c, h.D - o.c) - o.w / 2; ua = (o.z1 - p["roof"]["plank_z0"]) / h.tan       # last bay of a gable: the wall between the window and the roof
    Wg = (h.tan * (u0 * u0 - ua * ua) / 2 - (o.z1 - p["roof"]["plank_z0"]) * (u0 - ua)) * FT ** 2 * (h.ts * FT * ss["gamma"] + p["stone_unit"]["wall"]["t"] * IN * gw["wall_factor"] * gr["gamma"])
    add("Stone", "Flat arch at the outer attic window of a gable: sliding of the wall beside it", og["H"], mu * (Wg + og["V"]) / 1.5, "kN", f"Wall between the jamb and the roof steps above the bed of the head, {Wg:.0f} kN; the planks bearing on it are ignored; friction {mu}, factor 1.5")
    # granite skin: every bar stands on the land of the bar below; its hooked tail only keeps it upright
    Wj = Joint(h, "wall"); Ab, yb = props(wall_section(Wj))[:2]; nb = 18; strip_w = Wj.lip - Wj.land
    add("Stone", f"Wall skin: bearing on the land under {nb} courses", nb * Ab * IN ** 2 * gr["gamma"] / (strip_w * IN) / 1000, 0.1 * gr["fc"], "MPa", f"Bars stacked from the plinth to the eave on a level strip {strip_w:g} in wide; limit 10% of f'c")
    add("Stone", "Wall skin: weight of a bar from the middle of the land", abs(yb - (Wj.land + Wj.lip) / 2), strip_w / 2, "in", "Centre of the bar section over the bearing strip: the stack stands without pulling on the tails")
    # cross-wall lintel under a bridge-girder pocket: the girder bears on the course over the door head
    by_ = h.D / 2 - 2.75; GA = gallery_girder(h); Rg = max(GA["R"][1], GA["R"][2]) / FT ** 2; spb = h.hall_x[1] - h.hall_x[0] + 1     # the larger bridge-girder reaction (ft2)
    Pg = (p["dead"]["floor"] + p["live"]["floor"]) * ((3.0 * spb / 2 + Rg) * FT ** 2); cw_ = p["plan"]["cross_wall"]; worst = None
    for o in h.openings:
        if o.kind != "xdoor": continue
        for yg in (by_, h.D - by_):
            if o.level == "main" and o.c - o.w / 2 < yg < o.c + o.w / 2: worst = max(worst or (0, o), (min(yg - o.c + o.w / 2, o.c + o.w / 2 - yg), o), key=lambda q: q[0])
    if worst:
        a_, o = worst; Ll = o.w * FT; tri = Ll * (Ll / 2 * math.tan(math.radians(60))) / 2 * cw_ * FT * ss["gamma"]; Wl = Ll * h.course * FT * cw_ * FT * ss["gamma"]
        Ml = Pg * a_ * (o.w - a_) / o.w * FT + tri * Ll / 6 + Wl * Ll / 8; Sl = cw_ * FT * (h.course * FT) ** 2 / 6
        add("Stone", f"Cross-wall lintel under a bridge girder ({o.id})", Ml / Sl / 1000, lim, "MPa", f"One-piece sandstone lintel, one course deep, {o.w:g} ft door; girder reaction {Pg:.0f} kN (service) {a_ * 12:.0f} in from a jamb plus the 60 degree triangle of wall; 20% of MOR")
    # sandstone lintels over the outer openings and the cross-wall doors: 60 degree triangle of wall with its own weight (2026-12-23: they had no check before)
    from ..stone import fixes
    nc = 2 if "lintel" in fixes(h) else 1; dl = nc * h.course * FT
    for nm, ws, tk in (("outer opening", "SNEW", h.ts), ("cross-wall door", ("CE", "CW"), cw_)):
        o = max((q for q in h.openings if q.wall in ws and q.kind != "arch"), key=lambda q: q.w); Ll = (o.w + 1) * FT; b_ = tk * FT; tri = Ll * (Ll / 2 * math.tan(math.radians(60))) / 2 * b_ * ss["gamma"]; Wl = Ll * dl * b_ * ss["gamma"]
        add("Stone", f"Sandstone lintel, widest {nm} ({o.w:g} ft)", (tri * Ll / 6 + Wl * Ll / 8) / (b_ * dl ** 2 / 6) / 1000, lim, "MPa", f"{nc} course{'s' * (nc > 1)} deep; the wall above arches, only a 60 degree triangle and the lintel's own weight bend it; 20% of MOR. With no arching at all: concepts/whole_house")
    # kitchen relieving arch
    ar = next(o for o in h.openings if o.kind == "arch"); a2 = ar.w * FT
    wq = 2 * FT * GS * 26 * FT + L["roof_dead"] * 10.5 * FT + L["snow"] * 10.5 * FT; H = wq * a2 ** 2 / (8 * 10 * FT)
    Wab = 2 * FT * GS * (3 * FT) * 44 * FT + 5 * FT * 26.5 * ((h.tw + p["pier"]["hall_depth"]) * FT) * 26 * FT + wq * a2 / 2
    add("Stone", "Kitchen relieving arch: sliding of south abutment", H, 0.6 * Wab / 1.5, "kN", "10 ft rise; friction 0.6, factor 1.5, no steel")
    # gable wall free-standing in wind, no floors, no steel
    hg = (h.z_plank(0) + (h.z_plank(18) - h.z_plank(0)) / 2) * FT + 3.5 * FT; q = L["gust"] / 1.4; Wg = (h.ts * GS + h.tg * 26.5) * FT * hg
    ew = h.p["pier"]["end_width"]
    cant = (q * hg ** 2 / 2, Wg * h.tw * FT / 2 / 1.5)
    # the same wall spanning sideways between its corner returns as a flat arch with no tension (Heyman): lever arm 0.8 t
    sp = (h.D + 2 * h.ts) * FT; Hh = q * sp ** 2 / 8 / (0.8 * h.tw * FT); flat = (Hh / (0.2 * h.tw * FT) / 1000, 0.1 * p["materials"]["sandstone"]["fc"])
    if cant[0] <= cant[1]: add("Stone", "Gable wall alone in 1/50 wind, steel and floors gone", *cant, "kNm/m", "Strip, overturning factor 1.5; side returns and roof ignored")
    else: add("Stone", "Gable wall alone in 1/50 wind, spanning between corner returns", *flat, "MPa", "Flat no-tension arch, lever 0.8 t, thrust on 0.2 t; limit 10% of f'c; returns resist the thrust")
    # compression
    from .thrust import Arch
    a_ = Arch(h, 12, p["pier"]["hall_depth"], nd, win=.6, snow=(L["snow"], L["snow"])); g, sol = a_.gsf(); ln = a_.line(sol.x)["S"]
    worst = 0
    for cut, q_ in zip(a_.cuts["S"], ln):
        Ls = math.dist(cut[2], cut[3]) * FT; e = min(q_[4], 1 - q_[4]); F = math.hypot(q_[2], q_[3]); worst = max(worst, F / (2 * e * Ls * a_.width(cut)) / 1000)
    add("Stone", "Peak compression in rib and pier, no steel", worst, 0.1 * ss["fc"], "MPa", "Uniform block about thrust line; limit 10% of f'c")
    # friction: is there a safe line of force at all beds at once with the friction divided by 1.5? (until 2026-12-22 this looked at one line only, the one of least thrust)
    AS = allstone(h); mu5 = "0.5"
    for nm in ("wing", "hall"):
        g_ = AS["gravity"][nm]; wc = max(g_, key=lambda k: g_[k]["friction"]); add("Stone", f"{nm.capitalize()} rib, wall and pier: least friction at which they stand, no steel", g_[wc]["friction"], mu / 1.5, "-", f"Every bed and ring joint at once, rigid blocks, worst case {wc}; friction {mu}, factor 1.5. Narrowing every joint instead, safety {min(v['safety_06'] for v in g_.values()):.2f}")
    # ---- foundation
    for nm, trib, sd, wn_, base in (("Wing pier", wb, wd, .35, h.tw + wd), ("Hall pier", hb, p["pier"]["hall_depth"], .6, h.tw + p["pier"]["hall_depth"])):
        a_ = Arch(h, trib, sd, nd, win=wn_, snow=(L["snow"], L["snow"])); g, sol = a_.gsf(); b_ = a_.line(sol.x)["S"][-1]
        edge = (base + b_[0]) * FT
        add("Foundation", f"{nm} bearing on rock, no steel", b_[3] / (2 * edge * p["footing"]["pier_width"] * FT), p["rock_bearing_kpa"], "kPa", "Effective-width method on the pier's own foot, one footing block across; presumptive rock value")
        add("Foundation", f"{nm} sliding", b_[2], p["friction"]["stone_rock"] * b_[3] / 1.5, "kN", "Friction 0.6, factor 1.5")
        ia = max(i for i, q in enumerate(a_.cuts["S"]) if q[0] == "h"); ba = a_.line(sol.x)["S"][ia]; gk = AS["rock"][f"{nm.split()[0].lower()} 0.6"]["gravity"]; wc = max(gk, key=gk.get)
        add("Foundation", f"{nm.split()[0]} rib: piers and wall legs together on the rock, no steel", gk[wc], p["rock_bearing_kpa"], "kPa", f"Least peak pressure at friction 0.4 (0.6 / 1.5), rigid blocks, each on its own bed (concepts/allstone/toe.py); worst case {wc}. Until 2026-12-22 the wall leg was read off one line of thrust and a spread through the footing that its two rows of blocks do not give")
        add("Foundation", f"{nm.split()[0]} wall leaf sliding on rock", abs(ba[2]), p["friction"]["stone_rock"] * ba[3] / 1.5, "kN", "Friction 0.6, factor 1.5")
    fb = lambda q_, w_, b_: q_ * ((w_ - b_) / 2 * FT) ** 2 / 2 / ((p["footing"]["thickness"] * FT) ** 2 / 6) / 1000; pw_, cw_ = p["footing"]["pier_width"], p["footing"]["cross_width"]; RK = AS["rock"]
    g_ = max(fb(max(v for k in RK for v in RK[k]["gravity"].values()), pw_, p["pier"]["width"]), *(fb(AS["wall"][w]["0.6"]["rock_kpa"]["at_rest"], cw_, h.ts) for w in ("CW", "CE")))
    add("Foundation", "Footing block bending across, no steel, at rest", g_, gr["mor"] * p["materials"]["long_term_stress_ratio"], "MPa", f"One granite block {pw_:g} ft long and {p['footing']['thickness']:g} ft thick across the pier or cross wall, rock pressing evenly on its overhang; long-term limit, a fifth of the MOR")
    g_ = max(*(fb(RK[k]["limit"], pw_, p["pier"]["width"]) for k in RK), *(fb(max(v["rock_kpa"][s] or 1e9 for s in ("south", "north")), cw_, h.ts) for w in ("CW", "CE") for v in AS["wall"][w].values()))
    add("Foundation", "Footing block bending across, in the earthquake", g_, gr["mor"] / 2, "MPa", f"The rock pressing at the full limit allowed in each case ({p['rock_bearing_kpa']} kPa, {p['rock_quake_poor_kpa']} with poor friction); half the MOR for a short load")
    lw = (h.ts * GS * (h.z_plank(0) + 16) + h.tg * 26.5 * (h.z_plank(0) + 16)) * FT ** 2 + L["roof_dead"] * 4 * FT
    if "pad" in fixes(h):
        q_ = p["bedding"]["pad_mpa"] * 1000; sr = "Hot-mixed quicklime, metakaolin and crushed granite, "
        add("Foundation", "Levelling layer under the footings: squeezing, for good", p["rock_bearing_kpa"], .2 * q_, "kPa", sr + f"{p['bedding']['pad_mm']} mm between stone and rock; the most the rock may carry, against 20% of its ASSUMED {p['bedding']['pad_mpa']} MPa")
        add("Foundation", "Levelling layer under the footings: squeezing, earthquake", p["rock_quake_poor_kpa"], .6 * q_, "kPa", sr + "60% of its strength for a short load")
    add("Foundation", "Ring wall bearing on rock", lw / (h.ts * FT), p["rock_bearing_kpa"], "kPa", "Full height, no openings; on the wall's own thickness")
    # ---- seismic with stone walls only
    q_ = quantities(h); W = (q_["sandstone_walls"] + q_["ribs"] + q_["planks"]) * FT ** 3 * GS + (q_["roof_granite"] + q_["wall_granite"] + q_["pier_granite"]) * FT ** 3 * 26.5
    V = p["climate"]["Sa02"] * W
    An = (2 * h.tw + 2 * 2) * h.D * FT ** 2
    Ae = sum((x1 - x0) * (h.tw + abs(yo - yi)) for g, s_, x0, x1, yi, yo in h.piers) * FT ** 2
    # rocking of piers between openings, each carrying weight by tributary length (E-W)
    Hc = 0.0; tot = 0.0
    for g, side, x0, x1, yi, yo in h.piers:
        i = h.grid.index(g); lo = h.grid[i - 1] if i else g; hi = h.grid[i + 1] if i + 1 < len(h.grid) else g
        tr = (hi - lo) / 2; clear = 22.0 if side == "S" and g in h.hall_lines else 10.0
        Hc += tr * 0.9 * (x1 - x0) / clear; tot += tr
    mu_rock = Hc / tot
    add("Seismic", "Base sliding, whole building", V, 0.6 * W / 1.5, "kN", f"W = {W:.0f} kN, elastic Sa(0.2) with RdRo = 1.0")
    add("Seismic", "N-S wall shear stress", V / An / 1000, 0.5, "MPa", "Two gables + two cross walls; precompressed stone")
    add("Seismic", "E-W wall shear stress", V / Ae / 1000, 0.5, "MPa", "North and south piers, full section")
    add("Seismic", "E-W pier rocking (acceleration)", p["climate"]["Sa02"], mu_rock, "g", "Rigid blocks between openings, 0.9 b/h, weight by tributary length; elastic demand")
    Ah, Kr = AS["demand"], AS["roof_factor"]; src_ = f"Rigid blocks with friction, no steel (concepts/allstone/calc.py); {Ah} g, times {Kr} above the wall head, undivided (no ductility). An engineer must accept the {Kr}"
    assert Ah >= p["climate"]["Sa02"] - 1e-9, "concepts/allstone/results.json is for a weaker earthquake: rerun calc.py"
    HO = {(n, m): max(*(q[0] for q in AS["rib"][f"{n} {m}"]["hand_over"]), *(AS["rock"][f"{n} {m}"][s] for s in ("south", "north"))) for n in ("wing", "hall") for m in (.6, .5)}
    for m in (.6, .5):
        tag = "" if m == .6 else ", poor friction 0.5"; al = {n: min(AS["rib"][f"{n} {m}"]["starts"]) for n in ("wing", "hall")}
        for n, T_, F_ in (("wing", wb, 1.54 * HO["wing", m]), ("hall", hb, HO["hall", m])):
            Wd = L["roof_dead"] * T_ / 2 * FT * h.D * FT; add("Seismic", f"N-S, {n}: push the ribs hand to the roof deck, against friction at the plank seats{tag}", F_, (m - Ah * Kr) * Wd, "kN", f"Alone a {n} rib starts to rock at {al[n]:.3f} g; the deck, keyed and tongued, takes the rest, {HO[n, m]:.0f} kN a rib, to the cross walls and gables. {src_}")
        for w_, n_ in (("CW", "Cross wall CW"), ("CE", "Cross wall CE"), ("W", "West gable"), ("E", "East gable")):
            v_ = AS["wall"][w_][str(m)]; k_ = "with_pier" if "with_pier" in v_ else "alone"; add("Seismic", f"N-S, {n_} in its plane, with its share of the roof{tag}", min(v_[k_]), 1.0, "x", f"Multiple of the earthquake it stands, the worse way, {v_['hand_over']} kN handed over by the deck. " + (f"Counts 200 kN from the granite pier behind it, whose level struts must be packed tight; without it {min(v_['alone']):.2f}. " if k_ == "with_pier" else "") + src_, kind="min")
        lim = p["rock_bearing_kpa"] if m == .6 else p["rock_quake_poor_kpa"]; assert all(AS["rock"][f"{n} {m}"]["limit"] == lim for n in ("wing", "hall")), "rerun concepts/allstone/calc.py"
        for w_, n_ in (("CW", "Cross wall CW"), ("CE", "Cross wall CE"), ("W", "West gable"), ("E", "East gable")):
            v_ = AS["wall"][w_][str(m)]["rock_kpa"]; q_ = [v_["south"], v_["north"]]; add("Foundation", f"{n_}: pressure on the rock in the earthquake{tag}", 1e9 if None in q_ else max(q_), lim, "kPa", f"Least peak pressure with which it stands (concepts/allstone/toe.py); {v_['at_rest']} kPa at rest. The rib piers and wall legs are held to the same limit: they then hand {AS['rock'][f'wing {m}']['south']} (wing) and {max(AS['rock'][f'hall {m}'][s] for s in ('south', 'north'))} kN (hall) to the deck" + ("" if m == .6 else ". The rock must be PROVED to carry this"))
        for f_, n_ in (("S", "South"), ("N", "North")):
            v_ = AS["long"][f_]; k_ = f"{m} packed" if m == .6 else "0.5 packed, a quarter of the roof on the piers"; add("Seismic", f"E-W, {n_.lower()} long wall swaying in its plane{tag}", Ah, min(v_[k_]), "g", f"Every stone, upright joints near the jambs PACKED; left open it stands only {min(v_[f'{m} open']):.3f} g, so packing is part of the structure. {src_}")
    gs_ = AS["gable_strip"]; add("Seismic", "Gable strip rocking out of its plane, tied at the floors", Ah, gs_["tied"], "g", f"Between the floor ties, 24 ft free at the top; with the ties gone {gs_['free']:.3f} g to start rocking, then 22 mm of movement at code level and 116 mm at 2.1 times, of 500 mm")
    # deck: the wedges and the planks they cut
    from ..stone import plank as _pl
    K_ = p["deck"]["key"]; kh = (K_["z"][1] - K_["z"][0]) * IN; q_ = 90.0 / 2; gw_ = K_["waist"] * IN
    add("Seismic", "Deck key: bending across its waist", q_ * (K_["d"] / 2 * IN + Joint(h, "roof").gap * IN / 2) / (kh * gw_ ** 2 / 6) / 1000, gr["mor"] / 2, "MPa", f"90 kN along the worst joint (low courses, whole roof pushed along the house, review 2026-12-22) on two keys, each {K_['waist']:g} x {kh / IN:.3g} in at the waist; half the MOR for a short load")
    add("Seismic", "Deck key: bearing on the side of its groove", q_ / (K_["d"] * IN * kh) / 1000, 0.25 * ss["fc"], "MPa", "Same force on one flank in the sandstone; 0.25 f'c")
    sk_ = shake_result(AS, bay); gone = [s for s in ("1.0", "2.1") if s not in sk_]
    if gone: add("Seismic", f"Roof bars shaken: concepts/allstone/results.json has no 'shake_bay' result at {' and '.join(gone)} times the design earthquake", 1, .5, "-", "The stored 'shake' run is of 36 in bars; it says nothing about bay-long ones")
    for sc in [s for s in ("1.0", "2.1") if s not in gone]:
        v_ = sk_[sc]; add("Seismic", f"Roof bars shaken, {'design earthquake' if sc == '1.0' else 'about the 1 in 10,000 year one (2.1 times, estimate)'}: struts fallen", v_["fallen"], 0.5, f"of {v_['runs']}", f"3-D rigid-body run of {'a whole slope, eave to ridge, three stones wide,' if bay else '6 courses x 5 bars'} on their granite plates ({'concepts/v2_roof/slope.py' if bay else 'concepts/allstone/shake.py'}), {'16 records on a plain slope and 5 over the hall' if bay else str(v_['runs']) + ' synthetic records'} matched to the site, x 1.5 at the roof, friction 0.5, stops in the joints; bars move {v_['max_mm']:g} mm at most. {sk_['note']}" + (". A plain slope leaned slowly until a plate falls: " + ", ".join(f"{d} {v['falls']:g} g" for d, v in sk_["lean_g"].items() if "falls" in v) if sk_.get("lean_g") else ""))
    # ---- envelope
    for nm, k, sn in (("Roof", "roof", math.sin(h.pitch)), ("Wall", "wall", 1.0)):
        u = p["stone_unit"][k]
        add("Water", f"{nm} joint: water pushed up by gust vs upstand", L["gust"] / 9.81 * 1000, u["lap"] * 25.4 * sn, "mm", "Full gust across an unvented joint; the real joint is open and pressure-equalized")
        add("Water", f"{nm} joint: capillary rise vs upstand", 2 * 0.0728 / (9810 * u["gap"] * IN) * 1000, u["lap"] * 25.4 * sn, "mm", "Gap too wide for capillary climb")
        for y, lab in ((p["weathering"]["design"], "design"), (p["weathering"]["upper"], "upper")):
            e = y * p["weathering"]["years"] / 1000
            if k == "wall" and lab == "upper": continue
            add("Durability", f"{nm} lip after 10,000 years, {lab} rate ({y} mm/ka)", e, min(u["lip"], u["side_lip"] - u["rib"] - u["gap"]) * 25.4, "mm", "Loss must stay less than the thinnest stone cover: the lip, or the stone in front of the side joint (baffle kerf on walls, sawn gutter on the roof)")
        if k == "roof":                                                       # concepts/roof_water, reviewed 2026-12-22
            add("Water", "Roof side joint: the gutter's floor stays in front of the back of the lip", u["side_lip"] + u["gap"] + u["groove_d"], u["lip"], "in", "A deeper gutter breaks through the back of the lip and empties behind it: the 2 in gutter did, by 1/8 in")
            SP = json.loads((Path(__file__).resolve().parents[2] / "out/roof_water/splash.json").read_text()); J_ = Joint(h, "roof"); old = [k_ for k_, v in SP["sizes_in"].items() if abs(v - getattr(J_, k_)) > 1e-6]
            assert not old, f"out/roof_water/splash.json is for another joint ({old}): rerun concepts/roof_water/splash.py"
            sh_ = {t_: max(v["worst"] for n_, v in SP["share"].items() if ("eddies" in n_) == t_ and ("ridge closed" in n_ or "closed at the ridge" in n_)) for t_ in (True, False)}
            X_ = {float(n_.split(" at ")[1].split(" Pa")[0]): v for n_, v in SP["extra"].items() if n_.startswith("drip_carried")}; room_ = (u["groove_w"] - u["tip_w"] / 2) * 25.4
            far = lambda dp, k_: float(np.interp(dp, sorted(X_), [X_[q][k_] for q in sorted(X_)])); upto = lambda k_: max((dp for dp in range(10, 1401, 10) if far(dp, k_) <= room_), default=0); dp_ = sh_[False] * L["gust"] * 1000
            add("Water", "Roof side joint: a 2 mm drip off the lip's kerf lands in the gutter in steady wind", far(max(dp_, 50), 1), room_, "mm", f"concepts/roof_water/splash.py: worst joint's share of the wind with the ridge closed {sh_[False]:.2f}, {dp_:.0f} Pa. "
                f"The gutter catches 1 / 2 / 3 mm drips up to {upto(0)} / {upto(1)} / {upto(2)} Pa. In gust eddies a joint can see {sh_[True]:.2f} of the gust, {sh_[True] * L['gust'] * 1000:.0f} Pa: drips then blow over it into the drained cavity (next check)")
            ar_ = J_.width * J_.course * .0254 ** 2 * 100; K_ = SP["joint"]["cases"]; g_ = min((q for q in K_["new"] if float(q) >= sh_[True] * L["gust"] * 1000 - 5), key=float); cs_ = {n_: 100 * K_[n_][g_]["total"] / ar_ for n_ in ("new", "worn 220", "slid 0.3 in", "gutter blocked")}
            add("Water", "Roof side joint in a gust, the drip kerf given no credit: water passing into the drained cavity, share of the rain on the bar", max(cs_.values()), 5.0, "%", f"At {g_} Pa and 100 mm/h, the whole time: " + ", ".join(f"{n_} {v:.2f}" for n_, v in cs_.items()) + ". Limit 5% is a CHOICE; the splash share is ASSUMED. The cavity drains; the glass boards behind it are not watertight. To be proved by a spray test")
            add("Water", "Roof bed joint: a gust's pull along the bed vs its length from the kerf to the inner joint", SP["wash"]["1400"]["captured_within_mm"], u["drip_x"] * 25.4, "mm", "Film model at 1,400 Pa, the whole gust. The kerfs either side of the inner joint drain what gets nearer")
    hail_checks(h, add, L)
    u = p["stone_unit"]["wall"]
    add("Durability", "Wall lip at upper rate, reduced by sheltering", 0.5 * 250, (u["side_lip"] - u["rib"] - u["gap"]) * 25.4, "mm", "ASSUMES vertical sheltered faces lose half the horizontal rate")
    dT = p["climate"]["t_max"] + 30 - p["climate"]["t_min"]
    add("Durability", "Granite block thermal movement vs joint gap", gr["alpha"] * u["width"] * 25.4 * dT, u["gap"] * 25.4, "mm", f"{u['width']:g} in block, {dT} C range including sun heating")
    # ---- envelope, concept A (owner, 2026-12-18): granite skin | drained gap | cellular glass | sandstone, bare inside; cellular glass on the roof planks
    E = envelope(h); t = E; w, rf, wi, pr, gd, co, ev, tz, sk, rs, st_, dr = (E[k] for k in ("wall", "roof", "window", "pier", "grade", "corner", "eave", "ties", "skin", "roof_struts", "struts", "drying"))
    c_ = p["thermal"]; cgk = c_["cg"]["k"]; to_ = t["t_out"]; rhp = 100 * t["rh_in"]
    add("Thermal", f"Outer wall U: {w['cg_in']:g} in cellular glass, two granite ties a bar, air gaps between the boards", w["U"], w["U_nbc"], "W/m2K", f"ISO 6946: U0 {w['U0']:.3f} (granite skin beyond the drained gap ignored, R {c_['R_vent']}) + boards dry-laid, Annex F level 2, {w['dU_gaps']:.3f} + ties {w['ties_m2']:.1f}/m2 x chi {w['chi_tie']:.4f} W/K (axisymmetric finite volumes; closed form {w['chi_tie_closed']:.4f}) = {w['dU_ties']:.3f}. Limit: NBC 9.36.2.6 zone 7A, RSI 3.08; cellular glass k {cgk} W/mK")
    add("Thermal", f"Roof U: {p['roof']['cg_in']:g} in cellular glass on the planks, {f"{rf['struts_m2']:.1f} granite plates a m2" if bay else "two granite plates a bar"}", rf["U"], rf["U_nbc"], "W/m2K", f"U0 {rf['U0']:.3f} + air gaps {rf['dU_gaps']:.3f} " + (f"(ISO 6946 Annex F level 1: two layers of boards, joints staggered, lie on the planks with no cavity on the warm side, BR 443 4.8.1; with level 2 U would be {rf['U_level2']:.3f}{', over the limit' if rf['U_level2'] > rf['U_nbc'] else ''})" if bay else "(ISO 6946 Annex F level 2, kept though the boards are laid in staggered layers)") + f" + struts {rf['struts_m2']:.1f}/m2 x {rf['chi_strut']:.4f} W/K = {rf['dU_struts']:.3f} + the water channels cut in the glass above them {rf['dU_channels']:.4f}; it was {rf['U_before']:.2f} with bare planks and 0.33 with 5 1/2 in of glass. Meets NBC's prescriptive cathedral roof (RSI 5.02) outright (2026-12-19)")
    add("Thermal", f"Wall face at {to_} C where air is still (Rsi {t['Rsi_still']}): indoor RH vs condensation", rhp, 100 * w["rh_max_still"], "%", f"Face {w['t_si_still']:.1f} C ({w['t_si']:.1f} C at Rsi {t['Rsi']}); the sandstone's outer face stays at {w['t_sand_out']:.1f} C. The bare sandstone of the hall, entry and rec room is the warm inner leaf")
    add("Thermal", f"Wall: indoor RH vs interstitial condensation (Glaser) at {to_} C", rhp, 100 * w["rh_glaser"], "%", f"Highest indoor RH with none anywhere in the build-up, outdoor 90% RH; cellular glass sd {c_['cg']['sd_m']} m is the vapour control, on the cold side of the sandstone")
    add("Thermal", f"Window jamb: frame in the cellular glass plane, deep sandstone reveal (2-D plan) at {to_} C: indoor RH vs condensation", rhp, 100 * wi["rh_max"], "%", f"psi {wi['psi']:.3f} W/mK; coldest jamb face {wi['t_jamb']:.1f} C. At the inner sandstone face (v2's rule) psi was 1.85 and the jamb -5.7 C")
    add("Thermal", f"Window glass (U {wi['U']:g}) where air is still, at {to_} C: indoor RH vs condensation", rhp, 100 * wi["rh_glass_still"], "%", f"Centre of glass {wi['t_glass']:.1f} C at Rsi {t['Rsi']}; the glass governs every RH limit in the house")
    add("Thermal", f"Pier: cellular glass behind it (2-D plan) at {to_} C: indoor RH vs condensation", rhp, 100 * pr["rh_max"], "%", f"psi {pr['psi']:.3f} W/mK without the struts; struts PS chi {st_['chi_PS']:.3f}, PZ {st_['chi_PZ']:.3f} W/K, {st_['per_pier']:.2f} W/K a frame pier, {st_['total']:.0f} W/K for the {st_['n_piers']}. Through the glass (v2) psi 1.88")
    add("Thermal", f"Outside corner (2-D plan) at {to_} C: indoor RH vs condensation", rhp, 100 * co["rh_max"], "%", f"psi {co['psi']:.3f} W/mK against the inner lengths; coldest face {co['t_min']:.1f} C in the inside corner")
    add("Thermal", f"Grade line: cellular glass down to the footing (2-D section) at {to_} C: indoor RH vs condensation", rhp, 100 * gd["rh_max"], "%", f"psi {gd['psi']:.3f} W/mK; coldest basement face near grade {gd['t_min']:.1f} C. Stopped at grade it would be psi {gd['psi_stopped']:.2f} and {gd['t_min_stopped']:.1f} C; ground k {c_['k_ground']}, {c_['t_deep']} C at depth")
    add("Thermal", f"Eave: the warm plank row cut back {ev['break_in']:g} in at the wall line, the joint filled with glass (2-D section) at {to_} C: indoor RH vs condensation", rhp, 100 * ev["rh_max"], "%",
        f"psi {ev['psi']:.3f} W/mK against glass wrapped round the plank (it was {ev['psi_run_on']:.2f} with the plank running on, soffit {ev['t_min_run_on']:.1f} C); plank soffit at the wall {ev['t_min']:.1f} C. Stone only: the warm row bears on the sandstone and the ribs, the cold row on the skin and the piers")
    bs = E["base"]; cgp = c_["cg"]
    add("Thermal", f"Basement floor at the outer wall's footing (2-D section, stone on rock) at {to_} C: indoor RH vs condensation", rhp, 100 * es(bs["t_floor_edge"]) / es(t["t_in"]), "%",
        f"{bs['slab_cg_in']:g} in of glass under the floor on drained gravel, the wall's glass {bs['wall_cg_in']:g} in below {bs['z_thick']:g} ft and wrapped on the footing's toe: footing psi {bs['psi_outer']:.3f} W/mK, "
        f"cross-wall footing {bs['psi_cross']:.3f}, post pad {bs['chi_post']:.2f} W/K; floor edge {bs['t_floor_edge']:.1f} C")
    tb = 2.0 * FT - (bs["slab_cg_in"] + p["thermal"]["base"]["gravel_in"]) * IN; tg = bs["slab_cg_in"] * IN; W_ = tb * ss["gamma"] + tg * cgp["gamma"]; lid = p["thermal"]["base"]["lid_in"] * IN
    up_ = W_ / 9.81 - (tb + tg); lu = lid * gr["gamma"] * 1.44 / 9.81 - lid                 # water level over the floor that lifts the floor, and that lifts the lids (metres)
    u9 = .9 * W_ / 9.81 - (tb + tg)
    add("Flood", "Relief lids open before rising ground water can lift the basement floor (water level against the floor top)", lu * 1000 + 50, u9 * 1000, "mm", f"The water presses on the 10 in shaft, the lid is 12 in square. Lids lift at {lu * 1000:.0f} mm over the floor (50 mm added for a stuck gasket and the head lost in the shafts), the floor at {up_ * 1000:.0f} mm, {u9 * 1000:.0f} at 0.9 of its weight. Needs the ports through the footings (A-101 note)")
    al, bl = 5 * IN, 1.5 * IN; add("Flood", "Relief lid under a 2 kN furniture leg at its middle: bending", 3 * 2000 * (1.25 * math.log(al / bl) + 1 - (1 - .25) * bl ** 2 / (4 * al ** 2)) / (2 * math.pi * lid ** 2) / 1e6, .2 * gr["mor"], "MPa", "Round plate of the shaft's width on a simple edge, 3 in patch, Poisson 0.25; 20% of the MOR. Keep hoists and machine wheels off the lids")
    add("Flood", "Basement floor under water inside and out: weight vs lift of its glass", tg * (9.81 - cgp["gamma"]), tb * (ss["gamma"] - 9.81) / 1.2, "kPa", f"{tb / IN:.0f} in of stone over {tg / IN:.0f} in of glass, safety factor 1.2")
    fl = tb * ss["gamma"] + 4.8; fp = cgp["fc_mpa"] / cgp["creep_factor"] * 1000
    add("Envelope", "Cellular glass under the basement floor: bearing", fl, fp, "kPa", f"{tb / IN:.0f} in of stone bedding and flags and 4.8 kPa storage (wine cellar); limit the standard grade's {cgp['fc_mpa']:g} MPa / {cgp['creep_factor']:g} for creep. "
        "If the glass crushed, the floor would settle; nothing structural stands on it")
    wl = h.ts * FT * (h.z_plank(0) + 15.75) * FT * ss["gamma"]; fw = p["footing"]["wall_width"] * FT; qw = (wl + fw * 2.25 * FT * gr["gamma"]) / fw; hd = cgp["fc_hd_mpa"] / cgp["creep_factor"] * 1000
    pw = (p["pier"]["depth"] * p["pier"]["width"] * FT * FT * (h.z_plank(-h.tw) - h.lv["rock"]) * FT * gr["gamma"]) / (p["pier"]["depth"] * p["pier"]["width"] * FT * FT)
    add("Envelope", "Wall footing on high-load cellular glass, if it were used: bearing (NOT USED: footings stay stone on rock)", qw, hd, "kPa",
        f"Sandstone wall {wl:.0f} kN/m on a {p['footing']['wall_width']:g} ft footing; limit a high-load grade's {cgp['fc_hd_mpa']:g} MPa / {cgp['creep_factor']:g}. A pier would put about {pw:.0f} kPa on it, "
        f"beyond any grade. Short-term the walls would fit, but creep over 10,000 years is unknown and the accepted risk rests on no load passing through the glass, "
        f"so every footing stays on the rock and is counted as a bridge ({sum(v for k_, v in E['tradeoff']['bridges'].items() if 'footing' in k_ or 'pad' in k_):.0f} W/K)")
    add("Thermal", f"Roof planks where air is still, at {to_} C: indoor RH vs condensation", rhp, 100 * rf["rh_max_still"], "%", f"Plank face {rf['t_si_still']:.1f} C (Rsi {t['Rsi_still']}). With the glass on the roof the rec room and attic keep {rhp:.0f}% to the design low: no cold-snap step")
    to = E["tradeoff"]; br_ = sorted(to["bridges"].items(), key=lambda q: -q[1]); ld = to["load"]
    add("Thermal", "Whole-house heat loss vs a prescriptive reference house (trade-off, design-stage estimate)", to["UA_prop"], to["UA_ref"], "W/K",
        f"DESIGN-STAGE ESTIMATE, NOT a certified SB-12 / NBC 9.36.5 energy model: steady UA, same inner-face areas, reference at the prescriptive values "
        f"(params thermal.ref, ASSUMED zone 6) with a bare basement floor and no bridges. Proposed walls {to['proposed']['walls above grade']:.0f}, roof {to['proposed']['roof, wings'] + to['proposed']['roof, hall']:.0f} "
        f"(reference {to['reference']['roof, wings'] + to['reference']['roof, hall']:.0f}), windows U {c_['window']['U']:g} {to['proposed']['windows']:.0f} (reference {to['reference']['windows']:.0f}), "
        f"basement walls {to['proposed']['basement walls']:.0f} and floor {to['proposed']['basement floor']:.0f}, bridges {to['UA_bridges']:.0f} (largest {br_[0][0]} {br_[0][1]:.0f}, {br_[1][0]} {br_[1][1]:.0f}). "
        f"Heating about {to['kWh_prop'] / 1000:.0f} MWh a year through the envelope against {to['kWh_ref'] / 1000:.0f} ({to['hdd']} HDD), plus {to['kWh_air'] / 1000:.0f} for air. "
        f"Design heat load at {ld['t_heat']} C about {ld['total'] / 1000:.0f} kW, {ld['infiltration'] / 1000:.0f} of it infiltration")
    lim_ = lambda q: q
    add("Envelope", "Skin tie: tension in the neck (design lateral load)", tz["sigma_t"], tz["limit_t"], "MPa", f"{tz['p_design']:.2f} kPa on a bar (the larger of corner wind {tz['p_wind']:.2f} and NBC 4.1.8.18 {tz['p_seismic']:.2f}), two {p['stone_unit']['wall']['tie']:g} in ties, {tz['F']:.2f} kN each; limit 20% of granite MOR")
    add("Envelope", "Skin tie: tension with one tie of the bar missing", tz["sigma_t_one"], tz["limit_t"], "MPa", "The other tie takes the whole bar; limit 20% of granite MOR")
    add("Envelope", "Skin tie: lug bearing on the sandstone nib, one tie missing", tz["lug_bearing_one"], tz["limit_lug"], "MPa", f"{p['stone_unit']['wall']['lug']:g} in lug on the nib of the sandstone's bed rebate; limit 0.2 f'c sandstone")
    add("Envelope", "Skin tie: nose bearing in the bar's kerf", tz["nose_bearing"], tz["limit_nose"], "MPa", "Half the kerf depth less the play; limit 0.2 f'c granite")
    add("Envelope", "Skin bar: centre of weight on its land", sk["cg_n_in"], sk["land_in"], "in", f"Section with the tie kerf: {sk['cg_n_in']:.2f} in from the face, land {sk['land_in']:g}-{sk['lip_in']:g} in. Alone it stands to {sk['a_alone_g']:.3f} g; past that it leans on its ties within the {p['stone_unit']['wall']['play']:g} in play ({1000 * sk['lean_kN']:.0f} N a bar)", kind="min")
    rp = p["roof"]["bay"] if bay else p["roof"]
    Ls = rs["length_m"] if bay else (p["roof"]["cavity_in"] + p["roof"]["cg_in"]) / math.cos(h.pitch) * IN + .05; sz_ = f"{rp['strut_w']:g} x {rp['strut_in']:g} in"; Is = rp["strut_w"] * rp["strut_in"] ** 3 * IN ** 4 / 12; Pcr = math.pi ** 2 * gr["E"] * 1000 * Is / Ls ** 2
    add("Envelope", "Roof strut: buckling across its thin way, pinned (bar and snow)", rs["per_strut_kN"], Pcr / 3, "kN", f"{sz_} granite plate, {Ls / IN:.0f} in from the plank's rebate to the bar's slot through {p['roof']['cg_in']:g} in of glass; Euler with E {gr['E'] / 1000:g} GPa over 3")
    add("Envelope", "Roof strut: bearing on the sandstone plank (bar and snow)", rs["sigma"], rs["limit"], "MPa", f"The most loaded plate of the roof, under a {rs['code']}: {rs['per_strut_kN']:.1f} kN, {BR.PEAK} times the mean, on its {sz_} level end. Limit 0.2 f'c sandstone" if bay else f"Bar {rs['bar_kN']:.1f} kN + snow {rs['snow_kN']:.1f} kN on two {sz_} plates; down the slope {rs['downslope_kN']:.1f} kN is held by the struts' heads in the bar's slot. Limit 0.2 f'c sandstone")
    if bay: bay_checks(h, add, L, rs, own, PL)
    for nm, trib, sd, wn_ in (("Wing", wb, wd, .35), ("Hall", hb, p["pier"]["hall_depth"], .6)):
        lo, hi = 0.0, 14.0
        for _ in range(10):
            m = (lo + hi) / 2
            if Arch(h, trib, sd, nd, win=wn_, snow=(L["snow"], 0), strut_mpa=m).solve(1.0).status == 0: hi = m
            else: lo = m
        add("Envelope", f"{nm} pier struts: least bearing stress that carries the rib, snow one side", hi, 0.2 * ss["fc"], "MPa", f"Granite struts across the cellular glass behind the pier, PS level in courses {', '.join(map(str, p['pier']['struts']['PS']))}, PZ climbing from {', '.join(map(str, p['pier']['struts']['PZ']))}; stone, not load-bearing glass (its creep over centuries is unknown)")
        a_ = Arch(h, trib, sd, nd, win=wn_); worst = (9.0, "")
        for i in range(len(a_.struts)):
            g_ = Arch(h, trib, sd, nd, win=wn_, struts=[q for j, q in enumerate(a_.struts) if j != i]).gsf()[0]; worst = min(worst, (g_, f"{a_.struts[i][1]}{a_.struts[i][0]}"))
        add("Envelope", f"{nm} rib with one strut course missing: geometric safety factor", worst[0], 1.5, "-", f"Worst: {worst[1]} gone; self-weight, two-leaf model", kind="min")
    add("Thermal", "Construction moisture: years to dry to the room by vapour alone (upper bound)", dr["years_vapour"], 50.0, "years", f"{dr['kg_m2']:.0f} kg/m2 at {100 * c_['moisture_build']:.0f}% by mass, drying only inward (the glass is vapour tight); about {dr['first_year_kg_m2']:.1f} kg/m2 the first year by vapour alone, faster by capillary flow. Dehumidify the first winters, or season the bars")
    # ---- rain reach on the big window
    r = p["roof"]; drip_y = h.tw + p["pier"]["hall_depth"] + r["overhang"]; zd = h.z_plank(-drip_y)
    g = h.lv["grade"]; add("Water", "Big window: rain at 45 degrees, highest wet point vs sill (above grade)", h.wet_height(1, 6.5) - g, h.glass["z0"] - g, "ft", "Straight-line rain past the drip edge")
    # ---- bedrooms: an egress window and natural light (the wing windows went to 5 ft between the ribs, owner 2026-12-20)
    for r, W in bedroom_windows(h):
        e = max(W, key=lambda o: casement(o)[0]); a_, cw, ch, zs = casement(e); gl = sum(glass_area(o) for o in W); sn = [o for o in W if o.wall in "SN"]; lo = min(sn, key=lambda o: casement(o)[0]) if sn else None
        also = "" if not sn else "; each long-wall window ({}) also qualifies alone: {:.0f} x {:.0f} mm, {:.2f} m2".format(", ".join(o.id for o in sn), *(v * 304.8 for v in casement(lo)[1:3]), casement(lo)[0]) if all(casement(o)[0] >= .35 for o in sn) else "; the long-wall windows do not qualify alone"
        add("Code", f"{r.name}: egress casement, clear opening (OBC 9.9.10.1)", max(a_, 1e-6), .35, "m2", f"{e.id}: one casement {cw * 304.8:.0f} x {ch * 304.8:.0f} mm clear (no side under 380 mm), over the fixed light, its sill {(zs - h.lv[e.level]) * 12:.0f} in above the floor (sill height to confirm against the current OBC text), opens without tools{also}", kind="min")
        add("Code", f"{r.name}: unobstructed glass, 5% of the floor (OBC 9.7.2.3)", gl, .05 * r.area, "ft2", f"{', '.join(o.id for o in W)}: {gl:.0f} ft2 of glass for {r.area:.0f} ft2", kind="min")
    fire_checks(h, add)                                                                    # after a severe house fire (concepts/fire)
    from .heater import checks as heater_checks; heater_checks(h, add)                     # the masonry heater (rockhouse.calcs.heater)
    from .stairs import checks as stair_checks; stair_checks(h, add)                        # the floating-fins spirals (rockhouse.calcs.stairs)
    from .mep import checks as mep_checks; mep_checks(h, add)                              # building services (rockhouse.calcs.mep)
    return C


FRAME, SASH, MULL = (yaml.safe_load((ROOT / "params.yaml").read_text())["windows"][k] for k in ("frame", "sash", "mull"))   # ft: outer frame, casement sash, mullion and transom (scene.windows draws them)


def transom(o): return o.kind == "window" and (o.level == "second" or o.wall in "WE")       # scene.windows: a transom centred 2 ft 6 in over the sill; under it a fixed light


def casement(o):
    """(clear opening m2, width ft, height ft, sill z) of one casement of a window with a centre mullion: two lights, each opening clear of its frame
    and sash. Under a transom the low light is fixed (A-601 "Fixed + casement"): the casement is the light above it."""
    t = 2.5 + MULL / 2 if transom(o) else 0.0; cw = o.w / 2 - MULL / 2 - FRAME - 2 * SASH; ch = o.h - t - (FRAME if t else 2 * FRAME) - 2 * SASH
    return (cw * ch * FT * FT if min(cw, ch) * 304.8 >= 380 else 0.0), cw, ch, o.z0 + t


def hail_checks(h, add, L):
    """The record hailstone on stone, glass and cabinets; hail and rain together on the drains (owner, 2026-12-22)."""
    p = h.p; H = p["hail"]; g = p["materials"]["granite"]; u = p["stone_unit"]["roof"]; ky = p["weathering"]["years"] / 1000
    m = H["mass_kg"]; D = (6 * m / (math.pi * H["rho"])) ** (1 / 3); v = math.sqrt(4 * H["rho"] * 9.81 * D / (3 * 1.2 * H["cd"])); E = m * v * v / 2
    F = math.sqrt(2 * E * H["p_ice_mpa"] * 1e6 * math.pi * D) / 1000                      # kN: ice crushing at constant pressure on a growing cap
    add("Hail", "Roof: a layer of hail vs the design snow", H["depth_mm"] / 1000 * H["rho_layer"] * 9.81 / 1000, L["snow"], "kPa", f"{H['depth_mm']} mm at {H['rho_layer']} kg/m3 (ASSUMED)")
    a = (u["lap"] + u["gap"]) * .0254; b = 2 * a + D / 2
    for lab in ("design", "upper"):
        t = u["lip"] * .0254 - (p["weathering"][lab] * ky + H["chip_mm"]) / 1000; s = 6 * F * a / (b * t * t) / 1000
        nt = f"{m} kg at {v:.0f} m/s, {E:.0f} J, about {F:.0f} kN on the lip's tip, {a * 1000:.0f} mm out, spread at 45 degrees; {t * 1000:.0f} mm of lip left. One blow, so the full MOR"
        if lab == "design": add("Hail", "Roof bar lip, worn 10,000 years at the design rate: bending from the record hailstone", s, g["mor"], "MPa", nt + f". At the upper rate only {u['lip'] * 25.4 - p['weathering']['upper'] * ky - H['chip_mm']:.0f} mm is left and such a stone would break the lip")
    add("Hail", "Roof edges: weathering at the upper rate plus hail chips", p["weathering"]["upper"] * ky + H["chip_mm"], (u["side_lip"] - u["gap"]) * 25.4, "mm", f"{H['chip_mm']} mm of chipping is ASSUMED: no published rate found for hail on granite")
    w = math.sqrt(2 * p["climate"]["q50"] * 1000 / 1.29); Eh = m * w * w / 2
    for lab, k in (("gable windows", "gable_j"), ("other windows", "other_j")): add("Hail", f"Laminated outer pane, {lab}: sideways energy of the record hailstone", Eh, H["glass"][k], "J", f"Carried by the 1/50 hourly wind, {w:.0f} m/s. The rating is a timber missile test: the pane may crack but must not open. Ice to be tested on a sample unit")
    add("Hail", "Outdoor cabinets: steel lid needed to stop the record hailstone", (E / (1.4e9 * D ** 1.5)) ** (2 / 3) * 1000, H["lid_mm"], "mm", "BRL perforation formula, from memory, for a hard steel missile: ice is softer. The lid will dent")
    d = p["drain"]; s = d["size_in"] * .0254; q = s * s * (s / 4) ** (2 / 3) * math.sqrt(d["fall"]) / d["n"] * 1000
    A = (h.L + 2 * h.tw + 24) * (h.D + 2 * h.tw + p["pier"]["hall_depth"] + p["pier"]["depth"] + 10) * .3048 ** 2; melt = H["rain_mm_h"] * 4.19 * H["rain_c"] / 334
    add("Water", "Outlet drain: hail storm with one drain blocked", A * (H["rain_mm_h"] + melt) / 3600, q, "L/s", f"All {A:.0f} m2 inside the drain line, nothing soaking in: {H['rain_mm_h']} mm/h of rain and the {melt:.0f} mm/h of hail it melts. {d['size_in']:g} x {d['size_in']:g} in channel at {100 * d['fall']:g}%, Manning n {d['n']}")
    add("Water", "Outlet drains: cloudburst with both open", A * H["burst_mm_h"] / 3600, 2 * q, "L/s", f"{H['burst_mm_h']} mm/h, ASSUMED: take the rate from the site's IDF curve")


def glass_area(o):
    """Unobstructed glass, ft2: the opening inside the frame, less the mullions, the transom and the casement's sash."""
    n = 2 if o.w > 8 else 1; _, cw, ch, _ = casement(o); lw = o.w / 2 - MULL / 2 - FRAME
    return (o.w - 2 * FRAME - n * MULL) * (o.h - 2 * FRAME - (MULL if transom(o) else 0)) - (lw * (ch + 2 * SASH) - cw * ch)


def bedroom_windows(h):
    """(room, [outer windows on its walls]) for every bedroom."""
    out = []
    for r in h.rooms:
        if "bedroom" not in r.name.lower(): continue
        W = []
        for o in h.openings:
            if o.kind != "window" or o.level != r.level or o.wall not in "SNWE": continue
            for q in r.rects:
                on = {"S": q[1] < 1, "N": q[3] > h.D - 1, "W": q[0] < 1, "E": q[2] > h.L - 1}[o.wall]; a, b = (q[0], q[2]) if o.wall in "SN" else (q[1], q[3])
                if on and a - .01 <= o.c - o.w / 2 and o.c + o.w / 2 <= b + .01: W.append(o); break
        out.append((r, W))
    return out


def rain_reach(h):
    """(wind m/s, highest wet z ft on the big window, wing main-floor, wing upper-floor). 2 mm drops fall at 6.5 m/s."""
    r = h.p["roof"]; out = []
    for v in (4, 6, 8, 10, 12, 15):
        row = [v]
        row += [h.wet_height(1, v), h.wet_height(0, v)]
        out.append(row)
    return out


if __name__ == "__main__":
    h = House()
    for k, v in loads(h).items(): print(k, round(v, 2))
    for k, v in quantities(h).items(): print(k, round(v))
    for c in run(h): print("OK  " if c.ok else "FAIL", f"{c.group:10s} {c.item:60s} {c.demand:9.2f} / {c.capacity:9.2f} {c.unit:6s} {c.ratio:.2f}")
    for r in rain_reach(h): print(r)
