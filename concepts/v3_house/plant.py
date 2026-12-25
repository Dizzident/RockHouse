"""v3 house: its heat, bores, battery, generator and septic bed, by v2's own methods and numbers (rockhouse/calcs/mep.py and envelope.leakage; params.yaml `mep`, `thermal`), so that nothing is smaller than v2's rule gives.
size(UA, UAf, V, zr, L, D, m2, beds, fu) -> dict. UA: W/K to the outdoor air, bridges in; UAf: W/K of the floor on the rock; V: m3; zr: ft from the ground to the ridge; L, D: ft outside; m2: finished floor; fu: fixture units."""
import math, sys
from functools import lru_cache
from pathlib import Path
import numpy as np, yaml
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rockhouse.calcs.mep import E1, W_rh, fls
from rockhouse.calcs.heater import ETA, KWH_KG
ALL = yaml.safe_load((Path(__file__).resolve().parents[2] / "params.yaml").read_text()); P, T = ALL["mep"], ALL["thermal"]; TI, TO = T["t_in"], ALL["climate"]["t_heat"]; TF = -2.                       # TF: what the floor on the rock loses to on the coldest day, between the deep rock (6 C) under its middle and the air at its edge (ASSUMED)
WOOD = 2 * 14 * ETA * KWH_KG / 24                                   # kW: the masonry heater fired twice a day with 14 kg, for an outage (not counted in the sizes)


def leak(V, zr, L, D, to):
    """kg/s of outdoor air that leaks in (LBL, as envelope.leakage: leaks spread over walls, gables and roof)."""
    a = T["air"]; n = a["n_exp"]; ze = zr - D / 2; z = np.linspace(0, zr, 401); z = (z[1:] + z[:-1]) / 2; w = np.where(z < ze, 2 * (L + D), 2 * L * 1.414 + 2 * D * (zr - z) / (zr - ze)); w = w / w.sum(); C = a["ach50"] * V / 3600 / 50 ** n; r = lambda t: 98000 / (287.05 * (t + 273.15)); ro, ri = r(to), r(TI); lo, hi = 0., zr
    for _ in range(50):
        zn = (lo + hi) / 2; dp = 9.81 * (ro - ri) * (z - zn) * .3048; q = C * w * np.abs(dp) ** n; i, o = ro * q[dp < 0].sum(), ri * q[dp > 0].sum(); lo, hi = (lo, zn) if i > o else (zn, hi)
    ela = C * 4 ** n / math.sqrt(8 / 1.2) * 1e4; return math.hypot(i, ro * ela * math.sqrt(a["c_wind"]) * a["wind_ms"] / 1000)


