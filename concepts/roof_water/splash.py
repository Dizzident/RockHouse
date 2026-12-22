"""Step 5 of the roof water study (owner, 2026-12-22): what wind, film flow and splash do in ONE joint of today's lap with the gutter 1 in deep (A2), new and worn.
A direct two-phase model is not affordable: the air in a 9.5 mm slot runs at Re 5,000 to 20,000 beside films 0.1 to 0.5 mm thick (needs < 0.02 mm cells over 200 mm, in 3-D, for
seconds). So, the smallest physics that answers each question, each checked against known answers:
  verify   film solver (splash.c) against Nusselt, Huppert's front on a slope, wind set-up of a pool; capillary rise and the widest gap water can bridge
  share    resistance network of the whole roof: joints -> 1 in cavity -> neighbours; pressure left across a joint for mean and gust fields
  joint    air speed through the side joint; film on the ledge and hanging under the lip; Monte Carlo of drops and their splash, carried by that air
  uv run python concepts/roof_water/splash.py [verify share joint plot]   -> out/roof_water/splash.json, splash.png"""
import ctypes, json, math, os, subprocess, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT)); OUT = ROOT / "out/roof_water"
from rockhouse.model import House
from rockhouse.stone import Joint
SO = OUT / "splash.so"; subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", str(SO), str(HERE / "splash.c"), "-lm"], check=True)
C = ctypes.CDLL(str(SO)); C.film.restype = ctypes.c_double; D_ = ctypes.c_double; P_ = lambda a: None if a is None else a.ctypes.data_as(ctypes.c_void_p)
h_ = House(); J = Joint(h_, "roof"); I = .0254; RHO, MU, GAM, RA, NUA, G = 1000., 1.3e-3, .0745, 1.29, 1.35e-5, 9.81
CS, SN = J.cs, J.sn; GUST = 1.4 * h_.p["climate"]["q50"] * 2 * 1000                # Pa, the design gust of calcs.checks (factored)


def film(nx, ns, dx, T, src, gs, gn, ua=0., H=1., P=0., tau=-1., sink=None, h0=None):
    h = np.zeros((nx, ns)) if h0 is None else h0.copy(); out = np.zeros(5); C.film(P_(h), P_(src), P_(sink), nx, ns, D_(dx), D_(T), D_(gs), D_(gn), D_(ua), D_(H), D_(P), D_(tau), D_(MU), D_(GAM), P_(out)); return h, out


