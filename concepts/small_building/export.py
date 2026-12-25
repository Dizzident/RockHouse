"""Solids for the pictures, out of the same stones that are priced and checked, by v3's export.py (split faces, lime behind the joints, window frames).
`python concepts/small_building/export.py [A B C]`   writes out/small_building/NAME.npz and NAME.json"""
import json, math, sys
import numpy as np
from manifold3d import Manifold
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
import shell as SH, fit
from shell import B, M_, OUT
import export as E                                             # concepts/v3_house/export.py
E.RELIEF = (-.03, .05, .085, .22)


def mesh(m): q = m.to_mesh(); return np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts)
def join(L): o = np.cumsum([0] + [len(v) for v, _ in L]); return np.concatenate([v for v, _ in L]), np.concatenate([t + a for (_, t), a in zip(L, o)])
def cube(*b): return E.cube(*b) if all(b[i + 3] - b[i] > 1e-3 for i in range(3)) else Manifold()


def stones(h, name):
    open_south = name == "A"
    G, core = {}, {}; h = SH.closed(h, name); lo, hi = h.X[0] - M_ / 2, h.X[1] + M_ / 2
    for n, p in enumerate(h.S):
        b = p["m"].bounding_box(); part, k = p["part"], p["kind"]
        if k in ("slab", "ridge"):
            c = [(b[a] + b[a + 3]) / 2 for a in range(3)]; m = p["m"].translate([-v for v in c]).scale([1 - 2 * .012 / (b[3] - b[0]), 1, 1]).translate(c); G.setdefault("roof", []).append(mesh(m)); continue
        q = p["poly"]
        if k == "bench": G.setdefault("sawn", []).append(mesh(E.solid(q.buffer(-.015, join_style=2), "x", b[0] + .015, b[3] - .015))); continue
        if k != "eave": core.setdefault(part, []).append(q)
        ax = "y" if part in "SN" else "x"
        ends = [(a, s) for a, s, hit in ((0, -1, b[0] < lo + .01), (0, 1, b[3] > hi - .01), (1, -1, b[1] < .01), (1, 1, b[4] > h.D - .01)) if hit]
        if len(ends) > 1 and k != "rake": G.setdefault("out", []).append(E.block(b, ends, n))
        else: G.setdefault("out", []).append(E.split(q, ax, *((b[1], b[4]) if ax == "y" else (b[0], b[3])), [-1, 1], n))
    out = {f"stones_{k}": ({"out": "granite_rough", "roof": "granite_v3", "sawn": "granite_v3"}[k], join(L)) for k, L in G.items()}
    for k, L in core.items():                                  # the lime behind the open joints
        g = unary_union([q.buffer(.03, join_style=2) for q in L]).buffer(-.05, join_style=2)
        if k in "SN": y0 = 0 if k == "S" else h.D - M_; out["core_" + k] = ("lime_joint", mesh(E.solid(g, "y", y0 + .14, y0 + M_ - .14)))
        else: x = h.X[int(k[1])]; out["core_" + k] = ("lime_joint", mesh(E.solid(g.intersection(box(.16, -99, h.D - .16, 99)), "x", x - M_ / 2 + .14, x + M_ / 2 - .14)))
    for k, x, sx in (("cw", lo, 1), ("ce", hi, -1)):          # the corners, where the cores of two walls do not meet
        for j, (y, sy) in enumerate(((0., 1), (h.D, -1))):
            if j == 0 and open_south: continue
            a, b = sorted((x + .1 * sx, x + .7 * sx)); c, d = sorted((y + .1 * sy, y + .7 * sy)); out[f"core_{k}{j}"] = ("lime_joint", mesh(cube(a, c, -2.2, b, d, h.head - .05)))
    return out


def windows(h, name):
    out = {}; back, th = .55, .26
    def put(k, mat, m):
        if not m.is_empty(): out.setdefault((k, mat), []).append(mesh(m))
    if name.startswith("A"): return {}
    for f, u0, u1, z0, z1 in fit.openings(h):
        axis = "y" if f in "SN" else "x"; at, sg = dict(S=(0., 1), N=(h.D, -1), W=(h.X[0] - M_ / 2, 1), E=(h.X[1] + M_ / 2, -1))[f]
        if f == "S":
            hd = 7.0; leaf = (-1.6, .06, 1.6, hd - .1); F_, G_, L_ = E.window(u0, u1, z0, z1, [-1.8, 1.8], [hd] if z1 > 8 else [], [leaf])
        else: F_, G_, L_ = E.window(u0, u1, z0, z1, 1, [], fr=.2)
        a, b = sorted((at + sg * back, at + sg * (back + th))); m = (a + b) / 2; c = at + sg * (back + .07)
        put("frames", "oak_z", E.solid(F_, axis, *sorted((c, at + sg * (back + th))))); put("frames_out", "frame_out", E.solid(F_, axis, *sorted((at + sg * back, c)))); put("glass", "glass", E.solid(G_, axis, m - .03, m + .03))
        if not L_.is_empty:
            put("leaf", "oak_door", E.solid(L_, axis, m - .08, m + .08)); 
            for x in np.arange(-1.6 + .53, 1.5, .533): put("groove", "black", cube(x - .008, m - .09, .1, x + .008, m - .08, 6.85))
            for y in (m - .2, m + .12): put("pull", "brushed_steel", cube(1.05, y, 2.7, 1.13, y + .08, 4.1))
        if z0 > 1:                                              # stone sill
            s0, s1 = sorted((at - sg * .12, at + sg * .55)); put("sills", "granite_v3", cube(u0, s0, z0 - .03, u1, s1, z0 + .1) if axis == "y" else cube(s0, u0, z0 - .03, s1, u1, z0 + .1))
    return {f"{k}": (mat, join(L)) for (k, mat), L in out.items()}


