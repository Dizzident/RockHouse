"""v3: a freestanding two-storey stone house, stone by stone, in feet. Gabled stone walls stand across it; plain granite slabs lie from wall to wall and are the roof; one leaf of granite closes the long sides.
The slabs only press down: no arch, no buttress and no steel holds the roof. x east, y north from the outer south face, z up from the main floor.
`python concepts/v3_house/blocks.py` builds, counts and rests the house in v2's block simulator (concepts/whole_house/sim.py)."""
import math, os, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from manifold3d import CrossSection, Manifold
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
ROOT = Path(__file__).resolve().parents[2]; os.environ.setdefault("WH_OUT", str(ROOT / "out/v3_house")); (ROOT / "out/v3_house").mkdir(parents=True, exist_ok=True)
for q in (ROOT, ROOT / "concepts/whole_house", Path(__file__).parent): sys.path.insert(0, str(q))
F = .3048; G = 9.81; GAM = dict(sandstone=23.0, granite=26.5)
M_ = .36 / .3048                                              # the module, 360 mm (14 1/8 in): every wall is one module thick; blocks are 4, 3 or 2 modules long and 2 high (1440 x 720 x 360 mm whole), every opening, wall and floor stands on it
FRONT = os.environ.get("RH_FRONT", "mirror")                 # the entrance side. mirror, the owner's choice (2026-12-25): the middle bay open from wall to wall, its glass and door set back, every opening in the middle of its bay, so that the two halves are each other's mirror image, stone by stone. Earlier sketches, kept to compare: now (the first), lined (windows in pairs, two tall strips, a stone frame round the door), open (lined with the set-back middle)
OUT = ROOT / ("out/v3_house" + ("" if FRONT == "mirror" else "_" + FRONT)); OUT.mkdir(parents=True, exist_ok=True)
DEEP = ("open", "mirror")                                    # the fronts whose middle bay is set back
SETBACK = 25.0                                                # modules from the lake face to the inside of that glass
BEST = dict(front=FRONT, bays=(11, 11, 15, 11, 11), D=28, c=2 * M_, rock=-2 * M_, head=18 * M_, t=.75, lap=.75, gap=.04, verge=.8, second=10 * M_)


def openings(bays, D, front=FRONT):
    """What the rooms of plan.py need, as (from, to in modules, sill, head in ft[, rise of an arch]): in the walls across the house (0 and 5 the gables) from the south face; in the long sides from the west face of each bay, one module less clear than its length.
    Only four sizes of opening: 4 modules wide (doors, windows, gable lights), 6 (doors to the terrace, the front door), 2 (small windows) and the 9-module arch. A house deeper than 28 modules keeps its south rooms; its north rooms grow."""
    z = lambda k: k * 2 * M_; e = D - 28; m = e // 2; ARCH = (3, 12, 0., z(2), 3.); HALL = (15, 19, 0., z(3)); NORTH = (22 + e, 26 + e, z(5), z(8)); STAIR = (14, 18, z(5), z(8)); LOFT = (12 + m, 16 + m, z(9), z(12)); mid = lambda n, w: ((n - w) // 2, (n - w) // 2 + w)
    G = lambda *low: [*low, (6, 10, z(6), z(8)), (18 + e, 22 + e, z(6), z(8)), LOFT]; W = [G((6, 10, z(2), z(4)), (18 + e, 22 + e, z(2), z(4))), [ARCH, HALL, (21 + e, 25 + e, 0., z(3)), NORTH, LOFT], [ARCH, HALL, NORTH, LOFT], [HALL, STAIR, LOFT], [ARCH, STAIR, LOFT], G((6, 10, z(2), z(4)), (18 + e, 22 + e, z(2), z(4)))]
    S = [[(*mid(b - 1, 6), 0., z(4)), (*mid(b - 1, 6), z(6), z(8))] for b in bays]; S[2] = [(0, bays[2] - 1, 0., 99.)]; n = [b - 1 for b in bays]
    N = [[(*mid(n[0], 2), z(2), z(4)), (2, 6, z(6), z(8))], [(*mid(n[1], 4), 0., z(3)), (*mid(n[1], 4), z(6), z(8))], [(*mid(n[2], 6), 0., z(4)), (*mid(n[2], 6), z(6), z(8))], [(*mid(n[3], 4), z(3), z(7))], [(*mid(n[4], 2), z(2), z(4)), (n[4] - 6, n[4] - 2, z(6), z(8))]]
    if front != "now": N = [[(2, 6, z(2), z(4)), (2, 6, z(6), z(8))], [(*mid(n[1], 4), 0., z(8))], [(*mid(n[2], 6), 0., z(4)), (*mid(n[2], 6), z(6), z(8))], [(*mid(n[3], 4), z(3), z(8))], [(n[4] - 6, n[4] - 2, z(2), z(4)), (n[4] - 6, n[4] - 2, z(6), z(8))]]
    if front == "mirror": m4 = lambda i: mid(n[i], 4); N = [[(*m4(0), z(1), z(4)), (*m4(0), z(6), z(8))], [(*m4(1), 0., z(8))], None, [(*m4(3), 0., z(8))], [(*m4(4), z(1), z(4)), (*m4(4), z(6), z(8))]]
    if front in DEEP: N[2] = [(0, n[2], 0., 99.)]; W[2] = [(21 + e, 25 + e, *o[2:]) if o == NORTH else o for o in W[2]]
    return dict(walls=W, S=S, N=N)


