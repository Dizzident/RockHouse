"""The floating-fins spirals: how each fin's weight and the people on it reach the rock (2026-12-23; the review of 2026-12-22 found the crown ring's spokes
yielding under the stair's own weight). A fin is taken as pinned at the newel's clamp and hung at its two outer corners; each corner's load climbs its rod
to the crown ring, or, where the rod stops at a step-off, to the floor or approach fin that caps it, which stands on a seat on the well's curb.
Units: model in feet, results in kN, m, MPa."""
import math
from ..heater import RHO

FT, G = 0.3048, 9.81; LIVE = 2.4; LIVE_POINT = 1.3; GUARD = .75; STEEL = 77.0; GLASS_T, GLASS_KN = .0215, 25.0      # kPa and kN on a step, kN/m at the rail (OBC part 4, ASSUMED); glass helix 21.5 mm laminated


def model(h):
    """(fin geometry and loads, the rods' lines) of one spiral: {tip loads, seats, ring}, dead and live apart."""
    from ..model import spiral_fins
    s = h.stairs[0]; F = spiral_fins(s); th = math.radians(360 / s["per_turn"]); n = s["per_turn"]; r0, rr = (s["post"] + .02) * FT, s["rod_r"] * FT; t = s["fin"] * FT; out = []; per = []
    for f in F:
        ro = (s["r"] if f["kind"] == "tread" else s["well"] - .09) * FT; a = th + math.radians(s["lap"]); sec = lambda ang: ang * (ro ** 2 - r0 ** 2) / 2; cg = 2 / 3 * (ro ** 3 - r0 ** 3) / (ro ** 2 - r0 ** 2)
        W = sec(a) * t * RHO["granite"] * G / 1000; gl = GLASS_T * GLASS_KN * th * s["glass_r"] * FT * 1.35 if f["kind"] == "tread" else 0.0        # the helix: 3 ft over the nosing and 1.3 ft below it
        lever = (cg - r0) / (rr - r0); per.append(dict(dead=W * lever + gl * (s["glass_r"] * FT - r0) / (rr - r0), live=LIVE * sec(th) * lever, W=W + gl, L=LIVE * sec(th)))
    Z = {k: h.lv[k] for k in s["levels"]}; ring = [[0., 0.] for _ in range(n)]; seat = {}; rod = 0.0
    lines = [[] for _ in range(n)]                                             # line j passes the front corner of fin k = j + 1 (mod n) and the back corner of the fin before
    for i, f in enumerate(F): lines[i % n].append(i); lines[(i + 1) % n].append(i)
    cut = lambda za, zb: any(za < Z[lv] + 7.25 and zb > Z[lv] + s["rise"] for lv in s["levels"][1:])
    caps = {i for i, f in enumerate(F) if f["kind"] in ("floor", "approach", "top")}
    for j, L in enumerate(lines):
        L.sort(key=lambda i: F[i]["z"]); run = [0., 0.]
        for q, i in enumerate(L):
            run[0] += per[i]["dead"] / 2; run[1] += per[i]["live"] / 2; rod = max(rod, 1.25 * run[0] + 1.5 * run[1]); zt = F[L[q + 1]]["z"] - s["fin"] if q + 1 < len(L) else s["ring_z"]
            if i in caps and cut(F[i]["z"], zt) and (q + 1 == len(L) or L[q + 1] != i + 1):
                S = seat.setdefault(i, [0., 0.]); S[0] += run[0]; S[1] += run[1]; run = [0., 0.]
        ring[j] = run
    return dict(s=s, F=F, per=per, ring=ring, seat=seat, rod=rod, caps=caps, th=th, r0=r0, rr=rr, t=t)


