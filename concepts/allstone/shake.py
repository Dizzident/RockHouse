"""A patch of the real roof skin on its loose granite struts, shaken in 3-D (rigid bodies, dry friction; MuJoCo, not a dependency of the house).
Bars are convex prisms of the real section; struts stand in the planks' rebates and the bars' slots; nothing is glued and there is no glass.
The planks are the fixed world: the shaking enters as a changing gravity vector.
  PYTHONPATH=<where mujoco is> .venv/bin/python concepts/allstone/shake.py ramp|quake LAYOUT [scale ...]"""
import json, math, os, sys
import numpy as np
import mujoco
sys.path.insert(0, ".")
from rockhouse.model import House
from rockhouse.stone import Joint
h = House(); J = Joint(h, "roof"); K = J.sn / J.cs; I = .0254; G = 9.81; ST = float(os.environ.get("ST", .75))                   # strut thickness (in)
NC, NB = 6, 5; TOP = os.environ.get('TOP');                                            # TOP: the last course on plumb plates, as under the ridge
g, lp, sl, lip, t, c, w = J.gap, J.side_lap, J.side_lip, J.lip, J.t, J.course, J.width; k = J.slope; sh = lambda n: k * n
FL = K * 36 - (J.t + J.cavity + J.cg) / J.cs - J.heel_stop; under = lambda y: K * y - t / J.cs
foot = lambda y: FL if abs(y - 37.1) < .6 else FL + K * (y - ST / 2 - 36.5); head = lambda y: under(y + ST / 2 + .1875) + 1.5              # level seats sawn at plan y (centre of the strut)
def ew(w_=ST, y=37.125, s=4.5, off=18): z = head(y) - foot(y); o = z * math.tan(math.radians(off)); return [(-s - o, y, -s, y, w_), (s + o, y, s, y, w_)]
def ns(w_=ST, ya=33.2, yu=41.9, yb=39.8, yd=35.0, x=8.): return [(-x, ya, -x, yu, w_), (x, yb, x, yd, w_)]
PL = [(-9, 37.125, -9, 37.125, ST), (9, 37.125, 9, 37.125, ST)]
LAY = dict(plumb=[PL], lean=[ew(y=39.8), ns()], plate=[ns(6.)], plate4=[ns(4.)], v6=[ns(6., 37.125, 42.5, 37.125, 33.5)], v6b=[ns(6., 37.125, 41., 37.125, 33.)], v4=[ns(4., 37.125, 42.5, 37.125, 33.5)], v6c=[ns(6., 36.8125, 42.3, 37.25, 34.0)], w5=[ns(5., 36.8125, 42.3, 37.25, 34.0)], w45=[ns(4.5, 36.8125, 42.3, 37.25, 34.0)], x6=[ns(6., 33.2, 41.9, 39.8, 35.0)], plumb6=[[(-9, 37.125, -9, 37.125, 6.), (9, 37.125, 9, 37.125, 6.)]])
def prism(sec, x0, x1): return [(x, *J.world(n, s)) for x in (x0, x1) for n, s in sec]
def build(lay, mu=.5, jgap=g, hgap=g, side=2.0, up=2.0, dt=.0005):
    A = []; B = []; n_ = [0]
    def mesh(P): n_[0] += 1; m = f"m{n_[0]}"; A.append(f'<mesh name="{m}" inertia="convex" vertex="{" ".join(f"{q * I:.6f}" for p in P for q in p)}"/>'); return m
    def geom(m, ty, af, dens=0): return f'<geom type="mesh" mesh="{m}" contype="{ty}" conaffinity="{af}" density="{dens}"/>'
    # bits: 1 bars among themselves, 2 strut ends with their seats
    rear0 = sh(lip + g) + J.lap + hgap; top = c + sh(lip + g) + J.lap; tf = lip + g; x0, x1 = -w / 2, w / 2
    bar = [mesh(prism([(0, g), (sl, sh(sl) + g), (sl, c + sh(sl)), (0, c)], x0 + lp + g, x1 + lp - .01)), mesh(prism([(sl + g, sh(sl + g) + g), (lip, sh(lip) + g), (lip, c + sh(lip)), (sl + g, c + sh(sl + g))], x0, x1 - jgap)),
           mesh(prism([(lip, rear0), (t, rear0), (t, c + sh(lip)), (lip, c + sh(lip))], x0, x1 - jgap)), mesh(prism([(tf, c), (t, c), (t, top), (tf, top)], x0, x1 - jgap)),
           mesh(prism([(lip - J.land, c + sh(lip - J.land)), (lip, c + sh(lip)), (lip, c + sh(lip) + g), (lip - J.land, c + sh(lip - J.land) + g)], x0, x1 - jgap))]
    box = lambda X0, Y0, Z0, X1, Y1, Z1: [(x, y, z) for x in (X0, X1) for y in (Y0, Y1) for z in (Z0, Z1)]
    slots = {}; p_ = .1875; wx = 18.
    def slot(yf, yh):                                                          # the bar's level slot for a strut's head, its two sides leaning with the strut: 1.5 in deep on the uphill side, more on the downhill
        z = head(yh); q = (yh - yf) / (z - foot(yf)); a, b = yh - ST / 2 - p_, yh + ST / 2 + p_; W = lambda y, z0, s: [(x, y + e - q * (z - zz), zz) for x in (-wx, wx) for zz in (z0, z + .5) for e in (0, s)]
        return [mesh(box(-wx, a - 1, z, wx, b + 1, z + 1)), mesh(W(a, max(under(a), z - 3.2), -1)), mesh(W(b, z - 1.4, 1))]
    seat = lambda yf: ([mesh([(X * 8, Y, Z) for X, Y, Z in q]) for q in ((box(-18, 35, FL - 1, 18, 39.2, FL), box(-18, 35, FL - .5, 18, 36, FL + 2), box(-18, 38.25, FL - .5, 18, 39.2, FL + 4.6)) if abs(yf - 37.1) < .6 else
                        (box(-18, yf - ST / 2 - 1, foot(yf) - 1, 18, yf + ST / 2 + 1, foot(yf)), box(-18, yf - ST / 2 - 1.1875, foot(yf) - .5, 18, yf - ST / 2 - .1875, foot(yf) + .4), box(-18, yf + ST / 2 + .1875, foot(yf) - .5, 18, yf + ST / 2 + 1.1875, foot(yf) + .4)))]); seats = {}
    bm = 2650
    for j in range(NC):
        L = LAY['plumb6'][0] if j == NC - 1 and TOP else lay[j % len(lay)]; shift = 18. * (j % 2); o = (18. * j, 21. * j)
        for y in {q[1] if abs(q[1] - 37.1) >= .6 else 37.125 for q in L}:
            if y not in seats: seats[y] = seat(y)
            B.append(f'<body pos="{NB * w / 2 * I} {o[0] * I} {o[1] * I}">' + "".join(geom(m, 2, 0) for m in seats[y]) + "</body>")
        hy = sorted({(q[1], q[3]) for q in L})
        for i in range(NB):
            X = (i + .5) * w + shift; gm = "".join(geom(m, 1, 1, bm) for m in bar)
            for y in hy:
                if y not in slots: slots[y] = slot(*y)
                gm += "".join(geom(m, 4, 0) for m in slots[y])
            B.append(f'<body name="b{j}_{i}" pos="{X * I} {o[0] * I} {o[1] * I}"><freejoint/>{gm}</body>')
            for q, (xf, yf, xh, yh, wd) in enumerate(L):
                z0, z1 = foot(yf) + .003, head(yh) - .003; m = mesh([(xc + a * wd / 2, yc + b * ST / 2, z) for xc, yc, z in ((xf, yf, z0), (xh, yh, z1)) for a in (-1, 1) for b in (-1, 1)])
                B.append(f'<body name="s{j}_{i}_{q}" pos="{X * I} {o[0] * I} {o[1] * I}"><freejoint/>{geom(m, 0, 6, bm)}</body>')
        for s, xw in ((-1, shift - side), (1, NB * w + shift - jgap + side)): m = mesh(prism([(tf, rear0 + 12), (t, rear0 + 12), (t, top - 3), (tf, top - 3)], min(xw, xw + s * 4), max(xw, xw + s * 4))); B.append(f'<body pos="0 {o[0] * I} {o[1] * I}">{geom(m, 1, 1)}</body>')          # what the rest of the course would stop
    lo = mesh([(x * 8, y, z) for x, y, z in prism([(lip - J.land, -3), (lip, -3), (lip, sh(lip) + g), (lip - J.land, sh(lip - J.land) + g)], -18, 18)]); B.append(f'<body pos="{NB * w / 2 * I} 0 0">{geom(lo, 1, 1)}</body>')                         # the course below the patch: its land
    dn = mesh([(x * 8, y, z) for x, y, z in prism([(tf, -9), (t, -9), (t, sh(tf) + J.lap - up + g), (tf, sh(tf) + J.lap - up + g)], -18, 18)]); B.append(f'<body pos="{NB * w / 2 * I} 0 0">{geom(dn, 1, 1)}</body>')
    tp = mesh([(x * 8, y, z) for x, y, z in prism([(tf, top + up), (t, top + up), (t, top + up + 6), (tf, top + up + 6)], -18, 18)]); B.append(f'<body pos="{NB * w / 2 * I} {18 * (NC - 1) * I} {21 * (NC - 1) * I}">{geom(tp, 1, 1)}</body>')
    xml = f'''<mujoco><option timestep="{dt}" cone="elliptic" impratio="10" iterations="60" tolerance="1e-9" noslip_iterations="4" integrator="implicitfast"/><size memory="200M"/>
<default><geom friction="{mu} 0 0" condim="3" solref="0.003 1" solimp="0.95 0.99 0.0002"/></default><asset>{"".join(A)}</asset><worldbody>{"".join(B)}</worldbody></mujoco>'''
    M = mujoco.MjModel.from_xml_string(xml); return M, mujoco.MjData(M)
