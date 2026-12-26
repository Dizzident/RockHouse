"""A whole slope of v2's roof skin on its loose granite plates, eave to ridge, shaken in 3-D (rigid bodies, dry friction; MuJoCo, not a dependency of the house).
now: 24 rows of 36 in bars, two plates each; bay: an eave row, 11 rows two courses high and a ridge row, stones of 10 ft (the longest there are), three wide, plates at both ends (params roof.bay);
hall: the same rows with the joints over the great hall, 36 in stones across the ribs and 108 in ones between them.
The planks are the fixed world; the shaking enters as a changing gravity vector: three-way records matched to the site (concepts/whole_house/quake.py), through a stiff 0.2 s
building, x 1.5 for the roof (1.0 = the design earthquake; 2.1 = about 1 in 10,000 years, estimate; 3.15 = 1.5 times that).

  MJ=<folder with mujoco> .venv/bin/python concepts/v2_roof/slope.py now|bay|hall ramp [down up east]     lean the slope slowly until a plate falls
  MJ=...                                                          ... now|bay RECORD SCALE ...       shake it, records 0 to 15
  MJ=...                                                          ... now|bay rest                   the load of every plate at rest
Environment: MU friction (.5); WIDTH of the plates in inches (params); TOL each plate cut short by up to TOL mm at random (SEED); DROP=0,1 leaves out those plates (0 A left, 1 B left, 2 A right, 3 B right) of every
bar, or of every EVERY-th; CRACK=1 breaks every two-course bar right through at mid-length. One line of JSON a run; the table is results.json here."""
import json, math, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [p for p in (os.environ.get("MJ"), str(ROOT), str(ROOT / "concepts/whole_house")) if p]
import numpy as np, mujoco
from rockhouse.model import House
from rockhouse import stone as ST
TOL = float(os.environ.get('TOL', 0)); RNG = np.random.default_rng(int(os.environ.get('SEED', 1)))      # each plate cut short by up to TOL mm, at random
h = House(); J = ST.Joint(h, "roof"); BAY = h.p["roof"]["bay"]; D2 = BAY["double"]; PT, PW = BAY["strut_in"], float(os.environ.get("WIDTH", BAY["strut_w"])); L0, L1 = BAY["lanes"]; I = .0254; G = 9.81; K = J.sn / J.cs; g, sl, lip, t, k = J.gap, J.side_lip, J.lip, J.t, J.slope; lp = J.side_lap; sh = lambda n: k * n; tf = lip + g
FL = ST.strut_rows(J, "field")[0][3]; under = lambda y: K * y - t / J.cs; p_ = .1875
def prism(sec, x0, x1): return [(x, *J.world(n, s)) for x in (x0, x1) for n, s in sec]
def headz(yh, th): return under(yh + th / 2 + p_) + 1.5
def layout(kind):
    """rows of (kind, course multiple, y of the lower corner), bars of a row as (x0, x1), legs of a bar as (x of the middle, foot y, head y, foot level, thickness, width)."""
    R = []
    if kind == "now":
        for j in range(24): R.append(("eave" if j == 0 else "ridge" if j == 23 else "field", 1, 18. * j, [(36. * i + 18 * (j % 2), 36. * i + 18 * (j % 2) + 36) for i in range(6)]))
    else:
        for j in range(13):
            y = 0. if j == 0 else 18. + 36 * (j - 1); s = 18. * (j % 2); L = 144. if kind == "hall" else 120.; bars = [(L * i + s, L * i + s + L) for i in range(3)]
            if kind == "hall": c = 108. if j % 2 else 36.; bars = [b for x0, x1 in bars for b in ((x0, x0 + c), (x0 + c, x1))]      # a rib stands at 9, 153, 297 in: the short stones lie across it, first to its right, then to its left
            R.append(("eave" if j == 0 else "ridge" if j == 12 else "field", 1 if j in (0, 12) else 2, y, bars))
    return R
