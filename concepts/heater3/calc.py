"""Round 3 sizing and stone-only checks: the heater (contraflow rules of concepts/heater/sizing.py), quantities from the loft's own sections,
the tall column in the hall (rocking between the hearth and the attic floor), the rec-room shell with its 5 ft offset to the ridge and the
stone collar beam that takes the offset's thrust, and the stack on the ridge.

    uv run python -m concepts.heater3.calc            # writes out/heater_concepts3/calc.json
"""
import json
import math
from pathlib import Path

from concepts.heater import sizing as SZ
from concepts.heater2 import calc as C2
from concepts.heater3 import form as FM

FT, G = 0.3048, 9.81; GAM = C2.GAM; SA = C2.SA02; LIM = C2.MOR["sandstone"] * C2.RATIO
OUT = Path("/games/Projects/RockHouse/out/heater_concepts3")
PATH_FT = 36.0; FUEL = 24; FLUE_FT2 = 12 * 16 / 144


def kN(ft3, mat="sandstone"): return ft3 * FT ** 3 * GAM[mat] * G / 1000


def loft_volume(v, z0, z1, dz=.02):
    n = int((z1 - z0) / dz); return sum(FM.area(*FM.section(v, z0 + (i + .5) * dz)[:3]) * dz for i in range(n))


def capital_volume(v, k=400):
    if not v["cap"]: return 0.0
    vol = 0.0
    for i in range(k):
        za, a, n = FM.capital(v, i / k); zb, b, m = FM.capital(v, (i + 1) / k); vol += FM.area((a + b) / 2, (a + b) / 2, (n + m) / 2) * (zb - za)
    return vol