class Run:
    def __init__(s, lay, **kw):
        s.M, s.D = build(LAY[lay], **kw); nm = [mujoco.mj_id2name(s.M, 1, i) or "" for i in range(s.M.nbody)]; s.b = [i for i, n in enumerate(nm) if n[:1] == "b"]; s.s = [i for i, n in enumerate(nm) if n[:1] == "s"]; s.nm = nm
        s.D.qvel[:] = 0; s.set((0, 0, 0)); s.step(int(.4 / s.M.opt.timestep)); s.p0 = s.D.xipos.copy(); s.R0 = s.D.xmat.copy()
    def set(s, a): s.M.opt.gravity[:] = (-a[0] * G, -a[1] * G, -G * (1 + a[2]))
    def step(s, n): mujoco.mj_step(s.M, s.D, n)
    def move(s): return np.linalg.norm(s.D.xipos[s.b] - s.p0[s.b], axis=1).max() * 1000                            # mm, the worst bar
    def which(s):
        c_ = (np.einsum("ij,ij->i", s.D.xmat[s.s], s.R0[s.s]) - 1) / 2; return [s.nm[i] for i, a, d in zip(s.s, c_, np.linalg.norm(s.D.xipos[s.s] - s.p0[s.s], axis=1)) if a < .7 or d > .3]
    def fallen(s):                                                            # struts turned more than 45 degrees, or dropped
        c_ = (np.einsum("ij,ij->i", s.D.xmat[s.s], s.R0[s.s]) - 1) / 2; return int(((c_ < .7) | (np.linalg.norm(s.D.xipos[s.s] - s.p0[s.s], axis=1) > .3)).sum())
