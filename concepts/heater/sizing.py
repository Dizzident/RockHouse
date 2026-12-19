"""Masonry heater concept sizing: pure Python (also imported by the Blender concept scripts).

    uv run python concepts/heater/sizing.py            -> table of the four options, and sizing.json next to the renders

Rules (ASSUMED until checked against the full ASTM E1602 text, which follows the Austro-Finnish practice of EN 15544):
  firebox inner surface (walls, floor, ceiling, less the door) >= 900 cm2 per kg of fuel           -> m_fire
  flue-gas path from the firebox throat to the chimney >= 1.3 * sqrt(m) metres                    -> m_path
  energy given to the room 0.78 * 4.16 kWh per kg (78 % efficiency, wood at 15-20 % moisture), released over the storage period
IRC R1002 (which points to E1602): 36 in to combustibles, or 4 in where the heater wall is >= 8 in and the channel walls >= 5 in;
8 in from the capping slab to a combustible ceiling; body height <= 3.5 x body width (chimney not carried by the body); firebox
floor >= 4 in of non-combustible on a non-combustible footing. R1003: chimney 3 ft above the roof where it passes and 2 ft above
anything within 10 ft; 2 in air space to combustibles; walls >= 4 in solid masonry. Hearth extension 16 in (common practice, as for
a fireplace; 20 in used here) and nothing combustible within 48 in of the fire door.
Units: feet unless named. x east, y north, z up; the hall face of the west cross wall is x = 38, the main floor z = 0."""
import json
import math
from pathlib import Path

FT, KWH_KG, ETA = 0.3048, 4.16, 0.78
GAMMA = dict(sandstone=2350, black_granite=2950, firebrick=2000, soapstone=2950, granite=2700)   # kg/m3; black granite = quartz-free diabase / gabbro
C_P = dict(sandstone=0.92, black_granite=0.84, firebrick=1.0, soapstone=0.98, granite=0.79)    # kJ/kgK
SA02, RP_SP = 0.20, 4.0                    # params.yaml climate Sa(0.2) (PROVISIONAL); OBC 4.1.8.18 Sp capped at 4 on the roof (Cp 1, Ar 2.5, Ax 3, Rp 1.5)
Q50, CE, CG, CF = 0.50, 1.17, 2.0, 1.3     # kPa 1/50 wind; exposure at ~22 m, gust, square stack
# the shared chimney: up the hall face of the cross wall, through the rec room, raked at 30 deg inside the cross wall to the ridge, a stone stack
# astride the ridge on the cross-wall line (no uphill side to dam water: no cricket and no sealant). House numbers from rockhouse.model.
RIDGE, RIDGE_TOP, PLANK0, TAN, ROOF_DZ = 68.476, 69.916, 35.083, 1.16667, 4.226
STACK = dict(x0=35.0, x1=39.0, y0=23.0, y1=27.0, flue_in=(12, 16), liner_in=8, cap_posts=.83, cap_t=.67)


def z_top(y): return PLANK0 + TAN * min(y, 50 - y) + ROOF_DZ


def firebox(w, d, h, door=(1.5, 1.75)):
    """Inner width (across the door), depth and height, ft -> inner surface m2 and the fuel it allows (kg)."""
    A = (2 * d * h + 2 * w * h + 2 * w * d - door[0] * door[1]) * FT ** 2; return A, A / 0.09


def heater(name, fb, path_ft, fuel=None, mass_kg=None, active_kg=None, storage_h=12):
    """fb: firebox (w, d, h); path_ft: flue-gas path length, ft. Returns the sizing row."""
    A, m_fire = firebox(*fb); L = path_ft * FT; m_path = (L / 1.3) ** 2; m = fuel or math.floor(min(m_fire, m_path)); E = ETA * KWH_KG * m
    r = dict(name=name, firebox_ft=fb, firebox_m2=round(A, 2), fuel_max_firebox_kg=round(m_fire, 1), path_m=round(L, 2), path_min_m=round(1.3 * math.sqrt(m), 2),
             fuel_max_path_kg=round(m_path, 1), fuel_kg=m, heat_kwh=round(E, 1), kw_12h=round(E / 12, 1), kw_24h=round(E / 24, 1), burn_h=1.5 if m <= 20 else 2.0)
    if active_kg:                                                           # the mass the gas path warms: its mean rise after one firing
        r["active_mass_t"] = round(active_kg / 1000, 1); r["mean_rise_K"] = round(E * 3600 / (active_kg * .92), 0)
    tau = 6.0 if (active_kg or 0) > 6000 else 4.5                           # heavy store: output peaks tau hours after lighting, P = E t / tau^2 exp(-t / tau)
    r["release_kw"] = {t: round(E * t / tau ** 2 * math.exp(-t / tau), 2) for t in (1, 3, 6, 9, 12, 18, 24)}; r["release_24h_pct"] = round(100 * (1 - (1 + 24 / tau) * math.exp(-24 / tau)), 0)
    if mass_kg: r["mass_t"] = round(mass_kg / 1000, 1)
    return r


