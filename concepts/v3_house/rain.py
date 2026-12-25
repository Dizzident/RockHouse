"""v3 house: rain, wind and ice in the laps of its roof (2026-12-25). Can storms blow water up between two slabs, over the head of the lower one and into the drained gap; and can ice dam it up there?
  film    a water film on the lower slab, dragged up the slit by the air blown through it (lap.c), checked against Nusselt's film
  share   how much of the wind's pressure is left across each lap: the air's way from lap to lap through the gap under the slabs, bay by bay (v2's outside pressures, concepts/roof_water/splash.py share())
  storm   both together, with eddies of 1 to 4 m blowing over the lap
  fine    the chosen way once more, on cells of 0.5 mm: the film gets past a little sooner on them
  spray   rain that strikes the mouth, splashes, and is carried up as fine drops
  joint   water in the 6 mm joints between slabs, over the inner walls, and the gutter for it in the seat below
  ice     how thick a dam must be before water stands over a joint above the rooms, and the snow that heat melts from below
python concepts/v3_house/rain.py [film share storm fine spray joint ice]      two minutes in all; adds to out/v3_house/rain.json"""
import ctypes, json, math, os, subprocess, sys, tempfile
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); D_ = ctypes.c_double; F = .3048; G = 9.81; RA, RHO, MU, GAM, NUA = 1.29, 1000., 1.3e-3, .0745, 1.35e-5
P0 = dict(H=.0122, L=.2286, th=math.radians(31.32), course=1.018, n1=7)                                   # the slit, the lap along the slope, the slope of a slab, the distance from lap to lap along the roof (m), rows a slope; checked against blocks.py in __main__
Q = {"1 in 50 years": 1000., "1 in 10,000 years": 1900.}                                                 # Pa, gust: params.yaml q50 0.50 kPa x gust factor 2; x 1.9 from Gumbel maxima with a CoV of 0.12 (docs/review_2026-12-22/calc-water.md)
FEED = 100 / 3.6e6 * 7.2                                                                                 # m3/s a metre: 100 mm/h on a whole slope, at the lowest lap


def lib():
    so = Path(tempfile.gettempdir()) / f"v3_lap_{os.getuid()}_{int((HERE / 'lap.c').stat().st_mtime)}.so"
    if not so.exists(): t = f"{so}.{os.getpid()}"; subprocess.run(["gcc", "-O3", "-shared", "-fPIC", "-o", t, str(HERE / "lap.c"), "-lm"], check=True); os.replace(t, so)
    return ctypes.CDLL(str(so))


def film(dp, T=12., feed=FEED, H=P0["H"], L=P0["L"], th=P0["th"], dx=.001, drag=.005, out=40, Kin=.8, Kout=1.3):
    """dp: Pa, a number or a record over T seconds. Litres an hour past a metre of lap, and how far up the film got (mm). drag: friction of air on a smooth film (Wallis: .005 (1 + 300 h / 2 H))."""
    dp = np.atleast_1d(np.asarray(dp, float)).copy(); o = np.zeros(6); C = lib(); C.lap(out + round(L / dx), out, D_(dx), D_(T), len(dp), dp.ctypes.data_as(ctypes.c_void_p), D_(H), D_(Kin), D_(Kout), D_(G * math.sin(th)), D_(G * math.cos(th)), D_(feed), D_(MU), D_(drag), o.ctypes.data_as(ctypes.c_void_p)); return float(o[0] / T * 3.6e6), float(o[3] * 1e3), o


def air(dp, H=P0["H"], L=P0["L"]): return math.sqrt(2 * max(dp, 0) / RA / (2.1 + .046 * L / (2 * H)))      # m/s in the slit


