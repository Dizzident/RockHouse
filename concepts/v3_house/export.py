"""v3 house: solids for the pictures, out of the same stones that are checked and priced and the same rooms as plan.py. Feet; x east from the middle of the house, y north from the lake face, z up from the main floor.
python concepts/v3_house/export.py   writes out/v3_house/scene.npz (solids by name and material) and scene.json"""
import os, sys
import json, math
from pathlib import Path
import numpy as np, shapely
from manifold3d import CrossSection, Manifold, Mesh, OpType
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from blocks import DEEP, FRONT, House, M_, OUT, SETBACK, along_x, along_y
import plan as PL
MAIN = Path(os.environ.get("RH_MAIN") or Path(__file__).resolve().parents[2]).resolve()
HEATER_S = .86                                                            # v2's heater, this much smaller in plan (scene.py's column too)
X = lambda m: (m - 30) * M_                                       # modules from the west corner -> feet from the middle
Y = Z = lambda m: m * M_
JOINT = .02
RELIEF = (-.05, .10, .15, .4) if FRONT == "now" else (-.03, .05, .085, .22)                        # split faces, ft: edge, body, roughness, width of the edge


def geoms(g): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-4]
def cube(x0, y0, z0, x1, y1, z1): return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def add(L): L = [q for q in L if not q.is_empty()]; return Manifold.batch_boolean(L, OpType.Add) if L else Manifold()


def solid(g, axis, a, b):
    """A flat region drawn out along x (region in y, z), y (in x, z) or z (in x, y)."""
    out = []
    for q in geoms(g):
        q = orient(q, 1.); C = CrossSection([np.array(r.coords)[:-1] for r in (q.exterior, *q.interiors)]); m = Manifold.extrude(C, b - a); out.append(m.transform(np.array({"x": [[0, 0, 1, a], [1, 0, 0, 0], [0, 1, 0, 0]], "y": [[1, 0, 0, 0], [0, 0, -1, b], [0, 1, 0, 0]], "z": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, a]]}[axis], float)))
    return add(out)


def fbm(x, z, seed):
    r = np.random.default_rng(seed); out = 0.
    for k, (w, a) in enumerate(((1.5, .55), (.62, .3), (.27, .15))):
        g = r.random((64, 64)) - .5; u, v = x / w + 7 * k, z / w + 3 * k; i, j = np.floor(u).astype(int), np.floor(v).astype(int); f, e = u - i, v - j; f, e = f * f * (3 - 2 * f), e * e * (3 - 2 * e); q = lambda p, s: g[p % 64, s % 64]; out = out + a * ((q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - e) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * e)
    return 2 * out


def split(g, axis, a, b, sides, seed, joint=JOINT):
    """A stone as it comes from the wedge: `sides` (-1 low end, +1 high end of the axis) stand out rough between open joints."""
    g = max(geoms(g.buffer(-joint, join_style=2)), key=lambda q: q.area); m = solid(g, axis, a, b).refine_to_length(.36).to_mesh(); v = np.asarray(m.vert_properties)[:, :3].astype(float); k = "xyz".index(axis); uv = [(1, 2), (0, 2), (0, 1)][k]
    for s in sides:
        f = np.abs(v[:, k] - (a if s < 0 else b)) < 1e-4; d = shapely.distance(shapely.points(v[f][:, uv]), g.exterior); t = np.clip(d / RELIEF[3], 0, 1); t = t * (2 - t); v[f, k] += s * (RELIEF[0] + t * (RELIEF[1] + RELIEF[2] * fbm(v[f][:, uv[0]], v[f][:, uv[1]], 2 * seed + (s > 0))))
    return v, np.asarray(m.tri_verts)


def block(b, sides, seed):
    """A square block with more than one weathered face (corners): b its box, sides [(axis, -1 or +1)]."""
    b = [v + JOINT * (1 if a < 3 else -1) * ((a % 3, 1 if a > 2 else -1) not in sides) for a, v in enumerate(b)]; m = cube(*b).refine_to_length(.36).to_mesh(); v = np.asarray(m.vert_properties)[:, :3].astype(float); o = v.copy()
    for k, s in sides:
        uv = [a for a in range(3) if a != k]; f = np.abs(v[:, k] - b[k + (3 if s > 0 else 0)]) < 1e-4; d = np.min([o[f, a] - b[a] if e < 0 else b[a + 3] - o[f, a] for a in uv for e in (-1, 1)], axis=0); t = np.clip(d / RELIEF[3], 0, 1); t = t * (2 - t); v[f, k] += s * (RELIEF[0] + t * (RELIEF[1] + RELIEF[2] * fbm(o[f][:, uv[0]], o[f][:, uv[1]], 2 * seed + (s > 0) + 5 * k)))
    return v, np.asarray(m.tri_verts)


def slab_under(h, y):
    """The lowest roof slab's underside, y ft in from a long wall's outer face."""
    return h.head + h.nose + y * math.tan(h.b)


def eave_strips(h):
    """Granite strips on the head of the long walls, closing the slot under the lowest slab: (side, x0, y0, z0, x1, y1, z1). Three to a bay of 10 modules, the
    middle one bearing half a module each side of the window under it; from .05 ft behind the wall's outer face to .05 ft short of its inner one, up to .03 ft under
    the slab. They carry nothing, but the wind pulls at them: only .4 ft deep they slid at 180 km/h, and at 95 once 87 mm had worn off the wall (parts.py eaves)."""
    out = []; top = slab_under(h, .05) - .03
    for side, y0, y1 in (("S", .05, M_ - .05), ("N", h.D - M_ + .05, h.D - .05)):
        for i in (0, 1, 3, 4):
            out += [(side, X(h.g[i] + 1 + a), y0, h.head, X(h.g[i] + 1 + b), y1, top) for a, b in ((0, 2.5), (2.5, 7.5), (7.5, 10))]
    return out


J_IN = .006                                                              # the inner walls' stones are drawn this much in from their true outline: the design's 3 mm joint as one fine shadow line


