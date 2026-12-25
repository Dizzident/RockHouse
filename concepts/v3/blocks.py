"""v3 study: the three-vault house stone by stone, in feet, as solids; then the joints between them and a model for concepts/whole_house/sim.py (v2's block simulator).
`python concepts/v3/blocks.py` builds, counts and rests the house. The hill is weight and mass on the stones it stands on: it holds nothing together (as v2's floors and skins)."""
import math, os, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from manifold3d import CrossSection, Manifold
ROOT = Path(__file__).resolve().parents[2]; os.environ.setdefault("WH_OUT", str(ROOT / "out/v3")); (ROOT / "out/v3").mkdir(parents=True, exist_ok=True)
for q in (ROOT, ROOT / "concepts/whole_house", Path(__file__).parent): sys.path.insert(0, str(q))
from row import Section
from plan import BEST
SOIL = 3e6                                                   # Pa/m, stiffness of the fill against a moving arch: its cap at about 30 mm of movement (1% of the height), ASSUMED
F = .3048; G = 9.81; GAM = dict(sandstone=23.0, granite=26.5)
DOORS = {0: [(27., 31.5)], 1: [(27., 31.5), (4.5, 9.), (13.5, 18.)]}          # openings in the west and the east wall, ft from the lake glass: one stone left out. The hall crosses both; two lead to the kitchen


def joints(y0, y1, ell, off, least=1.1):
    """Ends of the stones of one course from y0 to y1: the joint grid of the whole house, less joints too close to an end."""
    k = math.ceil((y0 - off) / ell - 1e-9); J = []
    while off + k * ell < y1 - 1e-6:
        if y0 + least < off + k * ell < y1 - least: J.append(off + k * ell)
        k += 1
    return [y0] + J + [y1]


def geoms(g): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-4]


def bar(poly, y0, y1):
    """A polygon in x, z drawn out from y0 to y1."""
    p = np.asarray(poly, float); a = (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum(); p = p if a > 0 else p[::-1]
    return Manifold.extrude(CrossSection([p]), y1 - y0).transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]], float))


def coursed(reg, rock, block, top, size):
    """A wall region (x, z) laid in level courses of blocks from the rock up, half-bonded. The top course follows the slope of the wall's top (`top(x)`): where less than 1.35 ft would be left for another course, the stones below run up to the top
    instead, and the course above stops at their joint: no thin stones on top, no L shapes. Slivers beside an arch join a neighbour with which they make a plain shape, up to 7.6 ft and `size` (a test on the polygon)."""
    from shapely.geometry import box
    from shapely.ops import unary_union
    l, c = block; x0, _, x1, zt = reg.bounds; live = [(x0 - .01, x1 + .01)]; pc = []; k = 0
    while live and rock + k * c < zt:
        za, zb = rock + k * c, rock + (k + 1) * c; nxt = []
        for A, B in live:
            J = [a for a in np.arange(x0 - (0 if k % 2 else l / 2), x1 + l, l) if A + .9 < a < B - .9]; J = [A] + J + [B]
            for u, v in zip(J, J[1:]):
                H = np.array([top(x) for x in np.linspace(max(u, x0), min(v, x1), 9)]) - zb; up = H.mean() >= 1.35 and H.min() >= .6 or (H.mean() >= .9 and H.min() >= .3 and any(size(q) > 5. for q in geoms(reg.intersection(box(u, za, v, 99)))))      # too heavy in one piece
                if up: nxt.append((u, v))
                pc += geoms(reg.intersection(box(u, za, v, zb if up else 99)))
        live = []
        for u, v in nxt:
            if live and abs(live[-1][1] - u) < 1e-6: live[-1] = (live[-1][0], v)
            else: live.append((u, v))
        k += 1
    pc = [q for q in pc if q.area > .02]; join = lambda a, b: max(geoms(unary_union([a.buffer(1e-5, join_style=2), b.buffer(1e-5, join_style=2)]).buffer(-1e-5, join_style=2)), key=lambda e: e.area).simplify(1e-4); done = set()
    while True:
        L = sorted((q.area, i) for i, q in enumerate(pc) if q.area < 2.9 and id(q) not in done)
        if not L: break
        g = pc[L[0][1]]; best = None
        for b, q in enumerate(pc):
            if q is g or g.distance(q) > 1e-5: continue
            s = g.buffer(1e-6).intersection(q.buffer(1e-6)).length
            if s < .3: continue
            u = join(q, g); over = max(0, u.bounds[2] - u.bounds[0] - 7.6) + 3 * max(0, size(u) - 5.)
            if best is None or (over + (u.convex_hull.area - u.area), -s) < best[0]: best = ((over + (u.convex_hull.area - u.area), -s), b, u)
        if best is None: done.add(id(g)); continue
        pc = [q for i, q in enumerate(pc) if q is not g and i != best[1]] + [best[2]]
    return pc