def boards(out, key, mat, region, axis, a, b, along, pitch=.62):
    """A lining of boards: the region cut into strips `pitch` wide along the coordinate `along` (0 the first of the region, 1 the second)."""
    x0, y0, x1, y1 = region.bounds; lo, hi = (x0, x1) if along == 0 else (y0, y1)
    for u in np.arange(lo, hi, pitch):
        cut = box(u + .006, y0 - 1, min(u + pitch, hi) - .006, y1 + 1) if along == 0 else box(x0 - 1, u + .006, x1 + 1, min(u + pitch, hi) - .006)
        g = region.intersection(cut)
        for q in E.geoms(g): out.setdefault((key, mat), []).append(mesh(E.solid(q, axis, a, b)))


def inside(h, name):
    out = {}; x0, y0, x1, y1 = fit.inner(h); L = fit.LINE
    if name.startswith("A"):                                    # stone flags, 2 ft square
        for i, x in enumerate(np.arange(x0, x1, 2.36)):
            for j, y in enumerate(np.arange(0. if name == "A" else M_, y1, 2.36)): out.setdefault(("flags", "flags_out"), []).append(mesh(cube(x + .012, y + .012, -.4, min(x + 2.36, x1) - .012, min(y + 2.36, y1) - .012, 0)))
        out[("floorbed", "lime_joint")] = [mesh(cube(x0, 0 if name == "A" else M_, -.6, x1, y1, -.05))]
    else:
        holes = {f: unary_union([box(u0, z0, u1, z1) for g, u0, u1, z0, z1 in fit.openings(h) if g == f] or [Polygon()]) for f in "SNWE"}
        for f, a in (("S", y0), ("N", y1 - L)): boards(out, "lining_" + f, "oak_z", box(x0, 0, x1, h.head).difference(holes[f]), "y", a, a + L, 0)
        under = lambda d: E.under(h, d)
        for f, a in (("W", x0), ("E", x1 - L)): boards(out, "lining_" + f, "oak_z", unary_union([box(y0, 0, y1, h.head), under(.6)]).difference(holes[f]), "x", a, a + L, 0)
        ring = under(.15).difference(under(1.05)).intersection(box(0, h.head, 99, 99))        # the two slopes, in boards that run from gable to gable
        s = math.hypot(1, 1)
        for side, half in (("s", box(0, 0, h.D / 2, 99)), ("n", box(h.D / 2, 0, 99, 99))):
            g = ring.intersection(half); b0, _, b1, _ = g.bounds
            for u in np.arange(b0, b1, .5): 
                for q in E.geoms(g.intersection(box(u + .005, 0, min(u + .5, b1) - .005, 99))): out.setdefault(("roof_" + side, "oak_x"), []).append(mesh(E.solid(q, "x", x0, x1)))
        for x in np.arange(x0 + L, x1 - L, .7): out.setdefault(("floor_boards", "oak_y"), []).append(mesh(cube(x + .006, y0 + L, -.35, min(x + .7, x1 - L) - .006, y1 - L, 0)))
        out[("subfloor", "lime_joint")] = [mesh(cube(x0, y0, -.6, x1, y1, -.05))]
        for f, u0, u1, z0, z1 in fit.openings(h):               # reveals: oak from the lining's face to the frame
            z1_ = z1; t = .08
            if f == "S": d0, d1 = .81, y0 + L; side = [box(u0, z0, u0 + t, z1_), box(u1 - t, z0, u1, z1_), box(u0, z1_ - t, u1, z1_)]; axis = "y"
            elif f == "N": d0, d1 = y1 - L, h.D - .81; side = [box(u0, z0, u0 + t, z1_), box(u1 - t, z0, u1, z1_), box(u0, z1_ - t, u1, z1_), box(u0, z0, u1, z0 + t)]; axis = "y"
            else:
                d0, d1 = (h.X[0] - M_ / 2 + .81, x0 + L) if f == "W" else (x1 - L, h.X[1] + M_ / 2 - .81); side = [box(u0, z0, u0 + t, z1_), box(u1 - t, z0, u1, z1_), box(u0, z1_ - t, u1, z1_), box(u0, z0, u1, z0 + t)]; axis = "x"
            out.setdefault(("reveals", "oak_x"), []).append(mesh(E.solid(unary_union(side), axis, d0, d1)))
    return {k: (mat, join(v)) for (k, mat), v in out.items()}


if __name__ == "__main__":
    for name in sys.argv[1:] or ["A", "B", "C"]:
        h = SH.build(name); M = {**stones(h, name), **windows(h, name), **inside(h, name)}
        c = fit.chimney(name, h)
        if c: M["chimney"] = ("granite_v3", join([mesh(cube(*q)) for q in c]))
        Q = {}
        for n, (mat, m) in M.items(): Q[f"{n}|{mat}|v"], Q[f"{n}|{mat}|f"] = m[0].astype("f4"), m[1].astype("i4")
        np.savez_compressed(OUT / f"{name}.npz", **Q)
        (OUT / f"{name}.json").write_text(json.dumps(dict(D=h.D, W=h.X[1] - h.X[0] + M_, head=h.head, top=max(p["m"].bounding_box()[5] for p in h.S), inner=fit.inner(h), lined=fit.lined(h), furniture=fit.furniture(name, h))))
        print(name, len(M), "objects")