def verify():
    R = {}
    q = 2e-5; ex = (3 * MU * q / (RHO * G * SN)) ** (1 / 3); s = np.zeros((4, 200)); s[:, 0] = q / .002; h, _ = film(4, 200, .002, 20, s, G * SN, G * CS, tau=0.); R["nusselt_mm"] = dict(model=round(h[1, 150] * 1e3, 4), exact=round(ex * 1e3, 4))
    for n in (200, 400, 800):                                                          # Huppert 1982: x = (9 A^2 g sin t / 4 nu)^(1/3)
        dx = 1. / n; A = 2e-5; h0 = np.zeros((3, n)); h0[:, :n // 20] = A / .05; t = 3.; h, _ = film(3, n, dx, t, np.zeros((3, n)), G * SN, 1e-9, tau=0., h0=h0); hx = h[1]; k = int(np.argmax(hx * (np.arange(n) > n // 20)))
        R.setdefault("huppert_front_m", {})[f"{dx * 1e3:.2f} mm cells"] = round((np.where(hx > .5 * hx.max())[0].max() + 1) * dx, 4)
    R["huppert_front_m"]["exact"] = round((9 * A * A * G * SN * t / (4 * MU / RHO)) ** (1 / 3), 4)
    n = 80; dx = .0025; tau = .05; h0 = np.full((n, 2), .002); h, _ = film(n, 2, dx, 60, np.zeros((n, 2)), 0., G, P=-1., tau=tau, h0=h0)      # a pool blown up its tray
    i = n // 2; R["wind_setup_slope"] = dict(model=round((h[i + 1, 0] - h[i - 1, 0]) / (2 * dx), 5), exact=round(1.5 * tau / (RHO * G * h[i, 0]), 5))
    # menisci: hydrostatic Young-Laplace, wetting stone. rise between plates b apart; largest gap a level film on the floor can bridge to a wet ceiling
    b = J.gap * I; lc = math.sqrt(GAM / RHO / G); R["capillary"] = dict(rise_between_plates_mm=round(2 * GAM / (RHO * G * b) * 1e3, 2), capillary_length_mm=round(lc * 1e3, 2), widest_level_gap_bridged_mm=round(2 * lc / math.sqrt(CS) * 1e3, 2), gap_mm=round(b * 1e3, 2))
    # numeric check of the bridge height: integrate y'' of a meniscus between two wet plates with zero pressure at the foot
    y = 0.; th = 0.; ds = 1e-6; p = 0.; g = G * CS
    while th < math.pi and y < .05: th += (RHO * g * y / GAM + 1e-3) * ds; y += math.sin(th) * ds
    R["capillary"]["widest_level_gap_integrated_mm"] = round(y * 1e3, 2); return R


def air(dp, g):
    """Mean air speed (slot, ledge, back joint; m/s) for dp across the skin at one side joint: entry, friction, two bends, the gutter's step, exit."""
    bs, bl, bb = g["slot"], g["ledge"], g["back"]; U = np.array([1 / bs, 1 / bl, 1 / bb]); L = np.array([g["d_slot"], g["w_ledge"], g["d_back"]]); q = .05; r = 4e-4        # 0.4 mm: weathered, wet stone
    for _ in range(40):
        u = q * U; Dh = 2 / U; f = .25 / np.log10(r / 3.7 / Dh + 5.74 / np.maximum(u * Dh / NUA, 1000) ** .9) ** 2; K = f * L / Dh + np.array([.5 + 1.1, .3, 1.1 + 1.]); q = math.sqrt(max(dp, 1e-9) * 2 / RA / (K * U * U).sum())
    return q * U, q


def geom(name):
    g = dict(slot=J.gap * I, ledge=J.gap * I, back=J.gap * I, d_slot=(J.side_lip + J.gap) * I, w_ledge=J.side_lap * I, d_back=(J.t - J.side_lip - J.gap) * I, lip=J.side_lip * I, gut=(J.side_lap / 2 - J.gap - 1) * I, gutter=True, kerf=False)
    # distances across the ledge from the slot's inner wall (lip end) to the gutter's near edge; joints wear at a tenth of the face
    if "worn" in name: w = float(name.split()[-1]) / 1e3; g["d_slot"] -= w; g["lip"] -= w; g["slot"] += .2 * w; g["ledge"] += .2 * w; g["back"] += .02 * w
    if name == "gutter blocked": g["gutter"] = False
    if name == "slid 0.3 in": g.update(slot=(J.gap + .3) * I, back=(J.gap + .3) * I)
    if name == "slid, other side": g.update(slot=(J.gap - .3) * I, back=(J.gap - .3) * I)
    if name.startswith("drip kerf"): g["kerf"] = True
    return g


RAIN = lambda R: R / 3.6e6
rng = np.random.default_rng(5)


def drops(g, dp, R, V, n=60000, eject=.2, dm=.15):
    """Rain drops (Marshall-Palmer, falling and blown at V m/s) into one side slot; a drop that strikes with K > 57.7 throws `eject` of its mass as finer
    drops (median dm of its size, 0.15 to 0.6 of its speed, low angles; Mundo 1995 threshold; mass and size ASSUMED, both varied). Shares of the slot's catch."""
    u, _ = air(dp, g); L = J.course * I; Lam = 4.1e3 * R ** -.21; d = np.clip(rng.gamma(4 + .67, 1 / Lam, n), 2e-4, 6e-3); vt = 9.65 - 10.3 * np.exp(-600 * d); m = np.full(n, 1. / n)
    # axes: x from the slot toward the back joint, s up the slope, n inward (down through the skin)
    a = rng.normal(0, .2, n); vh = V * np.cos(a); v = np.stack([V * np.sin(a) * .5, vh * CS - vt * SN, vh * SN + vt * CS], 1); p = np.stack([-rng.random(n) * g["slot"], rng.random(n) * L, np.zeros(n)], 1); gr = np.array([0, -G * SN, G * CS])
    x_l, n0, n1 = g["w_ledge"], g["d_slot"] - g["ledge"], g["d_slot"]; gu0, gu1 = g["gut"], g["gut"] + J.groove_w * I; tot = dict(floor=0., ceiling=0., slot_wall=0., gutter=0., ceiling_past_gutter=0., floor_past_gutter=0., through=0.)
    for gen in range(4):
        k = len(d); on = np.ones(k, bool); hit = np.zeros(k, int); vn = np.zeros(k); nrm = np.zeros((k, 3))
        for step in range(4000):
            if not on.any(): break
            i = np.where(on)[0]; q, w = p[i], v[i]; ua = np.zeros_like(q); inn = q[:, 0] > 0; ua[~inn, 2] = u[0]; ua[inn, 0] = u[1]; ua[inn & (q[:, 0] > gu0) & (q[:, 0] < gu1) & (q[:, 2] > n1), 0] = 0
            rel = ua - w; sp = np.linalg.norm(rel, axis=1); Re = np.maximum(sp * d[i] / NUA, 1e-3); Cd = np.where(Re < 1000, 24 / Re * (1 + .15 * Re ** .687), .44); acc = gr + (.75 * Cd * RA / RHO / d[i] * sp)[:, None] * rel
            dt = np.minimum(1e-3, 1.5e-3 / np.maximum(np.linalg.norm(w, axis=1), .3)); tau = RHO * d[i] ** 2 / (18 * MU / 1.3e-3 * 1.75e-5); dt = np.minimum(dt, .3 * tau)[:, None]
            w = w + acc * dt; q = q + w * dt; p[i], v[i] = q, w; h = np.zeros(len(i), int); N = np.zeros((len(i), 3)); X, S, Z = q.T
            for c, ax, sg, m_ in ((1, 0, 1, (X < -g["slot"])), (1, 0, -1, (X > 0) & (Z < n0)), (2, 2, -1, (Z > n1) & ~((X > gu0) & (X < gu1) & g["gutter"])), (3, 2, 1, (X > 0) & (Z < n0 + .0) & (X - w[:, 0] * dt[:, 0] > 0)), (4, 2, -1, (Z > n1) & (X > gu0) & (X < gu1) & g["gutter"]), (5, 2, 1, X > x_l), (6, 2, 1, (Z < 0) | (S < -.02))):
                m2 = m_ & (h == 0); h[m2] = c; N[m2, ax] = sg
            on[i] = h == 0; hit[i] = h; nrm[i] = N; vn[i] = np.abs((w * N).sum(1))
        tot["slot_wall"] += m[hit == 1].sum(); f = hit == 2; past = p[:, 0] > gu1; tot["floor_past_gutter"] += m[f & past].sum(); tot["floor"] += m[f & ~past].sum(); c = hit == 3; tot["ceiling_past_gutter"] += m[c & past].sum(); tot["ceiling"] += m[c & ~past].sum(); tot["gutter"] += m[hit == 4].sum(); tot["through"] += m[hit == 5].sum()
        We = RHO * vn ** 2 * d / GAM; K = np.sqrt(We) * (RHO * vn * d / MU) ** .25; sp = np.where((K > 57.7) & (hit > 0) & (hit < 4))[0]
        if not len(sp): break
        lost = m[sp] * eject; c = 6; ii = np.repeat(sp, c)                                        # take the thrown mass back from where it was booked
        for key, mk in (("slot_wall", hit[sp] == 1), ("floor", (hit[sp] == 2) & ~past[sp]), ("floor_past_gutter", (hit[sp] == 2) & past[sp]), ("ceiling", (hit[sp] == 3) & ~past[sp]), ("ceiling_past_gutter", (hit[sp] == 3) & past[sp])): tot[key] -= lost[mk].sum()
        sd = np.clip(d[ii] * dm * np.exp(rng.normal(0, .5, len(ii))), 3e-5, 1e-3); vs = np.linalg.norm(v[ii], axis=1) * rng.uniform(.15, .6, len(ii)); el = np.radians(rng.uniform(8, 50, len(ii))); az = rng.uniform(0, 2 * math.pi, len(ii))
        N = nrm[ii]; t1 = np.where(np.abs(N[:, [0]]) > .5, [[0, 1., 0]], [[1., 0, 0]]); t2 = np.cross(N, t1); v2 = (np.sin(el)[:, None] * N + np.cos(el)[:, None] * (np.cos(az)[:, None] * t1 + np.sin(az)[:, None] * t2)) * vs[:, None]; p2 = p[ii] + N * 2e-4
        p2[:, 2] = np.where(hit[ii] == 2, np.minimum(p2[:, 2], n1 - 1e-4), np.where(hit[ii] == 3, n0 + 1e-4, p2[:, 2])); p2[:, 0] = np.where((hit[ii] == 1) & (N[:, 0] < 0), -1e-4, np.where((hit[ii] == 1), -g["slot"] + 1e-4, p2[:, 0])); m = m[ii] * eject / c; d, v, p = sd, v2, p2
    return {k: float(q) for k, q in tot.items()}


def joint(dp, name="new", R=100., V=20., face=.0, turn=.5, eject=.2, dm=.15, dx=.004, n=60000):
    """Litres an hour into the cavity through one bar's side joint. face: share of the sheet running down the face that wind works into the slot. turn: share of the water
    on the lip's end that clings round its arris to the underside (1 = all)."""
    g = geom(name); u, qa = air(dp, g); L = J.course * I; bar = J.width * I; catch = RAIN(R) * g["slot"] * L * (CS + V / 6.5 * SN) * 3.6e6; run = 13.7 / CS / 2           # l/h; sheet: rain on half the longest slope
    sheet = RAIN(R) * run * CS * bar * 3.6e6; Q = catch + face * sheet; S = drops(g, dp, R, V, n, eject, dm)
    nx, ns = int(round(g["w_ledge"] / dx)), int(round(L / dx)); X = (np.arange(nx) + .5) * dx; sink = np.zeros((nx, ns), np.uint8); st = (X > g["gut"]) & (X < g["gut"] + J.groove_w * I); grad = RA * .02 * u[1] ** 2 / (2 * g["ledge"]) / 2
    if g["gutter"]: sink[st] = 1
    wall = S["slot_wall"] * catch + .5 * face * sheet; q = 1 / 3.6e6; src = np.zeros((nx, ns)); floor = S["floor"] * catch + wall * (1 - turn / 2) + .5 * face * sheet; src[0] = floor * q / (ns * dx * dx); 
    def last(Ql): hh = (3 * MU * max(Ql, .02) * q / .1 / (RHO * G * SN)) ** (1 / 3); return min(2400., 12 * L / (RHO * G * SN * hh * hh / (3 * MU)))        # twelve passes of the slope at the film's own speed (as if spread over 0.1 m)
    T = last(floor)
    h, o = film(nx, ns, dx, T, src, G * SN, G * CS, u[1], g["ledge"], grad, sink=sink); fl = o[0] / (T / 2) / q
    under = wall * turn / 2; s2 = np.zeros((nx, ns)); s2[0] = under * q / (ns * dx * dx); s2 += S["ceiling"] * catch * q / (nx * ns * dx * dx); sk = np.zeros((nx, ns), np.uint8)
    if g["kerf"]: sk[(X > g["gut"] - dx / 2) & (X < g["gut"] + J.tip_w * I + dx / 2)] = 1                      # the drip kerf only, at the slot-side edge of the gutter
    T2 = last(under)
    hu, o2 = film(nx, ns, dx, T2, s2, G * SN, -G * CS, u[1], g["ledge"], grad, sink=sk); past = float(((X > g["gut"])[:, None] * hu).sum() / max(hu.sum(), 1e-30)); ceil = o2[0] / (T2 / 2) / q
    spray = (S["through"] + S["floor_past_gutter"] * .5 + S["ceiling_past_gutter"] * .5) * catch                                                        # half of what lands beyond the gutter is blown on, half drains down the ledge
    fl, ceil = float(fl), float(ceil); return dict(dp=round(dp), air_ms=round(float(u[1]), 1), air_m3h=round(qa * L * 3600), slot_l_h=round(Q, 2), film_floor=round(fl, 3), film_under_lip=round(ceil, 3), spray=round(spray, 3), total=round(fl + ceil + spray, 3), under_h_mm=round(float(hu.max()) * 1e3, 2), floor_h_mm=round(float(h.max()) * 1e3, 2), kinds={k: round(v, 4) for k, v in S.items()})


def share():
    """Pressure left across each joint. Grid of bars (36 x 27.66 in) over both slopes; joint conductance from air(); cavity 1 in between plates, struts included. Quasi-steady: the cavity fills in milliseconds."""
    from scipy.sparse import coo_matrix; from scipy.sparse.linalg import spsolve; from scipy.ndimage import gaussian_filter
    L, bar, c = J.course * I, J.width * I, J.cavity * I; g = geom("new"); _, q100 = air(100., g); kj = q100 * L / 10.; nx, n1 = 40, 24; ns = 2 * n1; R = dict(cavity_fill_time_ms=round(L * bar * c * .01 / (kj * math.sqrt(1000)) * 1e3, 1))      # kj: m3/s per sqrt(Pa) per bar
    kc = lambda w, l: w * c / math.sqrt(RA / 2 * (.05 * l / (2 * c) + .25)); ks, kx = kc(bar, L), kc(L, bar)                                             # .05: rough stone against cut glass; .25: a row of struts
    def solve(pe, ridge=True, eave=True, gable=False, kin=0.):
        N = nx * ns; id = np.arange(N).reshape(nx, ns); E = [(id[:, :-1].ravel(), id[:, 1:].ravel(), np.full(nx * (ns - 1), ks)), (id[:-1].ravel(), id[1:].ravel(), np.full((nx - 1) * ns, kx))]
        a, b, k = (np.concatenate(z) for z in zip(*E)); 
        if not ridge: k = np.where((a % ns == n1 - 1) & (b - a == 1), 0, k)
        pc = np.full(N, pe.mean()); po = pe.ravel(); ext = [(np.arange(N), po, np.full(N, kj)), (np.arange(N), np.full(N, 0.), np.full(N, kin))]
        if eave: ext += [(id[:, 0], pe[:, 0], np.full(nx, ks)), (id[:, -1], pe[:, -1], np.full(nx, ks))]
        for _ in range(60):                                                          # linearised: q = k dp / sqrt|dp|
            w = k / np.sqrt(np.abs(pc[a] - pc[b]) + .05); r = [a, b, a, b]; cc = [b, a, a, b]; v = [-w, -w, w, w]; rhs = np.zeros(N)
            for i, p, kk in ext: we = kk / np.sqrt(np.abs(p - pc[i]) + .05); r.append(i); cc.append(i); v.append(we); np.add.at(rhs, i, we * p)
            pn = spsolve(coo_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(cc))), (N, N)).tocsr(), rhs); e = np.abs(pn - pc).max(); pc = .5 * pc + .5 * pn
            if e < .05: break
        return (po - pc).reshape(nx, ns)
    s = (np.arange(ns) + .5) / n1; q = GUST; sm = np.where(s < 1, .55 - .45 * s ** 2, -.75 + .2 * (s - 1)); mean = np.tile(sm, (nx, 1)); X = np.arange(nx) * bar; cor = mean.copy(); cor -= .7 * np.exp(-X / 1.8)[:, None] * (s > .5)      # Cp ASSUMED from code tables for a 45 to 50 degree roof; second: a wind across the gable corner
    def eddies(l, rms, sd): z = np.random.default_rng(sd).normal(size=(nx, ns)); z = gaussian_filter(z, (l / bar / 2, l / L / 2), mode="wrap"); return z / z.std() * rms
    st = lambda d: dict(typical=round(float(np.percentile(np.maximum(d, 0)[d > 0], 50) / q), 2), p95=round(float(np.percentile(d, 95) / q), 2), worst=round(float(d.max() / q), 2), worst_row_from_eave=int(np.unravel_index(d.argmax(), d.shape)[1]))
    for nm, cp in (("wind on the slope, mean field", mean), ("wind across the gable corner", cor)):
        for r_ in (True, False): R[f"{nm}, cavity {'open' if r_ else 'closed'} at the ridge"] = st(solve(cp * q, r_))
    for l in (1., 2., 4.): R[f"gust eddies {l:g} m, ridge closed"] = st(np.stack([solve((mean + eddies(l, .2, sd)) * q, False) for sd in range(4)]).reshape(-1, ns)); R[f"gust eddies {l:g} m, ridge open"] = st(np.stack([solve((mean + eddies(l, .2, sd)) * q) for sd in range(4)]).reshape(-1, ns))
    R["air leaking on into the attic, 10x a tight house"] = st(solve(mean * q, False, kin=1.4e-3 * .6 * math.sqrt(2 / RA) * L * bar)); return R