class House:
    def __init__(h, s: Section = None, L=51.75, ell=4.5, south=5., north=5., brk=.6, tf=2.5, front=(2.5, 1.5), tp=None, doors=DOORS, porch=True, rows=2, pier="solid", worn=0., allow=1.1, edge=14., row=2.25, block=(5.1, 2.55), back=True):
        """front: height of the front wall over the crowns of the wings and of the hall. tp: thickness of the porch rings (the vaults' if none). worn: ft weathered off the open faces and tops of the porches. allow: ft added to the retaining walls for it. edge: how far in from the outer haunch the front wall is as thick as they are. row: length of the shorter stone where a porch is two stones deep: half a stone of the warm vaults, so that one shape serves both. block: length and height of the front-wall stones. back: rough quarry blocks behind the front wall on the rest of the porch rings, which take the push of the hill."""
        h.edge, h.row, h.block, h.back = edge, row, block, back
        h.s = s or Section(**BEST); h.tp = tp; h.rows = rows; h.pier = pier; h.allow = allow; h.sp = Section(**{**{k: getattr(h.s, k) for k in ("n", "R", "t", "chord", "hs", "T", "rock", "cover", "slope", "soil", "rubble", "flags", "fill", "haunch", "heavy", "gs", "berm", "end", "ta", "na", "course")}, **({"t": tp, "ta": max(tp, h.s.ta)} if tp else {})}); h.L, h.ell, h.south, h.north, h.brk, h.tf, h.front, h.doors = L, ell, south, north, brk, tf, front, doors; h.S = []; h.warm()
        if porch: h.porches()
        if worn: h.wear(worn)

    def add(h, m, kind, part, i=-1, mat="sandstone", q=0., qp=None, push=None, cut=False):
        """q: tonnes of hill on it, qp: where it bears. push: standing force, kN (side pressure of the fill). cut: trimmed to the arch on site."""
        if m.volume() < .05: return
        h.S.append(dict(m=m, kind=kind, part=part, mat=mat, i=i, q=q, qp=qp, push=np.zeros(3) if push is None else np.asarray(push, float), cut=cut))

    def warm(h):
        s, L, l = h.s, h.L, h.ell; course = Counter(); first = {}
        for i, (P, tag) in enumerate(zip(s.P, s.tag)):
            v = s.vi[i]
            if tag == "vault":
                k = course[v]; course[v] += 1; Y = joints(0, L, l, 0 if k % 2 == 0 else l / 2)
                for a, b in zip(Y, Y[1:]): d = (b - a) * F; h.add(bar(P, a, b), "vault", "WME"[v], i, q=s.Q[i] * d / G, qp=(s.Qx[i], (a + b) / 2, h.top(P, s.Qx[i])) if s.Q[i] else None, push=(.2 * s.H[i][0] * d, 0, 0))
            elif tag in ("wall", "saddle"):
                w = 0 if P[:, 0].mean() < 0 else 1; k = course["w", w]; course["w", w] += 1; off = 0 if k % 2 == 0 else l / 2; z0, z1 = P[:, 1].min(), P[:, 1].max()
                if tag == "wall":
                    D = sorted(h.doors.get(w, [])) if z0 > -1e-6 else []; e = [0.] + [y for d in D for y in d] + [L]
                    for a0, b0 in zip(e[::2], e[1::2]):
                        Y = joints(a0, b0, l, off)
                        for a, b in zip(Y, Y[1:]): h.add(bar(P, a, b), "wall", "WE"[w], i)
                else:
                    D = sorted(h.doors.get(w, [])); Y = joints(0, L, l, off); cut = []           # skewbacks and wedges over the openings: planes that lean out from the middle of the opening
                    fl = lambda a, b, y0, y1: (lambda m: m)(bar(P, a, b))
                    for d0, d1 in D: cut += [(d0, (d0 + d1) / 2), *[(d0 + (d1 - d0) * u / 5, (d0 + d1) / 2) for u in range(1, 5)], (d1, (d0 + d1) / 2)]
                    Y = [(y, None) for y in Y if not any(d0 - 1.2 < y < d1 + 1.2 for d0, d1 in D)] + cut; Y.sort(key=lambda q: q[0])
                    for (a, ca), (b, cb) in zip(Y, Y[1:]):
                        m = bar(P, a - 3 if ca is not None else a, b + 3 if cb is not None else b); zc = z0 - 4.5       # a plane through (y, z0) leaning so that it meets the middle 4.5 ft under the soffit
                        if ca is not None: t = (a - ca) / (z0 - zc); n = np.array([0, 1, -t]) / math.hypot(1, t); m = m.trim_by_plane(n, float(n @ [0, a, z0]))
                        if cb is not None: t = (b - cb) / (z0 - zc); n = np.array([0, -1, t]) / math.hypot(1, t); m = m.trim_by_plane(n, float(n @ [0, b, z0]))
                        d = (b - a) * F; wedge = ca is not None and cb is not None and ca == cb; h.add(m, "wedge" if wedge else "saddle", "WE"[w], i, q=s.Q[i] * d / G, qp=(s.Qx[i], (a + b) / 2, z1) if s.Q[i] else None)

    def wear(h, d):
        """The weather side of both porches and the tops of their front and head walls, d ft back; the tops along their own slope."""
        S = []; X = np.linspace(-120, 120, 961); under = bar([(-120, -30)] + [(120, -30)] + [(x, float(h.parapet(x)) - d) for x in X[::-1]], -30, h.L + 30)
        for p in h.S:
            if p["part"] in ("S", "N") and p["kind"] != "backing":
                n, o = ([0, 1, 0], -h.brk - h.south + d) if p["part"] == "S" else ([0, -1, 0], -(h.L + h.brk + h.north - d)); m = p["m"].trim_by_plane(n, o)
                if p["kind"] in ("front wall", "head wall"): m = m ^ under
                if m.volume() < .3: continue
                p = {**p, "m": m}
            S.append(p)
        h.S = S

    def top(h, P, x):
        """Height of the upper outline of a polygon at x."""
        z = [a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in zip(P, np.roll(P, -1, 0)) if min(a[0], b[0]) - 1e-9 <= x <= max(a[0], b[0]) + 1e-9 and abs(a[0] - b[0]) > 1e-9]; return max(z) if z else P[:, 1].max()

    def parapet(h, x):
        """Top of the front walls: over the crowns as `front` says, straight between them, down with the hill outside."""
        s = h.sp; fw, fm = h.front; X = [s.xk[0], s.xc[0], s.xc[1], s.xc[2], s.xk[1]]; zw = s.crown[0] + s.t + fw; y = np.interp(x, X, [zw, zw, s.crown[1] + s.t + fm, zw, zw]); return y - s.berm * np.maximum(0, np.abs(x) - s.xk[1])

    def porches(h):
        from shapely.geometry import LineString, Polygon, box
        from shapely.ops import unary_union
        s = h.sp; V = sorted({round(float(x), 6) for P in s.P for x in P[:, 0]}); lo, hi = V[0], V[-1]; ext = lambda x: max([h.top(P, min(max(x, P[:, 0].min()), P[:, 0].max())) for P in s.P if P[:, 0].min() - 1e-6 <= x <= P[:, 0].max() + 1e-6], default=s.rock); xe = s.xk[1] + (h.parapet(s.xk[1]) - s.rock - 1.5) / s.berm
        E = [(-xe, s.rock), (lo - 1e-7, s.rock)] + [q for x in V for q in ((x - 1e-7, ext(x - 1e-6)), (x + 1e-7, ext(x + 1e-6)))] + [(hi + 1e-7, s.rock), (xe, s.rock)]; E = [e for k, e in enumerate(E) if k == 0 or abs(e[0] - E[k - 1][0]) + abs(e[1] - E[k - 1][1]) > 1e-3]      # rock, the top of the ring and the saddles facet by facet, rock
        ring = LineString([e for e in E if e[1] > s.rock + .1])
        for nm, y0, y1, out in (("S", -h.brk - h.south, -h.brk, -1), ("N", h.L + h.brk, h.L + h.brk + h.north, 1)):
            dep = y1 - y0; rows = h.rows; cr = Counter(); thick = lambda g: min(dep, max(h.tf, .42 * (float(h.parapet(g.centroid.x)) - g.bounds[1])) + h.allow) if abs(g.centroid.x) > hi - h.edge else h.tf
            for i, (P, tag) in enumerate(zip(s.P, s.tag)):
                key = s.vi[i] if tag == "vault" else ("w", P[:, 0].mean() > 0); k = cr[key]; cr[key] += 1; Y = [y0, y1] if rows == 1 else [y0, y1 - h.row if k % 2 else y0 + h.row, y1]
                x = np.linspace(P[:, 0].min(), P[:, 0].max(), 9)[1:-1] if tag != "wall" else []; load = 0.; xq = 0.
                if len(x): d = np.array([max(0., float(h.parapet(u)) - .3 - h.top(P, u)) for u in x]); w = s.press(d) * (P[:, 0].max() - P[:, 0].min()) * F / len(x); load = w.sum(); xq = (w * x).sum() / load if load > 0 else x.mean()
                if tag == "wall" and h.pier == "cross" and k % 2:                                   # piers: every second course lies the other way, two stones side by side through the depth of the porch
                    xm = (P[:, 0].min() + P[:, 0].max()) / 2; z0, z1 = P[:, 1].min(), P[:, 1].max(); x0, x1 = P[:, 0].min(), P[:, 0].max()
                    for a, b in ((x0, xm), (xm, x1)): h.add(bar([(a, z0), (b, z0), (b, z1), (a, z1)], y0, y1), "pier", nm, i, "granite")
                    continue
                if tag == "wall" and h.pier == "cross": Y = [y0, (y0 + y1) / 2, y1]
                if tag == "wall" and h.pier == "solid": Y = [y0, y1]                               # one block a course, 2.9 t
                for a, b in zip(Y, Y[1:]):
                    u, v = (max(a, y0 + h.tf), b) if out < 0 else (a, min(b, y1 - h.tf)); d = 0. if h.back and abs(P[:, 0].mean()) < hi - .5 else max(0., v - u) * F                  # the front wall stands on the outer strip, the hill on the rest
                    h.add(bar(P, a, b), {"vault": "porch vault", "wall": "pier", "saddle": "porch saddle"}[tag], nm, i, "granite", q=load * d / G, qp=(xq, (u + v) / 2, h.top(P, xq)) if load * d > 0 else None, push=(.2 * s.H[i][0] * (b - a) * F, 0, 0) if tag == "vault" else None)
            reg = Polygon(E + [(x, max(float(h.parapet(x)), ext(x) + .01)) for x in np.linspace(xe, -xe, 90)]).buffer(0); reg = unary_union([g for g in getattr(reg, "geoms", [reg]) if g.area > 1]); x0, _, x1, zt = reg.bounds; pc = []; low = Polygon([(x0 - 1, -20)] + [(x, float(h.parapet(x)) - .6) for x in np.linspace(x0 - 1, x1 + 1, 120)] + [(x1 + 1, -20)])
            pc = coursed(reg, s.rock, h.block, lambda x: float(h.parapet(x)), lambda g: g.area * thick(g) * F ** 3 * 26.5 / G)
            for g in pc:
                c = np.array(g.exterior.coords)[:-1]; X = g.centroid.x; d = max(0., float(h.parapet(X)) - g.centroid.y); wing = abs(X) > hi - 9; th = thick(g); a, b = (y0, y0 + th) if out < 0 else (y1 - th, y1)
                pr = (.25 * 19 * d * F if wing else .3 * float(s.press(d))) * g.area * F * F; h.add(bar(c, a, b), "head wall" if abs(X) > hi else "front wall", nm, -1, "granite", push=(0, out * pr, 0), cut=g.boundary.intersection(ring.buffer(.02)).length > .4); h.S[-1]["poly"] = (c, a, b)
                u, v = (b, y1) if out < 0 else (y0, a)
                if h.back and abs(X) < hi and v - u > .8:
                    h.S[-1]["push"] = np.zeros(3); w = g.bounds[2] - g.bounds[0]; m = max(1, math.ceil(w / 5.6))                    # rough blocks no longer than 5.6 ft
                    for k in range(m):
                        for e in geoms(g.intersection(low).intersection(box(g.bounds[0] + w * k / m, -9, g.bounds[0] + w * (k + 1) / m, 60))): h.add(bar(np.array(e.exterior.coords)[:-1], u, v), "backing", nm, -1, "granite", push=(0, out * pr * e.area / g.area, 0))


