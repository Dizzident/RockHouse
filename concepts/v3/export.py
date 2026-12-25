"""v3 study: what the drawings and the pictures need, out of the same model that is checked and priced: every stone, the hill, the end walls with their glass, the partitions, the loft. Feet.
`python concepts/v3/export.py` writes out/v3/scene.npz (solids) and out/v3/scene.json (rooms, doors, numbers)."""
import json, math, sys
from pathlib import Path
import numpy as np, shapely
from manifold3d import CrossSection, Manifold, OpType
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).parent))
from blocks import ROOT, House, bar
from plan import P as PT, Plan, BEST
from row import Section
JOINT = .016                                                # what each stone gives up on every face, so that the joints can be seen
STAIR = dict(c=(-3.42, 42.36), r=2.75, z=9.2, n=14, turn=27.5, start=-87.)  # the spiral to the loft: middle, radius, height, risers, degrees a tread, where the first begins. One turn, arriving at the loft's edge.
#   Ontario Building Code 9.8.4.5A, as the municipalities of Centre Wellington and Parry Sound give it: 660 mm clear between two handrails, the outer 1070 mm high; rise at most 240 mm; treads at least 190 mm deep 300 mm out from the inner rail; 1980 mm of headroom; the only way out for no more than three people
HEATER = dict(box=(-2.7, 18.85, 2.7, 21.65), h=7.4, flue=1.05)            # its flue goes through the middle of one crown stone (18.0 to 22.5 ft)


def geoms(g): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-4]
def rings(g):
    """Outline turned left, holes turned right, as manifold's cross-sections want them."""
    g = orient(g, 1.); return [np.array(r.coords)[:-1] for r in (g.exterior, *g.interiors)]


def pr(g, y0, y1):
    """A region in x, z (shapely) drawn out from y0 to y1."""
    return Manifold.batch_boolean([Manifold.extrude(CrossSection(rings(q)), y1 - y0).transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]], float)) for q in geoms(g)], OpType.Add) if geoms(g) else Manifold()


def up(g, z0, z1): return Manifold.batch_boolean([Manifold.extrude(CrossSection(rings(q)), z1 - z0).translate((0, 0, z0)) for q in geoms(g)], OpType.Add) if geoms(g) else Manifold()
def cube(x0, y0, z0, x1, y1, z1): return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def arch(s, i, z=0., n=72, r=0.):
    """Clear opening of vault i above z, r ft bigger all round (r < 0: smaller) on the curve."""
    R = s.R + r; f = math.acos(max(-1, min(1, (z - s.zc[i]) / R))); a0, a1 = (-f if i == 0 else -s.th[i]), (f if i == len(s.n) - 1 else s.th[i]); A = np.linspace(a0, a1, n); Q = [(s.xc[i] + R * math.sin(a), s.zc[i] + R * math.cos(a)) for a in A]
    if i > 0: Q = [(s.xc[i] - s.half[i], z)] + Q
    if i < len(s.n) - 1: Q += [(s.xc[i] + s.half[i], z)]
    return Polygon(Q).buffer(0)


