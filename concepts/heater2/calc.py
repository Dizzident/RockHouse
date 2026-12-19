"""Sizing and stone-only checks for the second-round heater options: the heater (contraflow rules of concepts/heater/sizing.py),
its quantities, the chimney column in the hall and in the rec room (seismic rocking between the levels that brace it), the collar
beam that braces it at mid-height in the rec room, and the stack on the ridge.

    uv run python -m concepts.heater2.calc            # writes out/heater_concepts2/calc.json

Seismic demand on stone braced by the building: Sa(0.2) = 0.20 g, elastic, as rockhouse/calcs/checks.py takes it for the piers. The stack
above the roof is a part: Vp = 0.3 Sa Sp with Sp = 4 (0.24 g), as before. A column braced at two levels rocks as two rigid halves
hinging at mid-height; it holds while a <= (1 + 2 S / W) b / h, with W its own weight between the braces, S the weight it carries from
above, b its width and h the braced height. Stone tension is held to 20 % of the modulus of rupture (params long_term_stress_ratio)."""
import json
import math
from pathlib import Path

from concepts.heater import sizing as SZ
from concepts.heater2 import layout as L

FT, G = 0.3048, 9.81
GAM = dict(sandstone=2350, black_granite=2950, firebrick=2000, soapstone=2950, granite=2700)
SA02, VP = 0.20, 0.3 * 0.20 * 4.0
MOR = dict(sandstone=6.0, granite=10.3); RATIO = .20
OUT = Path("/games/Projects/RockHouse/out/heater_concepts2")


def kn(ft3, mat="sandstone"): return ft3 * FT ** 3 * GAM[mat] * G / 1000


def z_plank(y): return SZ.PLANK0 + SZ.TAN * min(y, 50 - y)


def stack(B_ew, y0, y1, flue=(12, 16)):
    """A granite stack astride the ridge, plan B_ew (E-W) x (y0..y1); 3 ft above the ridge saddle, cap slab on posts."""
    top = SZ.RIDGE_TOP + 3.0; Dp = y1 - y0; zl = min(SZ.z_top(y0), SZ.z_top(y1)); H = top - zl + .83 + .67
    Af = B_ew * Dp - flue[0] * flue[1] / 144; W = kn(Af * (top - zl), "granite") + kn((B_ew + .5) * (Dp + .5) * .67, "granite")
    lam = min(B_ew, Dp) / H; M = SZ.Q50 * SZ.CE * SZ.CG * SZ.CF * B_ew * FT * (H * FT) ** 2 / 2; R = W * min(B_ew, Dp) * FT / 2
    return dict(plan_ft=(B_ew, round(Dp, 2)), free_height_ft=round(H, 2), weight_kN=round(W), demand_g=VP, rocking_capacity_g=round(lam, 3), rocking_fs=round(lam / VP, 2),
                sliding_fs=round(.6 / VP, 2), wind_fs=round(R / M, 1), top_z=round(top + 1.5, 2))


def braced(b, h, W, S):
    a = (1 + 2 * S / W) * b / h; return dict(width_ft=b, braced_height_ft=round(h, 2), own_kN=round(W), carried_kN=round(S), capacity_g=round(a, 3), demand_g=SA02, fs=round(a / SA02, 2))


def chimney_column(cx, cy, col_r, z_base, rec, st):
    """Round column in the hall (z_base to the attic floor), square shell in the rec room to the roof, collar beam at mid-height."""
    zr = z_plank(cy + rec["side"] / 2 if cy < 25 else cy) - .2; s, w = rec["side"], rec["wall"]
    A_rec = s * s - (s - 2 * w) ** 2; h_rec = zr - L.ATTIC; W_up = kn(A_rec * h_rec / 2); W_lo = W_up
    r0, r1 = col_r; A_hall = math.pi * ((r0 + r1) / 2) ** 2 - .67 * .67 * math.pi / 4 * 1.6; h_hall = L.ATTIC - z_base; W_hall = kn(A_hall * h_hall)
    up = braced(s, h_rec / 2, W_up, st["weight_kN"]); lo = braced(s, h_rec / 2, W_lo, st["weight_kN"] + W_up)
    hall = braced(2 * r1, h_hall, W_hall, st["weight_kN"] + W_up + W_lo)
    # collar: two-span column, the middle brace takes 5/8 of the lateral load; a stone beam 2.5 ft wide (N-S) x 2 ft deep between the rib leaves
    Rk = .625 * SA02 * (W_up + W_lo); span = 9.0; a_ = cx - 51.5; b_ = span - a_; M = Rk * a_ * b_ / span * FT
    Sm = (2 * FT) * (2.5 * FT) ** 2 / 6; sig = M / Sm / 1000
    return dict(hall=hall, rec_lower=lo, rec_upper=up, rec_room_height_ft=round(h_rec, 1), collar=dict(load_kN=round(Rk, 1), moment_kNm=round(M, 1), stress_MPa=round(sig, 2),
                limit_MPa=MOR["sandstone"] * RATIO, ok=sig <= MOR["sandstone"] * RATIO), volumes_ft3=dict(hall=round(A_hall * h_hall), rec=round(A_rec * h_rec), collar=round(9 * 2.5 * 2)))


