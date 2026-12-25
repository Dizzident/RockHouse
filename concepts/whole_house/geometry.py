"""Whole-house stability study (owner, 2026-12-22), step 1: every load-bearing stone as a rigid block, and every face where two of them can touch.
Writes out/whole_house/blocks.npz (blocks: mass, centre, inertia; contacts: points with areas, normals and the joint's real opening).
  .venv/bin/python concepts/whole_house/geometry.py
Skins are weights, not blocks: the roof bars sit on the planks through their struts, the wall skin stands on its own plinth and is tied to the wall sideways only."""
import json, os, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); OUT = Path(os.environ.get("WH_OUT") or ROOT / "out/whole_house"); F = .3048
STR = ("footing", "sandstone_wall", "sandstone_rib", "sandstone_plank", "granite_pier", "granite_key", "granite_plank")
TOL = .09                                                       # ft: faces further apart than this never meet


def faces(m):
    """Flat faces of a mesh: (normal, offset, shapely polygon in the plane's own axes, axes)."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    q = m.to_mesh(); V = np.asarray(q.vert_properties)[:, :3].astype(float); T = np.asarray(q.tri_verts); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; n = np.cross(b - a, c - a); A = np.linalg.norm(n, axis=1); ok = A > 1e-6; n = n[ok] / A[ok, None]; T = T[ok]; d = (n * V[T[:, 0]]).sum(1)
    G = defaultdict(list)
    used = np.zeros(len(T), bool); out = []
    for i in range(len(T)):
        if used[i]: continue
        s = ~used & (n @ n[i] > .9998) & (abs(V[T] @ n[i] - d[i]).max(1) < .006); used |= s; u = np.cross(n[i], [0, 0, 1.]) if abs(n[i][2]) < .9 else np.array([1., 0, 0]) - n[i][0] * n[i]; u /= np.linalg.norm(u); v = np.cross(n[i], u)
        P = [Polygon(np.c_[V[t] @ u, V[t] @ v]) for t in T[s]]; P = [p if p.is_valid else p.buffer(0) for p in P if p.area > 1e-6]
        if not P: continue
        g = unary_union([p.buffer(1e-4) for p in P])
        if g.area > .008: out.append((n[i], d[i], g, u, v))
    return out


def points(g):
    """Four or more points that carry a face: a grid of its bounding directions, each with its share of the area."""
    import shapely
    from shapely.geometry import box
    r = np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]; e, f = r[1] - r[0], r[3] - r[0]; le, lf = np.hypot(*e), np.hypot(*f); ne, nf = (max(2, min(6, int(np.ceil(l / 1.0)))) for l in (le, lf)); P = []
    from shapely.geometry import Polygon
    for i in range(ne):
        for j in range(nf):
            c = Polygon([r[0] + e * a + f * b for a, b in ((i / ne, j / nf), ((i + 1) / ne, j / nf), ((i + 1) / ne, (j + 1) / nf), (i / ne, (j + 1) / nf))]).intersection(g)
            if c.area < .004: continue
            # the cell's own corner that lies furthest out on the face carries it: a block tips about its real edge
            q = np.array(c.centroid.coords[0]); w = np.array([(i / (ne - 1)) if ne > 1 else .5, (j / (nf - 1)) if nf > 1 else .5]); t = r[0] + e * w[0] + f * w[1]
            x = np.array([p for h in (getattr(c, "geoms", [c])) if h.geom_type == "Polygon" for p in h.exterior.coords]); k = x[np.argmin(((x - t) ** 2).sum(1))]
            P.append((*(k * .92 + q * .08), c.area))
    return P


def pair(a):
    i, j, FA, FB = a; out = []
    for n, d, g, u, v in FA:
        for n2, d2, g2, u2, v2 in FB:
            if n @ n2 > -.999: continue
            gap = -d2 - d                                       # along n, from face i to face j
            if gap < -.03 or gap > TOL: continue
            from shapely.affinity import affine_transform
            o = n2 * d2; h = affine_transform(g2, [u2 @ u, v2 @ u, u2 @ v, v2 @ v, o @ u, o @ v]); c = g.intersection(h)
            if c.area < .008: continue
            for q in getattr(c, "geoms", [c]):
                if q.geom_type == "Polygon" and q.area > .008: out += [(i, j, *(u * x + v * y + n * d), *n, ar, gap) for x, y, ar in points(q)]
    return out


def job(L): return [r for a in L for r in pair(a)]


def main():
    from scipy.spatial import cKDTree
    from rockhouse.model import House
    from rockhouse.pieces import Shell
    from rockhouse.stonedata import GAMMA
    h = House(); S = Shell(h); P = [p for p in S.P if (p.kind in STR and p.part not in ("granite_struts", "granite_areaway")) or (p.code or "")[:2] in ("PS", "PZ")]      # PS, PZ: the granite struts between pier and wall; print(len(P), Counter((p.part or "-", p.kind) for p in P).most_common())
    if os.environ.get("WH_CRACK"):                              # the listed stones cracked right through at mid-length, both halves in place
        from copy import copy; ck = set(json.loads(Path(os.environ["WH_CRACK"]).read_text())); Q = []
        for i, p in enumerate(P):
            if i not in ck: Q.append(p); continue
            b = p.m.bounding_box(); ax = int(b[4] - b[1] > b[3] - b[0]); e = [0., 0, 0]; e[ax] = 1.
            for m in p.m.split_by_plane(e, (b[ax] + b[ax + 3]) / 2): q = copy(p); q.m = m; Q.append(q)
        P = Q; print("cracked", len(ck), "->", len(P))
    B = np.array([p.m.bounding_box() for p in P]); FC = [faces(p.m) for p in P]; print("faces", sum(map(len, FC)))
    from scipy.sparse import coo_matrix
    order = np.argsort(B[:, 0]); J = []
    for a, i in enumerate(order):
        for j in order[a + 1:]:
            if B[j, 0] > B[i, 3] + TOL: break
            if (B[j, 1:3] < B[i, 4:6] + TOL).all() and (B[i, 1:3] < B[j, 4:6] + TOL).all(): J.append((min(i, j), max(i, j)))
    print("pairs", len(J)); L = [(i, j, FC[i], FC[j]) for i, j in J]; k = 400
    with ProcessPoolExecutor(8) as X: C = [r for q in X.map(job, [L[a:a + k] for a in range(0, len(L), k)]) for r in q]
    C = np.array(C); vol = np.array([p.m.volume() for p in P]); g = np.array([GAMMA if p.mat == "sandstone" else 26.5 for p in P]); cen, In = [], []
    for p in P:
        q = p.m.to_mesh(); V = np.asarray(q.vert_properties)[:, :3].astype(float); T = np.asarray(q.tri_verts); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; w = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6; s = a + b + c; m = (w[:, None] * s / 4).sum(0) / w.sum()
        cov = sum(np.einsum("i,ij,ik->jk", w, x, y) for x in (a, b, c) for y in (a, b, c)) / 20 + sum(np.einsum("i,ij,ik->jk", w, x, x) for x in (a, b, c)) / 20 - w.sum() * np.outer(m, m); cen.append(m); In.append(np.trace(cov) * np.eye(3) - cov)
    OUT.mkdir(parents=True, exist_ok=True); mat = np.array([p.mat for p in P]); np.savez_compressed(OUT / "blocks.npz", kind=np.array([p.kind for p in P]), part=np.array([p.part or "" for p in P]), key=np.array([str(p.key) for p in P]), code=np.array([p.code or "" for p in P]), mat=mat, box=B * F, vol=vol * F ** 3, gamma=g, cen=np.array(cen) * F, inertia=np.array(In) * F ** 5, ci=C[:, 0].astype(int), cj=C[:, 1].astype(int), cp=C[:, 2:5] * F, cn=C[:, 5:8], ca=C[:, 8] * F * F, cg=C[:, 9] * F)
    n = np.bincount(np.r_[C[:, 0], C[:, 1]].astype(int), minlength=len(P)); print("points", len(C), "stones with no contact", Counter((P[i].part, P[i].kind) for i in np.nonzero(n == 0)[0]))
    for nm, s in (("beds", abs(C[:, 7]) > .3), ("upright", abs(C[:, 7]) <= .3)): print(nm, s.sum(), "opening in", np.percentile(C[s, 9] * 12, [1, 10, 50, 90, 99]).round(3))


if __name__ == "__main__": main()