def roof_drawn(m):
    """A roof stone as it is drawn: .012 ft short at each end, so that the joint shows."""
    b = m.bounding_box(); c = [(b[a] + b[a + 3]) / 2 for a in range(3)]; return m.translate([-v for v in c]).scale([1 - 2 * .012 / (b[3] - b[0]), 1, 1]).translate(c)


def stones(h):
    G = {}; core = {}; lid = h.head + h.nose - .03                        # the roof slabs' lowest underside: no lime above it
    for n, p in enumerate(h.S):
        b = p["m"].bounding_box(); part, k = p["part"], p["kind"]
        if k in ("slab", "ridge"):
            m = roof_drawn(p["m"]).to_mesh(); G.setdefault("roof", []).append((np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))); continue
        q = p["poly"]
        if p.get("frame"): m = p["m"].to_mesh(); G.setdefault("frame", []).append((np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))); continue
        lo, hi = h.X[0] - M_ / 2, h.X[-1] + M_ / 2; e = [(a, sg) for a, sg, hit in ((0, -1, b[0] < lo + .01), (0, 1, b[3] > hi - .01), (1, -1, b[1] < .01), (1, 1, b[4] > h.D - .01)) if hit]
        if part in ("S", "N", "W0", "W5"):
            core.setdefault(part, []).append(q); ax = "y" if part in "SN" else "x"
            if len(e) > 1 and k != "rake": G.setdefault("out", []).append(block(b, e, n))
            else: G.setdefault("out", []).append(split(q, ax, *((b[1], b[4]) if ax == "y" else (b[0], b[3])), [-1 if part in ("S", "W0") else 1], n))
        else:
            core.setdefault(part, []).append(q); e = [s for s, hit in ((-1, b[1] < .01), (1, b[4] > h.D - .01)) if hit and k != "rake"]
            if e:                                                        # its end is in a long wall's face: that end as the wall round it, the rest in the rooms
                c0 = M_ + .05 if -1 in e else b[1] - 1; c1 = (Y(SETBACK) + .1 if FRONT in DEEP and part in ("W2", "W3") else h.D - M_ - .05) if 1 in e else b[4] + 1
                inner = cube(-99, c0, -99, 99, c1, 99)
                for J, keep in ((JOINT, lambda o: o - inner), (J_IN, lambda o: o ^ inner)):
                    v, f = split(box(b[0], b[2], b[3], b[5]), "y", b[1], b[4], e, n, J); o = keep(Manifold(Mesh(vert_properties=np.asarray(v, "f4"), tri_verts=np.asarray(f, "u4")))).to_mesh(); G.setdefault("out", []).append((np.asarray(o.vert_properties)[:, :3], np.asarray(o.tri_verts)))
                continue
            if FRONT in DEEP and part in ("W2", "W3") and b[4] > Y(SETBACK) + .5: p["mat"] = "recess"      # the sawn faces beside the set-back door stand in the weather
            J = .012 if p["mat"] == "recess" else J_IN
            m = solid(max(geoms(q.buffer(-J, join_style=2)), key=lambda r: r.area), "x", b[0], b[3])
            if k == "rake" and p["mat"] == "granite":                # its end under the eave shows outdoors: the walls' granite there, not the calm grain of the rooms
                face = cube(-99, -9, -99, 99, 1.30, 99) + cube(-99, h.D - 1.30, -99, 99, h.D + 9, 99); o = solid(max(geoms(q.buffer(-.012, join_style=2)), key=lambda r: r.area), "x", b[0], b[3]) ^ face; m = m - face
                if not o.is_empty(): o = o.to_mesh(); G.setdefault("out", []).append((np.asarray(o.vert_properties)[:, :3], np.asarray(o.tri_verts)))
            m = m.to_mesh(); G.setdefault("in_" + p["mat"], []).append((np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts)))
    for n, (side, x0, y0, z0, x1, y1, z1) in enumerate(eave_strips(h)):    # outdoor granite like the walls'; the plain stone's joint is taken up so that it sits on the stones below
        G.setdefault("out", []).append(split(box(x0, z0 - 2 * JOINT, x1, z1 + JOINT), "y", y0, y1, [-1 if side == "S" else 1], 5000 + n))
    lo, hi = h.X[0] - M_ / 2, h.X[-1] + M_ / 2                            # the lime also stands behind the joints round the ends of other walls' stones that show in a face
    for p in h.S:
        if p["kind"] in ("slab", "ridge") or p.get("frame"): continue
        b = p["m"].bounding_box()
        for k, hit, r in (("S", b[1] < .01, (b[0], b[2], b[3], b[5])), ("N", b[4] > h.D - .01, (b[0], b[2], b[3], b[5])), ("W0", b[0] < lo + .01, (b[1], b[2], b[4], b[5])), ("W5", b[3] > hi - .01, (b[1], b[2], b[4], b[5]))):
            if hit and p["part"] != k and k in core: core[k].append(box(r[0], r[1], r[2], min(r[3], lid)) if k in "SN" else box(*r))
    out = {}
    for k, L in G.items(): o = np.cumsum([0] + [len(v) for v, _ in L]); out["stones_" + k] = ({"out": "granite_rough", "roof": "granite_v3", "frame": "granite_v3", "in_recess": "granite_v3", "in_granite": "granite_in", "in_sandstone": "sandstone_v3"}[k], (np.concatenate([v for v, _ in L]), np.concatenate([t + a for (_, t), a in zip(L, o)])))
    for k, L in core.items():                                             # the lime behind the open joints; in the inner walls .03 ft behind the faces and .022 behind reveals and sills (a ray into a joint .03 in from a jamb still meets it)
        i = "SN".find(k); w = M_; deep = i < 0 and k not in ("W0", "W5"); g = unary_union([q.buffer(.03, join_style=2) for q in L]).buffer(-(.03 + .028) if deep else -.05, join_style=2)
        if deep: g = unary_union([g, *(affinity.translate(g.intersection(box(a, -99, b, 99)), d, 0) for a, b, d in ((-9, M_ + .2, -.1), (h.D - M_ - .2, h.D + 9, .1)))])      # but not drawn back from the long walls
        g = g if i >= 0 else g.intersection(box(.16, -99, h.D - .16, 99)); out["core_" + k] = ("lime_joint", solid(g, "y", *((.12, w - .1) if i == 0 else (h.D - w + .1, h.D - .12))) if i >= 0 else solid(g, "x", *(lambda x: (x - w / 2 + (.12 if k == "W0" else .05 if k == "W5" else .03), x + w / 2 - (.12 if k == "W5" else .05 if k == "W0" else .03)))(h.X[int(k[1])])))
    for k, L in {q: [p["poly"] for p in h.S if p["part"] == q and p["kind"] not in ("slab", "ridge") and not p.get("frame")] for q in ("W1", "W2", "W3", "W4")}.items():
        U = unary_union([q.buffer(.02, join_style=2) for q in L])          # a gap between stones that no joint covers (beside the shoulders of the arches): packed with bedding lime, 1/4 in back from the faces
        gap = [Polygon(r) for q in geoms(U) for r in q.interiors if Polygon(r).area < 1.]
        if gap: x = h.X[int(k[1])]; out["core_" + k + "p"] = ("lime_joint", solid(unary_union(gap).buffer(.1, join_style=2).difference(unary_union([q.buffer(-J_IN, join_style=2) for q in L])), "x", x - M_ / 2 + .021, x + M_ / 2 - .021))
    for k, y, sy in (("Sc", 0., 1), ("Nc", h.D, -1)):                    # and in the four corners, where the two walls' cores do not meet
        M = None
        for x, sx in ((lo, 1), (hi, -1)):
            top = max(b[5] for p, b in ((p, p["m"].bounding_box()) for p in h.S if p["kind"] not in ("slab", "ridge")) if abs((b[0] if sx > 0 else b[3]) - x) < .01 and abs((b[1] if sy > 0 else b[4]) - y) < .01); top = min(top, lid + .03)
            q = solid(box(min(x + .021 * sx, x + .45 * sx), -1.4, max(x + .021 * sx, x + .45 * sx), top - .03), "y", min(y + .021 * sy, y + .45 * sy), max(y + .021 * sy, y + .45 * sy)); M = q if M is None else M + q
        out["core_" + k] = ("lime_joint", M)
    return out