def legs(kind, rk, c, x0, x1):
    """(x middle, foot y, head y, foot level, thickness, width along the bar)."""
    if kind == "now": pl = [((x0 + x1) / 2 + q * 9, q) for q in (-1, 1)]; th, wd = .75, 4.5
    else: th, wd = PT, PW; a_, b_ = L0 + wd / 2, L1 + wd / 2; pl = [(x0 + a_, -1), (x0 + b_, 1), (x1 - a_, -1), (x1 - b_, 1)]
    few = kind != "now" and x1 - x0 <= 36 and os.environ.get("TWO")                                  # TWO=1: a 36 in stone on two plates, A at its left end, B at its right; it slides in the design earthquake
    if few or kind != "now" and rk == "ridge": pl = [(x0 + a_, -1), (x1 - a_, 1)]                      # a ridge stone has one plate an end
    if rk == "ridge": return [(x, 32.875, 32.875, K * 30 - (t + J.cavity + J.cg) / J.cs - (J.heel_stop - 1), th, wd) for x, q in pl]
    if c == 2: return [(x, *((D2["foot"][0], D2["head"][0], FL) if q < 0 else (D2["foot"][1], D2["head"][1], FL + 21)), th, wd) for x, q in (pl if few else [(x, q) for x in (x0 + a_, x1 - a_) for q in (-1, 1)])]      # both plates of an end in one lane, over the rib
    a, b = ((36.8125, 42.3), (37.25, 34.)) if kind == "now" else ((36.725, 42.3), (37.4, 34.))
    L = [(x, *(a if q < 0 else b), FL, th, wd) for x, q in pl]
    return L + [(x, f - 18, y - 18, z - 21, th, wd) for x, f, y, z, th, wd in L] if rk == "eave" else L
