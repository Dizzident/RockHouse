"""Member, envelope, foundation and durability checks. Each returns rows: demand vs capacity with its basis."""
import math
from dataclasses import dataclass
from ..model import House, FT
from ..stone import granite_weights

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
    cs = math.cos(h.pitch)
    plank = r["plank_in"] * IN * m["sandstone"]["gamma"] / cs
    gw = granite_weights(h); line = lambda cuft_ft: cuft_ft * FT ** 2 * m["granite"]["gamma"]           # kN per metre run
    gran = r["granite_in"] * IN * m["granite"]["gamma"] / cs * gw["roof_factor"]                         # true blocks: keys and noses included
    S = 0.8 * c["Ss"] + c["Sr"]                  # Cb 0.8; slope reduction conservatively ignored (Cs = 1)
    return dict(plank=plank, granite=gran, roof_dead=plank + gran, snow=S, roof_factored=1.25 * (plank + gran) + 1.5 * S,
                ridge_line=line(gw["ridge"]), eave_line=line(gw["eave"]), gust=1.4 * c["q50"] * 2.0)


def quantities(h):
    """Stone volumes (ft3), gross of pockets, net of openings."""
    L, D, s, t = h.L, h.D, h.ts, h.tw
    cs = math.cos(h.pitch); r = h.p["roof"]
    base = h.lv["basement"] - h.p["footing"]["thickness"]; g0 = h.lv["rock"]
    area = {"S": 0, "N": 0}
    for o in h.openings:
        if o.wall in area: area[o.wall] += o.w * o.h
    zr = h.z_plank(0)
    ring_s = sum((L + 2 * s) * s * (zr - base) - area[k] * s for k in "SN")
    gable_poly = D * (zr - base) + D / 2 * (h.z_plank(D / 2) - zr)
    ring_s += 2 * s * gable_poly
    cw = h.p["plan"]["cross_wall"]; arch = next(o for o in h.openings if o.kind == "arch")
    cross = 2 * cw * gable_poly - cw * arch.w * arch.h * .9 - sum(cw * o.w * o.h for o in h.openings if o.kind == "xdoor")
    n = 200; rib = 0
    for i in range(n):
        y = (i + .5) * D / n; rib += (h.z_plank(y) - h.rib_intrados(y)) * D / n
    ribs = rib * 2 * h.p["rib"]["leaf_in"] / 12 * len(h.frames)
    roofA = sum((x1 - x0) * ((D / 2 - ys) + (yn - D / 2)) / cs for x0, x1, ys, yn in h.roof_zones)
    planks = roofA * r["plank_in"] / 12; gw = granite_weights(h)
    run_ = sum(x1 - x0 for x0, x1, *_ in h.roof_zones); rg = roofA * r["granite_in"] / 12 * gw["roof_factor"] + run_ * (gw["ridge"] + 2 * gw["eave"]) + 4 * (D / 2 + 12.5) / cs * gw["verge"]
    wall_g = sum((L + 2 * t) * h.tg * (zr - 2 - h.lv["basement"]) - area[k] * h.tg for k in "SN") + 2 * h.tg * (gable_poly + 2 * s * (zr - base))
    wall_g *= gw["wall_factor"]
    pier = 0
    for g, side, x0, x1, yi, yo in h.piers:
        o = abs(yo - yi); y1 = h.tw; avg = h.z_plank(-(y1 + o / 2)); pier += (x1 - x0) * o * (avg - g0)
    return dict(sandstone_walls=ring_s + cross, ribs=ribs, planks=planks, roof_granite=rg, wall_granite=wall_g, pier_granite=pier, roof_area=roofA)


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
    # H gallery: edge girders run from the south wall to the bridge and cantilever to the north tips; the two bridge girders
    # span wall to wall across the hall and pick the gallery girders up 6.7 ft in from each cross wall.
    by = h.D / 2 - 2.75; tip = h.D / 2 + h.GALLERY_TIP; gl = by + .9; ov = tip - by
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
    for nm, c_c in ((f"wings, {h.bay('wing'):g} ft", h.bay("wing")), (f"hall, {h.bay('hall'):g} ft", h.bay("hall"))):
        sp = (c_c - 1.5) * FT; wn = (L["roof_dead"] + L["snow"]) * math.cos(h.pitch) ** 2; t = p["roof"]["plank_in"] * IN
        add("Stone", f"Roof plank bending, {nm}", wn * sp ** 2 / 8 / (t * t / 6) / 1000, lt * ss["mor"], "MPa", "Service load; tension limited to 20% of MOR for long-term crack growth")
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
    rib = 2 * p["rib"]["leaf_in"] * IN; worst = 0
    for (kind, v, I, O), q_ in zip(a_.cuts["S"], ln):
        Ls = math.dist(I, O) * FT; e = min(q_[4], 1 - q_[4]); F = math.hypot(q_[2], q_[3]); wdt = rib if kind == "v" else p["pier"]["width"] * FT
        worst = max(worst, F / (2 * e * Ls * wdt) / 1000)
    add("Stone", "Peak compression in rib and pier, no steel", worst, 0.1 * ss["fc"], "MPa", "Uniform block about thrust line; limit 10% of f'c")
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
            add("Durability", f"{nm} lip after 10,000 years, {lab} rate ({y} mm/ka)", e, min(u["lip"], u["side_lip"] - u["rib"] - u["gap"]) * 25.4, "mm", "Loss must stay less than the thinnest lip cover (side lap over its water-stop rib)")
        bar = (u["rib"] + u["gap"] + u["groove_d"]) * 25.4
        if k == "roof":
            add("Water", "Roof side joint: gust head vs water-stop rib", 0.25 * L["gust"] / 9.81 * 1000, bar * math.cos(h.pitch), "mm", "ASSUMES 75% pressure equalization through the open joint; confirm by mock-up spray test")
    u = p["stone_unit"]["wall"]
    add("Durability", "Wall lip at upper rate, reduced by sheltering", 0.5 * 250, (u["side_lip"] - u["rib"] - u["gap"]) * 25.4, "mm", "ASSUMES vertical sheltered faces lose half the horizontal rate")
    dT = p["climate"]["t_max"] + 30 - p["climate"]["t_min"]
    add("Durability", "Granite block thermal movement vs joint gap", gr["alpha"] * u["width"] * 25.4 * dT, u["gap"] * 25.4, "mm", f"54 in block, {dT} C range including sun heating")
    # ---- rain reach on the big window
    r = p["roof"]; drip_y = h.tw + p["pier"]["hall_depth"] + r["overhang"]; zd = h.z_plank(-drip_y)
    g = h.lv["grade"]; add("Water", "Big window: rain at 45 degrees, highest wet point vs sill (above grade)", h.wet_height(1, 6.5) - g, h.glass["z0"] - g, "ft", "Straight-line rain past the drip edge")
    return C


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