def geoms(g, a=1e-3): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > a]


def ring(poly): p = np.asarray(poly.exterior.coords[:-1] if hasattr(poly, "exterior") else poly, float); a = (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum(); return p if a > 0 else p[::-1]


def along_x(poly, x0, x1): return Manifold.extrude(CrossSection([ring(poly)]), x1 - x0).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))       # polygon in y, z


def along_y(poly, y0, y1): return Manifold.extrude(CrossSection([ring(poly)]), y1 - y0).transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]], float))    # polygon in x, z


def fill(a, b, below, shun=()):
    """Joints of one course between modules a and b: as few stones as can be, of 4, 3 or 2 modules (1 only where nothing else fits), none over a joint of the course below, none at `shun` (the sides of a wall it bonds with)."""
    best = {a: (0., None)}
    for u in range(a + 1, b + 1):
        w = 0 if u == b else (50. if u in below else .35 * (u - 1 in below or u + 1 in below)) + 5. * (u in shun); best[u] = min((best[u - l][0] + c + w, u - l) for l, c in ((4, 1.), (3, 1.12), (2, 1.3), (1, 2.6)) if u - l in best)
    J = [b]
    while J[-1] != a: J.append(best[J[-1]][1])
    return J[::-1]


def joined(pc, small=1.6, wide=6.6):
    """Slivers beside an arch join the neighbour with which they make the plainest shape."""
    join = lambda a, b: max(geoms(unary_union([a.buffer(1e-5, join_style=2), b.buffer(1e-5, join_style=2)]).buffer(-1e-5, join_style=2)), key=lambda e: e.area).simplify(1e-4); done = set()
    while True:
        L = sorted((q.area, i) for i, q in enumerate(pc) if q.area < small and id(q) not in done)
        if not L: return pc
        g = pc[L[0][1]]; best = None
        for b, q in enumerate(pc):
            if q is g or g.distance(q) > 1e-5 or g.buffer(1e-6).intersection(q.buffer(1e-6)).length < .3: continue
            u = join(q, g); k = u.convex_hull.area - u.area + 2 * max(0, u.bounds[2] - u.bounds[0] - wide)
            if best is None or k < best[0]: best = (k, b, u)
        if best is None: done.add(id(g)); continue
        pc = [q for i, q in enumerate(pc) if q is not g and i != best[1]] + [best[2]]