def option(k):
    v = FM.variant(k); P = v["pit"]; cy = v["c"][1]; fb = FM.FB
    top = v["cap"]["z"] if v["cap"] else FM.HALL["ceil"]
    base = loft_volume(v, FM.FL, v["zc"]); col = loft_volume(v, v["zc"], top) + capital_volume(v)
    voids = (fb["w"] + .42) * (fb["d"] + .42) * (fb["h"] + .42) + 2.5 * 1.8 * 3.5 + 2 * 1.0 * 1.0 * 7.5 + 2 * 1.5 * 2.5 * .9 + 1.33 * 1.0 * 7.5     # firebox, bell, two down channels, plenum, riser
    base_net = base - voids; col_net = col - FLUE_FT2 * (24.0 - v["zc"]) - (capital_volume(v) * .55 if v["cap"] else 0)                            # the capital is hollowed behind a 9 in shell
    gap = P["gap"]; f_ring = 1 - 4 * gap / (2 * math.pi * (P["r_back"] + P["r_rim"]) / 2)
    rim = math.pi * (P["r_rim"] ** 2 - P["r_back"] ** 2) * (P["rim_top"] + 2.6) * f_ring
    basin = math.pi * P["r_rim"] ** 2 * .85; floor = math.pi * P["r_back"] ** 2 * .25
    ring_wall = 8 * 2.0 * 2.0 * (14.0 - 2.6) + 2 * math.pi * (P["r_rim"] - .75) * 1.5 * 1.5; pier = 2 * v["a0"] * 2 * v["b0"] * (14.0 - 2.6) * .8
    # the rec room: a 3.5 ft square hollow shell, plumb 9 ft from the attic floor, raked 30 degrees to the ridge line, then plumb to the roof
    off = 25.0 - cy; h_rake = off / math.tan(math.radians(30)); z_bend0 = FM.HALL["attic"] + 9.0; z_bend1 = z_bend0 + h_rake; z_roof = C2.z_plank(25.0) - .2
    A_sh = 3.5 ** 2 - (3.5 - 2 * .67) ** 2; L_sh = 9.0 + off / math.sin(math.radians(30)) + (z_roof - z_bend1); shell = A_sh * L_sh; collar = 9 * 2.5 * 2
    st = C2.stack(4.0, 23.0, 27.0)
    vol = dict(sandstone=base_net + col_net + rim + basin * .5 + ring_wall + pier + shell + collar, black_granite=math.pi * P["hearth_r"] ** 2 * .25 + (2 * 2.6 * 2.6 * .3 if v["surround"] else 0) + 2.4 * math.pi * (FM.WELL_R + .25) * .5 * 2.1,
               firebrick=(fb["w"] + .42) * (fb["d"] + .42) * (fb["h"] + .42) - fb["w"] * fb["d"] * fb["h"] + 14, granite=st["weight_kN"] / (GAM["granite"] * G / 1000) / FT ** 3)
    if v["mat_lo"] == "black_polished":                                    # variant 2: the lower loft is diabase up to the seam (about 10.5 ft on average)
        lo = loft_volume(v, FM.FL, 10.5) - voids; vol["sandstone"] -= lo; vol["black_granite"] += lo
    kg = {m: round(x * FT ** 3 * GAM[m]) for m, x in vol.items()}; t = lambda f3: round(f3 * FT ** 3 * GAM["sandstone"] / 1000, 1)
    parts = dict(hearth_and_column=t(base_net + col_net), pit_rim_floor_basin=t(rim + basin * .5 + floor), basement_piers_and_ring_beam=t(ring_wall + pier), rec_room_shell_and_collar=t(shell + collar), stack=round(st["weight_kN"] / G, 1))
    active = base_net * FT ** 3 * GAM["sandstone"] + floor * FT ** 3 * GAM["sandstone"] * .5
    h = SZ.heater(v["name"], (fb["w"], fb["d"], fb["h"]), PATH_FT, FUEL, active_kg=active)
    A, mf = SZ.firebox(fb["w"], fb["d"], fb["h"], fb["door"]); mf2 = (A - fb["door"][0] * fb["door"][1] * FT ** 2) / .09; h["fuel_max_firebox_2doors_kg"] = round(mf2, 1)
    # seismic: the hall column, braced at the top of the flare and at the attic floor, carrying the rec-room shell and the stack
    W_shell = kN(shell); W_col = kN(col_net * (FM.HALL["attic"] - v["zc"]) / (24.0 - v["zc"]) if not v["cap"] else col_net); S = W_shell + st["weight_kN"]
    b = 2 * v["at"]; hcol = FM.HALL["attic"] - v["zc"]; a_col = (1 + 2 * S / W_col) * b / hcol
    # the 30 degree rake in the rec room puts the shell above it and the stack off the plumb line by `off`: the moment comes out as a couple
    # between the collar beam (z 46) and the attic floor; the collar spans 9 ft between the rib leaves and takes it in horizontal bending
    W_up = kN(A_sh * (z_roof - z_bend1)) + st["weight_kN"]; Hs = W_up * off / (46.0 - FM.HALL["attic"]); He = .625 * SA * W_shell
    Sm = (2 * FT) * (3.0 * FT) ** 2 / 6; sig = (Hs + He) * 9 * FT / 4 / Sm / 1000
    rec = C2.braced(3.5, (z_roof - FM.HALL["attic"]) / 2, W_shell / 2, st["weight_kN"])
    out = dict(name=v["name"], title=v["title"], centre=v["c"], size=dict(pit_dia_ft=2 * P["r_rim"], pit_depth_in=-FM.FL * 12, sofa_ring_ft=(P["r_front"], P["r_back"]), aisle_ft=gap,
               base_ft=(2 * v["a0"], 2 * v["b0"]), column_ft=round(2 * v["ac"], 2), column_top_ft=round(2 * v["at"], 2), capital_dia_ft=2 * v["cap"]["a"] if v["cap"] else None, landing_dia_ft=2 * FM.LANDING_R, oculus_dia_ft=2 * FM.WELL_R),
               heater=h, volumes_ft3={m: round(x, 1) for m, x in vol.items()}, mass_kg=kg, mass_t=round(sum(kg.values()) / 1000, 1), parts_t=parts,
               hearth_t=round(kN(base_net + col_net) / G, 1), stack=st,
               column=dict(width_ft=round(b, 2), braced_height_ft=hcol, own_kN=round(W_col), carried_kN=round(S), capacity_g=round(a_col, 2), demand_g=SA, fs=round(a_col / SA, 1)),
               rec_shell=dict(offset_ft=round(off, 2), rake_rise_ft=round(h_rake, 1), weight_kN=round(W_shell), lean_thrust_kN=round(Hs, 1), seismic_kN=round(He, 1), collar_stress_MPa=round(sig, 2), limit_MPa=LIM, ok=sig <= LIM, rocking=rec))
    return out


def main():
    R = {FM.VARIANTS[k]["name"]: option(k) for k in FM.VARIANTS}; OUT.mkdir(parents=True, exist_ok=True); (OUT / "calc.json").write_text(json.dumps(R, indent=1))
    for n, r in R.items():
        h = r["heater"]; print(n, r["size"]); print(f"   mass {r['mass_t']} t {r['parts_t']} | fuel {h['fuel_kg']} kg (firebox max {h['fuel_max_firebox_2doors_kg']}), {h['heat_kwh']} kWh, {h['kw_12h']} kW/12h, path {h['path_m']} m (min {h['path_min_m']}), active {h['active_mass_t']} t, rise {h['mean_rise_K']} K")
        print("   column", r["column"]); print("   rec", r["rec_shell"]); print("   stack FS", r["stack"]["rocking_fs"], "vol", r["volumes_ft3"])


if __name__ == "__main__":
    main()
