"""The masonry heater in the great hall (rockhouse.heater): what it weighs, its output and surface temperatures, and the stone-only checks.

Sizing rules (contraflow practice, EN 15544 / ASTM E1602 form; ASSUMED until checked against the full texts):
  firebox inner surface (walls, floor, ceiling, less the doors) >= 900 cm2 per kg of fuel; flue-gas path >= 1.3 sqrt(m) metres;
  heat to the room 0.78 x 4.16 kWh per kg (78 %, wood at 15-20 % moisture), released over about a day from a heavy store.
Surface temperatures: the release curve P(t) = E t / tau^2 exp(-t / tau) (tau 6 h for a store over 6 t) at its peak, 85 % of it through the
lower body (the gas path: firebox, bell, down channels, floor loop) and 15 % through the column round the flue; a combined surface
coefficient of 9 W/m2K (convection about 3.5, radiation about 5.5 at 50 C); the hot band at the door surround 1.5 x the body's mean rise.
Stone only: no steel holds stone. The column stands on the hearth pier and is held at the top, in service, by the attic floor's frame round
the core (lateral bearing only), and always by the stone yoke between the rib leaves at z 55-57.
Units: feet in, SI out. x east, y north, z up; main floor z = 0."""
import math
from functools import lru_cache
from .. import heater as HT

FT, G = 0.3048, 9.81; FT3 = FT ** 3
KWH_KG, ETA, FUEL, PATH_FT, TAU_H, H_SURF, T_ROOM, HOT = 4.16, .78, 24, 36.0, 6.0, 9.0, 20.0, 1.5
CP = dict(soapstone=.98, sandstone=.92, firebrick=1.0)                     # kJ/kgK
VOIDS = dict(bell=2.5 * 1.8 * 3.5, down_channels=2 * 1.0 * 1.0 * 7.5, floor_loop=2 * 1.5 * 2.5 * .9, riser=1.33 * 1.0 * 7.5)   # ft3 inside the lower body (round 3's core)
LIVE_PIT = 4.8                                                              # kPa on the pit: assembly use, ASSUMED (more than the 2.4 floor value)


@lru_cache(maxsize=1)
def volumes():
    """ft3 of each heater part, from the same solids as the scene (rockhouse.heater.solids)."""
    return {n: (mat, m.volume()) for n, (mat, m) in HT.solids().items()}


def kN(ft3, mat): return ft3 * FT3 * HT.RHO[mat if mat in HT.RHO else "sandstone"] * G / 1000