def option(k):
    out = dict(name=L.NAMES[k], title=L.TITLES[k])
    if k == 1:
        o = L.O1; fb = o["fb"]; r = o["r"]; vf = (fb["w"] + .42) * (fb["d"] + .42) * (fb["h"] + .42); drum = math.pi * r * r * o["top"]
        tabs = 2 * 2.8 * (r - o["flat"] + .3) * o["top"]; voids = vf + o["path_ft"] * .45
        st = stack(4.0, 23.0, 27.0); col = chimney_column(*o["c"], o["col_r"], o["top"] + o["cap"], o["rec"], st)
        V = dict(sandstone=drum - tabs - voids + col["volumes_ft3"]["hall"] + col["volumes_ft3"]["rec"] + col["volumes_ft3"]["collar"] + math.pi * (o["bench"]["r1"] ** 2 - o["bench"]["r0"] ** 2) * (o["bench"]["a1"] - o["bench"]["a0"]) / 360 * o["bench"]["z"],
                 black_granite=tabs + math.pi * 3.15 ** 2 * o["cap"] + math.pi * o["hearth_r"] ** 2 * .25, firebrick=vf - fb["w"] * fb["d"] * fb["h"] + 8, granite=st["weight_kN"] / (GAM["granite"] * G / 1000) / FT ** 3)
        active = (drum - voids) * FT ** 3 * GAM["sandstone"]
        out.update(size=dict(drum_dia_ft=2 * r, drum_h_ft=o["top"] + o["cap"], column_dia_ft=(2 * o["col_r"][0], 2 * o["col_r"][1]), bench_r_ft=(o["bench"]["r0"], o["bench"]["r1"]), bridge_landing_dia_ft=2 * o["ring_r"]),
                   heater=SZ.heater("1", (fb["w"], fb["d"], fb["h"]), o["path_ft"], o["fuel"], active_kg=active), stack=st, column=col)
    if k == 2:
        o = L.O2; fb = o["fb"]; Lx = o["x"][1] - o["x"][0]; D = o["y"][1] - o["y"][0]; vf = (fb["w"] + .42) * (fb["d"] + .42) * (fb["h"] + .42)
        plat = Lx * D * o["seat"] + (o["block"][1] - o["block"][0]) * D * (o["block_top"] - o["seat"]); voids = vf + o["path_ft"] * .5
        V = dict(sandstone=plat - voids - Lx * D * .17, soapstone=Lx * D * .17, black_granite=(o["block"][1] - o["block"][0]) * D * .33, firebrick=vf - fb["w"] * fb["d"] * fb["h"] + 10, granite=SZ.stack_check()["weight_kN"] / (GAM["granite"] * G / 1000) / FT ** 3)
        out.update(size=dict(length_ft=Lx, depth_ft=D, seat_in=o["seat"] * 12, fire_block_ft=(o["block"][1] - o["block"][0], D, o["block_top"]), ribbon_glass_ft=fb["glass"]),
                   heater=SZ.heater("2", (fb["w"], fb["d"], fb["h"]), o["path_ft"], o["fuel"], active_kg=(plat - voids) * FT ** 3 * GAM["sandstone"]), stack=SZ.stack_check(),
                   flue=cross_wall_flue(o["flue"]["y_in"], o["flue"]["z_rake"]))
    if k == 3:
        o = L.O3; fb = o["fb"]; Lx = o["x"][1] - o["x"][0]; D = o["y"][1] - o["y"][0]; vf = (fb["w"] + .42) * (fb["d"] + .42) * (fb["h"] + .42)
        isl = Lx * D * o["top"]; voids = vf + o["path_ft"] * .45; s = o["rec"]["side"]; y0 = o["col"][1] - s / 2
        st = stack(5.0, y0, 26.0); col = chimney_column(*o["col"], o["col_r"], o["top"], o["rec"], st)
        V = dict(sandstone=isl - voids - Lx * D * .42 + col["volumes_ft3"]["hall"] + col["volumes_ft3"]["rec"] + col["volumes_ft3"]["collar"], black_granite=(Lx + .5) * (D + .5) * .42,
                 firebrick=vf - fb["w"] * fb["d"] * fb["h"] + 6, granite=st["weight_kN"] / (GAM["granite"] * G / 1000) / FT ** 3)
        out.update(size=dict(island_ft=(Lx, D, o["top"]), column_dia_ft=(2 * o["col_r"][0], 2 * o["col_r"][1])),
                   heater=SZ.heater("3", (fb["w"], fb["d"], fb["h"]), o["path_ft"], o["fuel"], active_kg=(isl - voids) * FT ** 3 * GAM["sandstone"]), stack=st, column=col)
    if k == 4:
        o = L.O4; fb = o["fb"]; vf = (fb["w"] + .42) * (fb["d"] + .42) * (fb["h"] + .42); r = o["drum_r"]
        drum = math.pi * r * r * (o["drum_top"] - o["floor"]); bench = math.pi * (o["r_curb"] ** 2 - o["bench"][0] ** 2) * (o["seat"] - o["floor"]) * (360 - 2 * o["entry"][1]) / 360
        wall = math.pi * (o["r_out"] ** 2 - o["r_curb"] ** 2) * (o["curb_top"] - o["floor"]); basin = math.pi * o["r_out"] ** 2 * .75; voids = vf + o["path_ft"] * .45
        V = dict(sandstone=drum + bench + wall + basin - voids - math.pi * (o["r_curb"] ** 2 - o["bench"][0] ** 2) * .25, soapstone=math.pi * (o["r_curb"] ** 2 - o["bench"][0] ** 2) * .25 * .9,
                 black_granite=math.pi * o["bench"][0] ** 2 * .25 + math.pi * r * r * .5 + 2 * 2.4 * .3 * 5.75, firebrick=vf - fb["w"] * fb["d"] * fb["h"] + 6,
                 granite=SZ.stack_check()["weight_kN"] / (GAM["granite"] * G / 1000) / FT ** 3)
        out.update(size=dict(pit_dia_ft=2 * o["r_out"], pit_depth_in=-o["floor"] * 12, curb_in=o["curb_top"] * 12, bench_seat_in=(o["seat"] - o["floor"]) * 12, drum_dia_ft=2 * r, drum_top_ft=o["drum_top"]),
                   heater=SZ.heater("4", (fb["w"], fb["d"], fb["h"]), o["path_ft"], o["fuel"], active_kg=(drum + bench + basin - voids) * FT ** 3 * GAM["sandstone"]), stack=SZ.stack_check(),
                   flue=cross_wall_flue(o["flue"]["y_in"], o["flue"]["z_rake"]))
    V = {m: round(v, 1) for m, v in V.items()}; kg = {m: round(v * FT ** 3 * GAM[m]) for m, v in V.items()}
    out.update(volumes_ft3=V, mass_kg=kg, mass_t=round(sum(kg.values()) / 1000, 1), mass_in_hall_t=round((sum(kg.values()) - kg.get("granite", 0)) / 1000, 1))
    return out


