"""The masonry heater in the great hall (rockhouse.heater): what it weighs, its output and surface temperatures, its fire-code clearances and
the stone-only checks.

The firebox is glazed on all four faces (owner 2026-12-20). The smoke can no longer run down beside the firebox, so the heater is a bell
("Kachelofen" / free gas movement) heater: firebox -> two throat slots -> a bell filling the flare above it (6 in soapstone walls) -> down
along the bell's walls to ports at the foot of a firebrick riser up its middle -> the 12 x 16 in flue up the column.
Sizing rules (ASSUMED until a certified heater mason sizes the core):
  firebox inner surface (walls, floor, ceiling, less the four lights) >= 900 cm2 per kg of fuel (EN 15544 / contraflow practice);
  the bell: a heat exchanger with NTU = h A / (m cp), h 15 W/m2K, gas in at 850 C, walls at 150 C during the burn, 12.4 kg of gas per kg of wood
  (excess air 2), burnt over 2 h; the flue gas must leave the bell under the temperature that gives the 78 % assumed and over 110 C (draft,
  no condensing in the flue);
  heat to the room 0.78 x 4.16 kWh per kg; during the burn about 4 kW/m2 passes straight through the ceramic glass; the rest is stored.
Surface temperatures: the release curve P(t) = E t / tau^2 exp(-t / tau) (tau 6 h) at its peak, 85 % of it through the lower body (firebox
and bell, less the glass) and 15 % through the column round the flue; a combined surface coefficient of 9 W/m2K; the hot band round the
lights 1.5 x the body's mean rise.
Stone only: no steel holds stone. Over the firebox the column stands on four soapstone corner posts and a lintel course (the four lights
between them); it is held at the top, in service, by the attic floor's frame round the core (lateral bearing only), and always by the stone
yoke between the ribs at z 57.75-59.5 (flue_line).
Units: feet in, SI out. x east, y north, z up; main floor z = 0."""
from rockhouse.stonedata import FC as SFC, GAMMA as GS
import math
from functools import lru_cache
import shapely.geometry as sg
from shapely.ops import unary_union
from .. import heater as HT

FT, G = 0.3048, 9.81; FT3 = FT ** 3
KWH_KG, ETA, FUEL, TAU_H, H_SURF, T_ROOM, HOT = 4.16, .78, 24, 6.0, 9.0, 20.0, 1.5
BURN_H, Q_GLASS, GAS_KG, CP_GAS, H_GAS, T_IN, T_WALL, T_MIN, UNBURNT = 2.0, 4.0, 12.4, 1.15, 15.0, 850.0, 150.0, 110.0, .03   # ASSUMED, see above
CP = dict(soapstone=.98, sandstone=.92, firebrick=1.0)                     # kJ/kgK
SOAP = dict(fc=25.0, mor=10.0, src="soapstone 25-33 MPa compressive (ASTM C170), 10-13 MPa flexural (ASTM C99 / EN 12372): Alberene, Tulikivi Juuka; ASSUMED low end")
LIVE_PIT = 4.8                                                              # kPa on the pit: assembly use, ASSUMED (more than the 2.4 floor value)


@lru_cache(maxsize=1)
def solids(): return HT.solids()


@lru_cache(maxsize=1)
def volumes():
    """ft3 of each heater part, from the same solids as the scene (rockhouse.heater.solids)."""
    return {n: (mat, m.volume()) for n, (mat, m) in solids().items()}


def plan_area(m, z):
    """ft2 of the solid's horizontal cut at z."""
    return sum(sg.Polygon(p).area if sg.Polygon(p).exterior.is_ccw else -sg.Polygon(p).area for p in m.slice(z).to_polygons())


def sofas(): return unary_union([sg.Polygon(q) for mat, q, z0, z1, bev in HT.sofa_parts()])


def clearances():
    """Per light: the hearth in front of and beside it (provided vs required), the 48 in zone in front of the glass, the nearest upholstery."""
    x = HT.hearth_ext(); r = HT.PIT["hearth_r"]; S = sofas(); out = {}
    for o in HT.openings():
        f = o["face"]; hw = o["hw"]
        front = math.sqrt(r * r - (hw + x["side"]) ** 2) - o["s"]                  # the hearth's depth in front of the face, at the side extension's edge
        side = math.sqrt(r * r - (o["s"] + x["front"]) ** 2) - hw                  # its reach beside the opening, at the required depth
        z = sg.box(*HT.view_zone(f)); gl = sg.LineString(HT.glass_line(f))
        out[f] = dict(front_ft=round(front, 2), front_req_ft=round(x["front"], 2), side_ft=round(side, 2), side_req_ft=round(x["side"], 2),
                      covered=sg.Point(HT.C).buffer(r, 256).contains(sg.box(*HT.hearth_need(f))), zone_clear=z.intersection(S).area < 1e-3,
                      upholstery_ft=round(gl.distance(S), 2), aisle_ft=round(HT.PIT["r_rim"] - o["glass_s"], 2), glass_w=2 * o["glass_hw"], glass_h=o["z"][1] - o["z"][0], door=o["door"])
    return out


def kN(ft3, mat): return ft3 * FT3 * HT.RHO[mat if mat in HT.RHO else "sandstone"] * G / 1000


def flue_line(W, ah=0.0, mu=.4, z0=3.2, shell=None, yoke=None):
    """The column, the raked flue shell and the stack on its head, as dry stone that takes no tension, from the top of the lights to the roof: a linear program
    for the push of the yoke that keeps the line of force nearest the axis. No floor and no steel helps. W: weights (kN); ah: sideways g on all of it
    (+ north); mu: the most any bed may slide at. Returns (the largest share of the stone's half-width needed, the yoke's push, kN, + north) or None if a bed
    slides. shell = (bend0, rake), yoke = z: another shape. (2026-12-23. The 30 degree rake from z 45 needed 1.4 x the stone it had: finding S5 of the review.)"""
    import numpy as np
    from scipy.optimize import linprog
    q = HT.REC; b0, rk = shell or (q["bend0"], q["rake"]); off = q["ridge_y"] - HT.C[1]; b1 = b0 + off / math.tan(math.radians(rk)); zp = yoke or sum(HT.YOKE["z"]) / 2; zt = HT.STACK["z0"]
    g = W["rec_shell"] / (zt - q["z0"]); gc = (W["column"] + W["core"]) / (q["z0"] - HT.FL); S = W["stack"]; hs = 8.0; c = lambda z: off * min(max((z - b0) / (b1 - b0), 0), 1); dz = .02      # hs: the stack's centre over its foot
    def half(z): P = np.abs(np.array(HT.outline(float(z))) - HT.C).max(0) if z < q["z0"] - 3.83 else None; return q["a"] if P is None else float(P.min())
    Z = np.arange(z0 + dz / 2, zt, dz); C_ = np.array([c(z) for z in Z]); w = np.where(Z > q["z0"], g, gc) * dz; A, B = [], []
    for z in np.linspace(z0, zt - .01, 300):
        m = Z > z; N = S + w[m].sum(); H = ah * N; e = (S * off + (w * C_)[m].sum() + ah * (S * (zt + hs - z) + (w[m] * (Z[m] - z)).sum())) / N - c(z); a = max(zp - z, 0) / N; on = float(zp > z) / N; b = half(z)
        A += [[a, -b], [-a, -b], [on, 0], [-on, 0]]; B += [-e, e, mu - H / N, mu + H / N]
    r = linprog([0, 1], A_ub=A, b_ub=B, bounds=[(None, None), (0, None)], method="highs"); return (float(r.x[1]), float(r.x[0])) if r.status == 0 else None