def window(u0, u1, z0, z1, nx, zs, leaf=None, fr=.26, mu=.15):
    """(frame, glass, doors) in u, z. nx: lights side by side (a number, or their edges); zs: heights of the cross bars; leaf: (from, to, head) of plank doors."""
    A = box(u0, z0, u1, z1); I = box(u0 + fr, z0 + (fr if z0 > .5 or leaf is None else .08), u1 - fr, z1 - fr); e = np.linspace(u0 + fr, u1 - fr, nx + 1)[1:-1] if isinstance(nx, int) else nx; bars = [box(x - mu / 2, z0, x + mu / 2, z1) for x in e] + [box(u0, z - mu / 2, u1, z + mu / 2) for z in zs]; D = [box(*q) for q in leaf or []]; F_ = unary_union([A.difference(I)] + bars + [q.buffer(.14, join_style=2) for q in D]).intersection(A).difference(unary_union(D) if D else Polygon())
    return F_, I.difference(F_).difference(unary_union(D) if D else Polygon()), unary_union(D) if D else Polygon()


def lake_door(u0, u1, T, out):
    """The two middle lights of the great hall's window, floor to the first bar, as a pair of glazed doors (closed here; game.py opens them outward): stiles
    and top rail .28 ft, bottom rail .7 ft, oak inside and dark outside like the frames; no rail across the doorway, only a .06 ft threshold."""
    global LAKE
    fr, mu = .3, .2; e = np.linspace(u0 + fr, u1 - fr, 7); a, b, top = e[2] + mu / 2, e[4] - mu / 2, Z(6) - mu / 2; LAKE = (float(a), float(b), .62); hole = box(a, .06, b, top); c = (a + b) / 2
    for x0, x1 in ((a + .008, c - .004), (c + .004, b - .008)):
        pane = box(x0 + .28, .075 + .7, x1 - .28, top - .008 - .28); ring = box(x0, .075, x1, top - .008).difference(pane)
        out["lake_door_out"].append(solid(ring, "y", .62, .69)); out["lake_door"].append(solid(ring, "y", .69, .88)); out["lake_glass"].append(solid(pane, "y", .72, .78))
    return T[0].difference(hole), T[1].difference(hole), T[2]


