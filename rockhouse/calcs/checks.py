"""Member, envelope, foundation and durability checks. Each returns rows: demand vs capacity with its basis."""
import math
from dataclasses import dataclass
from ..model import House, FT
from ..stone import granite_weights, Joint, plank_section, wall_section, pier_edge, SKEW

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
    S = 0.8 * c["Ss"] + c["Sr"]                  # Cb 0.8; slope reduction conservatively ignored (Cs = 1)
    return dict(plank=plank, granite=gran, roof_dead=plank + gran, snow=S, roof_factored=1.25 * (plank + gran) + 1.5 * S,
                ridge_line=line(gw["ridge"]), eave_line=line(gw["eave"]), gust=1.4 * c["q50"] * 2.0)


def quantities(h):
    """Stone volumes (ft3) by the rules of the kit, net of openings; footings are not included.
    Walls: sandstone from the footings to the roof steps, less the chases at the frames, the openings with their through-wall
    sills and heads, and the through-wall plinth course. Granite: bars in front of the sandstone, plinth, sills and heads.
    Ribs: everything between the soffit and the hall planks, out to the outer sandstone face from the springing course up."""
    L, D, s, t = h.L, h.D, h.ts, h.tw; cs = math.cos(h.pitch); r = h.p["roof"]; c = h.course; gw = granite_weights(h); rb = h.p["rib"]
    base = h.lv["basement"] - c; g0 = h.lv["rock"]; z0 = r["plank_z0"]; step = c / 4                    # stepped tops lie about a quarter course under the plank line
    hole = lambda o: o.w * (o.h + 2 * c)                                                              # the sill and head courses are granite through the wall
    area = {k: sum(hole(o) for o in h.openings if o.wall == k) for k in "SNWE"}; glass = {k: sum(o.w * o.h for o in h.openings if o.wall == k) for k in "SNWE"}
    panels = {k: sum(b[2] - a[3] for a, b in zip(P, P[1:])) for k in "SN" for P in [sorted(q for q in h.piers if q[1] == k)]}
    zs = math.floor(rb["spring_z"] / c) * c; top = h.z_plank(-s); nf = len(h.frames); slot = rb["slot_in"] / 12; pw = h.p["pier"]["width"]
    chase = nf * (slot * (zs - base) + pw * (top - zs))
    long_s = sum(((L + 2 * s) * (top - base) - area[k] - chase - panels[k] * c) * s for k in "SN")
    gable_poly = D * (z0 - step - base) + D * D / 4 * h.tan; gable_s = sum((gable_poly - area[k] - D * c) * s for k in "WE")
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
    wall_g = sum(((L + 2 * t) - sum(q[3] - q[2] for q in h.piers if q[1] == k)) * (zk + c) * skin - (area[k] - glass[k] * 0) * skin for k in "SN")
    wall_g += sum((D + 2 * s) * (z0 - step + c) + (D + 2 * s) ** 2 / 4 * h.tan - area[k] for k in "WE") * skin
    wall_g += (sum(panels.values()) + 2 * (D + 2 * t)) * c * t + sum(o.w * 2 * c * t for o in h.openings if o.wall in "SNWE")    # plinth; sills and heads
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
    pier, so a pier can only turn over the height of the openings beside it."""
    m = h.p["materials"]; gs, gg = m["sandstone"]["gamma"], m["granite"]["gamma"]; W = h.p["stone_unit"]["wall"]; gw = granite_weights(h); mu = h.p["friction"]["stone_stone"]
    c = h.course * FT; face = h.ts * FT * gs + W["t"] * IN * gw["wall_factor"] * gg; t60 = math.tan(math.radians(60)); al = math.atan(SKEW / W["course"]); A = []
    for o in h.openings:
        if o.wall not in "SNWE": continue
        L = o.w * FT; top = (18.5 * h.course if o.wall in "SN" else h.z_plank(min(o.c, h.D - o.c)) - h.course / 2) * FT; hf = L / 2 * t60; ht = max(min(hf, top - o.z1 * FT - c), 0.0)
        Wf = L * hf / 2 * face; cut = hf - ht; W2 = cut * cut / t60 * face; b2 = 2 * cut / t60; Wh = L * c * h.tw * FT * gg
        M0 = Wf * L / 6 - W2 * (L / 4 - b2 / 12) + Wh * L / 8; H = M0 / (.8 * c); V = (Wf - W2 + Wh) / 2; N = H * math.cos(al) + V * math.sin(al); S = abs(V * math.cos(al) - H * math.sin(al))
        nose = h.tg * FT * (W["course"] - W["lap"] - W["gap"]) * IN / math.cos(al)                    # skewback: the granite zone, above the upstand of the course below
        A.append(dict(o=o, H=H, V=V, k=round(o.z1 / h.course), n=round(o.h / h.course), stress=N / nose / 1000, slide=S / N))
    slide = over = (0.0, "")
    for wall in "SN":
        for g, _, x0, x1, yi, yo in sorted(q for q in h.piers if q[1] == wall):
            ev = [(a["k"], -a["H"] if abs(a["o"].c - a["o"].w / 2 - x1) < .01 else a["H"], a["V"], a["n"]) for a in A if a["o"].wall == wall and (abs(a["o"].c - a["o"].w / 2 - x1) < .01 or abs(a["o"].c + a["o"].w / 2 - x0) < .01)]
            nose = -(h.tw + abs(yo - yi)) * 12; wt = lambda k: sum((x1 - x0) * (-h.ts * 12 - pier_edge(nose, q)) / 12 * h.course for q in range(k, 18)) * FT ** 3 * gg
            for k in sorted({e[0] for e in ev}, reverse=True):                  # heads within one course of each other act together
                grp = [e for e in ev if abs(e[0] - k) <= 1]; up = [e for e in ev if e[0] >= k - 1]; kb = k - max(e[3] for e in grp); nm = f"{'south' if wall == 'S' else 'north'} pier at {g:g} ft, heads at course {k}"
                slide = max(slide, (abs(sum(e[1] for e in grp)) / (mu * (wt(k - 1) + sum(e[2] for e in up)) / 1.5), nm))
                Mo = abs(sum(e[1] * ((e[0] - kb) * c + .1 * c) for e in grp)); over = max(over, (Mo / ((wt(kb) + sum(e[2] for e in up)) * (x1 - x0) * FT / 2 / 1.5), nm))
    return A, slide, over


def run(h=None):
    h = h or House(); p = h.p; C = []
    add = lambda *a, **k: C.append(Check(*a, **k))
    L = loads(h); st = p["steel_sections"]; mt = p["materials"]["steel"]; Fy, E = mt["Fy"] * 1e3, mt["E"] * 1e3; phi = 0.9   # kPa
    cb = "CSA S16 / AISC 370 form, 2205, phi 0.9, laterally restrained"
    # ---- roof rafters
    a = (h.D / 2 + h.ts / 2) * FT; rise = a * h.tan
    wb, hb = h.bays; wd = p["pier"]["depth"]
    for nm, trib, sec in (("Wing", wb, "R1"), ("Hall", hb, "R2")):
        s = section(st[sec]); w = L["roof_factored"] * trib * FT; M = w * a * a / 8; Pr = 1.25 * L["ridge_line"] * trib * FT / 2; V = w * a + Pr     # Pr: half the ridge saddle
        H = (w * a * a / 2 + Pr * a) / rise; N = H * math.cos(h.pitch) + V * math.sin(h.pitch)
        Nr = phi * s["A"] * Fy * 0.95
        add("Steel", f"{nm} rafter {sec}: axial + bending", N / Nr + M / (phi * s["Z"] * Fy), 1.0, "-", f"M={M:.0f} kNm, N={N:.0f} kN; " + cb)
        sl = a / math.cos(h.pitch); wn = (L["snow"]) * trib * FT * math.cos(h.pitch) ** 2
        add("Steel", f"{nm} rafter {sec}: snow deflection", 5 * wn * sl ** 4 / (384 * E * s["I"]) * 1000, sl / 360 * 1000, "mm", "L/360 along slope")
        t = st["TR"]; Ab = t["n"] * math.pi * (t["bar_d"] / 1000) ** 2 / 4
        add("Steel", f"{nm} rafter tie (2 bars)", H, phi * Ab * Fy * .75, "kN", "0.75 thread factor")
        flo = {"Wing": (1.25 * (p["dead"]["floor"] + 1) + 1.5 * p["live"]["bedroom"]) , "Hall": 0}[nm] * trib * FT * h.D / 2 * FT
        att = (1.25 * p["dead"]["attic"] + 1.5 * p["live"]["attic"]) * trib * FT * h.D / 2 * FT
        mn = (1.25 * p["dead"]["main_floor"] + 1.5 * p["live"]["floor"]) * trib * FT * h.D / 2 * FT
        P = V + flo + att + mn; c = section(st["C1"]); KL = 14 * FT
        lam = KL / c["ry"] * math.sqrt(Fy / (math.pi ** 2 * E)); Cr = phi * c["A"] * Fy * (1 + lam ** (2 * 1.34)) ** (-1 / 1.34)
        add("Steel", f"{nm} column C1", P, Cr, "kN", "KL = one storey, weak axis; chase gives further restraint")
        add("Steel", f"{nm} bearing on stone below column", P / (0.45 * 0.45) / 1000, 0.25 * p["materials"]["sandstone"]["fc"], "MPa", "450 mm base plate, 0.25 f'c")
    # ---- floor beams. Wing floors and the main floor have a line of posts at mid-depth (inside the partition between
    # the north and south suites, and in the basement); the attic floor spans the full depth over the great hall.
    span = (h.D + 1) * FT; half = (h.D / 2 + .5) * FT
    def beam(nm, sec, trib, dead, live, sp=span, n=1):
        s = section(st[sec]); w = (1.25 * dead + 1.5 * live) * trib + 1.25 * s["kg_m"] * 9.81 / 1000 * n; M = w * sp ** 2 / 8
        add("Steel", f"{nm} {sec}: bending", M, n * phi * s["Z"] * Fy, "kNm", cb)
        add("Steel", f"{nm} {sec}: live deflection", 5 * live * trib * sp ** 4 / (384 * E * n * s["I"]) * 1000, sp / 480 * 1000, "mm", "L/480")
        f = 18 / math.sqrt(5 * (dead + .2 * live) * trib * sp ** 4 / (384 * E * n * s["I"]) * 1000)
        add("Steel", f"{nm} {sec}: vibration", f, 4.0, "Hz", "First mode, 4 Hz minimum", kind="min")
    d, l = p["dead"], p["live"]
    beam("Second floor beam", "B1", wb * FT, d["floor"] + d["partitions"], l["bedroom"], sp=half)
    beam("Attic floor beam", "T1", hb * FT, d["floor"] + d["partitions"], l["floor"])
    beam("Attic floor beam, wings", "B1", wb * FT, d["floor"] + d["partitions"], l["floor"], sp=half)
    beam("Main floor beam (hall)", "B2", hb * FT, d["main_floor"], l["floor"], sp=half)
    # H gallery: edge girders run from the south wall to the bridge and cantilever past it to the spiral wells; a trimmer from the cross wall to each
    # girder end carries the deck tip cut round the well (taken here as a point load of half the tip at the girder end, as extra cantilever length).
    # The two bridge girders span wall to wall across the hall and pick the gallery girders up 6.7 ft in from each cross wall.
    by = h.D / 2 - 2.75; tip = h.D / 2 + h.GALLERY_TIP; gl = by + .9; ov = h.gallery_girder_end - by + (tip - h.gallery_girder_end) * 6 / 2 / 3.5 / 2
    beam("Gallery girder", "G1", 3.5 * FT, d["floor"], l["floor"], sp=gl * FT)
    R = 3.5 * (gl / 2 + ov + ov ** 2 / (2 * gl)); sp = h.hall_x[1] - h.hall_x[0] + 1; a = 6.7 + .5
    eq = 3.0 + 8 * R * a / sp ** 2                                       # two symmetric point loads as the UDL with the same mid-span moment
    beam("Bridge girder", "G1", eq * FT, d["floor"], l["floor"], sp=sp * FT)
    # kitchen arch lintel: 60 degree triangle of wall
    b = (next(o.w for o in h.openings if o.id == "A01") + 1) * FT; tri = 2 * FT * 23 * (b / 2 * math.tan(math.radians(60))); s = section(st["L1"]); M = 1.25 * tri * b ** 2 / 12
    add("Steel", "Kitchen arch lintel L1 pair", M, 2 * phi * s["Z"] * Fy, "kNm", "Triangular load inside 60 deg relieving arch")
    s = section(st["M1"]); lm = 22.5 * FT; w = L["gust"] * 3.0 * FT
    add("Steel", "Window mullion M1: wind bending", w * lm ** 2 / 8, phi * s["Z"] * Fy, "kNm", "9 ft panel between piers, 3 lights")
    add("Steel", "Window mullion M1: wind deflection", 5 * (w / 1.4 * .75) * lm ** 4 / (384 * E * s["I"]) * 1000, lm / 175 * 1000, "mm", "L/175, service wind")
    # ---- stone
    lt = p["materials"]["long_term_stress_ratio"]; ss, gr = p["materials"]["sandstone"], p["materials"]["granite"]
    # roof planks: real section with the rebate for the bar heels; the plank carries itself, one course of granite and its snow
    R = Joint(h, "roof"); gw = granite_weights(h); Kp = h.tan; strip = 18 * IN; lim = lt * ss["mor"]; cs_ = math.cos(h.pitch); spans = plank_spans(h); rb = p["rib"]
    def plank_w(t): P = plank_section(R, t); return P, props(P)[0] * IN ** 2 * ss["gamma"] + (L["granite"] + L["snow"]) * strip      # kN/m, service
    for nm, t, sp in (("wings", R.plank_t, spans[0]), ("hall", R.plank_hall, spans[1])):
        P, w = plank_w(t); add("Stone", f"Roof plank at its rebate, {nm}: bending over {sp:g} ft", bend(P, w * (sp * FT) ** 2 / 8), lim, "MPa",
                               f"{t:g} in bar less the rebate for the bar heels, {w:.1f} kN/m, simple span between bearing centres; tension limited to 20% of MOR for long-term crack growth")
    P, w = plank_w(R.plank_hall); Lp = (h.bay("hall") * 12 - R.gap) * IN; Rr = w * Lp / 2; sw = (R.seat[1] + R.drop) / Kp - R.seat[0]; A_, cy = props(P)[:2]
    add("Stone", "Plank seat on a rib leaf, hall: bearing", Rr / (rb["leaf_in"] * IN * sw * IN) / 1000, 0.25 * ss["fc"], "MPa", f"Half a {h.bay('hall'):g} ft plank with granite and snow, {Rr:.0f} kN, on a level sawn seat {sw:.1f} x {rb['leaf_in']:g} in; 0.25 f'c")
    yr = (A_ * IN ** 2 * ss["gamma"] * cy + (L["granite"] + L["snow"]) * strip * (R.seat[0] + R.heel / 2)) / w                                      # line of the load: own weight at the centroid, the granite on the heel
    add("Stone", "Plank seat, hall: line of load from the middle of the seat", abs(yr - R.seat[0] - sw / 2), sw / 2, "in", "Level seat with a plumb stop: the plank neither slides nor tips; no load on its neighbours")
    # end-bay plank: runs over the gable to the verge in one piece. Hogging over the gable puts the rebate in tension
    Z = h.roof_zones; a1 = -h.ts - (Z[0][0] + .5); a2 = -h.ts - Z[0][0]; P, w = plank_w(R.plank_t); wp = props(P)[0] * IN ** 2 * ss["gamma"]; leg = gw["verge"] * R.course / 12 * FT ** 3 * gr["gamma"]
    Mh = wp * (a1 * FT) ** 2 / 2 + (w - wp) * (a2 * FT) ** 2 / 2 + leg * a2 * FT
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
    by_ = h.D / 2 - 2.75; tip_ = h.D / 2 + h.GALLERY_TIP; gl_ = by_ + .9; ov_ = h.gallery_girder_end - by_ + (tip_ - h.gallery_girder_end) * 6 / 2 / 3.5 / 2; Rg = 3.5 * (gl_ / 2 + ov_ + ov_ ** 2 / (2 * gl_)); spb = h.hall_x[1] - h.hall_x[0] + 1
    Pg = (p["dead"]["floor"] + p["live"]["floor"]) * ((3.0 * spb / 2 + Rg) * FT ** 2); cw_ = p["plan"]["cross_wall"]; worst = None
    for o in h.openings:
        if o.kind != "xdoor": continue
        for yg in (by_, h.D - by_):
            if o.level == "main" and o.c - o.w / 2 < yg < o.c + o.w / 2: worst = max(worst or (0, o), (min(yg - o.c + o.w / 2, o.c + o.w / 2 - yg), o), key=lambda q: q[0])
    if worst:
        a_, o = worst; Ll = o.w * FT; tri = Ll * (Ll / 2 * math.tan(math.radians(60))) / 2 * cw_ * FT * ss["gamma"]; Wl = Ll * h.course * FT * cw_ * FT * ss["gamma"]
        Ml = Pg * a_ * (o.w - a_) / o.w * FT + tri * Ll / 6 + Wl * Ll / 8; Sl = cw_ * FT * (h.course * FT) ** 2 / 6
        add("Stone", f"Cross-wall lintel under a bridge girder ({o.id})", Ml / Sl / 1000, lim, "MPa", f"One-piece sandstone lintel, one course deep, {o.w:g} ft door; girder reaction {Pg:.0f} kN (service) {a_ * 12:.0f} in from a jamb plus the 60 degree triangle of wall; 20% of MOR")
    # kitchen relieving arch
    ar = next(o for o in h.openings if o.kind == "arch"); a2 = ar.w * FT
    wq = 2 * FT * 23 * 26 * FT + L["roof_dead"] * 10.5 * FT + L["snow"] * 10.5 * FT; H = wq * a2 ** 2 / (8 * 10 * FT)
    Wab = 2 * FT * 23 * (3 * FT) * 44 * FT + 5 * FT * 26.5 * ((h.tw + p["pier"]["hall_depth"]) * FT) * 26 * FT + wq * a2 / 2
    add("Stone", "Kitchen relieving arch: sliding of south abutment", H, 0.6 * Wab / 1.5, "kN", "10 ft rise; friction 0.6, factor 1.5, no steel")
    # gable wall free-standing in wind, no floors, no steel
    hg = (h.z_plank(0) + (h.z_plank(18) - h.z_plank(0)) / 2) * FT + 3.5 * FT; q = L["gust"] / 1.4; Wg = (h.ts * 23 + h.tg * 26.5) * FT * hg
    ew = h.p["pier"]["end_width"]
    cant = (q * hg ** 2 / 2, Wg * h.tw * FT / 2 / 1.5)
    # the same wall spanning sideways between its corner returns as a flat arch with no tension (Heyman): lever arm 0.8 t
    sp = (h.D + 2 * h.ts) * FT; Hh = q * sp ** 2 / 8 / (0.8 * h.tw * FT); flat = (Hh / (0.2 * h.tw * FT) / 1000, 0.1 * p["materials"]["sandstone"]["fc"])
    if cant[0] <= cant[1]: add("Stone", "Gable wall alone in 1/50 wind, steel and floors gone", *cant, "kNm/m", "Strip, overturning factor 1.5; side returns and roof ignored")
    else: add("Stone", "Gable wall alone in 1/50 wind, spanning between corner returns", *flat, "MPa", "Flat no-tension arch, lever 0.8 t, thrust on 0.2 t; limit 10% of f'c; returns resist the thrust")
    # compression
    from .thrust import Arch
    a_ = Arch(h, 12, p["pier"]["hall_depth"], 7, win=.6, snow=(L["snow"], L["snow"])); g, sol = a_.gsf(); ln = a_.line(sol.x)["S"]
    worst = 0
    for cut, q_ in zip(a_.cuts["S"], ln):
        Ls = math.dist(cut[2], cut[3]) * FT; e = min(q_[4], 1 - q_[4]); F = math.hypot(q_[2], q_[3]); worst = max(worst, F / (2 * e * Ls * a_.width(cut)) / 1000)
    add("Stone", "Peak compression in rib and pier, no steel", worst, 0.1 * ss["fc"], "MPa", "Uniform block about thrust line; limit 10% of f'c")
    # sliding where the rib meets the wall: level beds of the springers, ring joints square to the soffit
    for nm, trib, sd, wn_ in (("Wing", wb, wd, .35), ("Hall", hb, p["pier"]["hall_depth"], .6)):
        a_ = Arch(h, trib, sd, 7, win=wn_, snow=(L["snow"], L["snow"]))
        if not a_.kit: continue
        m_ = a_.solve(1.0); worst = (0.0, "")
        for cut, q_ in zip(a_.cuts["S"], a_.line(m_.x)["S"]):
            if a_.width(cut) > 2 * p["rib"]["leaf_in"] * IN + 1e-9: continue
            d_ = (cut[3][0] - cut[2][0], cut[3][1] - cut[2][1]); n_ = math.hypot(*d_); T_ = abs(q_[2] * d_[0] + q_[3] * d_[1]) / n_; N_ = abs(q_[2] * d_[1] - q_[3] * d_[0]) / n_
            worst = max(worst, (T_ / N_, f"bed under course {cut[1]}" if cut[0] == "h" else "ring joint"))
        add("Stone", f"{nm} rib: sliding where it meets the wall, no steel", worst[0], mu / 1.5, "-", f"Shear over normal force at the {worst[1]}, the worst of the level springer beds and ring joints, on the line of least thrust ({m_.x[0]:.0f} kN) with full snow; friction {mu}, factor 1.5")
    # ---- foundation
    for nm, trib, sd, wn_, base in (("Wing pier", wb, wd, .35, h.tw + wd), ("Hall pier", hb, p["pier"]["hall_depth"], .6, h.tw + p["pier"]["hall_depth"])):
        a_ = Arch(h, trib, sd, 7, win=wn_, snow=(L["snow"], L["snow"])); g, sol = a_.gsf(); b_ = a_.line(sol.x)["S"][-1]
        edge = (base + b_[0] + 1.0) * FT
        add("Foundation", f"{nm} bearing on rock, no steel", b_[3] / (2 * edge * p["footing"]["pier_width"] * FT), p["rock_bearing_kpa"], "kPa", "Effective-width method, presumptive rock value")
        add("Foundation", f"{nm} sliding", b_[2], p["friction"]["stone_rock"] * b_[3] / 1.5, "kN", "Friction 0.6, factor 1.5")
    lw = (h.ts * 23 * (h.z_plank(0) + 16) + h.tg * 26.5 * (h.z_plank(0) + 16)) * FT ** 2 + L["roof_dead"] * 4 * FT
    add("Foundation", "Ring wall bearing on rock", lw / (p["footing"]["wall_width"] * FT), p["rock_bearing_kpa"], "kPa", "Full height, no openings")
    # ---- seismic with stone walls only
    q_ = quantities(h); W = (q_["sandstone_walls"] + q_["ribs"] + q_["planks"]) * FT ** 3 * 23 + (q_["roof_granite"] + q_["wall_granite"] + q_["pier_granite"]) * FT ** 3 * 26.5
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
    for nm, trib, sd, wn_ in (("wing", wb, wd, .35), ("hall", hb, p["pier"]["hall_depth"], .6)):
        lo, hi = 0.0, 0.6
        for _ in range(9):
            m = (lo + hi) / 2
            if Arch(h, trib, sd, 7, win=wn_, ah=m).solve(1.0).status == 0: lo = m
            else: hi = m
        add("Seismic", f"N-S, {nm} rib alone, no steel (acceleration)", p["climate"]["Sa02"] / 1.5, lo, "g", "Static push at which the thrust line leaves the stone; gables and cross walls ignored; demand Sa/1.5")
    # ---- envelope
    for nm, k, sn in (("Roof", "roof", math.sin(h.pitch)), ("Wall", "wall", 1.0)):
        u = p["stone_unit"][k]
        add("Water", f"{nm} joint: water pushed up by gust vs upstand", L["gust"] / 9.81 * 1000, u["lap"] * 25.4 * sn, "mm", "Full gust across an unvented joint; the real joint is open and pressure-equalized")
        add("Water", f"{nm} joint: capillary rise vs upstand", 2 * 0.0728 / (9810 * u["gap"] * IN) * 1000, u["lap"] * 25.4 * sn, "mm", "Gap too wide for capillary climb")
        for y, lab in ((p["weathering"]["design"], "design"), (p["weathering"]["upper"], "upper")):
            e = y * p["weathering"]["years"] / 1000
            if k == "wall" and lab == "upper": continue
            add("Durability", f"{nm} lip after 10,000 years, {lab} rate ({y} mm/ka)", e, min(u["lip"], u["side_lip"] - u["rib"] - u["gap"]) * 25.4, "mm", "Loss must stay less than the thinnest stone cover: the lip, or the stone in front of the side joint (baffle kerf on walls, sawn gutter on the roof)")
        bar = (u["rib"] + u["gap"] + u["groove_d"]) * 25.4
        if k == "roof":
            add("Water", "Roof side joint: gust head vs depth of the sawn gutter", 0.25 * L["gust"] / 9.81 * 1000, bar * math.cos(h.pitch), "mm", "ASSUMES 75% pressure equalization through the open joint; confirm by mock-up spray test")
    u = p["stone_unit"]["wall"]
    add("Durability", "Wall lip at upper rate, reduced by sheltering", 0.5 * 250, (u["side_lip"] - u["rib"] - u["gap"]) * 25.4, "mm", "ASSUMES vertical sheltered faces lose half the horizontal rate")
    dT = p["climate"]["t_max"] + 30 - p["climate"]["t_min"]
    add("Durability", "Granite block thermal movement vs joint gap", gr["alpha"] * u["width"] * 25.4 * dT, u["gap"] * 25.4, "mm", f"{u['width']:g} in block, {dT} C range including sun heating")
    # ---- thermal (owner, 2026-12-18): the hall and rec room outer walls carry an insulated lining faced in sandstone slips; their cross walls stay bare
    t = exposed_stone(h); w = t["wall"]; j = t["corner"]; r = t["roof"]
    add("Thermal", f"Lined outer wall (hall, rec room) at {t['t_out']} C, U {w['U']:.2f} W/m2K: winter indoor RH vs condensation on the slip face", 100 * t["rh_in"], 100 * w["rh_max"], "%", f"Steady state, Rsi {t['Rsi']}; face {w['t_si']:.1f} C ({w['t_si_still']:.1f} C where air is still: {100 * w['rh_max_still']:.0f}%). Bare it was U {w['U_bare']:.2f}, face {w['t_si_bare']:.1f} C")
    add("Thermal", f"Lined outer wall: winter indoor RH vs interstitial condensation (Glaser) at {t['t_out']} C", 100 * t["rh_in"], 100 * w["rh_glaser"], "%", f"Highest indoor RH with no condensation anywhere in the build-up; cellular glass sd {w['sd_cg']:g} m (vapour tight), outdoor 90% RH; above it {w['g_60']:.1f} g/m2 a month at 60%")
    add("Thermal", f"Bare cross wall past the lining's {j['ret_ft']:g} ft corner return (2-D plan) at {t['t_out']} C: winter indoor RH vs condensation", 100 * t["rh_in"], 100 * j["rh_max"], "%", f"Finite-volume plan section, Rsi {t['Rsi']}: coldest face {j['t_si']:.1f} C ({j['at']}), 1D wall {j['t_far']:.1f} C; granite left out. With no return {j['bare']['t_si']:.1f} C ({100 * j['bare']['rh_max']:.0f}%)")
    add("Thermal", f"Same, where air is still (corners, behind furniture) at {t['t_out']} C: winter indoor RH vs condensation", 100 * t["rh_in"], 100 * j["rh_max_still"], "%", f"Rsi {t['Rsi_still']}: coldest face {j['t_si_still']:.1f} C ({j['at_still']}). With no return {j['bare']['t_si_still']:.1f} C ({100 * j['bare']['rh_max_still']:.0f}%); {j['ret_min_ft']:g} ft would do")
    add("Thermal", f"Return on the {j['jamb']['ft']:.1f} ft pier by the hall's east arch, still air at {t['t_out']} C: winter indoor RH vs condensation", 100 * t["rh_in"], 100 * j["jamb"]["rh_max_still"], "%", f"Return to the arch jamb, the jamb face bare: coldest {j['jamb']['t_si_still']:.1f} C ({j['jamb']['t_si']:.1f} C at Rsi {t['Rsi']})")
    add("Thermal", f"Attic roof planks (bare, not insulated: the attic's design everywhere) at {t['t_out']} C: winter indoor RH vs condensation", 100 * t["rh_in"], 100 * r["rh_max"], "%", f"U {r['U']:.2f}; plank face {r['t_si']:.1f} C (Rsi {t['Rsi_up']}); cavity taken as unventilated")
    add("Thermal", f"Attic roof planks where air is still, at {t['t_out']} C: cold-snap indoor RH (at {t['t_snap']} C and below) vs condensation", 100 * t["rh_snap"], 100 * r["rh_max_still"], "%", f"Plank face {r['t_si_still']:.1f} C (Rsi {t['Rsi_still']}); {100 * t['rh_in']:.0f}% holds down to {r['t_out_rh']:.0f} C outdoors, then the humidistat steps to {100 * t['rh_snap']:.0f}%")
    # ---- rain reach on the big window
    r = p["roof"]; drip_y = h.tw + p["pier"]["hall_depth"] + r["overhang"]; zd = h.z_plank(-drip_y)
    g = h.lv["grade"]; add("Water", "Big window: rain at 45 degrees, highest wet point vs sill (above grade)", h.wet_height(1, 6.5) - g, h.glass["z0"] - g, "ft", "Straight-line rain past the drip edge")
    return C


def es(t):
    """Saturation vapour pressure (Pa) over water, or over ice below 0 C (Magnus, as EN ISO 13788)."""
    return 611.2 * math.exp(17.62 * t / (243.12 + t)) if t >= 0 else 611.2 * math.exp(22.46 * t / (272.62 + t))


def lining_layers(h):
    """The insulated lining of the hall and rec room outer walls, then the sandstone wall, room side out: [(name, thickness m, k W/mK, sd m)]."""
    c = h.p["thermal"]; L = c["lining"]; lay = lambda n, q: (n, q[0] * IN, q[1], L["sd_cg"] if q[2] is None else q[0] * IN * q[2])
    return [lay("sandstone slip", L["slip"]), lay("lime collar", L["collar"]), lay("cellular glass", L["cg"]), lay("lime render", L["render"]), ("sandstone wall", h.ts * FT, c["k_sandstone"], h.ts * FT * c["mu_sandstone"])]


def glaser(h, rh_in, t_out=None, rh_out=.9):
    """Steady Glaser profile through the lined wall (EN ISO 13788 method, one month at constant conditions): interfaces [(name, t C, p Pa, psat Pa)] and the
    condensate (g/m2 a month): the vapour line is the lower convex hull of psat between the indoor and outdoor pressures, plotted against sd."""
    c = h.p["thermal"]; ti = c["t_in"]; to = h.p["climate"]["t_min"] if t_out is None else t_out; L = lining_layers(h); Rt = c["Rsi"] + sum(d / k for _, d, k, _ in L) + c["Rse"]
    t, sd, pts = ti - (ti - to) * c["Rsi"] / Rt, 0.0, []
    for n, d, k, s in L: pts.append((sd, t, n)); t -= (ti - to) * d / k / Rt; sd += s
    pts.append((sd, t, "outer face")); P = [(0.0, rh_in * es(ti))] + [(s_, es(t_)) for s_, t_, _ in pts] + [(sd + 1e-6, rh_out * es(to))]; H = []
    for q in P:
        while len(H) >= 2 and (H[-1][0] - H[-2][0]) * (q[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (q[0] - H[-2][0]) <= 0: H.pop()
        H.append(q)
    g = sum(2e-10 * ((a[1] - b[1]) / (b[0] - a[0]) - (b[1] - c_[1]) / (c_[0] - b[0])) for a, b, c_ in zip(H, H[1:], H[2:])) * 86400 * 30 * 1000
    pv = lambda s_: float(__import__("numpy").interp(s_, [q[0] for q in H], [q[1] for q in H]))
    return [(n, t_, pv(s_), es(t_)) for s_, t_, n in pts], g


_JC = {}


def junction(h, rsi, ret=0.0, d_r=None, jamb=None, step=.004):
    """Coldest room surface where a bare 2 ft sandstone cross wall meets a lined outer wall: steady 2-D finite volumes on a plan section (granite left
    out, as for the 1-D wall). Hall side lined (lining_layers), wing side with the framed lining (R_lining) and an uninsulated finish zone on the
    cross wall's wing face (R_finish). ret: the lining returns this far (m) along the cross wall from the outer wall's slip face, d_r (m, default the
    finish zone) thick, its layers wrapping the corner as L's (render on the stone, cellular glass, collar, slip). jamb: the cross wall stops this far
    (m) from the slip face (an arch in it: its jamb face bare, to the room on both sides). Returns (coldest hall-side face C, face of the plain lined
    wall far from it C, where the coldest face is: "corner", "return", "stone")."""
    import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
    c = h.p["thermal"]; d_r = h.fin * FT if d_r is None else d_r; key = (rsi, ret, d_r, jamb, step, repr(c), h.ts, h.fin, h.p["climate"]["t_min"])
    if key in _JC: return _JC[key]
    ti, to = c["t_in"], h.p["climate"]["t_min"]; cw, ts, fin = h.p["plan"]["cross_wall"] * FT, h.ts * FT, h.fin * FT; L = lining_layers(h)[:-1]; dr = d_r if ret > 0 else 0.0
    xs = np.arange(-cw - 1.0, 1.6, step) + step / 2; ys = np.arange(-fin - ret - 1.6, ts, step) + step / 2; X, Y = np.meshgrid(xs, ys, indexing="ij"); K = np.zeros(X.shape)
    K[Y > 0] = c["k_sandstone"]; K[(X > -cw) & (X < 0) & (Y > (-1e9 if jamb is None else -fin - jamb))] = c["k_sandstone"]; K[(X < -cw) & (Y < 0) & (Y >= -fin)] = fin / c["R_lining"]
    LN = (X > 0) & (Y < 0) & ((Y >= -fin) | ((X < dr) & (Y >= -fin - ret))); dep = np.minimum(np.maximum(dr - X, Y + fin), Y + fin + ret); ds = np.where(X < dr, np.minimum(X, -Y), -Y)    # depth from the slip faces (return end slipped too), from the stone
    K[LN] = L[2][2]; K[LN & (dep < L[0][1] + L[1][1])] = L[1][2]; K[LN & (dep < L[0][1])] = L[0][2]; K[LN & (ds < L[3][1])] = L[3][2]   # slip, collar, cellular glass, render
    s = K > 0; idx = np.full(X.shape, -1); idx[s] = np.arange(s.sum()); n = int(s.sum()); dg = np.zeros(n); b = np.zeros(n); R_, C_, V_ = [], [], []; F = []
    for di, dj in ((1, 0), (0, 1)):
        I, J_ = np.nonzero(s[:X.shape[0] - di, :X.shape[1] - dj] & s[di:, dj:]); g = 1 / (step / 2 / K[I, J_] + step / 2 / K[I + di, J_ + dj]); a, e = idx[I, J_], idx[I + di, J_ + dj]
        R_ += [a, e]; C_ += [e, a]; V_ += [-g, -g]; np.add.at(dg, a, g); np.add.at(dg, e, g)
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        I, J_ = np.nonzero(s); II, JJ = I + di, J_ + dj; out = (II < 0) | (II >= X.shape[0]) | (JJ < 0) | (JJ >= X.shape[1]); air = ~out; air[air] = ~s[II[air], JJ[air]]
        wing = (X[I, J_] < -cw / 2) & (di == -1); Ra = np.where(wing, rsi + c["R_finish"], rsi)[air]; g = 1 / (step / 2 / K[I, J_][air] + Ra); a = idx[I, J_][air]; np.add.at(dg, a, g); np.add.at(b, a, g * ti)
        F.append((I[air], J_[air], Ra, ~wing[air] & (X[I, J_][air] > -cw + step)))
        ex = out & (JJ >= X.shape[1]); g = 1 / (step / 2 / K[I, J_][ex] + c["Rse"]); a = idx[I, J_][ex]; np.add.at(dg, a, g); np.add.at(b, a, g * to)
    T = np.zeros(X.shape); T[s] = sl.spsolve((sp.csr_matrix((np.concatenate(V_), (np.concatenate(R_), np.concatenate(C_))), shape=(n, n)) + sp.diags(dg)).tocsc(), b)
    S = np.concatenate([np.c_[X[I, J_], Y[I, J_], T[I, J_] - (T[I, J_] - ti) * (step / 2 / K[I, J_]) / (step / 2 / K[I, J_] + Ra)][hl] for I, J_, Ra, hl in F]); k = int(S[:, 2].argmin())
    x, y = S[k, :2]; at = "corner" if y > -fin - step and x < dr + step else "return" if x > step / 2 and y > -fin - ret - step else "stone"
    _JC[key] = (float(S[k, 2]), float(S[S[:, 0] > 1.4, 2].min()), at); return _JC[key]


def exposed_stone(h, area_ft2=0.0):
    """Thermal state of the hall and rec room (owner, 2026-12-18) at the design low. wall: the lined outer wall (U with the anchors through the boards,
    ISO 6946 Annex F, and the support angle brackets; slip face temperature and the indoor RH that just condenses on it, plain and where air is still;
    the bare wall it replaced; Glaser). corner: the bare cross walls where they meet it (junction()), past the lining's corner returns (return_ft),
    with bare: the same with no return, jamb: the return on the pier between the hall's south-east corner and the east arch, ret_min_ft: the shortest
    return (0.25 ft steps) that keeps rh_in in still air. roof: the attic's bare roof planks, not insulated, the attic's design everywhere (granite and
    the unventilated drained cavity counted); t_out_rh: the outdoor temperature below which still air on them condenses at rh_in. extra_W: design heat
    loss over area_ft2 against the framed wing lining."""
    c = h.p["thermal"]; L = c["lining"]; to, ti = h.p["climate"]["t_min"], c["t_in"]; Rw = h.ts * FT / c["k_sandstone"]; Ly = lining_layers(h)
    tsi = lambda U, rsi: ti - (ti - to) * rsi / (1 / U - c["Rsi"] + rsi); rh = lambda t: es(t) / es(ti)     # U is taken with Rsi; rsi replaces it
    R0 = c["Rsi"] + sum(d / k for _, d, k, _ in Ly) + c["Rse"]; an = L["anchor"]; d_cg = L["cg"][0] * IN
    dUf = .8 * an["k"] * an["per_m2"] * math.pi * (an["d_mm"] / 2000) ** 2 / d_cg; dUa = L["angle"]["chi"] / L["angle"]["at_m"] / (14 * FT); U = 1 / R0 + dUf + dUa
    Ub = 1 / (c["Rsi"] + Rw + c["Rse"]); Ul = 1 / (c["Rsi"] + c["R_lining"] + Rw + c["Rse"])
    lo, hi = 0.0, 1.0
    for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if glaser(h, m)[1] <= 1e-9 else (lo, m)
    wall = dict(U=U, U0=1 / R0, dU_anchor=dUf, dU_angle=dUa, U_bare=Ub, U_framed=Ul, t_si=tsi(U, c["Rsi"]), t_si_still=tsi(U, c["Rsi_still"]), t_si_bare=tsi(Ub, c["Rsi"]), t_si_bare_still=tsi(Ub, c["Rsi_still"]),
                rh_max=rh(tsi(U, c["Rsi"])), rh_max_still=rh(tsi(U, c["Rsi_still"])), rh_max_bare=rh(tsi(Ub, c["Rsi"])), rh_glaser=lo, g_60=glaser(h, .6)[1], sd_cg=L["sd_cg"], layers=Ly, profile=glaser(h, c["rh_winter"])[0],
                thick_in=sum(d for _, d, _, _ in Ly[:-1]) / IN)
    Lr = L["return_ft"] * FT; o = next(o for o in h.openings if o.kind == "arch" and o.wall == "CE"); jb = (o.c - o.w / 2 - h.fin) * FT     # pier: slip face to arch jamb
    (a0, far, _), (b0, _, _) = junction(h, c["Rsi"]), junction(h, c["Rsi_still"]); (a, _, at), (b, _, bt) = junction(h, c["Rsi"], Lr), junction(h, c["Rsi_still"], Lr)
    (aj, _, _), (bj, _, _) = junction(h, c["Rsi"], Lr, None, jb), junction(h, c["Rsi_still"], Lr, None, jb)
    rmin = next((k / 4 for k in range(0, 13) if rh(junction(h, c["Rsi_still"], k / 4 * FT)[0]) >= c["rh_winter"]), None)
    corner = dict(ret_ft=L["return_ft"], t_si=a, t_far=far, t_si_still=b, at=at, at_still=bt, rh_max=rh(a), rh_max_still=rh(b), ret_min_ft=rmin,
                  bare=dict(t_si=a0, t_si_still=b0, rh_max=rh(a0), rh_max_still=rh(b0)), jamb=dict(ft=jb / FT, t_si=aj, t_si_still=bj, rh_max=rh(aj), rh_max_still=rh(bj)))
    r = h.p["roof"]; Rr = r.get("plank_hall_in", r["plank_in"]) * IN / c["k_sandstone"] + c["R_cavity"] + r["granite_in"] * IN / c["k_granite"] + c["Rse"]; Ur = 1 / (c["Rsi_up"] + Rr)
    tr, trs = ti - (ti - to) * c["Rsi_up"] / (c["Rsi_up"] + Rr), ti - (ti - to) * c["Rsi_still"] / (c["Rsi_still"] + Rr)
    lo, hi = to, ti                                                              # outdoor temperature at which still air on the planks just condenses at rh_in
    for _ in range(40): m = (lo + hi) / 2; lo, hi = (lo, m) if rh(ti - (ti - m) * c["Rsi_still"] / (c["Rsi_still"] + Rr)) >= c["rh_winter"] else (m, hi)
    roof = dict(U=Ur, t_si=tr, t_si_still=trs, rh_max=rh(tr), rh_max_still=rh(trs), t_out_rh=hi)
    return dict(t_out=to, Rsi=c["Rsi"], Rsi_still=c["Rsi_still"], Rsi_up=c["Rsi_up"], rh_in=c["rh_winter"], rh_snap=c["rh_coldsnap"], t_snap=c["t_coldsnap"], wall=wall, corner=corner, roof=roof,
                U=U, U_lined=Ul, extra_W=(U - Ul) * area_ft2 * FT * FT * (ti - to))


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