def run(h):
    V = volumes(); v = lambda n: V[n][1]; fb = HT.FB; R = {}
    fl = (fb["w"] + .42) * (fb["d"] + .42) * (fb["h"] + .42); fw, fd = HT.STACK["flue"][0] / 12, HT.STACK["flue"][1] / 12
    flue_col = fw * fd * (HT.CEIL - HT.FORM["zc"]); voids = sum(VOIDS.values())
    lo = sum(HT.area_se(*HT.section(HT.FL + (i + .5) * .05)) * .05 for i in range(int((HT.FORM["zc"] - HT.FL) / .05)))      # the lower body, FL to the flare's top
    col = v("heater_column") - voids - flue_col; lo_net = lo - fl - voids; up_net = col - lo_net
    W = dict(column=kN(col, "soapstone"), firebox=kN(v("heater_firebox"), "firebrick"), core=kN(v("heater_core") - fw * fd * (HT.CORE["z"][1] - HT.CORE["z"][0]), "sandstone"),
             rec_shell=kN(v("heater_rec_shell") + v("heater_cleanout"), "sandstone"), yoke=kN(v("heater_yoke"), "sandstone"))
    S = HT.STACK; x0, x1 = S["x"]; y0, y1 = S["y"]; top = HT.stack_top(h.ridge_top); zl = min(h.z_top(y0), h.z_top(y1)); Hs = top - zl + S["posts"] + S["cap"]
    A_st = (x1 - x0) * (y1 - y0) - fw * fd; W["stack"] = kN(A_st * (top - S["z0"]) + (x1 - x0 + 2 * S["cap_over"]) * (y1 - y0 + 2 * S["cap_over"]) * S["cap"] + 4 * .25 * S["posts"], "granite")
    pit = {n: kN(m_[1], m_[0]) for n, m_ in V.items() if n.startswith("heater_pit") or n in ("heater_hearth_ring", "heater_toe_plinths")}
    W.update(pit_stone=sum(pit.values()), basin=kN(v("heater_basin"), "sandstone"), ring_beam=kN(v("heater_ring_beam"), "sandstone"), piers=kN(v("heater_piers"), "sandstone"),
             hearth_pier=kN(v("heater_hearth_pier"), "sandstone"))
    R["weight_kN"] = {k: round(x, 1) for k, x in W.items()}; R["mass_t"] = round(sum(W.values()) / G, 1); R["soapstone_t"] = round(W["column"] / G, 1)
    R["soapstone_ft3"] = round(col + v("heater_cleanout"), 1)
    # ---- output
    A = (2 * fb["d"] * fb["h"] + 2 * fb["w"] * fb["h"] + 2 * fb["w"] * fb["d"] - 2 * fb["door"][0] * fb["door"][1]) * FT ** 2; m_fire = A / .09
    L = PATH_FT * FT; E = ETA * KWH_KG * FUEL; act = lo_net * FT3 * HT.RHO["soapstone"]; rise = E * 3600 / (act * CP["soapstone"])
    peak = E / (TAU_H * math.e)                                              # kW, at t = tau
    per = lambda z: sum(math.hypot(*(a - b for a, b in zip(p, q))) for p, q in zip(HT.outline(z), HT.outline(z)[1:] + HT.outline(z)[:1]))
    A_lo = sum(per(HT.FL + (i + .5) * .25) * .25 for i in range(int((HT.FORM["zc"] - HT.FL) / .25))) * FT ** 2
    A_up = sum(per(HT.FORM["zc"] + (i + .5) * .25) * .25 for i in range(int((HT.ZT - HT.FORM["zc"]) / .25))) * FT ** 2
    d_lo = .85 * peak * 1000 / (H_SURF * A_lo); d_up = .15 * peak * 1000 / (H_SURF * A_up)
    R["output"] = dict(firebox_m2=round(A, 2), fuel_max_kg=round(m_fire, 1), fuel_kg=FUEL, heat_kwh=round(E, 1), kw_12h=round(E / 12, 2), kw_24h=round(E / 24, 2), peak_kw=round(peak, 2),
                       path_m=round(L, 2), path_min_m=round(1.3 * math.sqrt(FUEL), 2), active_t=round(act / 1000, 1), mean_rise_K=round(rise, 1),
                       body_m2=round(A_lo, 1), column_m2=round(A_up, 1), t_body=round(T_ROOM + d_lo, 0), t_hot=round(T_ROOM + HOT * d_lo, 0), t_column=round(T_ROOM + d_up, 0),
                       burn_h=2.0, firings="one a day; two in the coldest weeks")
    # ---- stability, stone only
    sa = h.p["climate"]["Sa02"]; b = 2 * HT.FORM["ac"]
    zb0, zb1 = HT.REC["bend0"], HT.rake_top(); off = HT.REC["ridge_y"] - HT.C[1]; zy = sum(HT.YOKE["z"]) / 2
    f_r = (zb1 - zb0) / (S["z0"] - HT.REC["z0"]); f_u = (S["z0"] - zb1) / (S["z0"] - HT.REC["z0"])
    M_lean = W["rec_shell"] * f_r * off / 2 + (W["rec_shell"] * f_u + W["stack"]) * off               # kN ft: the rake puts the shell above it and the stack 5 ft north
    above_col = W["core"] + W["rec_shell"] + W["stack"]
    Wc = W["column"] * up_net / col; hc = HT.REC["z0"] - HT.FORM["zc"]; lam_s = (1 + 2 * above_col / Wc) * b / hc
    R["column_service"] = dict(b_ft=b, h_ft=round(hc, 2), own_kN=round(Wc), carried_kN=round(above_col), capacity_g=round(lam_s, 3), demand_g=round(sa / 1.5, 3))
    Wt = Wc + W["core"] + W["rec_shell"] * (zy - HT.REC["z0"]) / (S["z0"] - HT.REC["z0"]); St = W["rec_shell"] * (S["z0"] - zy) / (S["z0"] - HT.REC["z0"]) + W["stack"]
    Ht = zy - HT.FORM["zc"]; lam_t = 4 * (1 + 2 * St / Wt) * b / Ht
    R["column_stone_only"] = dict(b_ft=b, h_ft=round(Ht, 2), own_kN=round(Wt), carried_kN=round(St), capacity_g=round(lam_t, 3), demand_g=round(sa / 1.5, 3),
                                  rule="three-hinge mechanism between the flare's top and the stone yoke: 4 (b / H) (1 + 2 S / W)")
    H_serv = M_lean / (zy - HT.REC["z0"]); H_stone = M_lean / (zy - HT.FL); He = .625 * sa * (W["rec_shell"] + W["stack"])
    span = HT.YOKE["x"][1] - HT.YOKE["x"][0]; yb = HT.YOKE["y"][0][1] - HT.YOKE["y"][0][0]; yd = HT.YOKE["z"][1] - HT.YOKE["z"][0]
    P = H_serv + He; M = P * span * FT / 4; Sm = (yd * FT) * (yb * FT) ** 2 / 6; lim = h.p["materials"]["sandstone"]["mor"] * h.p["materials"]["long_term_stress_ratio"]
    R["yoke"] = dict(lean_kNft=round(M_lean, 1), lean_thrust_kN=round(H_serv, 1), lean_thrust_stone_only_kN=round(H_stone, 1), seismic_kN=round(He, 1), load_kN=round(P, 1), span_ft=span,
                     section_ft=(yb, yd), stress_MPa=round(M / Sm / 1000, 3), limit_MPa=lim, bearing_MPa=round(P / (yb * FT * yd * FT) / 1000, 3))
    vp = .3 * sa * 4.0; lam = min(x1 - x0, y1 - y0) / Hs; Mw = h.p["climate"]["q50"] * 1.17 * 2.0 * 1.3 * (x1 - x0) * FT * (Hs * FT) ** 2 / 2; Rw = W["stack"] * min(x1 - x0, y1 - y0) * FT / 2
    R["stack"] = dict(top_z=round(top + S["posts"] + S["cap"], 2), shaft_top=round(top, 2), above_ridge_ft=S["above"], free_h_ft=round(Hs, 2), weight_kN=round(W["stack"]), demand_g=round(vp, 3),
                      capacity_g=round(lam, 3), sliding_fs=round(.6 / vp, 2), wind_kNm=round(Mw, 1), wind_resist_kNm=round(Rw, 1))
    # ---- bearing: the hearth pier carries the heater, the core, the rec-room shell and the stack; the eight ring piers the basin, the pit and the people
    hp = HT.HEARTH_PIER; A_hp = (hp[2] - hp[0]) * (hp[3] - hp[1]) * FT ** 2
    N_hp = 1.25 * (W["column"] + W["firebox"] + W["core"] + W["rec_shell"] + W["stack"] + W["hearth_pier"] + pit.get("heater_hearth_ring", 0))
    pit_A = math.pi * (HT.PIT["r_rim"] * FT) ** 2; N_ring = 1.25 * (W["basin"] + W["ring_beam"] + W["piers"] + W["pit_stone"] - pit.get("heater_hearth_ring", 0)) + 1.5 * LIVE_PIT * pit_A
    A_p = len(HT.piers()) * (HT.PIERS["size"] * FT) ** 2
    R["bearing"] = dict(hearth_pier_kN=round(N_hp), hearth_pier_kPa=round(N_hp / A_hp), ring_piers_kN=round(N_ring), ring_pier_kPa=round(N_ring / A_p), rock_kPa=h.p["rock_bearing_kpa"],
                        column_on_pier_MPa=round(1.25 * (W["column"] + W["core"] + W["rec_shell"] + W["stack"]) / (HT.area_se(*HT.section(HT.FL)) * FT ** 2) / 1000, 3))
    # the basin slab: radial strips from the hearth pier to the ring beam, under the flags, the sofas and people
    t_ = (HT.BASIN["slab"][1] - HT.BASIN["slab"][0]) * FT; L_ = (HT.BASIN["ring"][0] - min(hp[2] - hp[0], hp[3] - hp[1]) / 2) * FT
    w_ = 1.25 * (t_ * 23.0 + .5 * FT * 23.0) + 1.5 * LIVE_PIT; Mb = w_ * L_ ** 2 / 8
    R["basin"] = dict(span_m=round(L_, 2), t_m=round(t_, 3), w_kPa=round(w_, 1), stress_MPa=round(Mb / (t_ ** 2 / 6) / 1000, 3), limit_MPa=lim)
    return R


