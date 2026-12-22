"""Snow and flood study (owner, 2026-12-22): how much snow the roof can hold before it slides, what that does to the stones and to people below, and what
water in and around the basement does to the house over 10,000 years. Nothing in rockhouse/ uses this.
  uv run python concepts/snow_flood/study.py   -> out/snow_flood/results.json"""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from rockhouse.model import House
from rockhouse.calcs import checks as CK
FT = .3048; G = 9.81; h = House(); R = {}; th = h.pitch; c, s = math.cos(th), math.sin(th)

# ---- snow: a slab of S kPa on plan pulls S sin cos down the slope and presses S cos^2 on it; it goes when that beats bond + friction
rho = dict(fresh=100, settled=250, old=350)                                       # kg/m3, handbook values
hold = lambda b, mu: b / (s * c - mu * c * c) if s * c > mu * c * c else math.inf
R["slide"] = {f"bond {b} kPa, friction {mu}": dict(kPa=round(hold(b, mu), 2), depth_m={k: round(hold(b, mu) * 1000 / G / v, 2) for k, v in rho.items()}) for b in (.15, .5, 1., 2.) for mu in (0., .3)}
R["friction_alone_holds_if_mu_over"] = round(math.tan(th), 2); R["ice_bond_200kPa_holds_kPa"] = round(hold(200, 0))
cov = .4; gum = lambda T: 1 - .45 * cov - .78 * cov * math.log(-math.log(1 - 1 / T)); C = h.p["climate"]; Ss = {T: C["Ss"] * gum(T) / gum(50) for T in (50, 500, 1000, 10000)}      # Gumbel annual maxima, CoV ASSUMED 0.4
S = {T: .8 * v + C["Sr"] for T, v in Ss.items()}; R["ground_snow_kPa"] = {T: round(v, 1) for T, v in Ss.items()}; R["roof_snow_kPa_if_none_slides"] = {T: round(v, 1) for T, v in S.items()}

# melt under the snow: the granite's face reaches 0 C when the snow's resistance passes (0 - To)/Ti of the roof's
U = .175; Rr = 1 / U; R["snow_depth_that_melts_from_below_m"] = {f"{To} C": {f"k {k}": round(k * Rr * -To / 21, 2) for k in (.1, .2)} for To in (-5, -10, -20)}
q = 21 * U; R["melt_mm_per_day_most"] = round(q * 86400 / 334e3, 2)

# slide-off: slab from mid-slope, friction mu after release, then a free fall to grade
def fall(ye, mu, frac=.5):
    d = (h.D / 2 - ye) * FT / c * frac; v = math.sqrt(2 * G * (s - mu * c) * d); H = (h.z_top(ye) - h.lv["grade"]) * FT; vy, vx = v * s, v * c; t = (-vy + math.sqrt(vy * vy + 2 * G * H)) / G; return dict(eave_height_m=round(H, 1), speed_off_ms=round(v, 1), lands_m_out=round(vx * t, 1), speed_at_ground_ms=round(math.hypot(vx, vy + G * t), 1))
Z = h.roof_zones; R["fall"] = {f"{nm}, mu {mu}": fall(ye, mu, f) for nm, ye in (("wing eave", Z[0][2]), ("hall eave", Z[1][2])) for mu, f in ((0., 1.), (.2, .5))}
R["zones"] = [list(map(float, z)) for z in Z]; R["mass_t_per_m_of_eave"] = {f"{k} kPa": round(k * (h.D / 2 - Z[0][2]) * FT / G, 1) for k in (1., round(S[50], 1), round(S[10000], 1))}

# ---- the whole check list again under heavier snow, and with soaked sandstone
def go(tag, f):
    k = House(); f(k); r = CK.run(k); rows = r["checks"] if isinstance(r, dict) else r; return rows
_st = CK.stone_stamp(h); CK.stone_stamp = lambda k: _st                          # the rigid-block results do not depend on the stone's strength, and hold the 10,000-year snow as cases of their own
base = go("base", lambda k: None)
def snow(T):
    def f(k): k.p["climate"]["Ss"] = Ss[T]
    return f
def soak(x):
    def f(k): m = k.p["materials"]["sandstone"]; m["fc"] *= x; m["mor"] *= x
    return f
R["checks"] = {}
ONLY = sys.argv[1:]
for tag, f in (("base", lambda k: None), ("snow 1000", snow(1000)), ("snow 10000", snow(10000)), ("sandstone soaked, -20%", soak(.8)), ("sandstone soaked, -45%", soak(.55))):
    if ONLY and tag not in ONLY: continue
    rows = base if tag == "base" else go(tag, f); use = lambda q: (q.demand / q.capacity if q.kind == "max" else q.capacity / q.demand) if q.capacity and q.demand else 0; bad = sorted((q for q in rows if use(q) > 1.0001), key=use, reverse=True)
    R["checks"][tag] = dict(n=len(rows), failing=[f"{q.group}: {q.item}: {use(q):.2f}" for q in bad], stone_max=max((round(use(q), 2), q.item) for q in rows if q.group == "Stone"))

# ---- flood
wet = lambda g: g - G; cg, gr, sa = h.p["thermal"]["cg"]["gamma"], h.p["materials"]["granite"]["gamma"], h.p["materials"]["sandstone"]["gamma"]; B = h.p["thermal"]["base"]; tg = B["slab_cg_in"] * .0254; tf = (24 - B["slab_cg_in"] - B["gravel_in"]) * .0254
R["floor"] = dict(glass_lift_kPa=round((G - cg) * tg, 2), stone_over_it_dry_kPa=round(24 * tf, 2), stone_over_it_submerged_kPa=round(wet(24.) * tf, 2), hold_down_ratio_all_submerged=round(wet(24.) * tf / ((G - cg) * tg), 2),
                  head_under_floor_that_lifts_it_with_the_room_pumped_dry_m=round((24 * tf + cg * tg) / G, 2))
wl = h.lv["thick" if "thick" in h.lv else "rock"]; hw = (h.lv["grade"] - h.lv["basement"]) * FT; R["wall"] = dict(water_depth_grade_to_floor_m=round(hw, 2), pressure_at_floor_kPa=round(G * hw, 1), thrust_kN_per_m=round(G * hw ** 2 / 2, 1), overturning_kNm_per_m=round(G * hw ** 3 / 6, 1))
A_ = h.L * h.D * FT ** 2; R["basement_fill_m3"] = round(A_ * hw)
ts = h.ts * FT
for lab, mu, w in (("vapour only", 30, 100.), ("half as tight", 15, 60.)):                         # kg/m3 of water to lose; one face, front retreating
    d = 2e-10 / mu; dp = 2487 * .5; t = w * ts ** 2 / (2 * d * dp) / 3.156e7; R.setdefault("sandstone_drying_years_one_face", {})[lab] = round(t, 1)
# The figure above is vapour alone, too slow by ten times or more (review, 2026-12-22): water in the pores also moves as liquid. Published moisture diffusivities of building stone, 3 to 6.5e-9 m2/s, dry from one face:
R["sandstone_drying_years_one_face_with_liquid_flow"] = {f"{D_:g} m2/s": round(.85 * ts ** 2 / D_ / 3.156e7, 1) for D_ in (6.5e-9, 3e-9, 1e-10)}      # to 85 to 90% dry: t = 0.85 L2 / D
R["current_push_kPa"] = {f"{v} m/s": round(.5 * 1.3 * v * v, 1) for v in (1, 2, 3)}
(ROOT / "out/snow_flood" / ("results.json" if not ONLY else ONLY[0].replace(" ", "_").replace(",", "") + ".json")).write_text(json.dumps(R, indent=1))