def cross_wall_flue(y_in, z0):
    """Flue hidden in the 2 ft west cross wall: vertical at y_in to z0, raked 30 deg to the ridge line, then vertical. Clearance over the wall's openings."""
    t = math.tan(math.radians(30)); z = lambda y: z0 + (y - y_in) / t
    heads = {"D15 (main)": (10.5, 8.75), "D11 (second)": (15.0, 22.75), "D19 (attic)": (23.5, 36.75)}
    return dict(rake_deg_from_vertical=30, top_of_rake_z=round(z(25.0), 1), clear_over_heads_ft={k: round(z(y) - h - .75, 2) for k, (y, h) in heads.items()},
                length_ft=round((25 - y_in) / math.sin(math.radians(30)) + z0 + (SZ.RIDGE - z(25.0)), 1))


def main():
    R = {L.NAMES[k]: option(k) for k in (1, 2, 3, 4)}; OUT.mkdir(parents=True, exist_ok=True); (OUT / "calc.json").write_text(json.dumps(R, indent=1))
    for n, r in R.items():
        h = r["heater"]; print(n, r["size"], f"| {r['mass_t']} t ({r['mass_in_hall_t']} t below the roof) | fuel {h['fuel_kg']} kg, {h['heat_kwh']} kWh, {h['kw_12h']} kW/12h, path {h['path_m']} m (min {h['path_min_m']}), active {h.get('active_mass_t')} t, rise {h.get('mean_rise_K')} K")
        print("   stack", r["stack"]); [print("   col", q, r["column"][q]) for q in ("hall", "rec_lower", "rec_upper", "collar")] if "column" in r else None
        print("   flue", r.get("flue")); print("   vol", r["volumes_ft3"])


if __name__ == "__main__":
    main()