def ramp(lay, d, rate=.05, amax=.4, **kw):
    """Lean the whole roof slowly: the sideways acceleration (g) at which the worst bar has moved 5 mm, 25 mm, or a strut falls."""
    r = Run(lay, **kw); n = 40; T = n * r.M.opt.timestep; a = 0; out = {}
    while a < amax:
        a += rate * T; r.set((d[0] * a, d[1] * a, 0)); r.step(n); m = r.move()
        for lim in (2, 5, 25):
            if m > lim and lim not in out: out[lim] = round(a, 3)
        if m > 120 or r.fallen(): out["falls"] = round(a, 3); break
    return out
if __name__ == "__main__":
    what, lay = sys.argv[1:3]; mu = float(os.environ.get("MU", .5)); kw = dict(mu=mu, jgap=float(os.environ.get("JG", g)), hgap=float(os.environ.get("HG", g)), side=float(os.environ.get("SIDE", 2)), up=float(os.environ.get("UP", 2)))
    if what == "ramp":
        for n, d in dict(E=(1, 0), W=(-1, 0), up=(0, 1), down=(0, -1)).items(): print(lay, "mu", mu, n, ramp(lay, d, **kw), flush=True)
    else:
        R = np.load(os.environ["REC"]); n = int(.005 / .0005)
        for sc in map(float, sys.argv[3:]):
            for q in (map(int, os.environ["ONLY"].split(",")) if "ONLY" in os.environ else range(R.shape[0])):
                r = Run(lay, **kw); a, b, v = R[q], R[(q + 5) % len(R)], R[(q + 9) % len(R)]; mx = 0; th = np.radians(37 * q); act = np.nonzero(np.abs(a) > .25 * np.abs(a).max())[0]; end = act[-1]
                for i in range(end):
                    x, y = a[i] * math.cos(th) - .7 * b[i] * math.sin(th), a[i] * math.sin(th) + .7 * b[i] * math.cos(th); r.set((sc * x, sc * y, sc * .6 * v[i])); r.step(n)
                    if i % 10 == 0:
                        mx = max(mx, r.move())
                        if r.fallen() or mx > 300: break
                print(json.dumps(dict(lay=lay, mu=mu, scale=sc, rec=q, max_mm=round(mx, 1), end_mm=round(r.move(), 1), fallen=r.fallen(), which=r.which(), t=round(i * .005, 1))), flush=True)
