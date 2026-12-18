"""terrain_near.glb, terrain_far.glb, lake.glb. Irregular triangulation: about 2.7 ft spacing near house, drive and path, coarser away."""
import numpy as np, contourpy, trimesh
from scipy.spatial import Delaunay, cKDTree
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from world import *
from glb import Mesh, write, FT

NEAR = (-950., -1000., 1060., 1060.); CUT = [(a[0] + 1, a[1] + 1, a[2] - 1, a[3] - 1) for a in APRON]     # ground runs 1 ft into the side of the apron slab, then stops


def perim(r, s): x0, y0, x1, y1 = r; nx, ny = int(round((x1 - x0) / s)), int(round((y1 - y0) / s)); a, b = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1); return np.unique(np.concatenate([np.c_[a, a * 0 + y0], np.c_[a, a * 0 + y1], np.c_[b * 0 + x0, b], np.c_[b * 0 + x1, b]]), axis=0)


def hexgrid(r, s, rng): x0, y0, x1, y1 = r; h = s * .866; ys = np.arange(y0, y1, h); P = np.concatenate([np.c_[np.arange(x0 + (j % 2) * s / 2, x1, s), np.full(len(np.arange(x0 + (j % 2) * s / 2, x1, s)), y)] for j, y in enumerate(ys)]); return P + rng.uniform(-.16, .16, P.shape) * s


def spacing(x, y):
    d = np.minimum.reduce([rect_dist(APRON, x, y) - 45, np.maximum(drive_edge(x, y) * 1.3 - 12, 0), np.maximum(path_edge(x, y) * 1.1 - 22, 0), np.hypot(x - LOOK[0], y - LOOK[1]) - 60]); s = 2.6 + .022 * np.maximum(d, 0) ; s = np.where((corridor(x, y) > .3) & (y > shore_y(x) - 30), np.minimum(s, 4.5), s); return np.clip(np.where(y < shore_y(x) - 90, np.maximum(s, 22), s), 2.6, 24)


def mesh_from(P, uvs=True):
    x, y = P[:, 0], P[:, 1]; z = height(x, y); e = .8; n = np.stack([-(height(x + e, y) - height(x - e, y)) / (2 * e), -(height(x, y + e) - height(x, y - e)) / (2 * e), np.ones(len(x))], 1); return np.c_[P, z], n, np.c_[x, -y] * FT / 4, np.c_[cover(x, y), np.ones(len(x))]


def flip(v, f): a, b, c = (v[f[:, k], :2] for k in range(3)); s = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); f = f[np.abs(s) > 1e-6]; s = s[np.abs(s) > 1e-6]; f[s < 0] = f[s < 0][:, ::-1]; return f


def near():
    rng = np.random.default_rng(1); lv = [2.6, 3.7, 5.2, 7.4, 10.5, 15, 21.5]; pts = []
    for k, s in enumerate(lv):
        P = hexgrid(NEAR, s, rng); t = spacing(*P.T); lo, hi = (0 if k == 0 else (lv[k - 1] * s) ** .5), (99 if k == len(lv) - 1 else (s * lv[k + 1]) ** .5); pts.append(P[(t >= lo) & (t < hi)])
    P = np.concatenate(pts); L = []                                                          # feature lines: both sides of the drive edge, ring, walk, apron
    for R in (DRIVE, SPUR):
        for e in (-.35, .35): o = (R["hw"][::3] + e)[:, None] * R["n"][::3]; L += [R["p"][::3] + o, R["p"][::3] - o]
    th = np.linspace(0, 2 * np.pi, 96, endpoint=False); L += [RING_C + (RING_R + o) * np.c_[np.cos(th), np.sin(th)] for o in (-7.35, -6.65, 6.65, 7.35)]; L = np.concatenate(L); de = drive_edge(*L.T); L = L[np.abs(de) < .45]
    wk = np.concatenate([perim((w[0] + .6, w[1], w[2] - .6, w[3]), 2.7) for w in WALK]); ap = np.concatenate([perim(a, 2.6) for a in APRON]); cut = np.concatenate([perim(c, 2.6) for c in CUT]); L = np.concatenate([L, wk, ap]); t = cKDTree(L); keep = np.ones(len(L), bool)
    for i, j in t.query_pairs(.45): keep[max(i, j)] = keep[max(i, j)] and not keep[min(i, j)]
    L = L[keep]; P = P[(cKDTree(L).query(P)[0] > 1.35) & (rect_dist(APRON, *P.T) > 0)]; L = L[rect_dist(CUT, *L.T) > 0]; edge = perim(NEAR, 24.); P = P[(P[:, 0] > NEAR[0] + 9) & (P[:, 0] < NEAR[2] - 9) & (P[:, 1] > NEAR[1] + 9) & (P[:, 1] < NEAR[3] - 9)]
    P = np.concatenate([P, L, cut, edge]); f = Delaunay(P).simplices; c = P[f].mean(1); f = f[rect_dist(CUT, *c.T) > 0]; v, n, uv, col = mesh_from(P); f = flip(v, f); return v, n, uv, col, f, edge