def run(h):
    V = volumes(); v = lambda n: V[n][1]; fb = HT.FB; R = {}; S_ = solids(); col_m = S_["heater_column"][1]
    fw, fd = HT.STACK["flue"][0] / 12, HT.STACK["flue"][1] / 12; col = v("heater_column")                   # the column solid is net of the firebox, lights, bell and flue
    W = dict(column=kN(col, "soapstone"), firebox=kN(v("heater_firebox"), "firebrick"), riser=kN(v("heater_riser"), "firebrick"), core=kN(v("heater_core") - fw * fd * (HT.CORE["z"][1] - HT.CORE["z"][0]), "sandstone"),
             rec_shell=kN(v("heater_rec_shell") + v("heater_cleanout"), "sandstone"), yoke=kN(v("heater_yoke"), "sandstone"))
    S = HT.STACK; x0, x1 = S["x"]; y0, y1 = S["y"]; top = HT.stack_top(h.ridge_top); zl = min(h.z_top(y0), h.z_top(y1)); Hs = top - zl + S["posts"] + S["cap"]
    A_st = (x1 - x0) * (y1 - y0) - fw * fd; W["stack"] = kN(A_st * (top - S["z0"]) + (x1 - x0 + 2 * S["cap_over"]) * (y1 - y0 + 2 * S["cap_over"]) * S["cap"] + 4 * .25 * S["posts"] + 54.8, "granite")     # 54.8 ft3: the laps over the roof (pieces.Shell.stack; test_heater compares the whole with the stones)
    pit = {n: kN(m_[1], m_[0]) for n, m_ in V.items() if n.startswith("heater_pit") or n in ("heater_hearth_ring", "heater_toe_plinths")}
    W.update(pit_stone=sum(pit.values()), basin=kN(v("heater_basin"), "sandstone"), ring_beam=kN(v("heater_ring_beam"), "sandstone"),
             round_wall=kN(v("heater_round_wall") + v("heater_round_arches") + v("heater_round_joints"), "sandstone"), hearth_pier=kN(v("heater_hearth_pier"), "sandstone"),
             round_table=kN(v("heater_table_base") + v("heater_table_joints"), "sandstone") + kN(v("heater_table_top"), "black_granite"))
    R["weight_kN"] = {k: round(x, 1) for k, x in W.items()}; R["mass_t"] = round(sum(W.values()) / G, 1); R["soapstone_t"] = round(W["column"] / G, 1)
    R["soapstone_ft3"] = round(col + v("heater_cleanout"), 1)
    from manifold3d import Manifold
    lo_net = (col_m ^ Manifold.cube((20, 20, HT.FORM["zc"] - HT.FL)).translate((HT.C[0] - 10, HT.C[1] - 10, HT.FL))).volume()      # the soapstone of the lower body, FL to the flare's top
    # ---- the four lights, the firebox and the output
    O = HT.openings(); A_gl = sum(o["glass_m2"] for o in O)
    A = (2 * fb["d"] * fb["h"] + 2 * fb["w"] * fb["h"] + 2 * fb["w"] * fb["d"]) * FT ** 2 - A_gl; m_fire = A / .09
    E = ETA * KWH_KG * FUEL; E_gl = min(A_gl * Q_GLASS * BURN_H, .3 * E); E_st = E - E_gl
    act = lo_net * FT3 * HT.RHO["soapstone"] + (v("heater_firebox") + v("heater_riser")) * FT3 * HT.RHO["firebrick"]; rise = E_st * 3600 / (act * CP["soapstone"])
    peak = E_st / (TAU_H * math.e)                                           # kW, at t = tau
    per = lambda z: sum(math.hypot(*(a - b for a, b in zip(p, q))) for p, q in zip(HT.outline(z), HT.outline(z)[1:] + HT.outline(z)[:1]))
    A_lo = sum(per(HT.FL + (i + .5) * .25) * .25 for i in range(int((HT.FORM["zc"] - HT.FL) / .25))) * FT ** 2 - A_gl
    A_up = sum(per(HT.FORM["zc"] + (i + .5) * .25) * .25 for i in range(int((HT.ZT - HT.FORM["zc"]) / .25))) * FT ** 2
    d_lo = .85 * peak * 1000 / (H_SURF * A_lo); d_up = .15 * peak * 1000 / (H_SURF * A_up)
    # the bell: inner walls, its ceiling and the riser's outside take the heat; the gas leaves through the riser's ports
    g = HT.GAS; zs = [g["slab"] + (i + .5) * .05 for i in range(int((g["bell_top"] - g["slab"]) / .05))]; rx, ry = HT.riser_half()
    A_bell = (sum(8 * HT.bell_half(z) * .05 for z in zs) + (2 * HT.bell_half(g["bell_top"])) ** 2 - 4 * rx * ry + 4 * (rx + ry) * (g["bell_top"] - g["slab"])) * FT ** 2
    V_bell = (sum((2 * HT.bell_half(z)) ** 2 * .05 for z in zs) - 4 * rx * ry * (g["bell_top"] - g["slab"])) * FT3
    mdot = FUEL / BURN_H / 3600 * GAS_KG; NTU = H_GAS * A_bell / (mdot * CP_GAS * 1000); T_out = T_WALL + (T_IN - T_WALL) * math.exp(-NTU)
    eta = 1 - mdot * CP_GAS * (T_out - T_ROOM) / (FUEL / BURN_H * KWH_KG) - UNBURNT
    path = (fb["h"] - .5) + (g["bell_top"] - g["slab"]) * 2 + HT.bell_half(g["slab"]) + (HT.CEIL - g["bell_top"])                     # ft: up the firebox, up and down the bell, to the riser, the flue to the ceiling
    R["output"] = dict(firebox_m2=round(A, 2), fuel_max_kg=round(m_fire, 1), fuel_kg=FUEL, heat_kwh=round(E, 1), glass_kwh=round(E_gl, 1), stored_kwh=round(E_st, 1), kw_12h=round(E / 12, 2),
                       kw_24h=round(E / 24, 2), peak_kw=round(peak, 2), glass_m2=round(A_gl, 2), bell_m2=round(A_bell, 1), bell_m3=round(V_bell, 2), ntu=round(NTU, 2), t_flue=round(T_out),
                       eta=round(eta, 3), path_m=round(path * FT, 2), active_t=round(act / 1000, 1), mean_rise_K=round(rise, 1),
                       body_m2=round(A_lo, 1), column_m2=round(A_up, 1), t_body=round(T_ROOM + d_lo, 0), t_hot=round(T_ROOM + HOT * d_lo, 0), t_column=round(T_ROOM + d_up, 0),
                       burn_h=BURN_H, firings="one a day; two in the coldest weeks")
    # ---- the posts and the lintels over the lights
    lim = h.p["materials"]["sandstone"]["mor"] * h.p["materials"]["long_term_stress_ratio"]; r_lt = h.p["materials"]["long_term_stress_ratio"]
    zp = (O[0]["z"][0] + O[0]["z"][1]) / 2; A_pp = plan_area(col_m, zp) * FT ** 2; zl_ = O[0]["z"][1] + HT.COURSE / 2
    above = W["column"] + W["riser"] + W["core"] + W["rec_shell"] + W["stack"]                                # all of the column counted (it is mostly above)
    N_p = 1.25 * (above + W["firebox"]); hw = O[0]["hw"]; Lc = 2 * hw; Le = Lc + 1 / 3; b_l = O[0]["s"] - (fb["w"] / 2 + fb["liner"]); d_l = HT.COURSE
    P_sh = 1.25 * above * Lc / per(HT.GAS["slab"]); M_l = P_sh * Le * FT / 8; S_l = (b_l * FT) * (d_l * FT) ** 2 / 6
    tri = .5 * Le * (Le / 2 * math.tan(math.radians(60))) * b_l * FT3 * HT.RHO["soapstone"] * G / 1000; own = b_l * d_l * Le * FT3 * HT.RHO["soapstone"] * G / 1000
    M_a = 1.25 * (tri + own) * Le * FT / 8                                                                      # arching: the 60 degree triangle of stone over the light, and its own weight
    b_post = O[0]["s"] - hw; h_post = O[0]["z"][1] - O[0]["z"][0] + 2 * fb["frame"]
    R["posts"] = dict(area_m2=round(A_pp, 3), load_kN=round(N_p), stress_MPa=round(N_p / A_pp / 1000, 2), limit_MPa=round(r_lt * SOAP["fc"], 2), b_ft=round(b_post, 2), h_ft=round(h_post, 2),
                      rocking_g=round(b_post / h_post, 3), demand_g=round(h.p["climate"]["Sa02"], 3), sliding_fs=round(.6 / h.p["climate"]["Sa02"], 1))
    R["lintel"] = dict(clear_ft=round(Lc, 2), span_ft=round(Le, 2), b_ft=round(b_l, 2), d_ft=d_l, share_kN=round(P_sh, 1), stress_MPa=round(M_l / S_l / 1000, 2), arching_MPa=round(M_a / S_l / 1000, 3),
                       limit_MPa=round(r_lt * SOAP["mor"], 2), short_MPa=round(SOAP["mor"] / 3, 2))
    R["flue"] = flue(h, mdot, T_out, top)
    R["clearances"] = clearances(); R["hearth_ext"] = HT.hearth_ext()
    a_d = HT.AIR["duct"][0] * HT.AIR["duct"][1] * FT ** 2; R["air"] = dict(duct_m2=round(a_d, 4), min_m2=round(math.pi * .05 ** 2, 4))
    # ---- stability, stone only
    sa = h.p["climate"]["Sa02"]; b = 2 * HT.FORM["ac"]
    zb0, zb1 = HT.REC["bend0"], HT.rake_top(); off = HT.REC["ridge_y"] - HT.C[1]; zy = sum(HT.YOKE["z"]) / 2
    f_r = (zb1 - zb0) / (S["z0"] - HT.REC["z0"]); f_u = (S["z0"] - zb1) / (S["z0"] - HT.REC["z0"])
    M_lean = W["rec_shell"] * f_r * off / 2 + (W["rec_shell"] * f_u + W["stack"]) * off               # kN ft: the rake puts the shell above it and the stack 5 ft north
    above_col = W["core"] + W["rec_shell"] + W["stack"]
    Wc = W["column"] * (col - lo_net) / col; hc = HT.REC["z0"] - HT.FORM["zc"]; lam_s = (1 + 2 * above_col / Wc) * b / hc
    R["column_service"] = dict(b_ft=b, h_ft=round(hc, 2), own_kN=round(Wc), carried_kN=round(above_col), capacity_g=round(lam_s, 3), demand_g=round(sa, 3))
    Wt = Wc + W["core"] + W["rec_shell"] * (zy - HT.REC["z0"]) / (S["z0"] - HT.REC["z0"]); St = W["rec_shell"] * (S["z0"] - zy) / (S["z0"] - HT.REC["z0"]) + W["stack"]
    Ht = zy - HT.FORM["zc"]; lam_t = 4 * (1 + 2 * St / Wt) * b / Ht
    R["column_stone_only"] = dict(b_ft=b, h_ft=round(Ht, 2), own_kN=round(Wt), carried_kN=round(St), capacity_g=round(lam_t, 3), demand_g=round(sa, 3),
                                  rule="three-hinge mechanism between the flare's top and the stone yoke: 4 (b / H) (1 + 2 S / W)")
    FL = {k: flue_line(W, a, m) for k, a, m in (("dead", 0.0, .4), ("quake north", sa, .6), ("quake south", -sa, .6))}; assert all(FL.values()), "the flue shell would slide on a bed"
    R["flue_line"] = dict(need={k: round(v[0], 2) for k, v in FL.items()}, yoke_kN={k: round(v[1], 1) for k, v in FL.items()}, rake_deg=HT.REC["rake"])
    H_serv = abs(FL["dead"][1]); H_stone = M_lean / (zy - HT.FL); P = max(abs(v[1]) for v in FL.values()); He = P - H_serv
    span = HT.YOKE["x"][1] - HT.YOKE["x"][0]; yb = HT.YOKE["y"][0][1] - HT.YOKE["y"][0][0]; yd = HT.YOKE["z"][1] - HT.YOKE["z"][0] + HT.YOKE["drop"]; ys = HT.YOKE["z"][1] - HT.YOKE["z"][0]
    t = HT.YOKE["bevel"]; Aq = yb * yd; At = t[0] * t[1] / 2; An = Aq - At; ey = (Aq * yb / 2 - At * t[0] / 3) / An; ez = (Aq * yd / 2 - At * (yd - t[1] / 3)) / An      # the beam's section less its beveled corner: centroid from the outer and the bottom face
    Iy = yd * yb ** 3 / 12 + Aq * (yb / 2 - ey) ** 2 - t[1] * t[0] ** 3 / 36 - At * (ey - t[0] / 3) ** 2; Iz = yb * yd ** 3 / 12 + Aq * (yd / 2 - ez) ** 2 - t[0] * t[1] ** 3 / 36 - At * (yd - t[1] / 3 - ez) ** 2
    own = An * FT ** 2 * GS; Mv = own * (span * FT) ** 2 / 8; M = P * span * FT / 4; Sm = Iy / max(ey, yb - ey) * FT ** 3; Sv = Iz / max(ez, yd - ez) * FT ** 3; Me = P / 2 * HT.YOKE["seat"] * FT / 2; se = Me / (ys * yb ** 2 / 6 * FT ** 3) / 1000; lim = h.p["materials"]["sandstone"]["mor"] * h.p["materials"]["long_term_stress_ratio"]
    R["yoke"] = dict(lean_kNft=round(M_lean, 1), lean_thrust_kN=round(H_serv, 1), lean_thrust_stone_only_kN=round(H_stone, 1), seismic_kN=round(He, 1), load_kN=round(P, 1), span_ft=span,
                     section_ft=(yb, yd), stress_MPa=round(max((M / Sm + Mv / Sv) / 1000, se), 3), limit_MPa=lim, bearing_MPa=round(P / 2 / (HT.YOKE["seat"] * FT * ys * FT) / 1000, 3), seat_kN=(round(P / 2, 1), round(own * span * FT / 2, 1)))
    vp = .3 * sa * 4.0; lam = min(x1 - x0, y1 - y0) / Hs; Mw = h.p["climate"]["q50"] * 1.17 * 2.0 * 1.3 * (x1 - x0) * FT * (Hs * FT) ** 2 / 2; Rw = W["stack"] * min(x1 - x0, y1 - y0) * FT / 2
    R["stack"] = dict(top_z=round(top + S["posts"] + S["cap"], 2), shaft_top=round(top, 2), above_ridge_ft=S["above"], free_h_ft=round(Hs, 2), weight_kN=round(W["stack"]), demand_g=round(vp, 3),
                      capacity_g=round(lam, 3), sliding_fs=round(.6 / vp, 2), wind_kNm=round(Mw, 1), wind_resist_kNm=round(Rw, 1))
    # ---- bearing: the hearth pier carries the heater, the core, the rec-room shell and the stack; the round wall the basin, the pit and the people
    hp = HT.HEARTH_PIER; A_hp = (hp[2] - hp[0]) * (hp[3] - hp[1]) * FT ** 2
    N_hp = 1.25 * (W["column"] + W["firebox"] + W["riser"] + W["core"] + W["rec_shell"] + W["stack"] + W["hearth_pier"] + pit.get("heater_hearth_ring", 0))
    # the main floor round the pit: the hall B2 that stop on the ring beam's outer ledge (heater.beam_stops), the joists that stop on it (a 3 ft band of floor round the rim)
    dl, ll = h.p["dead"]["main_floor"], h.p["live"]["floor"]; wb_, hb_ = h.bays; spans = []
    for g in h.hall_lines:
        st_ = HT.beam_stops(g)
        if not st_: continue
        spans += [(g, "S", st_[0]), (g, "N", h.D - st_[1])]                       # wall face to ledge; ledge to the north wall, past the spiral well (the web runs on, one flange coped)
    trib = hb_                                                                                          # a hall beam carries half a bay each side
    R_beams = sum((1.25 * dl + 1.5 * ll) * trib * FT * L_ * FT / 2 for g, side, L_ in spans)               # kN, every beam end on the ledge
    band = math.pi * (((HT.PIT["r_rim"] + 3.0) * FT) ** 2 - (HT.PIT["r_rim"] * FT) ** 2); R_joists = (1.25 * dl + 1.5 * ll) * band
    pit_A = math.pi * (HT.PIT["r_rim"] * FT) ** 2; N_on_ring = 1.25 * (W["basin"] + W["ring_beam"] + W["pit_stone"] - pit.get("heater_hearth_ring", 0)) + 1.5 * LIVE_PIT * pit_A + R_beams + R_joists
    R["floor_beams"] = dict(spans_ft=[(g, side, round(L_, 2)) for g, side, L_ in spans], reactions_kN=round(R_beams, 1), joists_kN=round(R_joists, 1), longest_ft=round(max(L_ for g, side, L_ in spans), 2) if spans else 0)
    R.update(round_wall(h, W, pit, N_on_ring, lim))
    B_ = HT.BASIN; RW = R["round_wall"]
    # the ring beam: the whole basin, pit, people and floor on it (none to the hearth pier); the round wall carries it everywhere but over the two
    # arches, where it spans the opening at its middle radius (the arch under it ignored), simply supported; an L section: the ring (ring r0..r1,
    # ring_z) and its outer ledge (r1..ledge, ring_z[0]..ledge_top); the basin and the pit wall above it ignored
    Lr = 2 * HT.ROUND["R"]; wr = N_on_ring / (2 * math.pi * HT.rm() * FT)
    parts = [(B_["ring"][1] - B_["ring"][0], B_["ring_z"][1] - B_["ring_z"][0]), (B_["ledge"][1] - B_["ledge"][0], B_["ledge_top"] - B_["ring_z"][0])]
    Ar = sum(b * d for b, d in parts); zc = sum(b * d * d / 2 for b, d in parts) / Ar; Ir = sum(b * d ** 3 / 12 + b * d * (d / 2 - zc) ** 2 for b, d in parts)
    Sr = Ir / max(zc, max(d for b, d in parts) - zc) * FT3; Mr = wr * (Lr * FT) ** 2 / 8
    R["ring_beam"] = dict(gap_deg=round(2 * HT.arch_half()[0], 1), clear_ft=round(Lr, 2), w_kNm=round(wr, 1), M_kNm=round(Mr, 1), stress_MPa=round(Mr / Sr / 1000, 3), limit_MPa=lim, load_kN=round(N_on_ring))
    R["bearing"] = dict(hearth_pier_kN=round(N_hp), hearth_pier_kPa=round(N_hp / A_hp), round_wall_kN=RW["foot_kN"], round_wall_kPa=RW["foot_kPa"], rock_kPa=h.p["rock_bearing_kpa"],
                        column_on_pier_MPa=round(1.25 * (W["column"] + W["firebox"] + W["riser"] + W["core"] + W["rec_shell"] + W["stack"]) / (HT.area_se(*HT.section(HT.FL)) * FT ** 2) / 1000, 3))
    # the basin slab: radial strips from the hearth pier to the ring beam, under the flags, the sofas and people
    t_ = (HT.BASIN["slab"][1] - HT.BASIN["slab"][0]) * FT; L_ = (HT.BASIN["ring"][0] - min(hp[2] - hp[0], hp[3] - hp[1]) / 2) * FT
    w_ = 1.25 * (t_ * GS + .5 * FT * GS) + 1.5 * LIVE_PIT; Mb = w_ * L_ ** 2 / 8
    R["basin"] = dict(span_m=round(L_, 2), t_m=round(t_, 3), w_kPa=round(w_, 1), stress_MPa=round(Mb / (t_ ** 2 / 6) / 1000, 3), limit_MPa=lim)
    return R


