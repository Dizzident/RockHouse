"""v3 study: a row of stone barrel vaults of one radius under a planted hill. Cross-section (west to east), 1 m of house, dry blocks that only push and rub.
Feet in, metres and kN inside. Limit analysis (static theorem): if one set of joint forces balances every block with no tension and friction not exceeded, the section stands.
  gsf: geometric safety factor, every joint shrunk about its middle until nothing balances. quake: the largest sideways g that still balances, the whole weight of the hill counted on the stones."""
import math
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
F = .3048
ACTIVE, PASSIVE = .2, 1.5                                   # side pressure of the rock-fill flank on the outer arches, as a share of its weight: least, and the most counted on in an earthquake (its real limit is about 4)


class Section:
    def __init__(s, n=(11, 11, 11, 11, 11), R=15., t=1.25, chord=2.5, hs=8., T=3.25, rock=-2., cover=4.2, slope=1 / 12, soil=1.0, rubble=.8, flags=.5, fill=5., haunch=0., heavy=17.,
                 gs=25., berm=1 / 2.5, end="rock", ta=2.5, na=4, Te=3.25, butt=11., course=2.):
        """n: courses of each vault between its springings. hs: springing over the floor. T: inner walls. cover: least hill over a crown. slope: fall of the hill's top. soil, rubble, flags: layers, ft. fill: light fill, kN/m3.
        haunch: how far up from the springing towards the crown the valleys hold heavy rubble (0 to 1). end: 'rock': the outer arches run on to a notch in the bedrock, their lowest na courses ta thick;
        'wall': an end wall Te thick with butt ft of coursed rough blocks behind it. gs: vault and wall stone, kN/m3."""
        s.__dict__.update({k: v for k, v in locals().items() if k != "s"}); s.n = list(n); s.dl = 2 * math.asin(chord / 2 / R)
        s.th = [k * s.dl / 2 for k in s.n]; s.half = [R * math.sin(a) for a in s.th]; s.zc = [hs - R * math.cos(a) for a in s.th]; s.crown = [z + R for z in s.zc]; x = 0; s.xc = []
        for h in s.half: s.xc.append(x + h); x += 2 * h + T
        mid = (s.xc[0] - s.half[0] + s.xc[-1] + s.half[-1]) / 2; s.xc = [q - mid for q in s.xc]
        if end == "rock":
            s.no = [max(1, round((math.acos(max(-1, min(1, (rock - s.zc[i]) / R))) - s.th[i]) / s.dl)) for i in (0, -1)]; ph = [s.th[i] + k * s.dl for i, k in zip((0, -1), s.no)]
            s.foot = [(s.xc[0] - R * math.sin(ph[0]), s.zc[0] + R * math.cos(ph[0])), (s.xc[-1] + R * math.sin(ph[1]), s.zc[-1] + R * math.cos(ph[1]))]; s.xe = (s.xc[0] - R - ta, s.xc[-1] + R + ta)
        else: s.no = [0, 0]; s.xe = (s.xc[0] - s.half[0] - Te, s.xc[-1] + s.half[-1] + Te)
        s.z0 = max(c + t + cover + slope * abs(q) for c, q in zip(s.crown, s.xc)); s.xk = (s.xc[0] - .3 * R, s.xc[-1] + .3 * R); s.grade = rock + 1.0     # the hill's top falls both ways from the middle, then turns down into the flanks
        zk = [s.z0 - slope * abs(q) for q in s.xk]; s.toe = (s.xk[0] - (zk[0] - s.grade) / berm, s.xk[1] + (zk[1] - s.grade) / berm); s.zk = zk; s.build()

    def ztop(s, x):
        x = np.asarray(x, float); return np.where(x < s.xk[0], np.maximum(s.grade, s.zk[0] - s.berm * (s.xk[0] - x)), np.where(x > s.xk[1], np.maximum(s.grade, s.zk[1] - s.berm * (x - s.xk[1])), s.z0 - s.slope * np.abs(x)))

    def build(s):
        R, t = s.R, s.t; s.P, s.J, s.tag, s.vi = [], [], [], []; arc = lambda i, a, r: (s.xc[i] + r * math.sin(a), s.zc[i] + r * math.cos(a))
        def add(poly, tag, i=-1): s.P.append(np.array(poly, float)); s.tag.append(tag); s.vi.append(i); return len(s.P) - 1
        joint = lambda i, j, p, q: s.J.append((i, j, tuple(p), tuple(q)))
        s.zw = [rock_ for rock_ in [s.rock]] + [k * (s.hs - s.course) / max(1, round((s.hs - s.course) / 2.3)) for k in range(max(1, round((s.hs - s.course) / 2.3)) + 1)]     # beds of the walls: rock, floor, then equal courses of about 2.3 ft up to the saddles
        def base(x0, T, tag):
            zt = s.hs - s.course; prev = -1; L = []
            for z0, z1 in zip(s.zw, s.zw[1:]): b = add([(x0, z0), (x0 + T, z0), (x0 + T, z1), (x0, z1)], tag); joint(b, prev, (x0, z0), (x0 + T, z0)); prev = b; L.append((b, z0, z1))
            return prev, zt, L
        N = len(s.n); tops = []
        for i in range(N - 1):                                                                # inner walls and their saddles
            x0 = s.xc[i] + s.half[i]; prev, zt, _ = base(x0, s.T, "wall"); a, c = s.th[i], s.th[i + 1]; l = (x0 + t * math.sin(a), s.hs + t * math.cos(a)); r = (x0 + s.T - t * math.sin(c), s.hs + t * math.cos(c))
            if r[0] - l[0] < .05: raise ValueError("wall too thin for two springings")
            b = add([(x0, zt), (x0 + s.T, zt), (x0 + s.T, s.hs), r, l, (x0, s.hs)], "saddle"); joint(b, prev, (x0, zt), (x0 + s.T, zt)); tops.append(b)
        ends = [None, None]
        if s.end == "wall": ends = [s.abut(0, -1, add, joint, base), s.abut(N - 1, 1, add, joint, base)]
        for i in range(N):
            k0 = -(s.no[0] if i == 0 else 0); k1 = s.n[i] + (s.no[1] if i == N - 1 else 0); L = tops[i - 1] if i else ends[0]; Rr = tops[i] if i < N - 1 else ends[1]; prev = L if L is not None else -2
            tk = lambda k: s.ta if s.end == "rock" and ((i == 0 and k < k0 + s.na) or (i == N - 1 and k >= k1 - s.na)) else t
            for k in range(k0, k1):
                a, c = -s.th[i] + k * s.dl, -s.th[i] + (k + 1) * s.dl; q = tk(k); b = add([arc(i, a, R), arc(i, c, R), arc(i, c, R + q), arc(i, a, R + q)], "vault", i); w = min(q, tk(k - 1)) if k > k0 else q; joint(b, prev, arc(i, a, R), arc(i, a, R + w)); prev = b
            joint(prev, Rr if Rr is not None else -2, arc(i, c, R), arc(i, c, R + tk(k1 - 1)))
        s.loads()

    def abut(s, i, side, add, joint, base):
        """The end wall and the rough blocks behind it, in the same courses, bonded, the back stepping in 1 in 2. Returns the block the vault springs from."""
        t, th = s.t, s.th[i]; xi = s.xc[i] + side * s.half[i]; xo = xi + side * s.Te; prev, zt, L = base(min(xi, xo), s.Te, "end"); up = s.hs + t * math.cos(th); e = xi + side * t * math.sin(th)
        b = add([(xi, zt), (xo, zt), (xo, up), (e, up), (xi, s.hs)][::side], "saddle"); joint(b, prev, (min(xi, xo), zt), (max(xi, xo), zt)); L += [(b, zt, up), (None, up, up + s.course)]; row = [(-1e9, 1e9, -1)]
        for k, (own, z0, z1) in enumerate(L):
            w = s.butt - .5 * (z0 - s.rock); m = max(1, round(w / 4.)); xs = [xo + side * w * u / m for u in range(m + 1)] if k % 2 == 0 or m == 1 else [xo] + [xo + side * w * (u + .5) / m for u in range(m)] + [xo + side * w]
            if own is None: xs[0] = e + side * .02                                              # the top course reaches in over the end wall
            new = []
            for a, c in zip(xs, xs[1:]):
                q = add([(a, z0), (c, z0), (c, z1), (a, z1)][::side], "rough"); new.append((min(a, c), max(a, c), q))
                for lo, hi, u in row:
                    A, B = max(lo, min(a, c)), min(hi, max(a, c))
                    if B - A > .05: joint(q, u, (A, z0), (B, z0))
            if own is not None: joint(new[0][2], own, (xs[0], z0), (xs[0], z1))
            for (_, _, u), (_, _, v), x in zip(new, new[1:], xs[1:]): joint(v, u, (x, z0), (x, z1))
            row = new + ([(min(e, xo), max(e, xo), b)] if own == b else [])
        return b

    def press(s, d, dv=0.):
        """kPa under d ft of hill: soil, rubble and flags on top, light fill below, and dv ft of heavy rubble at the bottom."""
        d = np.asarray(d, float); a = np.minimum(d, s.soil); b = np.clip(d - s.soil, 0, s.rubble); c = np.clip(d - s.soil - s.rubble, 0, s.flags); e = np.maximum(0, d - s.soil - s.rubble - s.flags); h = np.minimum(e, dv)
        return F * (a * 19 + b * 17 + c * 26 + (e - h) * s.fill + h * s.heavy)

    def loads(s):
        """W: weight of each block, kN per m of house. Q, Qx: the hill standing on its upper faces, and where. H: side pressure of the flank on the outer arches for a pressure of once the weight (force towards the house, height)."""
        n = len(s.P); s.W, s.C, s.Q, s.Qx, s.Qa, s.H = np.zeros(n), np.zeros((n, 2)), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros((n, 2)); lev = [s.hs + s.haunch * (c + s.t - s.hs) for c in s.crown]
        for i, p in enumerate(s.P):
            x, z = p[:, 0], p[:, 1]; x1, z1 = np.roll(x, -1), np.roll(z, -1); c = x * z1 - x1 * z; A = c.sum() / 2; s.C[i] = ((x + x1) * c).sum() / 6 / A, ((z + z1) * c).sum() / 6 / A; s.W[i] = abs(A) * F * F * (s.gs if s.tag[i] != "rough" else 26.5 * .85)
            if s.tag[i] in ("wall", "end"): continue
            out = s.tag[i] == "vault" and ((s.vi[i] == 0 and s.C[i][0] < s.xc[0] - s.half[0]) or (s.vi[i] == len(s.n) - 1 and s.C[i][0] > s.xc[-1] + s.half[-1])); q = m = ar = hx = hm = 0.
            for a, b in zip(p, np.roll(p, -1, 0)):
                if A < 0: a, b = b, a
                if s.tag[i] == "vault" and min(math.hypot(a[0] - s.xc[s.vi[i]], a[1] - s.zc[s.vi[i]]), math.hypot(b[0] - s.xc[s.vi[i]], b[1] - s.zc[s.vi[i]])) < s.R + s.t - 1e-3: continue      # only the back of a voussoir
                if s.tag[i] == "saddle" and min(a[1], b[1]) < s.hs + 1e-6: continue                                                                                                                  # its springing faces carry the vaults
                u = (np.arange(8) + .5) / 8; X = a[0] + (b[0] - a[0]) * u; Z = a[1] + (b[1] - a[1]) * u; d = np.maximum(0, s.ztop(X) - Z); v = min(range(len(s.xc)), key=lambda j: abs(X.mean() - s.xc[j])); pr = s.press(d, np.maximum(0, lev[v] - Z))
                if a[0] - b[0] > 1e-9: w = pr * (a[0] - b[0]) * F / 8; q += w.sum(); m += (w * X).sum(); ar += (a[0] - b[0]) * F
                if out: w = pr * abs(b[1] - a[1]) * F / 8; hx += w.sum(); hm += (w * Z).sum()
            s.Q[i], s.Qx[i], s.Qa[i] = q, (m / q if q else 0), ar
            if hx: s.H[i] = -math.copysign(hx, s.C[i][0]), hm / hx

    def solve(s, mu=.6, shrink=1., ah=0., snow=None, side=(ACTIVE, .5), maximise=False, notch=True):
        """Is there a balance? snow: function of x (ft), kPa on plan. side: least and most side pressure of the flanks (shares of the weight). maximise: the largest sideways g instead (towards +x). notch: the outer feet stand in a cut in the rock."""
        n, m = len(s.P), len(s.J); hv = [i for i in range(n) if s.H[i][0]]; nv = 6 * m + 1 + len(hv); lam = 6 * m; r, c, v = [], [], []; b = np.zeros(3 * n); X = s.C * F
        for i in range(n):
            sn = snow(s.Qx[i]) * s.Qa[i] if snow is not None and s.Qa[i] else 0.; f = s.Q[i] + sn; b[3 * i + 1] = s.W[i] + f; b[3 * i + 2] = f * (s.Qx[i] * F - X[i][0]); r.append(3 * i); c.append(lam); v.append(s.W[i] + f)
        for k, i in enumerate(hv): r += [3 * i, 3 * i + 2]; c += [lam + 1 + k] * 2; v += [s.H[i][0], -(s.H[i][1] * F - X[i][1]) * s.H[i][0]]
        for j, (i, k, p, q) in enumerate(s.J):
            p, q = np.array(p) * F, np.array(q) * F; mid = (p + q) / 2; e = (q - p) / np.linalg.norm(q - p); nn = np.array([-e[1], e[0]])
            if nn @ (X[i] - mid) < 0: nn = -nn
            for a, pt in enumerate((mid + (p - mid) * shrink, mid + (q - mid) * shrink)):
                for bl, sg in ((i, 1), (k, -1)):
                    if bl < 0: continue
                    d = pt - X[bl]
                    for w, dr in enumerate((nn, e, -e)):
                        g = sg * dr; col = 6 * j + 3 * a + w; r += [3 * bl, 3 * bl + 1, 3 * bl + 2]; c += [col] * 3; v += [g[0], g[1], d[0] * g[1] - d[1] * g[0]]
        A = coo_matrix((v, (r, c)), (3 * n, nv)).tocsr(); G, gr, gc = [], [], []
        for j, (i, k, p, q) in enumerate(s.J):
            mj = 5. if k == -2 and notch else mu
            for a in range(2): gr += [2 * j + a] * 3; gc += [6 * j + 3 * a + w for w in range(3)]; G += [-mj, 1, 1]
        cost = np.zeros(nv); cost[lam] = -float(maximise); bd = [(0, None)] * (6 * m) + [(0, 5) if maximise else (ah, ah)] + [side] * len(hv)
        return linprog(cost, A_ub=coo_matrix((G, (gr, gc)), (2 * m, nv)).tocsr(), b_ub=np.zeros(2 * m), A_eq=A, b_eq=b, bounds=bd, method="highs")

    def gsf(s, steps=8, **k):
        if s.solve(**k).status != 0: return 0.
        lo, hi = 0., 1.
        for _ in range(steps):
            m = (lo + hi) / 2
            if s.solve(shrink=m, **k).status == 0: hi = m
            else: lo = m
        return 1 / hi

    def quake(s, side=(ACTIVE, PASSIVE), **k): o = s.solve(maximise=True, side=side, **k); return o.x[6 * len(s.J)] if o.status == 0 else 0.

    def widths(s):
        """Clear widths at the floor, ft; an outer vault on the rock is counted to where there is 6 ft 8 in of height."""
        w = [2 * h for h in s.half]
        if s.end == "rock":
            for i in (0, -1): w[i] = s.half[i] + math.sqrt(s.R ** 2 - (6.67 - s.zc[i]) ** 2)
        return w

    def stress(s, **k):
        """Greatest mean pressure on a joint in the balance found, MPa."""
        o = s.solve(**k); return max((o.x[6 * j] + o.x[6 * j + 3]) / (math.dist(p, q) * F) for j, (_, _, p, q) in enumerate(s.J)) / 1000 if o.status == 0 else None


def snow_cases(p=5.5):
    """10,000-year snow, kPa: everywhere, on one half, on the middle only."""
    return {"all": lambda x: p, "west": lambda x: p * (x < 0), "middle": lambda x: p * (abs(x) < 15)}


if __name__ == "__main__":
    for nm, kw in {"5, rock": {}, "5, rock, rubble haunch": dict(haunch=.6), "5, wall": dict(end="wall", butt=14.), "4, rock": dict(n=(13,) * 4), "tall middle": dict(n=(11, 11, 15, 11, 11))}.items():
        s = Section(**kw); print(f"{nm:26s} spans {[round(w, 1) for w in s.widths()]} crowns {[round(c, 1) for c in s.crown]} hill {s.z0:.1f} toe {s.toe[1]:.0f} blocks {len(s.P)}  gsf {s.gsf():.2f}, no flank {s.gsf(side=(0, 0)):.2f}, snow {min(s.gsf(snow=f) for f in snow_cases().values()):.2f}  quake {s.quake():.3f}, no flank {s.quake(side=(0, 0)):.3f}, mu .5 {s.quake(mu=.5):.3f}  joint {s.stress():.2f} MPa", flush=True)