def windows(h):
    """Every opening of the outer walls with its frame, set back in the wall: dark metal outside, oak inside."""
    out = {"frames": [], "frames_out": [], "glass": [], "glass_bath": [], "glass_door": [], "glass_frost": [], "boards": [], "leaves": [], "sills": [], "lake_door": [], "lake_door_out": [], "lake_glass": []}; ALL = box(-99, -9, 99, 99); O = h.open; back, th = .62, .26; g = h.g
    def put(axis, at, sg, T, kind="glass", low=None):
        """at: outer face; sg: +1 the wall goes up the axis from it. kind: which glass; low: the part of it (u, z) that is glass_door instead."""
        a, b = sorted((at + sg * back, at + sg * (back + th))); m = (a + b) / 2; F_, G_, L_ = T; c = at + sg * (back + .07); out["frames"].append(solid(F_, axis, *sorted((c, at + sg * (back + th))))); out["frames_out"].append(solid(F_, axis, *sorted((at + sg * back, c)))); [out[k_].append(solid(q_, axis, m - .03, m + .03)) for k_, q_ in ((kind, G_.difference(low) if low else G_), ("glass_door", G_.intersection(low) if low else Polygon())) if not q_.is_empty]; L_.is_empty or out["leaves"].append(solid(unary_union([q.intersection(box(x + .006, -9, x + .494, 60)) for q in geoms(L_) for x in np.arange(math.floor(q.bounds[0] * 2) / 2, q.bounds[2], .5)]), axis, a + .02, b - .02)); L_.is_empty or out["leaves"].append(solid(L_, axis, m - .06, m + .06))
    def grid(u0, u1, z0, z1): w, t = u1 - u0, z1 - z0; return window(u0, u1, z0, z1, max(1, round(w / 2.4)), [Z(6)] if z0 < .1 and t > 8 else [z0 + t * .72] if z0 > 21 else [])
    def recess():
        """The set-back front between the two middle walls: a third of it oak boards from the ground to the eaves, the rest glass with the oak door in it."""
        u0, u1, top = X(23), X(37), h.head - .95; w = (u1 - u0) / 6; e = [u0 + w * i for i in range(7)]; fr, mu, hd, f0, f1 = .3, .2, Z(6) + .32, Z(9) + .2, Z(10) + .1; A = box(u0, 0, u1, top)
        if FRONT == "mirror":                                             # oak a sixth wide at both ends, the door in the middle
            leaf = box(-1.85, .06, 1.85, hd); D_ = unary_union([box(u0 + fr, 0, e[1] - mu / 2, top - fr), box(e[5] + mu / 2, 0, u1 - fr, top - fr), box(e[1] + mu / 2, f0, e[5] - mu / 2, f1), leaf]); bars = [box(u0, 0, u0 + fr, top), box(u1 - fr, 0, u1, top), box(u0, top - fr, u1, top), box(e[1], 0, e[2], .22), box(e[4], 0, e[5], .22), box(e[2], 0, e[4], .06), box(e[1], hd + .08, e[5], hd + .28), box(e[1], f0 - .16, e[5], f0), box(e[1], f1, e[5], f1 + .16), box(e[1], Z(14), e[5], Z(14) + mu), box(e[3] - mu / 2, hd + .1, e[3] + mu / 2, top), leaf.buffer(.14, join_style=2)] + [box(x - mu / 2, 0, x + mu / 2, top) for x in (e[1], e[2], e[4], e[5])]
            F_ = unary_union(bars).intersection(A).difference(D_); return F_, A.difference(F_).difference(D_), D_
        oak_ = [box(u0 + fr, .08, e[2] - mu / 2, top - fr), box(e[2] + mu / 2, f0, u1 - fr, f1)]; leaf = box(-1.85, .06, 1.85, hd); bars = [box(u0, 0, u0 + fr, top), box(u1 - fr, 0, u1, top), box(u0, top - fr, u1, top), box(e[4], 0, u1, .22), box(e[2], 0, e[4], .06), box(e[2], hd + .08, u1, hd + .28), box(e[2], f0 - .16, u1, f0), box(e[2], f1, u1, f1 + .16), box(e[2], Z(14), u1, Z(14) + mu)] + [box(x - mu / 2, 0, x + mu / 2, top) for x in (e[2], e[4], e[5])] + [box(e[3] - mu / 2, hd + .1, e[3] + mu / 2, top), leaf.buffer(.14, join_style=2)]
        D_ = unary_union(oak_ + [leaf]); F_ = unary_union(bars).intersection(A).difference(D_); return F_, A.difference(F_).difference(D_), D_
    def strip(u0, u1, z1, west):
        """One of the two tall openings beside the middle: oak to the head of a door (in the west one it is the side door), a band of oak at the floor above, glass between and over them."""
        fr, mu, hd, f0, f1 = .26, .15, Z(6) - .06, Z(9) + .2, Z(10) + .1; A = box(u0, 0, u1, z1); c = (u0 + u1) / 2; two = [box(u0 + fr, .06, u0 + fr + 3.1, hd), box(u0 + fr + 3.2, .08, u1 - fr, hd)]; two = two if west else [box(u0 + u1 - q.bounds[2], q.bounds[1], u0 + u1 - q.bounds[0], q.bounds[3]) for q in two]; D_ = unary_union(two + [box(u0 + fr, f0, u1 - fr, f1)])
        bars = [box(u0, 0, u0 + fr, z1), box(u1 - fr, 0, u1, z1), box(u0, z1 - fr, u1, z1), box(u0, 0, u1, hd + .15).difference(box(u0, 0, u1, hd)), box(u0, f0 - .12, u1, f0), box(u0, f1, u1, f1 + .12), box(u0, Z(14), u1, Z(14) + mu), box(c - mu / 2, hd, c + mu / 2, z1), box(u0, 0, u1, hd)]; F_ = unary_union(bars).intersection(A).difference(D_); return F_, A.difference(F_).difference(D_), D_
    for s, at, sg in (("S", 0., 1), ("N", h.D, -1)):
        for i, B in enumerate(O[s]):
            for o in B:
                u0, u1, z0, z1 = X(g[i] + 1 + o[0]), X(g[i] + 1 + o[1]), o[2], min(o[3], h.head)
                if s == "S" and o[3] > 90:
                    T = lake_door(u0, u1, window(u0, u1, 0, z1 + .15, 6, [Z(6), Z(11), Z(15)], fr=.3, mu=.2), out); out["frames_out"].append(cube(u0, .62, z1 + .15, u1, .86, slab_under(h, .62) - .04))      # a board from the top rail up to the slab
                elif s == "N" and i == 2 and o[3] > 90: T = recess(); put("y", Y(SETBACK) + .92, sg, T, low=box(-9, 0, 9, Z(6) + .5) if FRONT == "mirror" else None); continue
                elif s == "N" and FRONT == "mirror" and i in (1, 3): put("y", at, sg, strip(u0, u1, z1, i == 1)); continue
                elif s == "N" and FRONT == "mirror":
                    put("y", at, sg, window(u0, u1, z0, z1, 2, [Z(6)] if z0 < 5 else []), "glass_frost" if i == 0 and z0 < 5 else "glass_bath"); out["sills"].append(cube(u0, at - .62, z0 - .02, u1, at + .1, z0 + .1))
                    if i == 0 and z0 < 5: out["boards"].append(cube(u0 + .06, at - 1.16, z0 + .06, u1 - .06, at - 1.0, z1 - .06))       # inside the plaster reveal
                    continue
                elif s == "N" and i == 2 and z0 < .1: T = window(u0, u1, z0, z1, 1, [Z(6) + .4], [(-1.85, .06, 1.85, Z(6) + .32)])
                elif s == "N" and i == 1 and z0 < .1 and FRONT != "now": T = window(u0, u1, z0, z1, [(u0 + u1) / 2], [], [(u0 + .26, .06, u0 + 3.3, Z(6) - .2), (u0 + .26, Z(6) - .06, u1 - .26, Z(12))])
                elif s == "N" and i == 1 and z0 < .1: T = window(u0, u1, z0, z1, 1, [], [(u0 + .28, .06, u0 + 3.3, z1 - .28)])
                elif s == "N" and i == 3: T = window(u0, u1, z0, z1, 2, [Z(9), Z(11.5)] if FRONT == "now" else [Z(10), Z(14)])
                else: T = grid(u0, u1, z0, z1)
                put("y", at, sg, T)
                if z0 > 1: out["sills"].append(cube(u0, min(at - sg * .1, at + sg * .62), z0 - .02, u1, max(at - sg * .1, at + sg * .62), z0 + .1))
    if FRONT in DEEP: out["frames_out"].append(cube(X(23), h.D - .12, h.head - .55, X(37), h.D - .05, slab_under(h, .05) - .04))      # and over the set-back front, from the soffit's edge
    for i, at, sg in ((0, X(0), 1), (5, X(60), -1)):
        for o in O["walls"][i]: u0, u1 = o[0] * M_, o[1] * M_; put("x", at, sg, grid(u0, u1, o[2], o[3])); out["sills"].append(cube(min(at - sg * .1, at + sg * .62), u0, o[2] - .02, max(at - sg * .1, at + sg * .62), u1, o[2] + .1))
    return {k: ({"frames": "oak_z", "frames_out": "frame_out", "glass": "glass", "glass_bath": "glass", "glass_door": "glass", "glass_frost": "frosted", "boards": "board_lit", "leaves": "oak_door", "sills": "granite_v3", "lake_door": "oak_door", "lake_door_out": "frame_out", "lake_glass": "glass"}[k], add(v)) for k, v in out.items() if v}