def flue(h, mdot, t_base, top):
    """The flue gas up the 12 x 16 in flue, bare and with an insulated liner in it (params mep.flue_liner, review 2026-12-22 S9): gas and wall temperature
    at the top at the design cold against the water dew point of wood smoke; the draft on the mildest day it must draw, less the losses of the outdoor air
    duct (services A-F, A-FC), the liner and the bell; and the start with a cold flue, the firebox door open to the house."""
    from .. import services as SV
    from .mep import W_rh, dew
    P = h.p["mep"]; q = P["flue_liner"]; c = P["comb_air"]; to, ti = h.p["climate"]["t_heat"], h.p["thermal"]["t_in"]; zr = h.z_plank(h.D / 2); cp = CP_GAS * 1000
    r1 = q["d_in"] / 2 * .0254; r2 = r1 + q["wrap_in"] * .0254; Ul = 1 / (1 / q["h_in"] + r1 * math.log(r2 / r1) / q["k"] + r1 / (r2 * q["h_out"])); W, D_ = (x * .0254 for x in HT.STACK["flue"])
    def up(U, per, t, zs=((HT.CEIL, zr, ti), (zr, top, to))):
        for a, b, te in zs: t = te + (t - te) * math.exp(-U * per * (b - a) * FT / (mdot * cp))
        return t
    t_lin = up(Ul, 2 * math.pi * r1, t_base); t_bare = up(q["h_in"] / 2, 2 * (W + D_), t_base, ((HT.CEIL, zr, ti), (zr, top, to)))      # bare: a big slow flue (half the film) with its stone still at the temperature round it
    w_dry = 1 - q["wood_mc"]; w = (.54 * w_dry + q["wood_mc"]) / GAS_KG; pw = w / (1 - w); td = dew(pw, h.p["mep"]["design"]["p_atm"]); t_wall = t_lin - Ul * (t_lin - to) / q["h_in"]
    rho = lambda t: 98000 / (287.05 * (t + 273.15)); H = (top - HT.FL) * FT; tm = (t_base + t_lin) / 2; draft = 9.81 * H * (rho(c["draft_t_out"]) - rho(tm))
    m = FUEL / BURN_H / 3600 * c["kg_per_kg"]; run_ = {r["id"]: r for r in SV.RUNS}; La, Lc = SV.length(run_["A-F"]) * FT, SV.length(run_["A-FC"]) * FT
    da = c["duct_in"] * .0254; va = m / rho(to) / (math.pi * da ** 2 / 4); cw, ch = (x * .0254 for x in run_["A-FC"]["size"]); vc = m / rho(to) / (cw * ch); dh = 2 * cw * ch / (cw + ch)
    duct = .5 * rho(to) * ((.025 * La / da + 8 * .4 + 2) * va ** 2 + (.025 * Lc / dh + 5 * .6 + 1) * vc ** 2); vf = m / rho(tm) / (math.pi * r1 ** 2); loss = duct + .5 * rho(tm) * (.03 * (top - HT.CEIL) * FT / (2 * r1) + 4) * vf ** 2 + 4.0      # 4 Pa: grate, bell and ports (ASSUMED)
    hood = .5 * P["hood"]["depress_max"]; start = 9.81 * (rho(c["draft_t_out"]) - rho(ti)) * H - 9.81 * (rho(c["draft_t_out"]) - rho(ti)) * (h.z_plank(0) - HT.FL) * FT - hood        # the flue at room temperature against a house whose neutral plane is as high as the eave
    return dict(t_base=round(t_base), t_top=round(t_lin), t_wall=round(t_wall), t_bare=round(t_bare), dew=round(td, 1), draft=round(draft, 1), loss=round(loss, 1), duct_loss=round(duct, 1), air_ls=round(m / 1.2 * 1000, 1),
                start=round(start, 1), od_in=q["d_in"] + 2 * q["wrap_in"], len_m=round((top - HT.CEIL) * FT, 1), duct_m2=round(math.pi * da ** 2 / 4, 4))