def stack_check():
    """Stone-only checks on the free-standing stack above the ridge (no steel, no ties): seismic rocking and sliding, 1/50 wind overturning."""
    s = STACK; B, Dp = s["x1"] - s["x0"], s["y1"] - s["y0"]; top = RIDGE_TOP + 3.0; z_low = z_top(s["y0"])            # 3 ft above where it passes, which is the ridge
    H = top - z_low + s["cap_posts"] + s["cap_t"]; Af = B * Dp - s["flue_in"][0] * s["flue_in"][1] / 144
    W = (Af * (top - z_low) * GAMMA["granite"] + (B + .5) * (Dp + .5) * s["cap_t"] * GAMMA["granite"]) * FT ** 3 * 9.81 / 1000   # kN: granite shaft, cap slab
    lam = min(B, Dp) / H; c = .3 * SA02 * RP_SP                                                                                  # rigid-block rocking about a toe; Vp = 0.3 Sa Sp W
    p = Q50 * CE * CG * CF; M = p * B * FT * (H * FT) ** 2 / 2; R = W * min(B, Dp) * FT / 2
    return dict(top_z=round(top + s["cap_posts"] + s["cap_t"], 2), free_height_ft=round(H, 2), section_ft=(B, Dp), weight_kN=round(W, 0), seismic_coeff=round(c, 3),
                rocking_capacity_g=round(lam, 3), rocking_fs=round(lam / c, 2), sliding_fs=round(.6 / c, 2), wind_kNm=round(M, 1), wind_resist_kNm=round(R, 1), wind_fs=round(R / M, 1),
                terminal=dict(above_ridge_top_ft=3.0, rule="3 ft above where it passes (the ridge saddle), 2 ft above anything within 10 ft: the ridge itself"),
                draft_pa=round(9.81 * (top - 2) * FT * (1.34 - .90), 0))


def block_rocking(parts, toe_x):
    """Static rocking capacity (g) of a mass made of boxes (x0, x1, z0, z1, weight) about its front toe at toe_x, east face free."""
    num = sum(w * (toe_x - (a + b) / 2) for a, b, z0, z1, w in parts); den = sum(w * (z0 + z1) / 2 for a, b, z0, z1, w in parts); return num / den


def clearances(front_x, top_z, wall_in=8, channel_in=5):
    """IRC R1002.5 with its exception, and the ceiling rule. The cross wall is stone (non-combustible); the gallery deck over B and C is
    taken as combustible."""
    return dict(to_combustibles_in=4 if wall_in >= 8 and channel_in >= 5 else 36, heater_wall_in=wall_in, channel_wall_in=channel_in,
                ceiling_in=round((12.1 - top_z) * 12, 1) if top_z < 12.1 else None, hearth_in=20, door_zone_in=48, chimney_air_space_in=2)


OPTIONS = {
    "A": dict(title="Full-height chimney mass", fb=(2.0, 1.83, 3.5), path=25.2, bay=(3.0, 10.25), gallery_trim=11.5, door_move=None),
    "B": dict(title="Inglenook", fb=(2.0, 1.83, 3.5), path=30.5, bay=(14.25, 25.25), gallery_trim=None, door_move=None),
    "C": dict(title="Black granite monolith", fb=(2.0, 1.83, 3.25), path=23.0, bay=(14.5, 25.0), gallery_trim=None, door_move=None),
    "D": dict(title="Corbelled hood", fb=(2.0, 1.83, 3.25), path=23.5, bay=(3.0, 13.75), gallery_trim=14.5, door_move=("D15", 12.25, 16.0)),
}


if __name__ == "__main__":
    out = {"stack": stack_check()}
    for k, o in OPTIONS.items(): out[k] = heater(o["title"], o["fb"], o["path"])
    print(json.dumps(out, indent=1))
    p = Path("/games/Projects/RockHouse/out/heater_concepts"); p.mkdir(parents=True, exist_ok=True); (p / "sizing.json").write_text(json.dumps(out, indent=1))