def under(h, d):
    """The space under the roof slabs, d ft inside their undersides: y, z."""
    L = [tuple(h.P0 + k * h.step + h.sa * h.u) for k in range(h.nr)]; s = h.c / h.r; y0, z0 = L[0]; f = lambda y: z0 + (y - y0) * s - d / math.cos(math.atan(s)) - .2; return Polygon([(M_, 0), (M_, f(M_)), (h.D / 2, f(h.D / 2)), (h.D - M_, f(M_)), (h.D - M_, 0)]).intersection(box(0, h.head, 99, 99))


BATH_FLOOR = .025                                                # ft the stone finish of an upper bath stands over the boards


def saddles(h):
    """One oak board on the floor of every opening through the inner stone walls upstairs, a little proud of the floors on both sides."""
    out = []
    for i in (1, 2, 3, 4):
        U = unary_union([p["poly"].buffer(.02, join_style=2) for p in h.S if p["part"] == f"W{i}" and p["kind"] not in ("slab", "ridge") and not p.get("frame")])
        for z in (h.second, h.head):
            for g in geoms(box(0, z + 1, h.D, z + 1.02).difference(U)):
                a, _, b, _ = g.bounds
                if b - a > 1 and a > .5 and b < h.D - .5: out.append(cube(h.X[i] - M_ / 2 - .06, a - .02 - .008, z - .03, h.X[i] + M_ / 2 + .06, b + .02 + .008, z + .045))
    assert len(out) == 8, len(out)
    return out


def firebox():
    """v2's firebox whole (rockhouse.heater.solids): brick box, steel frames, glass, embers and logs, moved with scene.py's column so that they fit its openings."""
    sys.path.insert(0, str(MAIN)); from rockhouse import heater as HT
    lo = float(HT.Column().mesh()[0][:, 2].min()); S = HT.solids(); out = {}; at = (X(37) - 2.9, Y(7.5))
    for n in ("heater_firebox", "heater_door_frame", "heater_door_glass", "heater_embers", "heater_logs"):
        mat, m = S[n]; q = m.to_mesh(); v = np.asarray(q.vert_properties)[:, :3].astype(float); assert v[:, 2].max() - lo < 9, n
        v[:, :2] = (v[:, :2] - HT.C) * HEATER_S + at; v[:, 2] -= lo; out[n] = (mat, (v, np.asarray(q.tri_verts)))
    return out