def arch_loads(w_kNm, w_right=None, gamma=GS):
    """The ring of one round-room arch as voussoirs: [(x ft from the crown line, z ft, W kN)] from left springing to right, and the joints
    [(theta, rho_in, rho_out)]. Each voussoir carries its own stone, the coursed stone over its extrados up to the ring beam, and the ring
    beam's line load w over its plan length (all of the beam's load over the arch on the arch: the beam's own span ignored). w_right: the
    right half's load, for the unbalanced case. The wall is curved; the arch is taken flat along its middle radius (the faces are 10 % longer
    outside, 10 % shorter inside, the same stone either way)."""
    R = HT.ROUND; n, r0, t, zs = R["n"], R["R"], R["t"], R["spring"]; r1 = r0 + t; d = (R["r1"] - R["r0"]) * FT; L = []
    w_right = w_kNm if w_right is None else w_right
    for i in range(n):
        a0, a1 = math.pi * (1 - i / n), math.pi * (1 - (i + 1) / n); A = [a0 + (a1 - a0) * j / 16 for j in range(17)]
        P = [(r0 * math.cos(a), zs + r0 * math.sin(a)) for a in A] + [(r1 * math.cos(a), zs + r1 * math.sin(a)) for a in A[::-1]]
        poly = sg.Polygon(P); own = poly.area * FT ** 2 * d * gamma; cx, cz = poly.centroid.x, poly.centroid.y
        xa, xb = sorted((r1 * math.cos(a0), r1 * math.cos(a1)))                     # the extrados' plan run: the fill over it, the beam's load on it
        fill = sg.box(xa, zs, xb, R["top"]).difference(sg.Point(0, zs).buffer(r1, 128)); W_f = fill.area * FT ** 2 * d * gamma
        xm = (xa + xb) / 2; wb = (w_kNm if xm < 0 else w_right) * (xb - xa) * FT
        xf = fill.centroid.x if not fill.is_empty else xm; Wt = own + W_f + wb; L.append(((cx * own + xf * W_f + xm * wb) / Wt, cz, Wt))
    J = [(math.pi * (1 - j / n), r0, r1) for j in range(n + 1)]
    return L, J