def run(h):
    m = model(h); s = m["s"]; per = m["per"]; f = lambda q: 1.25 * q[0] + 1.5 * q[1]; sp = s["spoke"]; R = {}; Fy = h.p["materials"]["steel"]["Fy"] * 1e3; E = h.p["materials"]["steel"]["E"] * 1e3
    D = sum(p["dead"] for p in per); L = sum(p["live"] for p in per); arm = m["rr"] - s["post"] * FT; w, d, d1 = (sp[k] * FT for k in ("w", "root", "tip"))
    P = 1.25 * D / 4 + 1.5 * L / 4                                              # safe: every tip hung from the ring, none on the seats (a seat left loose)
    R["spoke"] = dict(share_dead=D / 4, factored=P, M=P * arm, Mr=.9 * w * d * d / 4 * Fy, V=P / (w * d1) / 1000)
    n = 200; I = lambda x: w * (d + (d1 - d) * x / arm) ** 3 / 12; dfl = lambda p: sum(p * (arm - x) ** 2 / (E * I(x)) * arm / n for x in ((i + .5) * arm / n for i in range(n)))
    R["spoke"] |= dict(sag_dead=dfl(D / 4) * 1000, sag_live=dfl(L / 4) * 1000, limit=2 * arm / 360 * 1000)
    b = .2 * FT; dr = .25 * FT; a = m["rr"] * math.pi / 2; q = P * 4 / (2 * math.pi * m["rr"]); R["ring"] = dict(M=q * a * a / 12, Mr=.9 * b * dr * dr / 4 * Fy, T=q * a * a / 12 * .5)     # quarter arc built in at the spokes
    seats = {i: f(v) for i, v in m["seat"].items()}; top = max(seats.values()); Ar = math.pi * (s["rod"] * FT) ** 2
    R["rod"] = dict(N=m["rod"], Nr=.75 * .6 * .75 * Ar * 620e3, ring=max(f(v) for v in m["ring"]))              # threaded: 0.75 of the area, 0.6 Fu, phi 0.75 (safe)
    # a capping fin: rods at the rod circle, seat at the well's edge, clamp at the newel
    i = max(m["seat"], key=lambda k: m["seat"][k][0]); Ls = (s["seat"] + s["well"]) / 2 * FT - m["r0"]; x = m["rr"] - m["r0"]; bw = m["th"] * m["rr"] * .9; S_ = bw * m["t"] ** 2 / 6; mor = h.p["materials"]["granite"]["mor"]
    Mcap = lambda v: max(v * (Ls - x) / Ls * x, 0.0); own = per[i]["W"] * Ls / 8
    R["cap"] = dict(sustained=(Mcap(m["seat"][i][0] - per[i]["dead"]) + own) / S_ / 1000, limit=.2 * mor, factored=(Mcap(seats[i]) + 1.25 * own) / S_ / 1000, mor=mor, seats=len(seats), worst=top, second=[sum(v[q] for j, v in m["seat"].items() if abs(m["F"][j]["z"] - h.lv["second"]) < 1) for q in (0, 1)], by_floor={k: round(sum(v for j, v in seats.items() if abs(m["F"][j]["z"] - h.lv[k]) < 1), 1) for k in s["levels"][1:]})
    # one step with a person on it; the rail's push at a fin's end
    sec = m["th"] * (m["r0"] + m["rr"]) / 2; Lf = m["rr"] - m["r0"]; Mt = (1.25 * per[5]["W"] + 1.5 * max(per[5]["L"], LIVE_POINT)) * Lf / 6; R["step"] = dict(stress=Mt / (sec * m["t"] ** 2 / 6) / 1000, rail=1.5 * GUARD * m["th"] * m["rr"] * (s["guard"] * FT + m["t"]) / (m["th"] * m["rr"] * m["t"] ** 2 / 6) / 1000, limit=mor / 3)
    # newel: all of it on one post, held sideways by the seated fins at each floor
    dn = 2 * s["post"] * FT; A = math.pi * dn ** 2 / 4; In = math.pi * dn ** 4 / 64; Ht = (s["ring_z"] - s["z0"]) * FT; W = sum(p["W"] for p in per) + A * STEEL * Ht + 2 * math.pi * m["rr"] * b * dr * STEEL + 4 * arm * w * (d + d1) / 2 * STEEL; Lv = sum(p["L"] for p in per); N = 1.25 * W + 1.5 * Lv
    def Cr(K): lam = K / (dn / 4) * math.sqrt(Fy / (math.pi ** 2 * E)); return .9 * A * Fy * (1 + lam ** (2 * 1.34)) ** (-1 / 1.34)
    st = (h.lv["second"] - h.lv["main"]) * FT; half = 1.5 * Lv / 2 / 3 * (m["rr"] * .6)                                         # a storey's live load on one half of the stair only
    sa = h.p["climate"]["Sa02"]; us = (W + .25 * Lv) / Ht; Me = us * sa * st * st / 8
    R["newel"] = dict(N=N, Cr=Cr(st), Cr_free=Cr(Ht), M=half + Me, Mr=.9 * dn ** 3 / 6 * Fy, util=N / Cr(st) + (half + Me) / (.9 * dn ** 3 / 6 * Fy), W=W, hz=(math.pi / 2) * math.sqrt(E * In * G / ((W + .2 * Lv) / Ht * st ** 4)), top_mm=(GUARD * 1.0 * ((s["ring_z"] - h.lv["attic"]) * FT) ** 2 * ((s["ring_z"] - h.lv["attic"]) * FT + st) / 3 / (E * In)) * 1000,
                      floor_kN=us * sa * st)
    side = h.p["footing"].get("newel_pad", 2.5) * FT; R["pad"] = dict(kPa=(W + Lv) / side ** 2, side=side / FT, limit=h.p["rock_bearing_kpa"])
    # steel for the bill: spokes, ring, seats (12 mm plate brackets), both stairs; the newel, rods and clamps are in the stair's own line
    R["steel_t"] = 2 * (A * Ht + 4 * arm * w * (d + d1) / 2 + 2 * math.pi * m["rr"] * b * dr + s["n"] * 2.2e-4 + 13 * Ar * Ht) * 7.8; R["extra_t"] = 2 * (4 * arm * (w * (d + d1) / 2 - .0762 * .0518) + 6 * .003) * 7.8
    R["loads"] = dict(dead=D, live=L, total=W)
    return R