class House:
    THROUGH = (2, 4)                                          # courses in which the door frame's blocks run through the wall
    def __init__(h, open_=None, worn=0., arch=1.3, roof=True, key=True, **k):
        """worn: ft weathered off every outer face. arch: depth of the arch rings. t: thickness of the roof slabs; c: a course, and the rise of one roof course; its run is two modules (45 degrees)."""
        p = {**BEST, **k}; [setattr(h, a, b) for a, b in p.items()]; h.worn, h.arch, h.key = worn, arch, key; h.open = open_ or openings(h.bays, h.D, h.front); h.S = []; h.frame = (h.bays[0] + h.bays[1] + 1 + (h.bays[2] - 1 - 6) // 2 - 1, h.bays[0] + h.bays[1] + 1 + (h.bays[2] - 1 - 6) // 2 + 7); h.g = [int(q) for q in np.cumsum([0, *h.bays])]; h.LM = h.g[-1] + 1; h.DM = h.D; h.D = h.DM * M_; h.tw = h.tg = h.tf = M_; h.x0 = -h.LM * M_ / 2; h.X = [h.x0 + (q + .5) * M_ for q in h.g]; h.N = len(h.X)
        c, r = h.c, 2 * M_; h.r = r; e = math.hypot(c, r); al = math.atan2(c, r); h.b = al - math.asin((h.t + h.gap) / e); h.u = np.array([math.cos(h.b), math.sin(h.b)]); h.v = np.array([-h.u[1], h.u[0]]); h.w = e * math.cos(al - h.b) + h.lap; h.sa = (h.w * h.u[0] - r + .04) / h.u[0]      # where a slab leaves the head of the one below and comes down on the wall
        h.nose = .5; h.step = np.array([r, c]); h.P0 = np.array([-h.sa * h.u[0], h.head + h.nose - h.sa * h.u[1]]); h.nr = round(h.D / 2 / r)
        for i in range(h.N): h.wall(i)
        for s in "SN": h.side(s)
        if h.front in DEEP:                                               # the course under the set-back glass
            a, b = h.g[2] + 1, h.g[3]; J = [a, a + 4, a + 7, a + 10, b]
            for u, v in zip(J, J[1:]): q = box(h.x0 + u * M_, h.rock, h.x0 + v * M_, h.rock + h.c); h.add(along_y(q, SETBACK * M_, (SETBACK + 1) * M_), "foot", "N", "granite", poly=q)
        if h.front == "lined":                                            # the frame round the front door: the wall's own blocks set across it, every other one through the wall under the lintel's ends, and a slab over them
            a, b = h.frame; at = lambda u: h.x0 + u * M_
            for k in range(5):
                for u in (a, b - 1): q = box(at(u), h.rock + k * h.c, at(u + 1), h.rock + (k + 1) * h.c); h.add(along_y(q, h.D - M_ * (k in h.THROUGH), h.D + 2 * M_), "foot" if k == 0 else "side", "N", "granite", poly=q, frame=True)
            z = h.rock + 5 * h.c; y0, y1 = h.D + .02, h.D + 2 * M_ + .42; h.add(along_x([(y0, z), (y1, z), (y1, z + .66), (y0, z + .78)], at(a) - .42, at(b) + .42), "lintel", "N", "granite", poly=box(at(a) - .42, z, at(b) + .42, z + .78), frame=True)
        if roof: h.roof()
        if worn: h.wear(worn)

    def add(h, m, kind, part, mat, **k):
        if m.volume() > .03: h.S.append(dict(m=m, kind=kind, part=part, mat=mat, **k))

    def rake(h):
        """Upper edge of a wall across the house: under each slab a seat along the slab, then a plumb step up to the next."""
        L = []
        for k in range(h.nr): A = h.P0 + k * h.step + h.sa * h.u; B = A + np.array([h.r, h.r * h.u[1] / h.u[0]]); L += [tuple(A), tuple(B)]
        L[-1] = (h.D / 2, L[-1][1]); L[0] = (0., L[0][1]); return L + [(h.D - y, z) for y, z in L[::-1][1:]]

    def ring(h, o):
        """The stones of an arch over an opening, and all the room it takes, as polygons."""
        a, b, z0, z1, r = o[0] * M_, o[1] * M_, *o[2:]; s = (b - a) / 2; R = (s * s + r * r) / 2 / r; m = np.array([(a + b) / 2, z1 + r - R]); th = math.asin(s / R); n = 2 * round(th * (R + h.arch / 2) / 1.45) + 1; T = np.linspace(-th, th, n + 1); at = lambda q, t: m + q * np.array([math.sin(t), math.cos(t)])
        V = [Polygon([at(R, t), at(R, u), at(R + h.arch, u), at(R + h.arch, t)]) for t, u in zip(T, T[1:])]; return V, unary_union(V + [box(a, z0, b, z1), Polygon([at(R, t) for t in T] + [(b, z1), (a, z1)]).buffer(0)])

    def lay(h, k, spans, O, below, shun=()):
        """One course: `spans` in modules less the openings, lintels whole. Returns stones (from, to, is a lintel) and the joints."""
        za, zb = h.rock + k * h.c, h.rock + (k + 1) * h.c; out, J = [], set(); hole = sorted((o[0], o[1]) for o in O if o[2] < zb - .01 and o[3] > za + .01); lin = sorted((o[0] - 1, o[1] + 1) for o in O if len(o) == 4 and abs(o[3] - za) < .01)
        for a, b in spans:
            cut = [(max(a, u), min(b, v), "hole") for u, v in hole if u < b and v > a] + [(max(a, u), min(b, v), "lintel") for u, v in lin if u < b and v > a]; at = a
            for u, v, w in sorted(cut) + [(b, b, None)]:
                if u > at: q = fill(at, u, below, shun); out += [(x, y, False) for x, y in zip(q, q[1:])]; J |= set(q)
                if w == "lintel": out.append((u, v, True)); J |= {u, v}
                at = max(at, v)
        return out, J

    def wall(h, i):
        g = i in (0, h.N - 1); x0, x1 = h.X[i] - M_ / 2, h.X[i] + M_ / 2; O = h.open["walls"][i]; R = Polygon([(0, h.rock)] + h.rake() + [(h.D, h.rock)]); c = h.c; n0 = round((h.head - h.rock) / c); arches = [h.ring(o) for o in O if len(o) == 5]; mat = "granite" if g else "sandstone"; J = set(); pc = []; square = [o for o in O if len(o) == 4]
        for k in range(n0 + h.nr):
            za, zb = h.rock + k * c, h.rock + (k + 1) * c; up = k - n0
            if up < 0:
                a, b = (0, h.DM) if k % 2 == 0 else (1, h.DM - 1); fix, sp, hole = [], [(a, b)], []
                for o in O:                                                  # every arch is bonded alike, so that its neighbours are the same five shapes in every wall: whole blocks to its springing, two stones beside the springers, three over the ring
                    if len(o) != 5: continue
                    if za < o[3] - .01 and zb > o[2] + .01: hole.append((o[0], o[1], o[2], o[3], 0.))
                    elif abs(za - o[3]) < .01: fix = [(o[0] - 2, o[0]), (o[1], o[1] + 3)]; sp = [(a, o[0] - 2), (o[1] + 3, b)]
                    elif abs(za - o[3] - c) < .01: fix = [(o[0] - 1, o[0] + 3), (o[0] + 3, o[0] + 7), (o[0] + 7, o[1] + 2)]; sp = [(a, o[0] - 1), (o[1] + 2, b)]
                L, J = h.lay(k, [q for q in sp if q[1] > q[0]], square + hole, J); L += [(u, v, False) for u, v in fix]; J |= {q for e in fix for q in e}
                pc += [(box(a * M_, za, b * M_, zb), "lintel" if l else "foot" if k == 0 else "wall", za) for a, b, l in L]; continue
            a, b = 2 * up, h.DM - 2 * up; inner = []; q = [(a, b)] if b - a <= 4 else [(a, a + 4), (b - 4, b)]                                                       # the raked courses: a stone of 4 modules at each end with the seat of a slab
            if b - a > 8: inner, J = h.lay(k, [(a + 4, b - 4)], square, J)
            else: J = set()
            J = J | {a, b, a + 4, b - 4}; pc += [(R.intersection(box(u * M_, za, v * M_, zb)), "rake", za) for u, v in q] + [(box(u * M_, za, v * M_, zb), "lintel" if l else "wall", za) for u, v, l in inner]
        for V, room in arches:
            A = [q for q in pc if q[0].intersects(room.buffer(.02))]; pc = [q for q in pc if not q[0].intersects(room.buffer(.02))]; pc += [(g_, "cut", g_.bounds[1]) for g_ in joined([e for q in A for e in geoms(q[0].difference(room), .01)])]
            for v in V: h.add(along_x(v, x0, x1), "arch", f"W{i}", mat, poly=v)
        for q, kind, za in pc: h.add(along_x(q, x0, x1), kind, f"W{i}", "granite" if kind in ("foot", "rake", "lintel") or q.bounds[0] < M_ - .01 or q.bounds[2] > (SETBACK * M_ if h.front in DEEP and i in (2, 3) else h.D - M_) + .01 else mat, poly=q)      # granite wherever a stone comes out into the weather
        if h.key:                                                        # a loose granite key across each seat, half in the wall and half in a groove of the slab; here one with the wall stone
            for k in range(h.nr):
                for m in (0, 1):
                    P = h.P0 + k * h.step; s = h.sk(); q = [P + a * h.u + b * h.v for a, b in ((s - .125, -.02), (s + .125, -.02), (s + .125, .125), (s - .125, .125))]; q = [(h.D - y, z) if m else (y, z) for y, z in q]; bar = along_x(q, x0, x1); y, z = np.mean(q, axis=0)
                    for p in h.S:
                        if p["part"] == f"W{i}" and p["kind"] == "rake" and p["poly"].buffer(.05).contains(Polygon([(y - .01, z - .12), (y + .01, z - .12), (y, z - .1)])): p["m"] = p["m"] + bar; break

    def sk(h): return h.sa + .62 * (h.w - h.sa)

    def side(h, s):
        y0, y1 = (0, M_) if s == "S" else (h.D - M_, h.D); O = [(h.g[i] + 1 + o[0], h.g[i] + 1 + o[1], *o[2:]) for i, L in enumerate(h.open[s]) for o in L]; O += [(u, u + 1, h.rock + k * h.c + .02, h.rock + (k + 1) * h.c - .02, 0.) for k in h.THROUGH for u in (h.frame[0], h.frame[1] - 1)] if s == "N" and h.front == "lined" else []; J = set(); shun = {q + e for q in h.g[1:-1] for e in (0, 1)}
        for k in range(round((h.head - h.rock) / h.c)):
            za, zb = h.rock + k * h.c, h.rock + (k + 1) * h.c; L, J = h.lay(k, [(a + 1, b) for a, b in zip(h.g, h.g[1:])] if k % 2 == 0 else [(0, h.LM)], O, J, shun if k % 2 else ())
            if s == "N" and h.front == "mirror": e, L0 = h.g[2] + 1, L; w = [q for q in L0 if q[1] <= e]; c = h.LM
            if s == "N" and h.front == "mirror": mid = [e, e + 4, c // 2, c - e - 4, c - e] if k == 0 else []; L = w + [(c - b, c - a, l) for a, b, l in w] + [(a, b, False) for a, b in zip(mid, mid[1:])]; J = {q for a, b, _ in L for q in (a, b)}
            for a, b, l in L: q = box(h.x0 + a * M_, za, h.x0 + b * M_, zb); h.add(along_y(q, y0, y1), "lintel" if l else "foot" if k == 0 else "side", s, "granite", poly=q)

    def slab(h, k, x0, x1, north, worn=0.):
        P = h.P0 + k * h.step; s, a, d = h.sk(), .135, .135; Q = [(0, 0), (s - a, 0), (s - a, d), (s + a, d), (s + a, 0), (h.w, 0), (h.w, h.t), (0, h.t)] if h.key else [(0, 0), (h.w, 0), (h.w, h.t), (0, h.t)]
        if worn: e = min(h.w - h.lap, h.w); Q = Q[:-2] + [(h.w, h.t), (e, h.t), (e - .02, h.t - worn), (worn, h.t - worn)]; Q[0] = (worn, 0)                       # the part under the next slab keeps its thickness
        q = [P + a * h.u + b * h.v for a, b in Q]; return along_x([(h.D - y, z) if north else (y, z) for y, z in q], x0, x1)

    def roof(h):
        lo, hi = h.X[0] - h.tg / 2 - h.verge, h.X[-1] + h.tg / 2 + h.verge; E = [lo, *h.X[1:-1], hi]
        for j, (a, b) in enumerate(zip(E, E[1:])):
            for k in range(h.nr):
                for m, s in enumerate("SN"): h.add(h.slab(k, a + .01 * (j > 0), b - .01 * (j < len(E) - 2), m, h.worn), "slab", f"{s}{j}", "granite", k=k)
            # ridge: a chevron on the heads of the two top slabs, as long as a bay
            top = h.P0 + (h.nr - 1) * h.step + h.t * h.v; tb = math.tan(h.b); za = top[1] + tb * (h.D / 2 - top[0]) + .005; r = 1.75; T = .75 - h.worn; q = [(h.D / 2 - r, za - r * tb), (h.D / 2, za), (h.D / 2 + r, za - r * tb), (h.D / 2 + r, za - r * tb + T), (h.D / 2 + .25, za + T + .1), (h.D / 2 - .25, za + T + .1), (h.D / 2 - r, za - r * tb + T)]; h.add(along_x(q, a + .01 * (j > 0), b - .01 * (j < len(E) - 2)), "ridge", f"R{j}", "granite")

    def wear(h, d):
        """d ft gone from the four outer faces of the walls (the slabs are cut thinner in roof())."""
        lo, hi = h.X[0] - h.tg / 2 + d, h.X[-1] + h.tg / 2 - d
        for p in h.S:
            if p["kind"] in ("slab", "ridge", "foot"): continue
            m = p["m"]
            for n, o in (([0, 1, 0], d), ([0, -1, 0], -(h.D - d)), ([1, 0, 0], lo), ([-1, 0, 0], -hi)): m = m.trim_by_plane(n, o)
            p["m"] = m
        h.S = [p for p in h.S if p["m"].volume() > .03]


def solid(m):
    """Volume, centre, inertia about it (density 1) from the mesh."""
    q = m.to_mesh(); V = np.asarray(q.vert_properties)[:, :3].astype(float); T = np.asarray(q.tri_verts); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; w = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6; s = a + b + c; m0 = (w[:, None] * s / 4).sum(0) / w.sum()
    cov = sum(np.einsum("i,ij,ik->jk", w, x, y) for x in (a, b, c) for y in (a, b, c)) / 20 + sum(np.einsum("i,ij,ik->jk", w, x, x) for x in (a, b, c)) / 20 - w.sum() * np.outer(m0, m0); return w.sum(), m0, np.trace(cov) * np.eye(3) - cov


def model(h, mu=.6, snow=None, floors=0.):
    """The house as a sim.Model. snow: kPa on plan as a function of x, y (ft), on the slabs. floors: kPa of the upper floors, what stands on them counted, as weight on the cross walls in the course that carries them (they brace nothing)."""
    import geometry as g, sim
    S = h.S; B = np.array([p["m"].bounding_box() for p in S]); FC = [g.faces(p["m"]) for p in S]; order = np.argsort(B[:, 0]); J = []
    for a, i in enumerate(order):
        for j in order[a + 1:]:
            if B[j, 0] > B[i, 3] + g.TOL: break
            if (B[j, 1:3] < B[i, 4:6] + g.TOL).all() and (B[i, 1:3] < B[j, 4:6] + g.TOL).all(): J.append((min(i, j), max(i, j)))
    L = [(i, j, FC[i], FC[j]) for i, j in J]; k = 150
    with ProcessPoolExecutor(8) as X: C = np.array([r for q in X.map(g.job, [L[a:a + k] for a in range(0, len(L), k)]) for r in q])
    R = [(i, -1, *(u * x + v * y + n * d), *n, a, 0.) for i in range(len(S)) for n, d, f, u, v in FC[i] if n[2] < -.9 and abs((u * f.centroid.x + v * f.centroid.y + n * d)[2] - h.rock) < .02 for x, y, a in g.points(f)]; C = np.r_[C, np.array(R)]
    P = [solid(p["m"]) for p in S]; rho = np.array([GAM[p["mat"]] / G * 1000 * F ** 3 for p in S]); ms = np.array([q[0] for q in P]) * rho; m = ms.copy(); cen = np.array([q[1] for q in P]) * F; I = np.array([q[2] for q in P]) * rho[:, None, None] * F * F; load = np.zeros((len(S), 3))
    for i, p in enumerate(S):
        if snow is not None and p["kind"] in ("slab", "ridge"):
            b = B[i]; dy = h.r if p["kind"] == "slab" else b[4] - b[1]; f = snow((b[0] + b[3]) / 2, (b[1] + b[4]) / 2) * 1000 / G * (b[3] - b[0]) * dy * F * F; m[i] += f                    # snow moves with the slab; its own height over the slab is left out
        load[i, 2] = -m[i] * G
    for lev, y0 in ((h.second, 15 * M_), (h.head, 0.)):                 # the second floor stops at the edge of the hall (y0), the attic floor covers all
        for i in range(h.N) if floors else ():
            I_ = [n for n, p in enumerate(S) if p["part"] == f"W{i}" and abs(B[n, 5] - (lev - 2 * M_)) < .1]
            for bay in (i - 1, i):
                if not 0 <= bay < len(h.bays): continue
                lo = y0 if bay == len(h.bays) // 2 else 0.; ln = np.array([max(0., B[n, 4] - max(B[n, 1], lo)) for n in I_]); kg = floors * 1000 / G * (h.X[bay + 1] - h.X[bay]) / 2 * (h.D - lo) * F * F * ln / ln.sum()
                for n, q in zip(I_, kg): m[n] += q; load[n, 2] -= q * G
    M = sim.Model(m, cen, I * (m / ms)[:, None, None], load, C[:, 0].astype(int), C[:, 1].astype(int), C[:, 2:5] * F, C[:, 5:8], C[:, 8] * F * F, C[:, 9] * F, mu)
    M.kind = np.array([p["kind"] for p in S]); M.part = np.array([p["part"] for p in S]); M.code = np.array([f"{p['kind']} {p['part']}" for p in S]); M.mat = np.array([p["mat"] for p in S]); M.box = B * F; M.m0 = ms; M.key = np.arange(len(S)); M.info = {"false mass": M.weigh(wmax=1.2e4)}; return M


if __name__ == "__main__":
    import time; t = time.time(); h = House(**{k: eval(v) for k, v in (a.split("=") for a in sys.argv[1:])}); n = Counter(p["kind"] for p in h.S); V = Counter()
    for p in h.S: V[p["mat"]] += p["m"].volume(); V[p["kind"]] += p["m"].volume()
    big = max(h.S, key=lambda p: p["m"].volume() * GAM[p["mat"]]); print(len(h.S), "stones", dict(n), {k: round(v) for k, v in V.items()}, f"slab {h.w:.2f} ft wide at {math.degrees(h.b):.1f} deg; heaviest {big['m'].volume() * F ** 3 * GAM[big['mat']] / G:.1f} t {big['kind']} {big['part']}")
    M = model(h); print(f"joints: {len(M.a)} points, {time.time() - t:.0f} s, dt {M.dt():.1e}, false mass {M.info['false mass']}, stone {M.m0.sum() / 1000:.0f} t"); k = np.bincount(np.r_[M.i, M.j[M.j >= 0]], minlength=len(M.m)); print("stones with no joint:", Counter(M.code[k == 0]))
    t = time.time(); r = M.run(settle=4.); u = np.linalg.norm(r["u"], axis=1) * 1000; print(f"at rest after 4 s ({time.time() - t:.0f} s): moved median {np.median(u):.2f}, most {u.max():.1f} mm, speed {r['speed']:.1e} m/s")
    for i in np.argsort(-u)[:8]: print("   ", M.code[i], (M.cen[i] / F).round(1), f"{u[i]:.1f} mm")
    f = np.linalg.norm(r["F0"], axis=1) / M.a / 1e6; print("joint pressure MPa: median", round(float(np.median(f[f > 0])), 2), "99%", round(float(np.percentile(f[f > 0], 99)), 2), "most", round(float(f.max()), 2), "| on the rock kN", round(float(-r["F0"][M.j < 0, 2].sum() / 1000)), "of", round(M.m.sum() * G / 1000))