def build(kind, mu, jgap=.14, hgap=g, side=2.8, dt=.0005):
    A, B, ids = [], [], {}
    def mesh(P):
        key = tuple(np.round(np.array(P).ravel(), 4))
        if key not in ids: ids[key] = f"m{len(ids)}"; A.append(f'<mesh name="{ids[key]}" inertia="convex" vertex="{" ".join(f"{q * I:.6f}" for q in np.array(P).ravel())}"/>')
        return ids[key]
    geom = lambda m, ty, af, dens=0: f'<geom type="mesh" mesh="{m}" contype="{ty}" conaffinity="{af}" density="{dens}"/>'
    box = lambda X0, Y0, Z0, X1, Y1, Z1: [(x, y, z) for x in (X0, X1) for y in (Y0, Y1) for z in (Z0, Z1)]
    seen = set(); rear0 = sh(tf) + J.lap + hgap
    for r, (rk, m_, y0, bars) in enumerate(layout(kind)):
        c = J.course * m_; top = c + sh(tf) + J.lap; o = f'{{}} {y0 * I} {K * y0 * I}'
        for i, (x0, x1) in enumerate(bars):
            w = x1 - x0; a, b = -w / 2, w / 2; P = []
            low = 0 if rk == "eave" else g
            P.append(prism([(0, low), (sl, sh(sl) * (rk != "eave") + low), (sl, c + sh(sl)), (0, c)], a + lp + g, b + lp - .01))                                      # the front leaf, which laps the next bar's side
            P.append(prism([(sl + g, sh(sl + g) * (rk != "eave") + low), (lip, sh(lip) * (rk != "eave") + low), (lip, c + sh(lip)), (sl + g, c + sh(sl + g))], a, b - jgap))
            if rk == "ridge": yc = 36 - J.ridge_gap; P[0] = prism([(0, low), (sl, sh(sl) + low), (sl, (yc - sl * J.sn) / J.cs), (0, yc / J.cs)], a + lp + g, b + lp - .01); P[1] = prism([(sl + g, sh(sl + g) + low), (lip, sh(lip) + low), (lip, (yc - lip * J.sn) / J.cs), (sl + g, (yc - (sl + g) * J.sn) / J.cs)], a, b - jgap); P.append(prism([(lip, rear0), (t, rear0), (t, (yc - t * J.sn) / J.cs), (lip, (yc - lip * J.sn) / J.cs)], a, b - jgap))
            else:
                P.append(prism([(lip, 0 if rk == "eave" else rear0), (t, 0 if rk == "eave" else rear0), (t, c + sh(lip)), (lip, c + sh(lip))], a, b - jgap)); P.append(prism([(tf, c), (t, c), (t, top), (tf, top)], a, b - jgap))
                P.append(prism([(lip - J.land, c + sh(lip - J.land)), (lip, c + sh(lip)), (lip, c + sh(lip) + g), (lip - J.land, c + sh(lip - J.land) + g)], a, b - jgap))
            gm = "".join(geom(mesh(q), 1, 1, 2650) for q in P); X = (x0 + x1) / 2; L = legs(kind, rk, m_, a, b)
            done = set()
            for xl, yf, yh, fz, th, wd in L:                                                          # the slot over each leg's head: seat and two sides, 2 in longer than the leg
                z = headz(yh, th); q = (yh - yf) / (z - fz); ya, yb = yh - th / 2 - p_, yh + th / 2 + p_; hw = 24. if kind == "now" else wd / 2 + 1; xc = 0. if kind == "now" else xl
                hw = w / 2; xc = 0.; qa, qb = (q, q) if kind == "now" else (max(q, 0), min(q, 0))      # the wall the bar would push against its plate on its way down is plumb (stone.strut_slot)
                key = (yh, round(qa, 3), round(qb, 3))
                if key in done: continue
                done.add(key); W_ = lambda y, z0, s, q_: [(xc + x, y + e - q_ * (z - zz), zz) for x in (-hw, hw) for zz in (z0, z + .5) for e in (0, s)]
                w0, w1 = (-1, 1) if m_ == 1 else (-.8, .8); gm += geom(mesh(box(xc - hw, ya + w0, z, xc + hw, yb + w1, z + 1)), 4, 0) + geom(mesh(W_(ya, max(under(ya), z - 3.2), w0, qa)), 4, 0) + geom(mesh(W_(yb, z - 1.4, w1, qb)), 4, 0)
            if os.environ.get("CRACK") and m_ == 2:                                                      # every large bar cracked right through at mid-length: two halves, each on the plates of its own end
                gs = gm[len("".join(geom(mesh(q), 1, 1, 2650) for q in P)):]
                for nm_, u, v in (("a", -1e9, 0.), ("b", 0., 1e9)): B.append(f'<body name="b{r}_{i}{nm_}" pos="{o.format(X * I)}"><freejoint/>' + "".join(geom(mesh([(min(max(x, u), v), y, z) for x, y, z in q]), 1, 1, 2650) for q in P) + gs + "</body>")
            else: B.append(f'<body name="b{r}_{i}" pos="{o.format(X * I)}"><freejoint/>{gm}</body>')
            for q_, (xl, yf, yh, fz, th, wd) in enumerate(L):
                if str(q_) in os.environ.get('DROP', '').split(',') and rk != 'eave' and (r + i) % int(os.environ.get('EVERY', 1)) == 0: continue      # a plate that has broken and fallen out
                z0, z1 = fz + .003, headz(yh, th) - .003 - (RNG.uniform(0, TOL) / 25.4 if TOL else 0); m = mesh([(a_ * wd / 2, yc + b_ * th / 2, z) for yc, z in ((yf, z0), (yh, z1)) for a_ in (-1, 1) for b_ in (-1, 1)]); B.append(f'<body name="s{r}_{i}_{q_}" pos="{o.format((X + xl) * I)}"><freejoint/>{geom(m, 0, 6, 2650)}</body>')
                n = round((yf - 37) / 18); key = (round(y0 + 18 * n, 1), rk == "ridge", th)
                if key not in seen:                                                                   # the plank's rebate (or the ridge plank's channel), along the whole slope
                    seen.add(key); base = 18 * n; lo, hi = (36 + base, 39.25 + base if th > 1 else 38.25 + base) if rk != "ridge" else (32.875 - th / 2 - .2, 32.875 + th / 2 + .2); z = fz
                    B.append(f'<body pos="{o.format(0)}">' + "".join(geom(mesh(v), 2, 0) for v in (box(-24, lo - 1, z - 1, 460, hi + 1, z), box(-24, lo - 1, z - .5, 460, lo, z + (2 if rk != "ridge" else .8)), box(-24, hi, z - .5, 460, hi + 1, z + (4.6 if rk != "ridge" else .8)))) + "</body>")
        for s, xw in ((-1, bars[0][0] - side), (1, bars[-1][1] - jgap + side)): B.append(f'<body pos="{o.format(0)}">' + geom(mesh(prism([(tf, rear0 + 6), (t, rear0 + 6), (t, c + 2), (tf, c + 2)], min(xw, xw + s * 4), max(xw, xw + s * 4))), 1, 1) + "</body>")      # what the rest of the row would stop
    xml = f'''<mujoco><option timestep="{dt}" cone="elliptic" impratio="10" iterations="60" tolerance="1e-9" noslip_iterations="4" integrator="implicitfast"/><size memory="1G"/>
<default><geom friction="{mu} 0 0" condim="3" solref="0.003 1" solimp="0.95 0.99 0.0002"/></default><asset>{"".join(A)}</asset><worldbody>{"".join(B)}</worldbody></mujoco>'''
    M = mujoco.MjModel.from_xml_string(xml); return M, mujoco.MjData(M)