def checks(h, add):
    R = run(h); s, r, k, c, t, n, p = (R[q] for q in ("spoke", "ring", "rod", "cap", "step", "newel", "pad")); cb = "2205, phi 0.9"
    add("Stairs", "Spiral crown ring's spoke: bending at the newel", s["M"], s["Mr"], "kNm", f"{R['loads']['dead']:.0f} kN dead and {R['loads']['live']:.0f} kN live at the fin tips, all on 4 spokes (no help from the seats): {s['factored']:.0f} kN each, factored; {cb}")
    add("Stairs", "Spiral crown ring's spoke: live deflection", s["sag_live"], s["limit"], "mm", f"2L/360; {s['sag_dead']:.1f} mm more under dead load, taken out by the rods' nuts")
    add("Stairs", "Spiral crown ring: bending between spokes", r["M"], r["Mr"], "kNm", "A quarter ring built in at the spokes; " + cb)
    add("Stairs", "Spiral rod: tension", k["N"], k["Nr"], "kN", "5/8 in threaded 2205, the most loaded line")
    add("Stairs", "Fin that caps the cut rods: bending in the granite, sustained", c["sustained"], c["limit"], "MPa", f"{c['seats']} floor and approach fins on seats; up to {c['worst']:.0f} kN factored on a seat; 20% MOR")
    add("Stairs", "Step with a person on it: bending in the granite", t["stress"] + t["rail"], t["limit"], "MPa", "Pinned at the newel, hung at the rods, with the rail's push of 0.75 kN/m at the fin's end; MOR / 3")
    add("Stairs", "Newel: axial load and bending", n["util"], 1.0, "-", f"{n['N']:.0f} kN factored against {n['Cr']:.0f} kN held at each floor ({n['Cr_free']:.0f} kN if no floor held it); half a stair loaded and the design earthquake, {n['M']:.0f} of {n['Mr']:.0f} kNm")
    add("Stairs", "Newel held by the floors alone if every floor let go: axial load", n["N"], n["Cr_free"], "kN", "Buckling over its full height, pinned ends")
    add("Stairs", "Spiral stair: sideways vibration", n["hz"], 4.0, "Hz", "The newel between floors, the whole stair's mass on it", kind="min")
    add("Stairs", "Newel pad: pressure on the rock", p["kPa"], p["limit"], "kPa", f"{p['side']:g} ft square granite pad")