MU = .6 / 1.5                                                               # friction on a dry or lime-bedded sandstone joint, 0.6, over 1.5


def joint_axes(J, j):
    """(normal, tangent) of joint j, the normal pointing from the part left of it into the part right of it: the springings are level beds (the
    arch stands on the left one and pushes down on the right one), the rest radial."""
    th = J[j][0]; n = (0.0, 1.0) if j == 0 else (0.0, -1.0) if j == len(J) - 1 else (math.sin(th), -math.cos(th)); return n, (n[1], -n[0])


def thrust_fits(L, J, band, rc, mu=MU):
    """Is there a thrust line (no tension, Heyman) inside a band of width `band` about radius rc on every joint, that also does not slide on any
    joint (shear <= mu x normal)? Linear programme in the left springing's reaction (H, V) and its moment m about the crown line: the
    resultant on each joint must cross it inside the band. Returns (H kN, V kN) of the least-thrust such line, or None."""
    from scipy.optimize import linprog
    zs = HT.ROUND["spring"]
    def f(Px, Pz, j):                                                            # moment about P of the left reaction and the loads left of joint j: c . (m, V, H) + k
        k = -sum(W * (x - Px) for x, z, W in L[:j]); return [1.0, -Px, Pz - zs], k
    for sgn in (1, -1):
        rows, rhs = [], []
        for j, (th, r0, r1) in enumerate(J):
            for rho, side in ((rc - band / 2, 1), (rc + band / 2, -1)):
                c, k = f(rho * math.cos(th), zs + rho * math.sin(th), j); s_ = sgn * side      # inside edge: f >= 0, outside edge: f <= 0 (or the reverse)
                rows.append([-s_ * c[0], -s_ * c[1], -s_ * c[2]]); rhs.append(s_ * k)
            if mu is not None and 0 < j < len(J) - 1:                            # the force across a radial joint, (H, V - loads left of it): |shear| <= mu normal. Not on the
                                                                                 # springing beds: the springer is let into the course beside it (HRA), which takes its thrust in bearing
                n, t = joint_axes(J, j); Wl = sum(W for x, z, W in L[:j])
                fn = ([0, n[1], n[0]], -n[1] * Wl); ft = ([0, t[1], t[0]], -t[1] * Wl)      # normal and shear force, as c . (m, V, H) + const
                for sg_ in (1, -1):                                              # +-shear <= mu normal
                    rows.append([sg_ * ft[0][i] - mu * fn[0][i] for i in range(3)]); rhs.append(-(sg_ * ft[1] - mu * fn[1]))
        res = linprog([0, 0, 1], A_ub=rows, b_ub=rhs, bounds=[(None, None), (0, None), (0, None)], method="highs")
        if res.status == 0: return res.x[2], res.x[1]
    return None