def floor(a, T=.2, z=.05, dt=.005): N = len(a); w = 2 * np.pi / T; f = np.fft.rfftfreq(2 * N, dt) * 2 * np.pi; F = np.fft.rfft(np.r_[a, np.zeros(N)]); return np.fft.irfft(F * (w * w + 2j * z * w * f) / (w * w - f * f + 2j * z * w * f))[:N]
class Run:
    def __init__(s, kind, mu):
        s.M, s.D = build(kind, mu); nm = [mujoco.mj_id2name(s.M, 1, i) or "" for i in range(s.M.nbody)]; s.b = [i for i, n in enumerate(nm) if n[:1] == "b"]; s.s = [i for i, n in enumerate(nm) if n[:1] == "s"]; s.nm = nm
        s.set((0, 0, 0)); s.D.qvel[:] = 0; mujoco.mj_forward(s.M, s.D); s.q0 = s.D.xipos.copy(); s.step(int(.6 / s.M.opt.timestep)); s.p0 = s.D.xipos.copy(); s.R0 = s.D.xmat.copy(); s.settle = np.linalg.norm(s.p0[s.b] - s.q0[s.b], axis=1).max() * 1000
    def set(s, a): s.M.opt.gravity[:] = (-a[0] * G, -a[1] * G, -G * (1 + a[2]))
    def step(s, n): mujoco.mj_step(s.M, s.D, n)
    def move(s): return np.linalg.norm(s.D.xipos[s.b] - s.p0[s.b], axis=1) * 1000
    def fallen(s): c = (np.einsum("ij,ij->i", s.D.xmat[s.s], s.R0[s.s]) - 1) / 2; return [s.nm[i] for i, a, d in zip(s.s, c, np.linalg.norm(s.D.xipos[s.s] - s.p0[s.s], axis=1)) if a < .7 or d > .3]
if __name__ == "__main__":
    kind, what = sys.argv[1:3]; mu = float(os.environ.get("MU", .5))
    if what == "ramp":                                                                              # lean the slope slowly: the sideways share of g at which the worst bar has moved 5 and 25 mm, or 120 mm / a plate falls
        for n, d in dict(down=(0, -1), up=(0, 1), east=(1, 0)).items():
            if len(sys.argv) > 3 and n not in sys.argv[3:]: continue
            r = Run(kind, mu); a = 0; out = {}; st = 40; T = st * r.M.opt.timestep
            while a < .5:
                a += .05 * T; r.set((d[0] * a, d[1] * a, 0)); r.step(st); m = r.move().max()
                for lim in (5, 25):
                    if m > lim and lim not in out: out[lim] = round(a, 3)
                if m > 120 or r.fallen(): out["falls"] = round(a, 3); break
            print(json.dumps(dict(kind=kind, mu=mu, way=n, settle=round(r.settle, 2), **{str(k): v for k, v in out.items()})), flush=True)
    elif what == "rest":                                                                            # the load of every plate under the slope's own weight
        r = Run(kind, mu); r.step(600); f = np.zeros(6); P = {n: 0. for n in r.nm if n[:1] == "s"}
        for c in range(r.D.ncon):
            q = r.D.contact[c]; mujoco.mj_contactForce(r.M, r.D, c, f); a, b = (r.nm[r.M.geom_bodyid[i]] for i in (q.geom1, q.geom2)); w = f[:3] @ q.frame.reshape(3, 3)
            for s_, o_ in ((a, b), (b, a)):
                if s_[:1] == "s" and o_[:1] == "b": P[s_] += abs(w[2]) / 1000
        n = sorted({int(k[1:].split("_")[0]) for k in P}); v = np.array([x for k, x in P.items() if int(k[1:].split("_")[0]) not in (n[0], n[-1])])      # without the eave and the ridge row
        print(json.dumps(dict(kind=kind, short_mm=TOL, settle=round(r.settle, 2), plate_kN_mean=round(v.mean(), 1), plate_kN_max=round(v.max(), 1), times_mean=round(v.max() / v.mean(), 2), idle=int((v < 1).sum()), plates=len(v))))
    else:
        import quake; q = int(what); rec = [1.5 * floor(quake.record(3 * q + i)) for i in (1, 2, 3)]; n = int(.005 / .0005); e = np.nonzero(np.abs(np.array(rec)).max(0) > .15 * np.abs(np.array(rec)).max())[0][-1]
        for sc in map(float, sys.argv[3:]):
            r = Run(kind, mu); mx = np.zeros(len(r.b)); f = []
            for i in range(e):
                r.set((sc * rec[0][i], sc * rec[1][i], sc * .67 * rec[2][i])); r.step(n)
                if i % 10 == 0:
                    mx = np.maximum(mx, r.move()); f = r.fallen()
                    if f or mx.max() > 400: break
            print(json.dumps(dict(kind=kind, mu=mu, rec=q, scale=sc, peak_g=[round(float(sc * np.abs(v).max()), 3) for v in rec], max_mm=round(float(mx.max()), 1), median_mm=round(float(np.median(mx)), 1), where=r.nm[r.b[int(mx.argmax())]], end_mm=round(float(r.move().max()), 1), plates_fallen=len(f), which=f[:4], t=round(i * .005, 1), settle=round(r.settle, 2))), flush=True)