def inside(h):
    out = {}; g = h.g; O = h.open; li = .85; lin, oak = [], []; cl = 0.                             # in the model solid from the stone to the lining's face: a hollow would be open at every free end and reveal. The design keeps its drained gap of 1 1/4 in (.10 ft) behind the lining
    for i in range(5):                                                    # linings of the long sides, both floors; the great hall is all glass to the lake
        x0, x1 = X(g[i] + 1), X(g[i + 1]); holes = {s: unary_union([box(X(g[i] + 1 + o[0]), o[2], X(g[i] + 1 + o[1]), min(o[3], 90)) for o in O[s][i]]) for s in "SN"}
        for s, a, b in (("S", M_ + cl, M_ + li), ("N", h.D - M_ - li, h.D - M_ - cl)): lin.append(solid(box(x0, 0, x1, h.head).difference(holes[s]), "y", a, b))
        r = under(h, .15).difference(under(h, 1.05)).intersection(box(0, h.head, 99, 99)); lin.append(solid(r, "x", x0, x1))
    for i, a, b in ((0, X(1) + cl, X(1) + li), (5, X(59) - li, X(59) - cl)): lin.append(solid(unary_union([box(M_, 0, h.D - M_, h.head), under(h, .6)]).difference(unary_union([box(o[0] * M_, o[2], o[1] * M_, o[3]) for o in O["walls"][i]])), "x", a, b))
    y1, rec = Y(SETBACK), FRONT in DEEP
    if rec: lin += [cube(X(22) - li, y1, 0, X(22) - cl, h.D - M_ - cl, h.head), cube(X(38) + cl, y1, 0, X(38) + li, h.D - M_ - cl, h.head)]        # the two walls beside the set-back front, lined on their warm side
    f1, f2 = h.second, h.head; t, fr_ = .06, .87; runs = {0: [], 1: [], 2: []}; strips = []        # reveals: plaster carried from the lining's face to the frame's (which stands .88 in from the outer face) round every window and door
    for s, i, axis, out_, sg, u0, u1, z0, z1 in [(s, i, "y", 0. if s == "S" else h.D, 1 if s == "S" else -1, X(g[i] + 1 + o[0]), X(g[i] + 1 + o[1]), o[2], min(o[3], h.head)) for s in "SN" for i in range(5) if (s, i) != ("S", 2) and not (rec and (s, i) == ("N", 2)) for o in O[s][i]] + [
            ("W", i, "x", X(0) if i == 0 else X(60), 1 if i == 0 else -1, o[0] * M_, o[1] * M_, o[2], o[3]) for i in (0, 5) for o in O["walls"][i]]:
        d0, d1 = sorted((out_ + sg * fr_, out_ + sg * (M_ + li))); floors = [(l, z) for l, z in enumerate((0., f1, f2)) if z0 - .2 <= z < z1 - .5]
        side = [box(u0, z0, u0 + t, z1), box(u1 - t, z0, u1, z1), box(u0, z1 - t, u1, z1)] + ([] if any(abs(z0 - z) < .2 for z in (0., f1, f2)) else [box(u0, z0, u1, z0 + t)])
        lin.append(solid(unary_union(side), axis, d0, d1))
        e0, e1 = sorted((out_ + sg * fr_, out_ + sg * (M_ + .002)))        # and the floors run out to the frame there
        for l, z in floors:
            if (s, i) == ("N", 3) and l: continue                          # the stair well
            a0_, a1_ = sorted((out_ + sg * fr_, out_ + sg * (M_ + li + .05))); strips.append((l, box(u0, a0_, u1, a1_) if axis == "y" else box(a0_, u0, a1_, u1)))
            runs[l].append(cube(u0 - .005, e0, z - (.4 if l == 0 else .95), u1 + .005, e1, z + .01) if axis == "y" else cube(e0, u0 - .005, z - (.4 if l == 0 else .95), e1, u1 + .005, z + .01))
    for y0_, y1_ in ((h.D - M_ - li, h.D - M_),):                          # over the stair well the wall's lining goes up to meet the slope
        lin.append(solid(under(h, 1.0).intersection(box(y0_, h.head - .01, y1_, h.head + 6)), "x", X(38), X(48)))
    if rec: lin.append(solid(under(h, 1.0).intersection(box(Y(SETBACK), h.head - .01, h.D - M_, h.head + 6)), "x", X(38), X(38) + li))   # and the side lining of the set-back front with it, or its top is a ledge
    out["lining"] = ("plaster", add(lin)); bay = lambda z0, z1, d=.3: [cube(X(23) - .02, y1 + d, z0, X(37) + .02, h.D + 9, z1)] if rec else []
    if rec: out["paving"] = ("flags_out", cube(X(23) + .01, y1 + .3, -.4, X(37) - .01, h.D + .05, -.06)); out["soffit"] = ("oak_y", cube(X(23) + .01, h.D - M_ + .015, h.head - .55, X(37) - .01, h.D - .12, h.head - .4))          # from inside the step board: behind the step the loft's floor is the ceiling
    U = .01                                                            # floor finishes stand this much over z = 0 and the storeys, so that no floor shares a plane with a stone
    K = .005                                                           # and they reach this far into the walls, so that their ends share no plane with a lining or a jamb
    deck = lambda z, holes, t=.95: add([cube(X(g[i] + 1) - K, M_ - K, z - t, X(g[i + 1]) + K, h.D - M_ + K, z + U) for i in range(5)]) - add(holes)
    ST = PL.FLIGHTS; well1 = cube(X(38) - .006, Y(18.07), f1 - 2, X(48) + .006, h.D, f1 + 1); well2 = cube(X(38) - .006, Y(18.8), f2 - 2, X(48) + .006, h.D, f2 + 1); out["floor"] = ("floor", cube(X(1) - K, M_ - K, -.4, X(59) + K, h.D - M_ + K, U) - add(bay(-1, 1)) + cube(X(23) + .01, .87, -.4, X(37) - .01, M_ + .002, U)); out["deck1"] = ("oak_y", deck(f1, [cube(X(23) - .1, 0, f1 - 2, X(37) + .1, Y(15), f1 + 1), well1] + bay(f1 - 2, f1 + 1, .06))); out["deck2"] = ("oak_y", deck(f2, [well2]) + cube(X(23) + .01, .87, f2 - .95, X(37) - .01, M_ + .002, f2 + U))       # and out to the great hall's tall window, or one sees up past the floor's edge
    wet, sills = [], []; t = PL.P / 2 * M_                                # the upper baths: honed flags from wall to wall as a thin finish on the boards, a stone threshold in the doorway
    for n in ("Bath 2", "Bath 3", "Bath 4", "Bath 5"):
        l, boxes, _ = PL.ROOMS[n]; z = (0, f1, f2)[l]
        for x0, y0, x1, y1 in boxes: wet.append(cube(X(x0) - .03, Y(1 if l == 2 else y0) - .03, z - .01, X(x1) + .03, Y(y1) + .03, z + BATH_FLOOR))
        for k, x, y, w, q, *rooms in PL.DOORS:
            if n in rooms and not (k and x in (11.5, 48.5)): u, v = (w * M_ / 2 - .13, t + .03) if q == "x" else (t + .03, w * M_ / 2 - .13); sills.append(cube(X(x) - u, Y(y) - v, z - .03, X(x) + u, Y(y) + v, z + .045))
    out["bath_floors"] = ("floor", add(wet)); out["bath_thresholds"] = ("floor", add(sills))
    out["saddles"] = ("oak_y", add(saddles(h)))
    if rec: out["soffit_step"] = ("oak_x", cube(X(23) + .01, h.D - M_ + K - .01, f2 - .96, X(37) - .01, h.D - M_ + K + .03, h.head - .54))      # on the upright face where the loft's floor meets the soffit: the face is lit above it and dark below, and the two bled into one another
    out["stair_fascia"] = ("oak_x", add([cube(X(38), Y(y) - .002, z - .962, X(48), Y(y) + .05, z) for y, z in ((18.07, f1), (18.8, f2))]))   # the floors' edges on the south side of the stair well, grain along the edge
    for l in range(3):                                                    # partitions, as plan.py leaves them between its rooms
        z0, z1 = [(0, f1 - .95), (f1, f2 - .95), (f2, 60)][l]; R = [box(X(b[0]), Y(b[1]), X(b[2]), Y(b[3])) for r in PL.ROOMS.values() if r[0] == l for b in r[1]]; yS, yN = (M_ + li, h.D - M_ - li) if l < 2 else (5 * M_, 23 * M_); clear = unary_union([box(X(a + 1) + (li if a == 0 else 0), yS, X(b) - (li if b == 59 else 0), yN if not rec or a != g[2] or l == 2 else y1 - .1) for a, b in zip(g, g[1:])])
        void = [box(X(23), 0, X(37), Y(15))] if l == 1 else []; void += [box(X(38), Y(18.07), X(48), Y(26.3))] if l == 1 else [box(X(38), Y(18.8), X(48), Y(23))] if l == 2 else []; W = clear.difference(unary_union([r.buffer(.002, join_style=2) for r in R + void])).buffer(-.02, join_style=2).buffer(.02, join_style=2)
        D = [box(X(x - w / 2), Y(y - .6), X(x + w / 2), Y(y + .6)) if q == "x" else box(X(x - .6), Y(y - w / 2), X(x + .6), Y(y + w / 2)) for k, x, y, w, q, *_ in PL.DOORS if k == l]; m = solid(W, "z", z0, z1) - add([solid(d, "z", z0 - .1, z0 + 7.0) for d in D] or [Manifold()])
        if l == 2: m = m ^ solid(under(h, 1.05), "x", -60, 60)
        out[f"partitions{l}"] = ("plaster", m - out["lining"][1])
    for l, n in enumerate(("floor", "deck1", "deck2")):
        if runs[l]: out[n] = (out[n][0], out[n][1] + add(runs[l]))
    fins = []                                                            # stairs: stone fins let into the bare inner walls, landings between them
    for k, x0, x1, y, s, n, z0, z1 in ST:
        r = (z1 - z0) / (n + 1)
        for i in range(n):                                              # a tread tapers, .38 ft thick in the wall to .24 at its open end (the rods' end); the top is flat
            a = y + s * PL.T * i; b = a + s * (PL.T + .06); u, v, top = X(x0) + .01, X(x1) - .01, Z(z0 + r * (i + 1)); tu, tv = (.24, .38) if x0 > 40 else (.38, .24)
            fins.append(solid(Polygon([(u, top), (u, top - tu), (v, top - tv), (v, top)]), "y", Y(min(a, b)), Y(max(a, b))))
    for k, b, z in PL.LAND: fins.append(cube(X(b[0]) + .01, Y(b[1]), Z(z) - .45, X(b[2]) - .01, Y(b[3]), Z(z)))
    out["fins"] = ("soapstone", add(fins))
    if os.environ.get("RH_FINISH", "") == "plain": plain_finish(h, out, strips)
    return out


