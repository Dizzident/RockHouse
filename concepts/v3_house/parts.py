"""v3 house: two parts that the block model leaves out.
chimney  the granite stack of export.outside() as a pile of blocks, shaken by what the ridge beside it does in the made-up earthquakes (the roof's motion below 20 Hz), and pushed by the wind. The roof slabs round it are not counted, though they would stop it
stairs   one stone tread, let into the wall at one end, under the code's 1.3 kN at its other end
landing  the stone landing, from wall to wall; walls: how far the two walls that carry it move apart in the earthquakes
eaves    the loose strips on the long walls' heads, in the wind
python concepts/v3_house/parts.py [stairs landing walls eaves chimney]     the ridge's motion is kept in out/v3_house/ridge_*.npz: about 15 s a run the first time, then all in half a minute"""
import math, os, sys
from multiprocessing import get_context                                # spawn: the graphics card does not survive a fork
import numpy as np
from blocks import House, model, F, M_, OUT
SQ, CAP, FLUE = 2.7, 3.5, 1.1                                          # ft: the stack's side, its cap's, the hole for the flue
STONES = [(SQ, SQ, 1.18)] * 6 + [(2.44, 2.44, .8), (CAP, CAP, .39)]     # six rings, four posts (one block of their weight and spread), a cap. With five, so that none shows under the lined ridge, it moves twice as far (92 mm at 3.15x): the sixth is boxed in (scene.py, flue_foot)
KG = np.array([(SQ ** 2 - FLUE ** 2) * 1.18] * 6 + [4 * .44 ** 2 * .8, CAP ** 2 * .39]) * F ** 3 * 2700; H = sum(c for *_, c in STONES) * F; W = KG.sum() * 9.81e-3
SEATS = {(SQ, None): "as wide as the stack", (M_, None): "as wide as the wall", (M_, .003): "as wide as the wall, ridge stones packed tight against it"}
RIDGE = lambda r, s: OUT / f"ridge_{r}_{s:g}.npz"


def pile(seat, mu=.6, soft=30, held=None):
    """The stack on a seat `seat` ft wide across the wall. Joints 30 times softer than the house's (a longer time step): 3 to 5 mm of give at most, small beside what it moves.
    held: the ridge stones' ends stand this far (m) from the stack on both sides, 1.76 to 3.67 ft over the seat: they cannot give way here."""
    import sim
    m = sim.slab([(a * F, b * F, c * F) for a, b, c in STONES], mu); k = KG / m.m; m.m = KG; m.I = m.I * k[:, None, None]; m.load = m.load * k[:, None]; e = m.j == -1; m.pt[e, 0] = np.sign(m.pt[e, 0]) * seat / 2 * F; m.a[e] *= seat / SQ; m.kn = m.kn / soft
    if held is not None:
        A = [(k, s * SQ / 2 * F, y * F, z * F, s) for k, zs in ((1, (1.80, 2.32)), (2, (2.40, 3.50))) for z in zs for y in (-1., 1.) for s in (-1, 1)]; n = len(A); q = lambda a, b: np.concatenate([a, b])
        m.i, m.j, m.pt, m.n = q(m.i, [a[0] for a in A]), q(m.j, [-1] * n), q(m.pt, [a[1:4] for a in A]), q(m.n, [[a[4], 0, 0] for a in A]); m.a, m.g, m.kn, m.mu = q(m.a, [SQ * .25 * F * F] * n), q(m.g, [held] * n), q(m.kn, [m.kn[0]] * n), q(m.mu, [mu] * n)
    return m


def one(a): seat, r, s = a; q = np.load(RIDGE(r, s)); d = pile(seat[0], held=seat[1]).run(q["a"], dr=float(q["dt"]), settle=1, tail=1, stop=False)["max"]; return float(d.max()) * 1e3


def ridges(recs, scales):
    """For each record and strength: ground plus ridge acceleration beside the stack, m/s2, and how far the two stair walls move apart and together at the landings, m."""
    todo = [(r, s) for s in scales for r in recs if not RIDGE(r, s).exists()]
    if not todo: return
    import plan as PL, quake; from scipy.signal import butter, filtfilt; from shake import rest
    h = House(); M = model(h); ok, u, _, st = rest(M); assert ok; C = M.cen / F; dt = quake.DT
    near = lambda k, y, z: int(min(np.flatnonzero(np.abs(C[:, 0] - h.X[k]) < .7), key=lambda i: np.hypot(C[i][1] - y, C[i][2] - z)))
    at = [((b[1] + b[3]) / 2 * M_, z * M_) for _, b, z in PL.LAND]; see = [int(min(np.flatnonzero(M.kind == "ridge"), key=lambda i: abs(C[i][0] - h.X[3])))] + [near(k, y, z) for y, z in at for k in (3, 4)]
    for r, s in todo:
        a = quake.motion(r)[:2600] * s; R = M.run(a, dr=dt, settle=0, tail=1, state=st.copy(), watch=see, every=dt, stop=False); X = R["path"].astype(float); x = X[:len(a), 0]; t = R["every"]; b, c = butter(4, 20 * 2 * t)
        gap = np.stack([X[:, 2 * j + 2, 0] - X[:, 2 * j + 1, 0] for j in range(len(at))], 1); np.savez(RIDGE(r, s), a=a[:len(x)] + filtfilt(b, c, np.gradient(np.gradient(x, t, axis=0), t, axis=0), axis=0), dt=t, gap=gap - gap[:1])