def end_wall(s, i, side):
    """The wall in the end of vault i: (frame, glass, panels, door leaves) in x, z. side 'S': the lake, four fifths glass; 'N': the entrance side, a third."""
    A = arch(s, i, .04).buffer(-.03, join_style=2); I = A.buffer(-.24, join_style=2); x0, _, x1, zt = A.bounds; sg = 1 if i == 2 else -1; lo, hi = (s.xc[i] - s.half[i], s.xc[i] + s.half[i]); fr = A.difference(I); pan, D = [], []
    win = lambda u0, u1, z0, z1: (lambda w: ([q.difference(w) for q in pan], fr.union(w.buffer(.16, join_style=2).difference(w))))(box(u0, z0, u1, z1))
    if side == "S":
        n = 8 if i == 1 else 6; a, b = (lo + 3.7, hi - 3.7) if i == 1 else sorted((sg * 21.9, sg * 46.4)); X = list(np.linspace(a, b, n + 1)); Z = [7.6] + ([12.6] if i == 1 else []); m = n // 2 - 1 if i == 1 else (2 if sg > 0 else 3); D = [(X[m] + .08, X[m + 1] - .02), (X[m + 1] + .02, X[m + 2] - .08)] if i == 1 else [(X[m] + .08, X[m + 1] - .08)]
        pan += [box(x0, 0, a, 40), box(b, 0, x1, 40)] + ([] if i == 1 else [box(a, 0, X[m], 1.8), box(X[m + 1], 0, b, 1.8)]); V = X; H = [(a, b, z) for z in Z]                    # the wings have a window seat under the glass, but at the door
    elif i == 1:
        V = [-4.5, -2.35, 2.35, 4.5]; H = [(-4.5, 4.5, 8.3), (-4.5, 4.5, 12.4)]; pan += [box(x0, 0, -4.5, 40), box(4.5, 0, x1, 40)]; D = [(-2.2, 2.2), (9.6, 12.7)]; pan, fr = win(-13.7, -8.5, 2.9, 7.4); V.append((-11.1, -13.7, -8.5)); pan, fr = win(9.5, 12.8, .04, 7.1)
    else:
        V, H = [], []; pan = [box(x0, 0, x1, 40)]
        for c in ((22.9, 31.1), (36.6, 44.8)): u0, u1 = sorted((sg * c[0], sg * c[1])); pan, fr = win(u0, u1, 1.2, 7.8); V += [(u0 + (u1 - u0) * k / 3, u0, u1) for k in (1, 2)]
    pan = unary_union(pan).intersection(I); bars = []
    for v in V:
        q = v if isinstance(v, tuple) else (v, x0, x1); g = box(q[0] - .11, 0, q[0] + .11, 40); g = g.intersection(box(q[1], 0, q[2], 40)); bars.append(g.intersection(I))
    bars += [box(a, z - .11, b, z + .11).intersection(I) for a, b, z in H]
    pan = pan.difference(fr); fr = unary_union([fr] + [g.difference(pan.buffer(-.05)) for g in bars]); hd = 7.49 if side == "S" else 8.19; L = [box(a, .06, b, hd if b - a > 3.4 or side == "S" else 7.0) for a, b in D]; leaf = unary_union(L) if L else Polygon()
    gl = I.difference(pan).difference(fr).difference(leaf); solid = side == "N"; lf = leaf if solid else unary_union([q.difference(q.buffer(-.42, join_style=2)) for q in L]) if L else leaf; gl = gl if solid or not L else gl.union(unary_union([q.buffer(-.42, join_style=2) for q in L]))
    return fr, gl, pan, lf


def boards(g, w=.5):
    x0, _, x1, _ = g.bounds; return unary_union([g.intersection(box(x + .008, -9, x + w - .008, 60)) for x in np.arange(math.floor(x0 / w) * w, x1, w)])


def fbm(x, z, seed):
    """Smooth noise about 0, for split faces: three octaves, the coarsest 1.4 ft."""
    r = np.random.default_rng(seed); out = 0.
    for k, (w, a) in enumerate(((1.4, .55), (.6, .3), (.27, .15))):
        g = r.random((64, 64)) - .5; u, v = x / w + 7 * k, z / w + 3 * k; i, j = np.floor(u).astype(int), np.floor(v).astype(int); f, e = u - i, v - j; f, e = f * f * (3 - 2 * f), e * e * (3 - 2 * e); q = lambda a_, b_: g[a_ % 64, b_ % 64]; out = out + a * ((q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - e) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * e)
    return 2 * out


def split_face(p, k):
    """A front-wall stone as it comes from the wedge: joints open a little, the face standing out between them."""
    c, a, b = p["poly"]; g = Polygon(c).buffer(-.035, join_style=2); g = max(geoms(g), key=lambda q: q.area); m = bar(rings(g)[0], a, b).refine_to_length(.34).to_mesh(); v = np.asarray(m.vert_properties)[:, :3].astype(float); yf, sg = (a, -1) if p["part"] == "S" else (b, 1); f = np.abs(v[:, 1] - yf) < 1e-4
    d = shapely.distance(shapely.points(v[f][:, [0, 2]]), g.exterior); t = np.clip(d / .42, 0, 1); t = t * (2 - t); v[f, 1] += sg * (-.05 + t * (.13 + .20 * fbm(v[f, 0], v[f, 2], k))); return v, np.asarray(m.tri_verts)