def share(cp, ridge=False, battens=True, uprights=0., dx=.25, neck=.032, weep=.0015, eave=.012):
    """cp: outside pressure / wind pressure by (place along the bay, row): eave slot, laps 1..6, then the other slope back down. Returns outside less gap behind each lap. ridge: the gap runs on over the ridge. battens: one behind the head of every slab, with weeps. uprights: m between battens up the slope, in the first 2.4 m (0: none)."""
    nx, ns = cp.shape; N = nx * ns; I = np.arange(N).reshape(nx, ns); r = math.sqrt(2 / RA); k1 = np.full((nx, ns - 1), dx * (weep / math.sqrt(2.5) if battens else neck / math.sqrt(1.5)) * r); k1[:, ns // 2 - 1] *= ridge; k2 = np.full((nx - 1, ns), .16 * P0["course"] * r / math.sqrt(.3 + .05 * dx / .2))
    if uprights: k2[[i for i in range(nx - 1) if (i + 1) * dx <= 2.41 and int((i + 1) * dx / uprights + 1e-6) != int(i * dx / uprights + 1e-6)]] = 0
    a = np.r_[I[:, :-1].ravel(), I[:-1].ravel()]; b = np.r_[I[:, 1:].ravel(), I[1:].ravel()]; k = np.r_[k1.ravel(), k2.ravel()]; ke = np.full((nx, ns), dx * P0["H"] * r / math.sqrt(2.1 + .046 * P0["L"] / (2 * P0["H"]))); ke[:, [0, -1]] = dx * eave * r / math.sqrt(2.5); ke, po = ke.ravel(), cp.ravel(); pc = np.full(N, po.mean()); n = np.arange(N)
    for _ in range(200):
        w = k / np.sqrt(np.abs(pc[a] - pc[b]) + 1e-4); we = ke / np.sqrt(np.abs(po - pc) + 1e-4); pn = spsolve(coo_matrix((np.r_[-w, -w, w, w, we], (np.r_[a, b, a, b, n], np.r_[b, a, a, b, n])), (N, N)).tocsr(), we * po); e = np.abs(pn - pc).max(); pc = .5 * (pc + pn)
        if e < 1e-3: break
    return (po - pc).reshape(nx, ns)


def outside(gable, W=3.96, dx=.25):
    """Wind square to one slope: .55 at the eave to .1 at the ridge, -.75 to -.55 behind it; beside a gable up to .7 more suction above mid-slope and behind (ASSUMED from code tables, as v2)."""
    nx = round(W / dx); s = np.arange(P0["n1"]) / P0["n1"]; cp = np.tile(np.r_[.55 - .45 * s ** 2, (-.75 + .2 * (1 - s))[::-1]], (nx, 1)); X = (np.arange(nx) + .5) * dx; return cp - gable * .7 * np.exp(-X / 1.8)[:, None] * (np.r_[s, 2 - s[::-1]] > .5)


def eddy(shape, l, sd, rms=.2, dx=.25): z = np.random.default_rng(sd).normal(size=shape); z = gaussian_filter(z, (l / dx / 2, l / P0["course"] / 2), mode="wrap"); return z / z.std() * rms


CHOSEN = ("closed over the ridge | elsewhere", "and uprights every 2 1/2 ft by the gables | beside a gable")      # the drained gap closed over the ridge in every bay; battens behind the slabs' heads and up the slope in the two bays by the gables. They are renewed with the underlay
WAYS = {"gap open from eave to eave": dict(ridge=True, battens=False), "closed over the ridge": dict(ridge=False, battens=False), "and a batten behind every slab's head": dict(battens=True), "and uprights every 2 1/2 ft by the gables": dict(battens=True, uprights=.75)}


def shares():
    R = {}
    for nm, kw in WAYS.items():
        for g in (0, 1): f = outside(g); d = share(f, **kw)[:, 1:-1]; R[f"{nm} | {'beside a gable' if g else 'elsewhere'}"] = dict(steady_worst=round(float(d.max()), 2), eddies_rms={f"{l:g} m": round(float(np.std([share(f + eddy(f.shape, l, s), **kw)[:, 1:-1] - d for s in range(4)])), 3) for l in (1., 2., 4.)})
    return R


def record(q, mean, rms, l, T, sd, dt=.002):
    U = .6 * math.sqrt(2 * q / RA); n = int(T / dt); f = np.fft.rfftfreq(n, dt); z = np.fft.irfft(np.fft.rfft(np.random.default_rng(sd).normal(size=n)) * np.exp(-.5 * (2 * math.pi * f * l / U / 2.5) ** 2), n); return (mean + rms * z / z.std()) * q


def _one(a): q, m, rms, l, kw = a; r = [film(record(q, m, rms, l, 20., s), 20., **kw) for s in range(2)]; return [round(float(np.mean([x[0] for x in r])), 1), round(max(x[1] for x in r))]


def storm(S, dx=.001):
    """Litres an hour past a metre of the worst lap while the strongest gusts last, under 100 mm/h of rain; the worst of three sizes of eddy. Second number: how far up the 229 mm the film got."""
    J = [(y, k, a, l) for y in Q for k in S for a in ("", "worn 87 mm") for l in (1., 2., 4.)]; A = [(Q[y], S[k]["steady_worst"], S[k]["eddies_rms"][f"{l:g} m"], l, dict(dx=dx, **(dict(L=P0["L"] - .087) if a else {}))) for y, k, a, l in J]; R = {}
    with Pool(3) as P:
        for (y, k, a, l), v in zip(J, P.imap(_one, A)): t = R.setdefault(f"{y} | {k}{' | ' + a if a else ''}", [0., 0]); R[f"{y} | {k}{' | ' + a if a else ''}"] = max(t, v)
    return R


def spray(dp, V=30., R=100., n=20000, H=P0["H"], L=P0["L"], th=P0["th"], eject=.2, dm=.15, seed=1):
    """Rain blown level at V m/s into the mouth of the slit (Marshall-Palmer), its splash (a drop that strikes hard throws `eject` of its mass as drops of about `dm` its size; both ASSUMED), in the air driven by dp. Millilitres an hour past a metre of lap."""
    rng = np.random.default_rng(seed); u = air(dp, H, L); d = np.clip(rng.gamma(4.67, 1 / (4.1e3 * R ** -.21), n), 2e-4, 6e-3); vt = 9.65 - 10.3 * np.exp(-600 * d); m = np.ones(n) / n; v = np.stack([V * math.cos(th) - vt * math.sin(th), -V * math.sin(th) - vt * math.cos(th)], 1); p = np.stack([np.zeros(n), rng.random(n) * H], 1); g = np.array([-G * math.sin(th), -G * math.cos(th)]); past = 0.
    for _ in range(5):
        on = np.ones(len(d), bool); hit = np.zeros(len(d), int); vn = np.zeros(len(d))
        for _ in range(6000):
            i = np.where(on)[0]
            if not len(i): break
            q, w = p[i], v[i]; rel = np.stack([u * 1.2 * np.clip(1 - np.abs(2 * q[:, 1] / H - 1), 0, 1) ** (1 / 7), np.zeros(len(i))], 1) - w; sp = np.linalg.norm(rel, axis=1); Re = np.maximum(sp * d[i] / NUA, 1e-3); Cd = np.where(Re < 1000, 24 / Re * (1 + .15 * Re ** .687), .44); dt = np.minimum(np.minimum(5e-4, 8e-4 / np.maximum(np.linalg.norm(w, axis=1), .3)), .3 * RHO * d[i] ** 2 / (18 * 1.75e-5))
            w = w + (g + (.75 * Cd * RA / RHO / d[i] * sp)[:, None] * rel) * dt[:, None]; q = q + w * dt[:, None]; p[i], v[i] = q, w; h = np.where(q[:, 0] > L, 3, np.where(q[:, 0] < -.01, 4, np.where(q[:, 1] < 0, 1, np.where(q[:, 1] > H, 2, 0)))); on[i] = h == 0; hit[i] = h; vn[i] = np.abs(w[:, 1])
        past += m[hit == 3].sum(); K = np.sqrt(RHO * vn ** 2 * d / GAM) * (RHO * vn * d / MU) ** .25; s = np.where((K > 57.7) & ((hit == 1) | (hit == 2)))[0]
        if not len(s): break
        i = np.repeat(s, 6); vs = np.linalg.norm(v[i], axis=1) * rng.uniform(.15, .6, len(i)); el, az = np.radians(rng.uniform(8, 50, len(i))), rng.uniform(0, 2 * math.pi, len(i)); sg = np.where(hit[i] == 1, 1, -1); p = np.stack([p[i, 0], np.where(sg > 0, 1e-4, H - 1e-4)], 1); d = np.clip(d[i] * dm * np.exp(rng.normal(0, .5, len(i))), 3e-5, 1e-3); v = np.stack([vs * np.cos(el) * np.cos(az), sg * vs * np.sin(el)], 1); m = m[i] * eject / 6
    return round(float(past * R * (V / 6.5 * math.sin(th) + math.cos(th)) * H * 1e3), 1)


def joint(h, rain=100., drift=(5, 45), wide=.05, deep=.015, n=.015):
    """A joint takes all the water that drifts across it on its way down; at 45 degrees wind along the roof drags the film as hard sideways as its weight pulls it down. The loose granite strip in the slots of the joint holds back most; what passes runs down the seat, in a gutter sawn along its middle, between the two halves of the key, from seat to seat to the eave: granite all the way, over the warm wall. Litres an hour."""
    run = h.nr * h.r * F; A = wide * deep; Rh = A / (wide + 2 * deep); return dict(into_a_joint_l_h={f"drift {d} degrees": round(rain * run * math.hypot(h.nr * h.r, h.nr * h.c) * F / 2 * math.tan(math.radians(d))) for d in drift}, gutter_carries_l_h=round(A / n * Rh ** (2 / 3) * math.sqrt(h.u[1]) * 3.6e6), bearing_left_mm=round((h.tw / 2 - .01) * F * 1e3 - wide * 500))


def ice(h):
    """Dams: ice at the lower edge of a slab holds a level pool as high as itself. Melt: heat.py's section along the roof, with snow on it, where the bare inner wall touches the slabs and between walls; no air through the gap (snow closes the laps)."""
    import heat
    s, c = h.u[1], h.u[0]; eave = -h.P0[0] * F; R = dict(dam_at_the_eave_mm=dict(until_its_pool_reaches_the_outer_wall_face=round(eave * s / c * 1e3), until_it_stands_over_the_lining=round((eave + h.tf * F) * s / c * 1e3), until_it_reaches_the_first_lap=round(h.c * F * 1e3)), dam_below_a_lap_mm=dict(at_its_mouth=round(h.lap * s * F * 1e3), a_foot_lower=round((h.lap * s + s) * F * 1e3))); M = {}
    for To in (-3, -10, -20):
        for snow in (.15, .3, .6):
            kw = dict(wrap=.35, leaf=h.t * F, ins=.28, to=To, rse=.04 + snow / .2); T = []; heat.section(**kw, top=T); a, b = T[0][1], T[-1][1]; wet = set()
            for _ in range(6):
                hot = wet | {i for i, t in enumerate(T) if t[1] > 1e-6}
                if hot == wet: break
                wet = hot; T = []; heat.section(**kw, top=T, thaw=wet)
            M[f"{To} C, {snow:g} m of snow"] = dict(slab_top_over_wall_C=round(a, 1), between_walls_C=round(b, 1), melt_kg_day_per_m_of_wall_line=round(sum(max(0., T[i][2] + To / kw["rse"]) for i in wet) * .04 * 86400 / 334e3, 1))
    return {**R, "melt": M}


if __name__ == "__main__":
    from blocks import House, OUT
    h = House(); assert abs(h.gap * F - P0["H"]) < 1e-4 and abs(h.lap * F - P0["L"]) < 1e-4 and abs(h.b - P0["th"]) < 1e-3 and h.nr == P0["n1"] and abs(math.hypot(h.r, h.c) * F - P0["course"]) < 1e-3; W = sys.argv[1:] or ["film", "share", "storm", "fine", "spray", "joint", "ice"]; J = OUT / "rain.json"; A = json.loads(J.read_text()) if J.exists() else {}
    if "film" in W:
        n = (3 * MU * FEED / (RHO * G * math.sin(P0["th"]))) ** (1 / 3); A["film"] = dict(nusselt_mm=round(n * 1e3, 3), model_mm=round(film(10.)[2][5] * 1e3, 3), **{nm: {f"{dp} Pa": round(film(dp, **kw)[0], 1) for dp in (100, 150, 200, 250, 300, 400, 500)} for nm, kw in {"l/h past a metre": {}, "slit 6 mm": dict(H=.006), "slit 20 mm": dict(H=.02), "87 mm worn off": dict(L=P0["L"] - .087), "twice the drag": dict(drag=.01), "three times the water": dict(feed=3 * FEED), "cells of 0.5 mm": dict(dx=.0005)}.items()})
    if {"share", "storm", "fine"} & set(W): A["share"] = shares()
    if "storm" in W: A["storm"] = storm(A["share"])
    if "fine" in W: A["fine"] = storm({k: A["share"][k] for k in CHOSEN}, .0005)
    if "spray" in W: A["spray_ml_h_a_metre"] = {f"{dp} Pa": spray(dp) for dp in (30, 100, 300)} | {"100 Pa, twice the splash at half the size": spray(100, eject=.4, dm=.07)}
    if "joint" in W: A["joint"] = joint(h)
    if "ice" in W: A["ice"] = ice(h)
    J.write_text(json.dumps(A, indent=1)); print(json.dumps({k: A[k] for k in W}, indent=1))
