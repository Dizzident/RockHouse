"""A severe house fire that nobody puts out: gas temperatures (EN 1991-1-2 Annex A), heat into the sandstone, what is left of ribs, planks, lintels, arch and
walls, the bare floor steel, and its push on the stone. Writes results.json, which rockhouse.calcs.checks reads.
Run: OMP_NUM_THREADS=2 .venv/bin/python concepts/fire/fire.py   (about two minutes). Sources and limits: README.md here."""
import json, math, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); OUT = Path(__file__).with_name("results.json"); FT = .3048; IN = .0254
CONTENT = 948.0                 # MJ/m2 of floor: dwelling, 80 % fractile (EN 1991-1-2 table E.4; the mean is 780)
RHO, CP, ALPHA, K0 = 2350.0, 920.0, 11e-6, 2.3
H_C, EPS = 35.0, .8             # W/m2K and emissivity on the hot face, parametric fire (EN 1991-1-2 3.3.1.1); 4 W/m2K + radiation on the cold one
# strength left, by the highest temperature reached: compression from tests on one Czech sandstone (Jankovicova et al. 2025); the low line is this study's allowance for the worst stones
T_ = [20, 180, 460, 620, 900]; UCS = [1, .99, 1.0, .76, .67]; LOW = [1, .95, .75, .50, .35]; YOUNG = [20.6, 20.6, 17.0, 13.2, 7.4]


def k_stone(T, low=True):
    """W/mK. low: falls with heat as sedimentary rock does (Vosteen and Schellschmidt form, measured to 300 C, stretched beyond it: ASSUMED). Else constant: deeper heating, the safe end."""
    return K0 / (.99 + np.minimum(T, 900.) * (.0034 - .0039 / K0)) if low else K0 + 0 * T


def curve(O, b, qt, tlim=20 / 60, dt=5.0, tail=0.0):
    """Gas temperature every dt seconds. O opening factor (m^.5), b lining (J/m2 s^.5 K), qt fuel per m2 of the whole enclosing surface (MJ). tail: hours held at 600 C afterwards (a bed of
    burning debris; not in the standard)."""
    O = min(max(O, .02), .2); b = min(max(b, 100), 2200); qt = min(max(qt, 50), 1000); th = lambda s: 20 + 1325 * (1 - .324 * np.exp(-.2 * s) - .204 * np.exp(-1.7 * s) - .472 * np.exp(-19 * s))
    G = (O / b) ** 2 / (.04 / 1160) ** 2; tv = .2e-3 * qt / O; fuel = tv < tlim
    if fuel:
        Ol = .1e-3 * qt / tlim; k = 1 + (O - .04) / .04 * (qt - 75) / 75 * (1160 - b) / 1160 if O > .04 and qt < 75 and b < 1160 else 1; Gh = k * (Ol / b) ** 2 / (.04 / 1160) ** 2
    else: Gh = G
    tm = max(tv, tlim); smax = tm * G; Tm = th(tm * Gh); x = 1 if not fuel else tlim * G / max(smax, 1e-9); sm = .2e-3 * qt / O * G; t = np.arange(0, 3600 * 60, dt) / 3600
    rate = 625 if sm <= .5 else 250 * (3 - sm) if sm < 2 else 250; T = np.where(t <= tm, th(t * Gh), Tm - rate * (t * G - sm * x)); T = np.maximum(T, 20)
    if tail: T = np.where((t > tm) & (t < tm + tail), np.maximum(T, 600), T)
    return t, T, dict(O=round(O, 3), gamma=round(G, 2), t_max_h=round(tm, 2), T_max=round(float(Tm)), fuel_controlled=bool(fuel))


def heat(T, L, dt=5.0, both=False, low=True, dx=.01):
    """Highest temperature reached and the history (every 10 min) through a stone L m thick, heated on one face or both."""
    n = int(round(L / dx)); dx = L / n; u = np.full(n + 1, 20.); top = u.copy(); H = []; q = lambda Tg, Ts, h: h * (Tg - Ts) + EPS * 5.67e-8 * ((Tg + 273) ** 4 - (Ts + 273) ** 4); m = np.full(n + 1, RHO * CP * dx); m[[0, -1]] /= 2
    for i, Tg in enumerate(T):
        km = k_stone((u[1:] + u[:-1]) / 2, low); f = km * (u[:-1] - u[1:]) / dx; d = np.zeros(n + 1); d[:-1] -= f; d[1:] += f; d[0] += q(Tg, u[0], H_C); d[-1] += q(Tg, u[-1], H_C) if both else q(20., u[-1], 4.); u = u + d * dt / m; top = np.maximum(top, u)
        if i % 120 == 0: H.append(u.copy())
    return np.linspace(0, L, n + 1), top, np.array(H)