# v4's plainer rooms (RH_FINISH=plain): everything but the great hall, foyer, stair hall, dining and kitchen
PORCELAIN = ("Pantry", "Mudroom and laundry", "Powder", "Main bath", "Bath 2", "Bath 3", "Bath 4", "Bath 5")
BOARDS = ("Main bedroom", "Dressing", "Bedroom 2", "Closet 2", "Lobby 2", "Bedroom 3", "Lobby 3", "Closet 3", "Gallery", "Library landing", "Upper stair hall", "Office", "Bedroom 4", "Dressing 4", "Loft: games, screen, studio", "Attic hall", "Bedroom 5")
WHITE_CEILING = ("West hall", "Pantry", "Mudroom and laundry", "Powder", "Main bedroom", "Dressing", "Main bath", "Bedroom 2", "Closet 2", "Bath 2", "Lobby 2", "Bedroom 3", "Bath 3", "Lobby 3", "Closet 3", "Gallery", "Office", "Bedroom 4", "Dressing 4", "Bath 4")


def plain_finish(h, out, strips):
    """Porcelain tile and oak board floors laid piece by piece, painted ceilings under the oak decks, a square 4 in base."""
    import random
    rnd = random.Random(5); J = .0104; Zs = (0., h.second, h.head)
    out.pop("bath_floors", None); sills = []
    def walls(l):
        m = out["lining"][1] + out[f"partitions{l}"][1]; r = Polygon()
        P = [(Polygon(c), sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, np.roll(c, -1, 0)))) for c in m.slice(Zs[l] + .2).to_polygons() if len(c) > 2]
        for q, s in sorted(P, key=lambda v: -abs(v[1])): r = r.union(q.buffer(0)) if s > 0 else r.difference(q.buffer(0))
        return r
    W = [walls(l) for l in range(3)]
    room = lambda n: unary_union([box(X(a), Y(b), X(c), Y(d)) for a, b, c, d in PL.ROOMS[n][1]])
    flat = lambda g, z0, z1: add([solid(q, "z", z0, z1) for q in geoms(g) if q.area > .02])
    tile, board, grout, gap, ceil, base, thr_oak, thr = [], [], [], [], [], [], [], []
    for n, (l, *_) in PL.ROOMS.items():
        z = Zs[l]
        if n in PORCELAIN or n in BOARDS:                                # pieces end .007 and their bed .014 inside the walls: no two edges in one plane with each other or with what stands against the wall
            B = sorted(PL.ROOMS[n][1]); through = [box(X(p[2]) - .02, Y(max(p[1], q[1])), X(q[0]) + .02, Y(min(p[3], q[3]))) for p, q in zip(B, B[1:]) if 0 < q[0] - p[2] <= 1.01]      # the floor runs through the arch in a stone wall
            g = unary_union([room(n).difference(W[l]), *through]); ox, oy, *_ = g.bounds
            g = unary_union([g, *[q.difference(W[l]) for k, q in strips if k == l and q.distance(room(n)) < .2]]); x0, y0, x1, y1 = g.bounds                  # and out to the window frames
            if n in PORCELAIN: x0, y0 = ox - 2 * math.ceil((ox - x0) / 2), oy - 2 * math.ceil((oy - y0) / 2)
            if n in PORCELAIN:
                grout.append(flat(g.buffer(.014, join_style=2), z - .01, z + .019)); i = 0
                while x0 + 2 * i < x1:
                    j = 0
                    while y0 + 2 * j < y1:
                        q = g.buffer(.007, join_style=2).intersection(box(x0 + 2 * i, y0 + 2 * j, x0 + 2 * i + 2 - J, y0 + 2 * j + 2 - J))
                        if q.area > .02: tile.append(flat(q, z + .012, z + BATH_FLOOR))
                        j += 1
                    i += 1
            else:
                gap.append(flat(g.buffer(.014, join_style=2), z - .01, z + .019)); j = 0
                while y0 + .5 * j < y1:
                    x = x0 - rnd.uniform(0, 4)
                    while x < x1:
                        L = rnd.uniform(2.5, 6.5); q = g.buffer(.007, join_style=2).intersection(box(x, y0 + .5 * j, x + L - .004, y0 + .5 * j + .5 - .006))
                        if q.area > .02: board.append(flat(q, z + .012, z + BATH_FLOOR))
                        x += L
                    j += 1
        if n in WHITE_CEILING: ceil.append(flat(room(n).buffer(.03, join_style=2), Zs[l + 1] - .95 - .012, Zs[l + 1] - .95 + .004))
    opening = []
    for l, x, y, w, q, *rooms in PL.DOORS:
        t = (M_ / 2 if x in (11.5, 48.5) else PL.P / 2 * M_) + .03; u, v = (w * M_ / 2 - .13, t) if q == "x" else (t, w * M_ / 2 - .13)
        cut = (w * M_ / 2 + .14, t + .2) if q == "x" else (t + .2, w * M_ / 2 + .14); opening.append((l, box(X(x) - cut[0], Y(y) - cut[1], X(x) + cut[0], Y(y) + cut[1])))
        d = box(X(x) - u, Y(y) - v, X(x) + u, Y(y) + v)
        if l and x in (11.5, 48.5): continue                             # upstairs in a stone wall the oak saddle is the threshold
        if any(n in PORCELAIN for n in rooms): thr.append(flat(d, Zs[l] - .02, Zs[l] + .045))
        elif any(n in BOARDS for n in rooms): thr_oak.append(flat(d, Zs[l] - .02, Zs[l] + BATH_FLOOR + .006))
    for l in range(3):
        R = unary_union([room(n) for n, r in PL.ROOMS.items() if r[0] == l and (n in PORCELAIN or n in BOARDS or n in WHITE_CEILING)]).buffer(.08, join_style=2)
        if R.is_empty: continue
        g = W[l].buffer(.05, join_style=2).difference(W[l].buffer(-.021, join_style=2)).intersection(R).difference(unary_union([b for k, b in opening if k == l]))
        base.append(flat(g, Zs[l] + .004, Zs[l] + .333))
    for n, mat, L in (("floor_tile", "porc_floor", tile), ("floor_grout", "porc_grout", grout), ("floor_boards", "oak_x", board), ("floor_gap", "oak_gap", gap), ("ceil_white", "plaster", ceil), ("base_board", "trim", base), ("thresholds_oak", "oak_y", thr_oak), ("bath_thresholds", "floor", thr)):
        if L: out[n] = (mat, add(L))