def tiles(v, n, uv, col, f, nx=3, ny=3):
    c = v[f].mean(1); xs, ys = np.array([NEAR[0], -220, 330, NEAR[2]]), np.array([NEAR[1], -230, 250, NEAR[3]]); out = {}
    for i in range(3):
        for j in range(3):
            m = (c[:, 0] >= xs[i]) & (c[:, 0] < xs[i + 1]) & (c[:, 1] >= ys[j]) & (c[:, 1] < ys[j + 1]); g = f[m]; u, r = np.unique(g, return_inverse=True); out[f"terrain_near_{i}{j}"] = Mesh().add("terrain", v[u], n[u], uv[u], col[u], r.reshape(-1, 3))
    return out


def far(edge):
    R = 5500.; rng = np.random.default_rng(2); P = hexgrid((-R, -R, R, R), 70, rng); d = rect_dist(NEAR, *P.T); r = np.hypot(*P.T); w = smooth(0, 2500, d); P = P[(d > 25) & (r < R) & (rng.random(len(P)) > .72 * w)]
    s = np.arange(-R, R, 45); sh = np.concatenate([np.c_[s, far_shore(s) + o] for o in (-70, -20, 25)]); isl = np.concatenate([np.c_[cx + a * t * np.cos(q), cy + a * t * np.sin(q)] for cx, cy, a, *_ in ISLANDS for t in (.3, .6, .9, 1.2, 1.5) for q in [np.linspace(0, 6.28, int(8 + 24 * t), endpoint=False)]])
    ad = np.concatenate([sh, isl]); ad = ad[(rect_dist(NEAR, *ad.T) > 25) & (np.hypot(*ad.T) < R)]; P = np.concatenate([P[cKDTree(ad).query(P)[0] > 28], ad, edge]); f = Delaunay(P).simplices; c = P[f].mean(1); f = f[rect_dist(NEAR, *c.T) > 0]; v, n, uv, col = mesh_from(P); return v, n, uv, col, flip(v, f)


def lake():
    R = 5400.; a = np.linspace(-R, R, 900); X, Y = np.meshgrid(a, a); Z = height(X, Y); ln = contourpy.contour_generator(a, a, Z).lines(WATER + 1.2); near = [Polygon(q).buffer(0) for q in contourpy.contour_generator(a, a, np.pad(Z, 0)).filled(-1e9, WATER + 1.2)[0] if len(q) > 3]
    # outer rings only; islands stay under their own ground
    P = unary_union(near).simplify(6).buffer(8); P = max(getattr(P, "geoms", [P]), key=lambda g: g.area if g.covers(Polygon([(100, -700), (110, -700), (105, -690)])) else 0); P = Polygon(P.exterior); v, f = trimesh.creation.triangulate_polygon(P, engine="manifold"); v = np.c_[v, np.full(len(v), WATER)]; f = flip(v, np.asarray(f)); return v, f, P


def main():
    v, n, uv, c, f, edge = near(); M = tiles(v, n, uv, c, f); t = write(OUT / "terrain_near.glb", M, FT); print("terrain_near tris", t, {k: m.tris() for k, m in M.items()})
    d = rect_dist(WALLS, v[:, 0], v[:, 1]); m = (d < 60); print(f"near house (<60 ft from walls) z {v[m, 2].min():.2f}..{v[m, 2].max():.2f}; mesh z {v[:, 2].min():.1f}..{v[:, 2].max():.1f}; max slope within 60 ft {np.hypot(n[m, 0], n[m, 1]).max():.2f}")
    v, n, uv, c, f = far(edge); print("terrain_far tris", write(OUT / "terrain_far.glb", {"terrain_far": Mesh().add("terrain", v, n, uv, c, f)}, FT), f"z {v[:, 2].min():.0f}..{v[:, 2].max():.0f}")
    v, f, P = lake(); print("lake tris", write(OUT / "lake.glb", {"lake": Mesh().add("water", v, np.tile((0, 0, 1.), (len(v), 1)), np.c_[v[:, 0], -v[:, 1]] * FT / 4, (0, 0, 0, 1), f)}, FT), "area acres", P.area / 43560)


if __name__ == "__main__": main()