def checks(h, add):
    """The heater's rows for calcs.checks.run."""
    R = run(h); o = R["output"]; cs, ct, y, st, br, bs = R["column_service"], R["column_stone_only"], R["yoke"], R["stack"], R["bearing"], R["basin"]
    add("Heater", "Fuel a firing vs the firebox (900 cm2 a kg, two glass doors)", o["fuel_kg"], o["fuel_max_kg"], "kg", f"Firebox {HT.FB['w']:g} x {HT.FB['d']:g} x {HT.FB['h']:g} ft, inner surface {o['firebox_m2']} m2 less both doors")
    add("Heater", "Flue-gas path vs the minimum for the fuel load", o["path_min_m"], o["path_m"], "m", "1.3 sqrt(m): firebox, bell, two down channels, the floor loop under the hearth ring, riser")
    add("Heater", "Surface at the door surround (hot band), at the peak of release", o["t_hot"], 80.0, "C", f"Body mean {o['t_body']:.0f} C over {o['body_m2']} m2, x{HOT} at the doors; {o['heat_kwh']} kWh a firing, peak {o['peak_kw']} kW (ASSUMED 80 C touch limit)")
    add("Heater", "Column, in service: rocking between the flare and the attic floor (stone)", cs["demand_g"], cs["capacity_g"], "g", f"(1 + 2S/W) b/h, b {cs['b_ft']:g} ft, h {cs['h_ft']} ft, carrying {cs['carried_kN']} kN; Sa(0.2)/1.5")
    add("Heater", "Column and flue, no steel: three-hinge rocking between the flare and the stone yoke", ct["demand_g"], ct["capacity_g"], "g", f"4 (b/H)(1 + 2S/W), H {ct['h_ft']} ft; the attic floor and its frame ignored")
    add("Heater", "Stone yoke: lean of the rake plus seismic, horizontal bending", y["stress_MPa"], y["limit_MPa"], "MPa", f"{y['load_kN']} kN at mid-span of {y['span_ft']:g} ft, one beam {y['section_ft'][0]:g} x {y['section_ft'][1]:g} ft; limit 20% MOR")
    add("Heater", "Stack on the ridge: rocking, stone only", st["demand_g"], st["capacity_g"], "g", f"Rigid block {HT.STACK['x'][1] - HT.STACK['x'][0]:g} x {HT.STACK['y'][1] - HT.STACK['y'][0]:g} ft, {st['free_h_ft']} ft free; 0.3 Sa Sp, Sp 4 (roof element)")
    add("Heater", "Stack on the ridge: 1/50 wind overturning", st["wind_kNm"], st["wind_resist_kNm"] / 1.5, "kNm", "Restoring moment of its own weight / 1.5")
    add("Foundation", "Heater: hearth pier on rock (heater, core, rec-room shell, stack)", br["hearth_pier_kPa"], br["rock_kPa"], "kPa", f"{br['hearth_pier_kN']} kN factored on {HT.HEARTH_PIER[2] - HT.HEARTH_PIER[0]:g} x {HT.HEARTH_PIER[3] - HT.HEARTH_PIER[1]:g} ft")
    add("Foundation", "Heater: eight ring piers on rock (basin, pit, people)", br["ring_pier_kPa"], br["rock_kPa"], "kPa", f"{br['ring_piers_kN']} kN factored; pit live load {LIVE_PIT} kPa (ASSUMED)")
    add("Foundation", "Heater: soapstone base on the basin over the hearth pier", br["column_on_pier_MPa"], .25 * 70, "MPa", "0.25 f'c of the sandstone below")
    add("Heater", "Pit basin slab: radial span, hearth pier to ring beam", bs["stress_MPa"], bs["limit_MPa"], "MPa", f"{bs['span_m']} m span, {bs['t_m'] * 1000:.0f} mm sandstone, {bs['w_kPa']} kPa factored; limit 20% MOR")