def depth(x, top, lim):
    """mm from the hot face that passed lim."""
    j = np.nonzero(top < lim)[0]; j = j[0] if len(j) else len(x) - 1
    return 0.0 if j == 0 else 1000 * float(np.interp(-lim, [-top[j - 1], -top[j]], [x[j - 1], x[j]]))


def steel_T(T, AV, dt=5.0):
    """Bare steel (EN 1993-1-2 4.2.5.1, no shadow factor), AV section factor 1/m."""
    u = 20.; out = []
    for Tg in T: c = 425 + .773 * u - 1.69e-3 * u ** 2 + 2.22e-6 * u ** 3 if u < 600 else 650.; u += AV / (c * 7850) * (H_C * (Tg - u) + .7 * 5.67e-8 * ((Tg + 273) ** 4 - (u + 273) ** 4)) * dt; out.append(u)
    return np.array(out)


def steel_gain(T): return 1.2e-5 * T + .4e-8 * T * T - 2.416e-4 if T < 750 else 1.1e-2 if T < 860 else 2e-5 * T - 6.2e-3      # strain, EN 1993-1-2 3.4.1.1
def steel_fy(T): return float(np.interp(T, [20, 400, 500, 600, 700, 800, 900], [1, 1, .78, .47, .23, .11, .06]))


def strain(T): return ALPHA * (T - 20) + .0045 * np.clip((T - 500) / 75, 0, 1) * .5      # quartz turns at 573 C: about 0.45 % along a crystal, half of it taken as free opening of the grain joints (ASSUMED)


def thermal(x, H, L):
    """Largest tension (MPa) inside a bar free to bow and lengthen, over the fire: hot face crushes at its own strength, nothing creeps."""
    best = (0., 0., 0.); z = x - L / 2
    for i, T in enumerate(H):
        E = np.interp(T, T_, YOUNG) * 1e3; fc = 70 * np.interp(T, T_, UCS); e = strain(T); a = b = 0.0
        for _ in range(40):
            s = np.maximum(E * (a + b * z - e), -fc); N, M = s.mean(), (s * z).mean(); D = np.array([[E.mean(), (E * z).mean()], [(E * z).mean(), (E * z * z).mean()]]); da = np.linalg.solve(D, [-N, -M]); a, b = a + da[0], b + da[1]
            if abs(da[0]) + abs(da[1]) * L < 1e-9: break
        if s.max() > best[0]: best = (float(s.max()), i / 6, float(x[s.argmax()] * 1000))
    return best


def ribs(d, side):
    """Safety of both ribs' line of force after the soffit has lost d mm and each cheek `side` mm (dead, one-sided design snow)."""
    from rockhouse.calcs import ribblocks as R
    J = R.Jn[:]; cut = d / 25.4; out = {}
    try:
        for i, (f, o) in enumerate(J): v = np.subtract(o, f); R.Jn[i] = (tuple(np.add(f, v * min(cut / np.linalg.norm(v), .9))), o)
        cuts = {("A", k): -cut for k in range(-2, 11)}
        for nm, a in (("wing", R.WING), ("hall", R.HALL)):
            for mu in (.4, .6): out[f"{nm} {mu}"] = [R.gsf(0., mu=mu, decto=8, cuts=cuts, **a), R.gsf(0., mu=mu, decto=8, cuts=cuts, snow=(3.2, 0), **a)]
            out[f"{nm} quake"] = max(R.cap(**a, mu=.6, SG=s_, amp=1.5, snow=(.8, .8), cuts=cuts, decto=q) or 0 for q in (4, 8) for s_ in (1,))
    finally: R.Jn[:] = J
    return out


def planks(h, d):
    """Bending in the thinned planks (MPa), dead and snow, and the weight each still carries."""
    import shapely.geometry as sg, shapely.affinity as sa
    from rockhouse.calcs.checks import plank_section, plank_spans, props, bend, loads, Joint
    R = Joint(h, "roof"); L = loads(h); out = {}
    for nm, t, sp in zip(("wings", "hall"), (R.plank_t, R.plank_hall), plank_spans(h)):
        P = sg.Polygon(plank_section(R, t)).buffer(0); lo = min(P.exterior.coords, key=lambda q: q[1]); E = [(a, b) for a, b in zip(P.exterior.coords, P.exterior.coords[1:])]; e = max((q for q in E if lo in q), key=lambda q: math.dist(*q))
        Q = P.difference(sg.LineString(e).buffer(d / 25.4, cap_style="square")) if d else P; Q = max(getattr(Q, "geoms", [Q]), key=lambda g: g.area); C = [tuple(q) for q in Q.exterior.coords[:-1]]
        for lab, sn in (("dead", 0.0), ("snow", L["snow"])): w = abs(props(C)[0]) * IN ** 2 * 23.05 + (L["granite"] + sn) * 18 * IN; out[f"{nm} {lab}"] = round(bend(C, w * (sp * FT) ** 2 / 8), 2)
        w = abs(props(C)[0]) * IN ** 2 * 23.05 + (L["granite"] + L["snow"]) * 18 * IN; rise = max((t * IN - d / 1000) * .8 - .03, .02); out[f"{nm} arch thrust"] = round(w * (sp * FT) ** 2 / 8 / rise)      # kN a course if cracked at mid-span and wedged between its neighbours
    return out