def solid(m):
    """Volume, centre, inertia about it (density 1) from the mesh."""
    q = m.to_mesh(); V = np.asarray(q.vert_properties)[:, :3].astype(float); T = np.asarray(q.tri_verts); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; w = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6; s = a + b + c; m0 = (w[:, None] * s / 4).sum(0) / w.sum()
    cov = sum(np.einsum("i,ij,ik->jk", w, x, y) for x in (a, b, c) for y in (a, b, c)) / 20 + sum(np.einsum("i,ij,ik->jk", w, x, x) for x in (a, b, c)) / 20 - w.sum() * np.outer(m0, m0); return w.sum(), m0, np.trace(cov) * np.eye(3) - cov


def model(h, mu=.6, snow=None, flank=None):
    """The house as a sim.Model. snow: kPa on plan as a function of x (ft). flank: the most the rock fill round the outer arches may push back when they sway into it, as a share of its weight at that depth
    (its real limit is about 4: angle of friction 37 degrees), on top of the standing side pressure; None: not counted on. It gives way for good at that pressure (dem.cu)."""
    import geometry as g, sim
    S = h.S; B = np.array([p["m"].bounding_box() for p in S]); FC = [g.faces(p["m"]) for p in S]; order = np.argsort(B[:, 0]); J = []
    for a, i in enumerate(order):
        for j in order[a + 1:]:
            if B[j, 0] > B[i, 3] + g.TOL: break
            if (B[j, 1:3] < B[i, 4:6] + g.TOL).all() and (B[i, 1:3] < B[j, 4:6] + g.TOL).all(): J.append((min(i, j), max(i, j)))
    L = [(i, j, FC[i], FC[j]) for i, j in J]; k = 150
    with ProcessPoolExecutor(8) as X: C = np.array([r for q in X.map(g.job, [L[a:a + k] for a in range(0, len(L), k)]) for r in q])
    # the rock: level beds under the walls; the feet of the outer arches on the sloping face of a skewback stone let into the rock (counted in quant.py, here part of the rock)
    R = []; s = h.s; ft = h.feet()
    for i, p in enumerate(S):
        for n, d, f, u, v in FC[i]:
            c = np.array(f.centroid.coords[0]); q = u * c[0] + v * c[1] + n * d
            if (n[2] < -.9 and abs(q[2] - s.rock) < .02) or (p["i"] in ft and n[2] < -.7): R += [(i, -1, *(u * x + v * y + n * d), *n, a, 0.) for x, y, a in g.points(f)]
    B0 = len(C) + len(R); Q = []
    if flank:
        for i, p in enumerate(S):
            if p["kind"] not in ("vault", "porch vault"): continue
            for n, d, f, u, v in FC[i]:
                c = np.array(f.centroid.coords[0]); q = u * c[0] + v * c[1] + n * d; e = 1 if q[0] > 0 else -1; k_ = 0 if e < 0 else 2
                if n[0] * e > .35 and abs(q[0]) > abs(s.xc[k_]) + s.half[k_] - .5 and abs(math.hypot(q[0] - s.xc[k_], q[2] - s.zc[k_]) - s.R) > .8: Q += [(i, -1, *(u * x + v * y + n * d), *n, a, 0.) for x, y, a in g.points(f)]
    R += Q; C = np.r_[C, np.array(R)] if len(R) else C
    P = [solid(p["m"]) for p in S]; rho = np.array([GAM[p["mat"]] / G * 1000 * F ** 3 for p in S]); ms = np.array([q[0] for q in P]) * rho; m, cen, I, load = ms.copy(), [], [], np.zeros((len(S), 3))
    for i, p in enumerate(S):
        v, c, In = P[i]; c = c * F; In = In * rho[i] * F * F; f = p["q"] * 1000
        if snow is not None and p["i"] >= 0 and p["qp"] is not None: b = B[i]; f += snow(p["qp"][0]) * 1000 / G * (b[3] - b[0]) * (b[4] - b[1]) * F * F
        if f > 0: qp = np.array(p["qp"]) * F; e = (ms[i] * c + f * qp) / (ms[i] + f); D = lambda r: (r @ r) * np.eye(3) - np.outer(r, r); In = In + ms[i] * D(c - e) + f * D(qp - e); c = e; m[i] += f
        cen.append(c); I.append(In); load[i] = p["push"] * 1000; load[i, 2] -= m[i] * G
    M = sim.Model(m, np.array(cen), np.array(I), load, C[:, 0].astype(int), C[:, 1].astype(int), C[:, 2:5] * F, C[:, 5:8], C[:, 8] * F * F, C[:, 9] * F, mu); M.soil = np.zeros(len(C), bool)
    if Q: M.soil[-len(Q):] = True; M.kn[M.soil] = SOIL; pt = M.pt[M.soil] / F; dp = np.maximum(.5, s.ztop(pt[:, 0]) - pt[:, 2]); M.mu[M.soil] = -np.maximum(1., (flank - .2) * s.press(dp) * 1000 * M.n[M.soil, 0] ** 2)
    M.kind = np.array([p["kind"] for p in S]); M.part = np.array([p["part"] for p in S]); M.code = np.array([f"{p['kind']} {p['part']}" for p in S]); M.mat = np.array([p["mat"] for p in S]); M.box = B * F; M.m0 = ms; M.key = np.arange(len(S)); M.info = {"false mass": M.weigh(wmax=1.2e4)}; return M