def wash():
    """The bed joint: water from the side slot above stands 9.4 in to one side of the back joint below. Air sinks into that joint's 3/8 x 3/8 in mouth, so its pull fades with distance.
    Distance (mm) within which it beats the 10 degree fall for a film of q (l/h per joint, spread 50 mm), and whether drops blown into the 3/8 in mouth of the bed joint get 11.5 in in."""
    H = J.gap * I; R = {}; b = math.radians(J.fall_deg)
    for dp in (100, 350, 700, 1400):
        u, _ = air(dp, geom("new")); Qa = u[2] * H * H; q = 2. / 3.6e6 / .05; h = (3 * MU * q / (RHO * G * math.sin(b))) ** (1 / 3); r = np.linspace(.003, .3, 3000); ur = Qa / (math.pi * r * H); tau = .5 * RA * ur ** 2 * .005 * (1 + 300 * h / (2 * H)); dpdr = RA * ur ** 2 / r; pull = 1.5 * tau + h * dpdr
        R[dp] = dict(air_at_the_slot_ms=round(float(Qa / (math.pi * .239 * H)), 2), captured_within_mm=round(float(r[pull > RHO * G * h * math.sin(b)].max(initial=0)) * 1e3), needed_mm=239, static_head_mm=round(dp / G, 1))
    n = 40000; d = np.clip(rng.gamma(4.67, 1 / (4.1e3 * 100 ** -.21), n), 2e-4, 6e-3); vt = 9.65 - 10.3 * np.exp(-600 * d); w = np.ones(n) / n
    for V in (20., 40.):                                                                # frame: y into the bed joint along its 10 degree rise, z square to it
        vy, vz = V * math.cos(b) - vt * math.sin(b), -vt * math.cos(b) - V * math.sin(b); z = rng.random(n) * H; y = np.zeros(n); m = np.ones(n) / n; far = []; D = d.copy()
        for gen in range(6):
            t = np.where(vz < 0, z / np.maximum(-vz, 1e-6), (H - z) / np.maximum(vz, 1e-6)); y = y + np.maximum(vy, 0) * t; far.append((y, m)); vn = np.abs(vz); K = np.sqrt(RHO * vn ** 2 * D / GAM) * (RHO * vn * D / MU) ** .25; k = K > 57.7
            if not k.any(): break
            sp = np.hypot(vy, vz)[k] * rng.uniform(.15, .6, k.sum()); el = np.radians(rng.uniform(8, 50, k.sum())); z = np.where(vz[k] < 0, 0, H); sg = np.where(vz[k] < 0, 1, -1); y, m, D = y[k], m[k] * .2, D[k] * .15; vy, vz = sp * np.cos(el), sg * sp * np.sin(el)
        y, m = (np.concatenate(q) for q in zip(*far)); o = np.argsort(y); cm = np.cumsum(m[o]) / m.sum(); R[f"drops into the bed joint, wind {V:g} m/s"] = dict(reach_half_mm=round(float(y[o][np.searchsorted(cm, .5)]) * 1e3), reach_99pc_mm=round(float(y[o][np.searchsorted(cm, .99)]) * 1e3), share_past_292_mm=float(f"{m[y > .292].sum() / m.sum():.2g}"))
    return R