def main():
    from rockhouse.model import House
    h = House(); A = {lv: sum(r.area for r in h.rooms if r.level == lv) * FT * FT for lv in ("basement", "main", "second", "attic")}; ext = [o for o in h.openings if o.wall in "SNWE"]
    av = lambda lvs: (sum(o.w * o.h for o in ext if o.level in lvs) * FT ** 2, sum(o.w * o.h * o.h for o in ext if o.level in lvs) / max(sum(o.w * o.h for o in ext if o.level in lvs), 1e-9) * FT)
    wood = (48.3 + 1.4 + 1.2 + 3.7) * 700 * 17.5 / sum(A.values()) + 40                                       # oak floors, fascias, doors and trims, basement joists; 40 for cables, foam, paper on the drywall
    q = CONTENT + wood; L, D = h.L * FT, h.D * FT; res = dict(fuel=dict(contents=CONTENT, building=round(wood), total=round(q), all_GJ=round(q * sum(A.values()) / 1000)))
    slope = D / math.cos(h.pitch); At = 2 * L * slope / 2 + 2 * D * (h.tan * D / 2 + 2.7) / 1.4 + A["attic"]; C = {}
    a, e = av(["attic"]); C["attic, ribs and planks bare"] = (a * math.sqrt(e) / At, 2200, q * A["attic"] / At, 0)
    rm = max((r for r in h.rooms if r.level == "second" and "Bed" in r.name or r.level == "second" and "uite" in r.name), key=lambda r: r.area); Ar = rm.area * FT ** 2; Pr = 4 * math.sqrt(Ar) * 3.66; o = next(o for o in ext if o.level == "second"); C["bedroom, plasterboard lined"] = (2 * o.w * o.h * FT ** 2 * math.sqrt(o.h * FT) / (2 * Ar + Pr), 520, q * Ar / (2 * Ar + Pr), 0)
    Ah = 36 * 50 * FT ** 2; big = 33 * 22.8 * FT ** 2; Ath = 2 * Ah + 2 * (36 + 50) * 24 * FT ** 2; C["great hall, bare stone"] = ((big + 20) * math.sqrt(4.5) / Ath, 2000, q * Ah * 1.45 / Ath, 0)      # its galleries and the bridge burn too
    a, e = av(["main", "second", "attic"]); Aw = 2 * (L + D) * 11.2 + A["basement"] + 2 * L * slope / 2 + 4 * D * 9; C["whole shell, floors down"] = (a * math.sqrt(e) / Aw, 2200, q * sum(A.values()) / Aw, 0)
    C["whole shell, then a bed of debris burning 12 h"] = (*C["whole shell, floors down"][:3], 12.0)
    F = {}; ST = {}
    for nm, (O, b, qt, tail) in C.items():
        t, T, info = curve(O, b, qt, tail=tail); m = t < 40; row = dict(info, b=b, fuel_MJ_m2_of_surface=round(qt))
        for lab, low in (("k falls", True), ("k constant", False)):
            x, top, H = heat(T[m], .61, low=low); row[lab] = {f"{lim} C": round(depth(x, top, lim)) for lim in (300, 460, 573)} | dict(back=round(float(top[-1])))
        AVs = dict(T1=2 * (.8 + 2 * .3 - .014) / .02836, B1=2 * (.53 + 2 * .21 - .012) / .01626, G1=2 * (.5 + 2 * .2 - .012) / .0154); row["steel min to 550 C"] = {k: (round(float(t[np.argmax(s > 550)] * 60)) if (s := steel_T(T[m], v)).max() > 550 else None) for k, v in AVs.items()}; F[nm] = row; print(nm, row, flush=True)
        ST[nm] = (T[m], x)
    res["fires"] = F
    base = F["attic, ribs and planks bare"]; deb = F["whole shell, then a bed of debris burning 12 h"]
    loss = dict(expected=max(30, round(base["k falls"]["573 C"])), severe=round(max(base["k constant"]["460 C"], F["whole shell, floors down"]["k constant"]["460 C"])), extreme=round(max(f["k constant"]["300 C"] for n_, f in F.items() if n_ != "whole shell, then a bed of debris burning 12 h"))); res["loss_mm"] = loss; print(loss, flush=True)
    res["plank_thermal"] = {}
    for nm, th in (("wings", 14 * IN), ("hall", 17.5 * IN)): x, top, H = heat(ST["attic, ribs and planks bare"][0], th); s, tt, xx = thermal(x, H, th); res["plank_thermal"][nm] = dict(tension_MPa=round(s, 1), hour=round(tt, 1), depth_mm=round(xx), back_C=round(float(top[-1])))
    res["ribs"] = {k: ribs(v, v) for k, v in dict(new=0, **loss).items()}; print(res["ribs"], flush=True)
    res["planks"] = {k: planks(h, v) for k, v in dict(new=0, **loss).items()}; print(res["planks"], res["plank_thermal"], flush=True)
    mor = h.p["materials"]["sandstone"]["mor"]; G_ = 23.05; lint = {}
    for k, d in dict(new=0, **loss).items():                                                                # 9 ft opening, two courses, wall 24 in: soffit and the room face burnt
        d /= 1000; b_, dl = .61 - d, 42 * IN - d; Ll = (9 + 1) * FT; tri = .61 * G_ * Ll * (Ll / 2 * math.tan(math.radians(60))) / 2; own = .61 * 42 * IN * G_ * Ll; s = (tri * Ll / 6 + own * Ll / 8) / (b_ * dl ** 2 / 6) / 1000
        arch = 24 * IN - 2 * d; lint[k] = dict(lintel_MPa=round(s, 2), wall_mm=round(1000 * (.61 - d)), cross_wall_mm=round(1000 * (.61 - 2 * d)), rib_wide_mm=round(1000 * (.914 - 2 * d)), arch_ring_thick_mm=round(1000 * arch), arch_ring_deep_mm=round(30 * 25.4 - 1000 * d))
    res["sections"] = lint; res["mor"] = mor
    gap = h.p["fire"]["beam_gap_in"] * IN; S = h.p["steel_sections"]; Lb = 51.0 * FT - 2 * gap; beams = {}
    from rockhouse.calcs.checks import section
    for nm, sec, Lx in (("hall, attic floor", "T1", 46.7 * FT), ("wings, second floor", "B1", Lb), ("bridge girder", "G1", 37.2 * FT)):
        sc = section(S[sec]); hit = {g: next((T for T in range(50, 1100, 5) if steel_gain(T) * Lx > 2 * g * IN), None) for g in (1.0, h.p["fire"]["beam_gap_in"])}; g_ = 4.8 if sec == "G1" else None
        beams[nm] = dict(length_m=round(Lx, 1), gain_600C_mm=round(steel_gain(600) * Lx * 1000), touches_at_C={f"{g:g} in": v for g, v in hit.items()} if not g_ else {"4.8 in": next((T for T in range(50, 1100, 5) if steel_gain(T) * Lx > 2 * g_ * IN), None)}, squash_at_touch_MN={f"{g:g} in": round(sc["A"] * 345 * steel_fy(v), 1) for g, v in hit.items() if v} if not g_ else {})
    res["beams"] = beams
    from rockhouse.calcs.checks import stone_stamp, loads
    hg = (h.z_plank(0) + (h.z_plank(18) - h.z_plank(0)) / 2) * FT + 3.5 * FT; wind = loads(h)["gust"] / 1.4 * hg ** 2 / 2; sand, gran = h.ts * FT, h.tg * FT; res_ = lambda d: ((sand - d) * G_ * (h.tw * FT - d - (sand - d) / 2) + gran * 26.5 * gran / 2) * hg / 1.5     # turning about the outer face; the burnt inner face carries nothing
    strap_ft = 8.3; pull = .4 * h.p["fire"]["strap_kn"] / (strap_ft * FT) * sum(h.lv[k] + 14 for k in ("main", "second", "attic")) * FT      # about 6 straps to a gable at each floor
    H_ = (h.z_plank(18) + 14) * FT; buck = lambda t: math.pi ** 2 * 5e6 * t ** 3 / 12 / H_ ** 2; load = .61 * G_ * H_ / 2 + 80
    res["gable"] = dict(wind_kNm_m=round(wind, 1), resist={k: round(res_(v / 1000), 1) for k, v in dict(new=0, **loss).items()}, strap_pull_kNm_m=round(pull, 1), strap_ft=strap_ft, wall_height_m=round(H_, 1), wall_load_kN_m=round(load), wall_buckling_kN_m={k: round(buck(.61 - 2 * v / 1000)) for k, v in dict(new=0, **loss).items()})
    res["stamp"] = json.loads(json.dumps(stone_stamp(h))); OUT.write_text(json.dumps(res, indent=1)); print(json.dumps({k: v for k, v in res.items() if k != "stamp"}, indent=1))


if __name__ == "__main__": main()