def chimney(recs=(0, 1, 2), scales=(3.15, 7.)):
    ridges(recs, scales); J = [(w, r, s) for s in scales for w in SEATS for r in recs]
    with get_context("spawn").Pool(3) as P: D = dict(zip(J, P.map(one, J, chunksize=1)))
    for s in scales:
        p = np.max([np.abs(np.load(RIDGE(r, s))["a"]).max(0) for r in recs], 0) / 9.81; print(f"{s:g}x: the ridge's peak {p[0]:.2f} g along the house, {p[1]:.2f} across, {p[2]:.2f} up")
        for w, n in SEATS.items(): v = [D[w, r, s] for r in recs]; print(f"    seat {n}: " + (f"moves {min(v):.0f} to {max(v):.0f} mm" if max(v) < 1000 else f"FALLS in {sum(x > 1000 for x in v)} of {len(v)}"))
    V = 300 / 3.6; f = 1.4 * .613e-3 * V * V * 5. * SQ * F * F; arm = H - 2.5 * F; print(f"stack {W:.0f} kN, {H / F:.1f} ft high; wind of 300 km/h pushes {f:.1f} kN on the 5 ft over the ridge and tips {f * arm:.0f} kNm; its weight holds {W * SQ * F / 2:.0f} kNm on a seat as wide as itself, {W * M_ * F / 2:.0f} on one as wide as the wall")


def stairs(wall=.38 * F, tip=.24 * F, b=.255 + .06 * M_ * F, L=3 * M_ * F, P=1.3, rail=.75, mor=10.3):
    """A tread tapers from the wall to its open end. One person's 1.3 kN there, the push on the handrail, its own weight, at every section; shares of the stone's bending strength (granite's; soapstone tests higher). Limit: a third.
    The handrail does not help: it gives far more than the stone does."""
    x = np.linspace(0, L, 201); t = tip + (wall - tip) * x / L; w = 26.5 * t * b; own = np.array([np.trapezoid(w[:i + 1] * (x[i] - x[:i + 1]), x[:i + 1]) for i in range(len(x))]); M = P * x + own + rail * .255 * .95; use = M / (b * t * t / 6 * 1e3) / mor
    I = b * ((wall + tip) / 2) ** 3 / 12; ks = 3 * 50e6 * I / L ** 3; Ir = math.pi / 64 * (.048 ** 4 - .038 ** 4); kr = 48 * 200e6 * Ir / (8 * .255) ** 3
    print(f"tread {wall * 1e3:.0f} mm thick at the wall, {tip * 1e3:.0f} at its open end, {L:.2f} m free: {use.max():.0%} of its strength ({own[-1] / (b * wall ** 2 / 6 * 1e3) / mor:.0%} from its own weight); the stone is {ks / kr:.0f} times as stiff as the handrail"); return dict(use=float(use.max()), stiffer=ks / kr)


def landing(t=.45 * F, L=10 * M_ * F, live=1.9, mor=10.3):
    Z = t * t / 6 * 1e3; g = 26.5 * t; r = dict(own=g * L * L / 8 / Z / mor, people=(g + live) * L * L / 8 / Z / mor); print(f"landing {t * 1e3:.0f} mm thick over {L:.2f} m: {r['own']:.0%} of its strength for ever, {r['people']:.0%} with people on it"); return r


def walls(recs=(0, 1, 2), scales=(3.15, 7.), seat=.15):
    """Can the stair's two walls let go of a landing?"""
    ridges(recs, scales)
    for s in scales: G = [np.load(RIDGE(r, s))["gap"] for r in recs]; print(f"{s:g}x: the stair's two walls move apart by at most {max(g.max() for g in G) * 1e3:.0f} mm at the landings, together by {-min(g.min() for g in G) * 1e3:.0f}; the landings lie {seat * 1e3:.0f} mm deep in each wall")


def eaves(d=(M_ - .1) * F, t=.5 * F, cp=1.3, mu=.6):
    """The wind (km/h) that pulls a loose strip d deep and t high (m) off its wall: it slides or tips over its outer edge. cp: suction at a corner of the wall and the pressure behind the strip together (ASSUMED). The lime under it does not count. Worn: 87 mm off the wall and the strip."""
    kmh = lambda q: math.sqrt(q * 1e3 / .613) * 3.6; r = {n: dict(slides=kmh(mu * 26.5 * a / cp), tips=kmh(26.5 * a * a / (cp * t))) for n, a in (("new", d), ("worn", d - .087))}
    print(f"eave strip {d * 1e3:.0f} mm deep: " + "; ".join(f"{n}: slides at {v['slides']:.0f} km/h, tips at {v['tips']:.0f}" for n, v in r.items())); return r


if __name__ == "__main__": [dict(chimney=chimney, stairs=stairs, landing=landing, walls=walls, eaves=eaves)[k]() for k in sys.argv[1:] or ("stairs", "landing", "walls", "eaves", "chimney")]