def feet(h):
    """Indices of the two section polygons that stand in the rock."""
    return {i for i, k, p, q in h.s.J if k == -2}
House.feet = feet


if __name__ == "__main__":
    import time; t = time.time(); h = House(); n = Counter((p["kind"], p["part"]) for p in h.S); print(len(h.S), "stones", dict(n)); print(f"{sum(p['m'].volume() for p in h.S):.0f} ft3 of stone, hill on it {sum(p['q'] for p in h.S):.0f} t"); M = model(h); print(f"joints: {len(M.a)} points, {time.time() - t:.0f} s, dt {M.dt():.1e}, false mass {M.info['false mass']}, stone {M.m0.sum() / 1000:.0f} t, all {M.m.sum() / 1000:.0f} t")
    k = np.bincount(np.r_[M.i, M.j[M.j >= 0]], minlength=len(M.m)); print("stones with no joint:", Counter(M.code[k == 0])); g_ = np.bincount(M.i[M.j < 0], minlength=len(M.m)) > 0; print("on the rock:", Counter(M.code[g_]))
    t = time.time(); r = M.run(settle=4.); u = np.linalg.norm(r["u"], axis=1) * 1000; print(f"at rest after 4 s ({time.time() - t:.0f} s): moved median {np.median(u):.2f}, most {u.max():.1f} mm, speed {r['speed']:.1e} m/s")
    for i in np.argsort(-u)[:8]: print("   ", M.code[i], (M.cen[i] / F).round(1), f"{u[i]:.1f} mm")
    f = np.linalg.norm(r["F0"], axis=1) / M.a / 1e6; print("joint pressure MPa: median", round(float(np.median(f[f > 0])), 2), "99%", round(float(np.percentile(f[f > 0], 99)), 2), "most", round(float(f.max()), 2), "| on the rock kN", round(float(-r["F0"][M.j < 0, 2].sum() / 1000)), "of", round(M.m.sum() * G / 1000))