def drip():
    """How far wind along the ledge carries a drop that lets go of the lip's drip kerf, from rest, before it is down past the ledge's face and into the gutter (mm), by the pressure across the joint."""
    R = {}; g = geom("drip kerf")
    for dp in (50, 100, 200, 350, 500, 700, 940, 1400):
        u = air(dp, g)[0][1]; L = []
        for d in (.001, .002, .003, .0045, .006):
            x = z = vx = vz = 0.; dt = 2e-5
            while z < g["ledge"]:
                rx, rz = u - vx, -vz; sp = math.hypot(rx, rz); Re = max(sp * d / NUA, 1e-3); k = .75 * (24 / Re * (1 + .15 * Re ** .687) if Re < 1000 else .44) * RA / RHO / d * sp; vx += k * rx * dt; vz += (G * CS + k * rz) * dt; x += vx * dt; z += vz * dt
            L.append(round(x * 1e3, 1))
        R[f"drip_carried_mm at {dp} Pa (1, 2, 3, 4.5, 6 mm drops)"] = L
    return R


def studies():
    from multiprocessing import Pool; N = 20000; jobs = [("threshold", str(dp), dict(dp=dp)) for dp in (2, 5, 10, 20, 50, 100, 200, 350, 700, 1400)]
    jobs += [("cases", (nm, str(dp)), dict(dp=dp, name=nm)) for nm in ("new", "worn 87", "worn 220", "gutter blocked", "slid 0.3 in", "slid, other side", "drip kerf", "drip kerf worn 220") for dp in (100, 350, 700, 940, 1400)]
    jobs += [("sens", k, dict(dp=350, **kw)) for k, kw in dict(none_clings=dict(turn=0.), all_clings=dict(turn=1.), face_1pc=dict(face=.01), face_5pc=dict(face=.05), eject_half=dict(eject=.1), eject_double=dict(eject=.4), finer=dict(dm=.07), coarser=dict(dm=.3), rain_300=dict(R=300.), rain_10=dict(R=10.), film_grid_2mm=dict(dx=.002), film_grid_8mm=dict(dx=.008), drops_x4=dict(n=80000), kerf_face_5pc=dict(name="drip kerf", face=.05)).items()]
    R = dict(threshold={}, cases={}, sens={})
    with Pool(int(os.environ.get("NP", 2))) as P:
        for (a, k, _), v in zip(jobs, P.imap(_one, [{"n": N, **q} for _, _, q in jobs])): (R[a].setdefault(k[0], {}) if a == "cases" else R[a])[k[1] if a == "cases" else k] = v
    return R


def _one(kw): np.random.seed(1); return joint(**kw)


if __name__ == "__main__":
    F = OUT / "splash.json"; A = json.loads(F.read_text()) if F.exists() else {}
    for w in sys.argv[1:] or ("verify", "share", "wash", "extra", "joint"):
        A[w] = dict(verify=verify, share=share, joint=studies, wash=wash, extra=drip)[w](); A["sizes_in"] = {k: getattr(J, k) for k in ("groove_w", "groove_d", "tip_w", "tip_d", "side_lap", "side_lip", "gap", "course")}; F.write_text(json.dumps(A, indent=1)); print(w, json.dumps(A[w], indent=None if w == "joint" else 1))