def arch_thrust(w_kNm, w_right=None):
    """Stone-only check of a round-room arch: the geometric safety factor (ring depth / the least depth that still holds a thrust line about its
    middle), the least thrust, and the worst joint's shear-to-normal ratio along that line."""
    L, J = arch_loads(w_kNm, w_right); R = HT.ROUND; rc = R["R"] + R["t"] / 2; t = R["t"]
    lo, hi = 0.0, t
    if thrust_fits(L, J, t, rc) is None: return dict(gsf=0.0, H_kN=None, t_min_ft=None)
    for _ in range(40):
        m = (lo + hi) / 2
        if thrust_fits(L, J, m, rc) is None: lo = m
        else: hi = m
    H, V = thrust_fits(L, J, t, rc); worst = 0.0; Fx, Fz = H, V
    for j in range(1, len(J) - 1):                                             # the force across radial joint j (from the left part) against the joint's normal
        Fz = V - sum(W for x, z, W in L[:j])
        n, tg = joint_axes(J, j); fn, ft = abs(Fx * n[0] + Fz * n[1]), abs(Fx * tg[0] + Fz * tg[1]); worst = max(worst, ft / fn if fn else 9.9)
    free = thrust_fits(L, J, t, rc, None)
    return dict(gsf=round(t / hi, 2), t_min_ft=round(hi, 3), H_kN=round(H, 1), V_kN=round(V, 1), load_kN=round(sum(W for x, z, W in L), 1), shear_ratio=round(worst, 3), friction=.6, mu=round(MU, 3),
                H_least_kN=round(free[0], 1) if free else None)


def round_wall(h, W, pit, N_on_ring, lim):
    """The round room's wall: bearing on the rock, compression at its narrowest course and under each arch's springer, the arches by thrust
    line in stone only (balanced and unbalanced load), the jambs between the arches. Factored loads, kN; the pit's live load as in run()."""
    R = HT.ROUND; S_ = solids(); rm = HT.rm(); C_ = 2 * math.pi * rm * FT; gs = h.p["materials"]["sandstone"]["gamma"]; fc = h.p["materials"]["sandstone"]["fc"]
    wall = S_["heater_round_wall"][1] + S_["heater_round_arches"][1] + S_["heater_round_joints"][1]
    A_foot = plan_area(wall, (R["foot"] + R["floor"]) / 2) * FT ** 2; zs_ = sorted({(a + b) / 2 for a, b in zip(HT.beds()[1:], HT.beds()[2:])})
    A_min, z_min = min((plan_area(wall, z) * FT ** 2, z) for z in zs_)
    N_foot = N_on_ring + 1.25 * W["round_wall"]; N_min = N_on_ring + 1.25 * W["round_wall"] * (R["top"] - z_min) / (R["top"] - R["foot"])
    w = N_on_ring / C_                                                            # kN/m along the wall's middle, factored
    w_D = .9 * (W["basin"] + W["ring_beam"] + W["pit_stone"] - pit.get("heater_hearth_ring", 0)) / C_        # dead only, 0.9, for the unbalanced case
    bal, unb = arch_thrust(w), arch_thrust(w, w_D)
    # under the springers: half the arch and what stands on it, plus the wall's own w over half the stone zone, on the springer's bed (t x the wall)
    hz = math.radians(HT.arch_half()[1]) * rm; Vs = bal["load_kN"] / 2 + w * (hz - R["R"] - R["t"]) * FT; A_s = (R["t"] + (hz - R["R"] - R["t"])) * FT * (R["r1"] - R["r0"]) * FT
    # a jamb: the shorter run of wall between the arches, rocking about its toe under one arch's thrust at the springing (the other arch unloaded)
    runs = sorted(((b - a) % 360 for a, b in zip(R["arches"], R["arches"][1:] + R["arches"][:1])))
    Lj = math.radians(runs[0] - 2 * HT.arch_half()[0]) * rm; hj = R["spring"] - R["floor"]; Nj = w * Lj * FT + Lj * FT * (R["r1"] - R["r0"]) * FT * hj * FT * gs * .9
    e = max(bal["H_kN"], unb["H_kN"]) * hj * FT / Nj
    return {"round_wall": dict(foot_kN=round(N_foot), foot_kPa=round(N_foot / A_foot), foot_m2=round(A_foot, 2), w_kNm=round(w, 1), w_dead_kNm=round(w_D, 1),
                               min_course_z=round(z_min, 2), min_course_m2=round(A_min, 2), min_course_MPa=round(N_min / A_min / 1000, 3), limit_MPa=round(.2 * fc, 1),
                               springer_kN=round(Vs, 1), springer_m2=round(A_s, 3), springer_MPa=round(Vs / A_s / 1000, 3),
                               jamb_ft=round(Lj, 2), jamb_e_ft=round(e / FT, 3), jamb_kern_ft=round(Lj / 6, 2), slender=round((R["top"] - R["floor"]) / (R["r1"] - R["r0"]), 2)),
            "round_arches": dict(balanced=bal, unbalanced=unb, span_ft=2 * R["R"], ring_ft=R["t"], rise_ft=R["R"], spring_z=R["spring"], clear_ft=round(R["spring"] + R["R"] - R["floor"], 2))}