@lru_cache(None)
def pulse(n, depth):
    """v2's bore field (three pulses, finite line source, 30 years) with n bores: resistances and the drift one bore gives the others, per W/m."""
    g = P["ground"]; k, al, rb = g["k"], g["k"] / g["rho_c"], g["r_bore"]; Gf = lambda t: E1(rb * rb / (4 * al * t)) / (4 * math.pi * k); t1, t2, t3 = g["years"] * 365 * 86400, 30 * 86400, 6 * 3600; own = lambda t, r: fls(k, al, depth, g["top"], t, r)
    xy = [(i % g["cols"] * g["spacing"], i // g["cols"] * g["spacing"]) for i in range(n)]; far = lru_cache(None)(lambda r: own(t1, r)); tp = np.mean([sum(far(round(math.dist(a, b), 6)) for b in xy if a != b) for a in xy]) if n > 1 else 0.
    return own(t1 + t2 + t3, rb) - own(t2 + t3, rb), Gf(t2 + t3) - Gf(t3), Gf(t3), tp


def bores(qa, qm, qh, deepest=180):
    """(number, depth in m): v2's rule for its 150 m holes; or, where that takes fewer metres, one hole less and each a little deeper, up to `deepest`."""
    g = P["ground"]; best = None
    for n in range(1, 40):
        for L in range(int(g["depth"]), deepest + 1, 5):
            a, m, d, tp = pulse(n, L); head = g["t_g"] - g["t_f_min"] - qa / (n * L) * tp
            if head > 0 and (qa * a + qm * m + qh * (g["R_b"] + d)) / head <= n * L: best = min(best or (9e9,), (n * L, n, L)); break
        if best and n * g["depth"] >= best[0]: return best[1], best[2]


def size(UA, UAf, V, zr, L, D, m2, beds, fu, days=3, persons=8, hood=400, range_kw=0., fire=False):
    """days: how long the battery carries the whole house at -25 C. fire: count the masonry heater, lit twice a day, in an outage. range_kw: a gas range on the same tank."""
    DO, HU, HD, gp, dh, el, bt, gn, sp = (P[k] for k in ("doas", "humid", "hood", "gshp", "dhw", "elec", "battery", "generator", "septic")); Q = max(DO["obc"]["primary"] + DO["obc"]["bed"] * (beds - 1) + DO["obc"]["room"] * 13, .15 * m2 + 3.5 * (beds + 1)); pa = P["design"]["p_atm"]
    rh = lambda t: T["rh_winter"] + (HU["rh_cold"] - T["rh_winter"]) * min(1., max(0., (HU["t_reset"] - t) / (HU["t_reset"] - TO)))
    moist = lambda t: max(0., (leak(V, zr, L, D, t) + 1.2 * Q / 1000 * (1 - DO["eff_lat"])) * (W_rh(TI, rh(t), pa) - W_rh(t, HU["rh_out"], pa)) - HU["gain_kg_day"] / 86400); mua = lambda t: 1.2 * hood * 1.006 * (HD["t_makeup"] - t) * HD["hours_day"] / 24
    heat = lambda t: (UA + leak(V, zr, L, D, t) * 1006 + 1.2 * Q * (1 - DO["eff_design"])) * (TI - t) + UAf * (TI - TF) * (TI - t) / (TI - TO) + moist(t) * 2.5e6 + mua(t); Hd = heat(TO); gshp = next(s for s in (17, 22, 26, 33, 40, 45, 60, 90) if s * gp["derate_design"] * 1000 >= Hd)
    ts, hdd = T["air"]["t_season"], T["hdd"]; dh_ = hdd / (18 - ts) * 24 / 1000; Qh = UA * hdd * 24 / 1000 + UAf * (TI - T["t_deep"]) * 8.76 + (1.2 * Q * (1 - DO["eff_sens"]) + leak(V, zr, L, D, ts) * 1006) * hdd * 24 / 1000 + (moist(ts) * 2.5e6 + mua(ts)) * dh_; cool = .035 * m2 * gp["cool_eflh"]      # 35 W/m2 of cooling plant (v2: 34)
    dday = persons * 50 * 4.186 * (dh["t_store"] - dh["t_cold"]) / 3600; dg = dday * (1 - 1 / dh["cop"]) / 24 * 1000; qa = (Qh * (1 - 1 / gp["scop"]) - cool * (1 + 1 / gp["eer_cool"])) / 8.76 + dg; qm = Qh * gp["jan_hdd_share"] * (1 - 1 / gp["scop"]) / .744 + dg; qh = Hd * (1 - 1 / gp["cop_design"]) + dh["hp_kw"] * 1000 * (1 - 1 / dh["cop"])
    pumps, erv = .8, .35 * Q / 150; dl = {k: a * b for k, (a, b) in el["daily"].items() if k not in ("wine cooling", "service cabinet heater")}; day = (heat(P["design"]["t_snap"]) / 1000 - (WOOD if fire else 0)) * 24 / gp["cop_snap"] + dday / dh["cop"] + (pumps + erv) * 24 + el["base_load_kwh_day"] + sum(dl.values()) + HD["fan_w"] / 1000 * HD["hours_day"]
    full = lambda kwh: math.ceil(kwh / (bt["dod"] * bt["eta"] * bt["eol"]) / bt["module_kwh"]) * bt["module_kwh"]; ess = sum(a * b for k, (a, b) in P["essentials_kw"].items() if k != "cabinet_heater") + erv * 24
    peak = Hd / 1000 / gp["cop_design"] + pumps + erv + dh["hp_kw"] / dh["cop"] + el["base_peak_kw"] + 1.1 + HD["fan_w"] / 1000; need = max(peak, day / 24 + gn["charge_kw"] * .5) * gn["margin"]; gen = next(s for s in gn["sizes_kw"] if s >= need)
    kg = (gen / gn["eff"] + range_kw) / 12.87; tank = next(t for t in gn["tanks_usg"] if t * 3.785 >= day / gn["eff"] / 7.03 * gn["days"] / gn["fill"]); D_, L_ = gn["tank_in"][tank]; nat = lambda t: D_ * L_ * gn["k_20pct"] * float(np.interp(t * 1.8 + 32, [-15.001, -15, -10, -5, 0, 5, 10], [0, .25, .5, .75, 1, 1.25, 1.5])) / 3412 / 12.87
    qb = next(q for n, q in reversed(sp["beds"]) if min(beds, 5) >= n) + max(0, beds - 5) * sp["per_bed_over5"]; ar = m2 * sp["partitions"]; lpd = qb + max(sum(math.ceil(max(0., min(ar, b) - a) / 10) * l for a, b, l in sp["area_steps"]), max(0, math.ceil(fu - sp["fu_over"])) * sp["per_fu"]); side = math.sqrt(max(lpd / sp["stone_loading"], lpd * sp["sand_T"] / 850))
    return dict(kw=Hd / 1000, gshp=gshp, vent=Q, heat_kwh=Qh, **dict(zip(("bores", "bore_m"), bores(qa, qm, qh))), day=day, ess_day=ess, battery=full(day * days), battery_ess=full(ess * days), pcs=math.ceil(peak * bt["pcs_margin"] / 5) * 5, gen=gen, tank=tank, vaporizer=0 if nat(TO) >= kg else 15 if kg <= 15 else 25, fuel=(kg, nat(TO)), lpd=lpd, bed=(side + 2) * (side + 2 + sp["mantle_m"]), humid=moist(TO) * 3600)


if __name__ == "__main__": print(size(300, 27, 1150, 40, 71, 33, 402, 5, 34)); print(size(300, 27, 1150, 40, 71, 33, 402, 5, 34, fire=True)["battery"], WOOD)