def outside(h):
    """Porch and chimney: granite, a few stones each. The chimney stands on the wall behind the heater."""
    D = h.D; S = [] if FRONT != "now" else [cube(s * 4.55 - .59, D + 4.6, -.6, s * 4.55 + .59, D + 5.78, 4.6) for s in (-1, 1)] + [cube(s * 4.55 - .59, D + 4.6, 4.62, s * 4.55 + .59, D + 5.78, 9.7) for s in (-1, 1)] + [cube(-5.6, D + 4.6, 9.72, 5.6, D + 5.78, 10.9)]; q = Polygon([(D - .2, 11.45), (D + 6.7, 10.92), (D + 6.7, 11.5), (D - .2, 12.05)]); S += [solid(q, "x", -6.1, 6.1)] if FRONT == "now" else []; top = max(p["m"].bounding_box()[5] for p in h.S)
    for i in (3,):
        x = h.X[i]; y = D / 2; w = 1.35; z = top - 3.6
        while z < top + 2.6: S.append(cube(x - w, y - w, z, x + w, y + w, z + 1.18 - .025)); z += 1.18
        S += [cube(x + a * 1.0 - .22, y + b * 1.0 - .22, z, x + a * 1.0 + .22, y + b * 1.0 + .22, z + .8) for a in (-1, 1) for b in (-1, 1)] + [cube(x - 1.75, y - 1.75, z + .81, x + 1.75, y + 1.75, z + 1.2)]
    m = [s.to_mesh() for s in S]; o = np.cumsum([0] + [len(np.asarray(q.vert_properties)) for q in m]); return {"porch_chimneys": ("granite_v3", (np.concatenate([np.asarray(q.vert_properties)[:, :3] for q in m]), np.concatenate([np.asarray(q.tri_verts) + a for q, a in zip(m, o)])))}


if __name__ == "__main__":
    h = House(); M = {**stones(h), **windows(h), **inside(h), **outside(h), **firebox()}; Q = {}
    for n, (mat, m) in M.items():
        if not isinstance(m, tuple): q = m.to_mesh(); m = (np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts))
        Q[f"{n}|{mat}|v"], Q[f"{n}|{mat}|f"] = m[0].astype("f4"), m[1].astype("i4"); print(f"{n:16s} {mat:14s} {len(m[0]):7d} points  {m[0].min(0).round(1)} .. {m[0].max(0).round(1)}" if len(m[0]) else n)
    D = OUT; np.savez_compressed(D / "scene.npz", **Q); (D / "scene.json").write_text(json.dumps(dict(wc=PL.WC, front=FRONT, D=h.D, L=h.X[-1] - h.X[0] + M_, X=list(h.X), M=M_, second=h.second, head=h.head, flights=PL.FLIGHTS, land=PL.LAND, T=PL.T, top=max(p["m"].bounding_box()[5] for p in h.S))))