def hill(h, step=1.):
    """The meadow: a surface that meets the fronts a little under their tops and rises behind them."""
    s = h.s; y0, y1 = -h.brk - h.south + h.tf, h.L + h.brk + h.north - h.tf; X = np.unique(np.r_[np.arange(-96, 97, 2.), np.arange(-44, 45, step)]); Y = np.linspace(y0, y1, 70); G = np.array([[min(float(s.ztop(x)), float(h.parapet(x)) - .35 + min(y - y0, y1 - y) / 2.) for x in X] for y in Y]); n = len(X)
    G += .12 * np.sin(X * .9)[None] * np.sin(Y * .7)[:, None] + .1 * np.sin(X * .31 + 1)[None] * np.cos(Y * .23)[:, None]; V = np.array([(x, y, G[j, i]) for j, y in enumerate(Y) for i, x in enumerate(X)]); T = [(a, a + 1, a + n + 1) for j in range(len(Y) - 1) for i in range(n - 1) for a in (j * n + i,)] + [(a, a + n + 1, a + n) for j in range(len(Y) - 1) for i in range(n - 1) for a in (j * n + i,)]; return V, np.array(T)


def build(h=None, p=None):
    """name -> (material, vertices, triangles)."""
    h = h or House(); s = h.s; p = p or Plan(s, h.L); out = {}
    def put(name, mat, m):
        if isinstance(m, tuple): out[name] = (mat, np.asarray(m[0], float), np.asarray(m[1])); return
        if m.is_empty(): return
        q = m.to_mesh(); out[name] = (mat, np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts))
    G = {}
    for n_, q in enumerate(h.S):                                                         # stones, each a little smaller than its place
        k = "warm" if q["mat"] == "sandstone" else {"front wall": "front", "head wall": "head"}.get(q["kind"], "porch")
        if "poly" in q: G.setdefault(k, []).append(split_face(q, n_)); continue
        if q["kind"] == "backing": continue                                              # never seen
        b = q["m"].bounding_box(); c = [(b[a] + b[a + 3]) / 2 for a in range(3)]; f = [1 - 2 * JOINT / (b[a + 3] - b[a]) for a in range(3)]; m = q["m"].translate([-v for v in c]).scale(f).translate(c).to_mesh(); G.setdefault(k, []).append((np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts)))
    for k, L in G.items(): o = np.cumsum([0] + [len(v) for v, _ in L]); put("stones_" + k, "sandstone" if k == "warm" else "granite", (np.concatenate([v for v, _ in L]), np.concatenate([t + a for (_, t), a in zip(L, o)])))
    for sd in "SN":                                                                     # behind the joints: the pinnings and the lime of the front walls
        Q = [q["poly"] for q in h.S if "poly" in q and q["part"] == sd]; u = unary_union([Polygon(c).buffer(.02) for c, _, _ in Q]).buffer(-.03); y = min(a for _, a, _ in Q) if sd == "S" else max(b for _, _, b in Q); put("pinning_" + sd, "granite", pr(u, y + .16, y + .5) if sd == "S" else pr(u, y - .5, y - .16))
    put("hill", "meadow", hill(h))
    for side, (a, b) in (("S", (-.42, -.10)), ("N", (h.L + .10, h.L + .42))):
        m = (a + b) / 2
        for i in range(3):
            fr, gl, pan, lf = end_wall(s, i, side); t = f"{side}{i}"; put("frame_" + t, "oak_z", pr(fr, a, b)); put("glass_" + t, "glass", pr(gl, m - .04, m + .04)); put("panel_" + t, "oak_z", pr(boards(pan), a + .04, b - .04) + pr(pan, m - .05, m + .05) if not pan.is_empty else Manifold()); put("leaf_" + t, "oak_door", pr(lf, m - .09, m + .09) if not lf.is_empty else Manifold())
    # the partitions, up to the vaults, less the doors and the loft
    air = [pr(arch(s, i, 0., r=-.01), 0, h.L) for i in range(3)]; O = p.openings(h.doors); holes = []
    for a, b, k, x, y, ax, w in O:
        if k in ("leaf", "open"): t = 7.0 if k == "leaf" else 30. if b == "Gallery" else 8.0; holes.append(cube(x - w / 2, y - .5, -1, x + w / 2, y + .5, t) if ax == "x" else cube(x - .5, y - w / 2, -1, x + .5, y + w / 2, t))
    lo = p.rooms.get("Library loft"); cut = Manifold.batch_boolean(holes, OpType.Add)
    if lo: b = lo["box"]; cut += cube(b[0] - .01, b[1], 8.0, b[2] + .01, b[3] + PT, 40)
    W = up(p.walls(), 0, 40) - cut
    if lo:                                                                              # side walls of the loft, down to its beams
        for x0, x1 in ((b[0] - PT, b[0]), (b[2], b[2] + PT)): W += cube(x0, b[1], 8.0, x1, b[3] + PT, 40)
        W += cube(b[0] - PT, b[3], 8.0, -p.rooms["Foyer"]["box"][2] - 0., b[3] + PT, 40) + cube(p.rooms["Foyer"]["box"][2], b[3], 8.0, b[2] + PT, b[3] + PT, 40)
    put("partitions", "plaster", Manifold.batch_boolean([W ^ q for q in air], OpType.Add))
    fl = unary_union([box(-p.m, -.5, p.m, h.L + .5), box(-p.foot, -.5, -p.a, h.L + .5), box(p.a, -.5, p.foot, h.L + .5)] + [box(*sorted((sg * p.m, sg * p.a))[:1], d[0], sorted((sg * p.m, sg * p.a))[1], d[1]) for w, sg in ((0, -1), (1, 1)) for d in h.doors[w]]); put("floor", "floor", up(fl, -.42, 0))
    if lo:
        x0, y0, x1, y1 = lo["box"]; c, r = STAIR["c"], STAIR["r"]; put("loft_deck", "oak_y", up(box(x0, y0, x1, y1 + PT).difference(Point(c).buffer(r + .1)), 9.0, 9.2)); f = p.rooms["Foyer"]["box"][2]
        put("loft_beams", "oak_x", Manifold.batch_boolean([cube(x0 - .1, y, 8.15, x1 + .1, y + .55, 9.0) for y in np.linspace(y0 + .05, y1 - .4, 6)], OpType.Add)); put("loft_posts", "oak_z", Manifold.batch_boolean([cube(x - .3, y, 0, x + .3, y + .6, 8.15) for x in (-7.6, 7.6) for y in (y0 + .05,)], OpType.Add))
    rooms = {n: dict(r, box=[round(v, 3) for v in r["box"]], area=round(p.area(n), 1), h=round(max(p.height(x) for x in np.linspace(r["box"][0], r["box"][2], 41)) - r["z"], 2)) for n, r in p.rooms.items()}
    info = dict(L=h.L, m=p.m, a=p.a, o=p.o, c=p.c, foot=p.foot, R=s.R, hs=s.hs, xc=s.xc, zc=s.zc, half=s.half, crown=s.crown, t=s.t, T=s.T, rock=s.rock, toe=s.toe, z0=s.z0, brk=h.brk, porch=[h.south, h.north], tf=h.tf, rooms=rooms, doors=[[a, b, k, round(x, 2), round(y, 2), ax, round(w, 2)] for a, b, k, x, y, ax, w in O], stone_doors={str(k): v for k, v in h.doors.items()}, stair=STAIR, heater=HEATER, fin=round(p.fin), xe=float(max(abs(out["stones_head"][1][:, 0]))), parapet=[[x, float(h.parapet(x))] for x in np.arange(-90, 91, 2.)], hilltop=[[x, float(s.ztop(x))] for x in np.arange(-94, 95, 2.)])
    return out, info


if __name__ == "__main__":
    M, info = build(); D = ROOT / "out/v3"; np.savez_compressed(D / "scene.npz", **{f"{k}|{a}|{q}": v for k, (a, V, T) in M.items() for q, v in (("v", V.astype("f4")), ("f", T.astype("i4")))}); (D / "scene.json").write_text(json.dumps(info))
    for k, (a, V, T) in M.items(): print(f"{k:14s} {a:10s} {len(V):6d} points {len(T):6d} faces  {V.min(0).round(1)} .. {V.max(0).round(1)}")
    s = Section(**BEST)
    for side in "SN": T = [end_wall(s, i, side) for i in range(3)]; print(side, "glass with its frames, share of the arches:", round(sum(arch(s, i).area - t[2].area - (t[3].area if side == "N" else 0) for i, t in enumerate(T)) / sum(arch(s, i).area for i in range(3)), 2), "| area", round(sum(arch(s, i).area for i in range(3))))