def checks(h, add):
    """The heater's rows for calcs.checks.run."""
    R = run(h); o = R["output"]; cs, ct, y, st, br, bs, po, li, cl, x = R["column_service"], R["column_stone_only"], R["yoke"], R["stack"], R["bearing"], R["basin"], R["posts"], R["lintel"], R["clearances"], R["hearth_ext"]
    fb = HT.FB; gw, gh = fb["door"]
    add("Heater", "Fuel a firing vs the firebox (900 cm2 a kg, four lights)", o["fuel_kg"], o["fuel_max_kg"], "kg", f"Firebox {fb['w']:g} x {fb['d']:g} x {fb['h']:g} ft, inner surface {o['firebox_m2']} m2 less four lights of {gw:g} x {gh:g} ft ({o['glass_m2']} m2)")
    add("Heater", "Bell: efficiency from the flue gas leaving it vs the 78 % assumed", ETA, o["eta"], "-", f"Bell {o['bell_m2']} m2 inside (walls, crown, riser), NTU {o['ntu']}, gas out {o['t_flue']} C; h {H_GAS:g} W/m2K, gas in {T_IN:.0f} C, walls {T_WALL:.0f} C, {UNBURNT:.0%} unburnt (ASSUMED)")
    add("Heater", "Bell: flue gas leaves warm enough to draw and not condense", T_MIN, o["t_flue"], "C", f"{T_MIN:.0f} C minimum (ASSUMED); the 12 x 16 in flue then rises {HT.CEIL - HT.GAS['bell_top']:g} ft inside the column")
    add("Heater", "Surface at the light surrounds (hot band), at the peak of release", o["t_hot"], 80.0, "C", f"Body mean {o['t_body']:.0f} C over {o['body_m2']} m2, x{HOT} round the lights; {o['stored_kwh']} of {o['heat_kwh']} kWh stored ({o['glass_kwh']} through the glass while it burns), peak {o['peak_kw']} kW (ASSUMED 80 C touch limit)")
    for f, c in cl.items():
        add("Fire code", f"Hearth in front of the {f} light (OBC 9.22.5.1, CSA B365, MFeuV 4.(8))", c["front_req_ft"] * 12, c["front_ft"] * 12, "in", f"{x['front_mm']} mm: 400 mm + {x['obc_front_mm'] - 400} mm for the fire chamber floor {x['raise_mm']} mm above the hearth; black granite ring r {HT.PIT['hearth_r']:g} ft")
        add("Fire code", f"Hearth beside the {f} light", c["side_req_ft"] * 12, c["side_ft"] * 12, "in", f"{x['side_mm']} mm each side (MFeuV; OBC 200 mm), measured at the full depth in front")
        add("Fire code", f"Upholstery from the {f} glass, any direction (IRC R1002.5, 36 in)", 36.0, c["upholstery_ft"] * 12, "in", f"The 48 in zone in front of the glass (CSA B365 fuelling side) lies in the 3 ft aisle: {'clear' if c['zone_clear'] else 'NOT CLEAR'}, {c['aisle_ft']:.1f} ft to the pit rim")
    fl = R["flue"]
    add("Heater", f"Flue top at {h.p['climate']['t_heat']} C: wall of the insulated liner stays over the smoke's water dew point (+ {h.p['mep']['flue_liner']['dew_margin']:g} K)", fl["dew"] + h.p["mep"]["flue_liner"]["dew_margin"], max(fl["t_wall"], .1), "C",
        f"gas {fl['t_base']} C at the ceiling, {fl['t_top']} C at the top, {fl['len_m']} m up; dew point {fl['dew']} C. In the bare 12 x 16 in flue it would leave at about {fl['t_bare']} C and wet the stone with tar and acid. The liner, {fl['od_in']:g} in over its insulation, drops in and comes out from the top")
    add("Heater", f"Draft with the heater's own outdoor air at {h.p['mep']['comb_air']['draft_t_out']:g} C outside, against every loss", fl["loss"], max(fl["draft"], .01), "Pa", f"{fl['air_ls']} L/s of outdoor air; {fl['duct_loss']} Pa of it lost in the duct (services A-F, A-FC)")
    add("Heater", "Lighting it with a cold flue and the door open: the flue's pull less the house's own", 1.0, max(fl["start"], .01), "Pa", "At least 1 Pa (ASSUMED). The flue starts at room temperature; the house's neutral plane is taken as high as the eave and the hood at half its limit")
    add("Fire code", "Outdoor combustion air duct vs OBC 9.22.1.4 (100 mm diameter)", R["air"]["min_m2"] * 1e4, fl["duct_m2"] * 1e4, "cm2", "8 in round from the intake snorkel, tight damper, no opening to the rooms")
    add("Fire code", "Combustion air duct vs OBC 9.22.1.4 (100 mm diameter)", R["air"]["min_m2"] * 1e4, R["air"]["duct_m2"] * 1e4, "cm2", f"{HT.AIR['duct'][0] * 12:.0f} x {HT.AIR['duct'][1] * 12:.0f} in stone duct up the hearth pier to the ash pit and the airwash slots")
    add("Heater", "Four corner posts beside the lights: compression", po["stress_MPa"], po["limit_MPa"], "MPa", f"{po['load_kN']} kN factored (everything above) on {po['area_m2']} m2 of soapstone; limit 0.2 f'c, f'c {SOAP['fc']:g} MPa (ASSUMED, {SOAP['src']})")
    add("Heater", "Lintel over each light: perimeter share, no arching", li["stress_MPa"], li["short_MPa"], "MPa", f"{li['share_kN']} kN on {li['span_ft']} ft, {li['b_ft']} x {li['d_ft']:g} ft soapstone; MOR/3 (a bound: the stone above arches)")
    add("Heater", "Lintel over each light: with the stone above arching (60 degree triangle)", li["arching_MPa"], li["limit_MPa"], "MPa", f"limit 20% MOR, MOR {SOAP['mor']:g} MPa (ASSUMED)")
    add("Heater", "Corner posts: sway (each post rocks, the lintel course rigid)", po["demand_g"], po["rocking_g"], "g", f"b/h = {po['b_ft']} / {po['h_ft']} ft; sliding on the dry beds: friction 0.6, FS {po['sliding_fs']}")
    add("Heater", "Column, in service: rocking between the flare and the attic floor (stone)", cs["demand_g"], cs["capacity_g"], "g", f"(1 + 2S/W) b/h, b {cs['b_ft']:g} ft, h {cs['h_ft']} ft, carrying {cs['carried_kN']} kN; Sa(0.2)/1.5")
    add("Heater", "Column and flue, no steel: three-hinge rocking between the flare and the stone yoke", ct["demand_g"], ct["capacity_g"], "g", f"4 (b/H)(1 + 2S/W), H {ct['h_ft']} ft; the attic floor and its frame ignored")
    fl = R["flue_line"]
    for k, nm in (("dead", "dead load, friction 0.4"), ("quake north", "design earthquake to the north"), ("quake south", "design earthquake to the south")):
        add("Heater", f"Column, raked flue and stack, no steel, {nm}: share of the stone's half-width needed", fl["need"][k], 1.0, "-", f"No-tension line of force from the lights to the cap through the {fl['rake_deg']:g} degree rake, held only by the yoke's push of {abs(fl['yoke_kN'][k]):.0f} kN; above 1 it falls")
    add("Heater", "Stone yoke: lean of the rake plus seismic, bending both ways", y["stress_MPa"], y["limit_MPa"], "MPa", f"{y['load_kN']} kN sideways at mid-span of {y['span_ft']:g} ft with its own weight, one beam {y['section_ft'][0]:g} x {y['section_ft'][1]:g} ft; its ends sit 12 in deep in the ribs' second crown course for {y['seat_kN'][0]} kN sideways and {y['seat_kN'][1]} kN down each; limit 20% MOR")
    add("Heater", "Stack on the ridge: rocking, stone only", st["demand_g"], st["capacity_g"], "g", f"Rigid block {HT.STACK['x'][1] - HT.STACK['x'][0]:g} x {HT.STACK['y'][1] - HT.STACK['y'][0]:g} ft, {st['free_h_ft']} ft free; 0.3 Sa Sp, Sp 4 (roof element)")
    add("Heater", "Stack on the ridge: 1/50 wind overturning", st["wind_kNm"], st["wind_resist_kNm"] / 1.5, "kNm", "Restoring moment of its own weight / 1.5")
    add("Foundation", "Heater: hearth pier on rock (heater, core, rec-room shell, stack)", br["hearth_pier_kPa"], br["rock_kPa"], "kPa", f"{br['hearth_pier_kN']} kN factored on {HT.HEARTH_PIER[2] - HT.HEARTH_PIER[0]:g} x {HT.HEARTH_PIER[3] - HT.HEARTH_PIER[1]:g} ft")
    rb, fb_ = R["ring_beam"], R["floor_beams"]
    rw, ra = R["round_wall"], R["round_arches"]; bal, unb = ra["balanced"], ra["unbalanced"]
    add("Foundation", "Heater: round wall on rock (basin, pit, people, the floor round it, the wall)", br["round_wall_kPa"], br["rock_kPa"], "kPa", f"{br['round_wall_kN']} kN factored on {rw['foot_m2']} m2 of footing course, {fb_['reactions_kN']} kN of it from the hall beams on the ledge and {fb_['joists_kN']} kN from the joists; pit live load {LIVE_PIT} kPa (ASSUMED)")
    add("Heater", "Round wall: compression at its narrowest course (arches and niches out)", rw["min_course_MPa"], rw["limit_MPa"], "MPa", f"Course at z {rw['min_course_z']:g}: {rw['min_course_m2']} m2 of sandstone; limit 0.2 f'c")
    add("Heater", "Round wall: bearing under each arch's springer", rw["springer_MPa"], rw["limit_MPa"], "MPa", f"{rw['springer_kN']} kN (half the arch and its load, and the wall's to the stone zone's edge) on {rw['springer_m2']} m2")
    add("Heater", "Round room arches, stone only: thrust line in the ring (geometric safety factor, balanced load)", 2.0, bal["gsf"], "-", f"{ra['span_ft']:g} ft semicircle, {ra['ring_ft'] * 12:.1f} in ring x 2 ft; {bal['load_kN']} kN on it (the ring beam's whole load over it, the beam's own span ignored); least thrust {bal['H_kN']} kN; needs a ring of {bal['t_min_ft'] * 12:.1f} in")
    add("Heater", "Round room arches, stone only: unbalanced (one half dead load only)", 2.0, unb["gsf"], "-", f"least thrust {unb['H_kN']} kN; needs a ring of {unb['t_min_ft'] * 12:.1f} in")
    add("Heater", "Round room arches: sliding on the voussoir joints along that thrust line", round(max(bal["shear_ratio"], unb["shear_ratio"]), 3), round(bal["mu"], 3), "-", "shear / normal force on the worst joint; friction 0.6 / 1.5 (the safety factors above are for lines that also do not slide)")
    add("Heater", "Round wall: the shorter wall between the arches under one arch's thrust (resultant in the kern)", rw["jamb_e_ft"], rw["jamb_kern_ft"], "ft", f"{rw['jamb_ft']} ft run, its weight (0.9) and its share of the beam; thrust at the springing")
    add("Heater", "Pit ring beam over each round-room arch: bending, stone", rb["stress_MPa"], rb["limit_MPa"], "MPa", f"{rb['clear_ft']} ft clear over an arch (the wall carries it elsewhere), {rb['w_kNm']} kN/m factored (all of the pit on the ring); ring and ledge as one L section, the basin over it ignored; simple span, the arch under it ignored; limit 20% MOR")
    add("Foundation", "Heater: soapstone base on the basin over the hearth pier", br["column_on_pier_MPa"], .25 * SFC, "MPa", "0.25 f'c of the sandstone below")
    add("Heater", "Pit basin slab: radial span, hearth pier to ring beam", bs["stress_MPa"], bs["limit_MPa"], "MPa", f"{bs['span_m']} m span, {bs['t_m'] * 1000:.0f} mm sandstone, {bs['w_kPa']} kPa factored; limit 20% MOR")
