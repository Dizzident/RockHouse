"""Check: no two faces that the finished game shows lie in one plane, one over the other (they flicker, or the wrong one shows). Reads what the game reads:
viewer/house.glb without its outdoor granite (the game shows the exact loose stones there) and without glass, and pieces/pieces.glb without the sawn faces
that only the pile shows. A spot counts only if it can be seen: a ray starting .01 ft off the plane runs .3 ft before it meets anything; nothing under the apron's top counts.
  <main>/.venv/bin/python concepts/v3_house/flicker.py [out/house_v3]          (default RH_OUT, else that; game.py runs it after pieces.py)"""
import json, struct, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from shapely import STRtree, area, contains_xy, intersection, polygons, union_all

F = .3048; TOL = .003; OFF = .01; RUN = .3
GROUND = -1.53                                  # the apron's top: what lies under it is buried
CT = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)


def load(p):
    """(node name, triangles in ft: x east, y north, z up) of a glb."""
    b = open(p, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]
    def acc(i): a = J["accessors"][i]; v = J["bufferViews"][a["bufferView"]]; c = NC[a["type"]]; return np.frombuffer(B, CT[a["componentType"]], a["count"] * c, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, c)
    for nd in J["nodes"]:
        if "mesh" not in nd: continue
        for pr in J["meshes"][nd["mesh"]]["primitives"]:
            v = acc(pr["attributes"]["POSITION"]).astype(float) / F; v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1); yield nd.get("name") or J["meshes"][nd["mesh"]]["name"], v[acc(pr["indices"]).ravel().reshape(-1, 3)]


class Rays:
    """Is there a triangle within RUN along d from o: triangles found through a grid of 1 ft cells."""
    def __init__(s, T):
        s.T = T; lo, hi = np.floor(T.min(1)).astype(int), np.floor(T.max(1)).astype(int); s.G = defaultdict(list)
        for i, (a, b) in enumerate(zip(lo, hi)):
            for x in range(a[0], b[0] + 1):
                for y in range(a[1], b[1] + 1):
                    for z in range(a[2], b[2] + 1): s.G[x, y, z].append(i)

    def blocked(s, o, d):
        lo, hi = np.floor(np.minimum(o, o + d * RUN)).astype(int), np.floor(np.maximum(o, o + d * RUN)).astype(int)
        I = [i for x in range(lo[0], hi[0] + 1) for y in range(lo[1], hi[1] + 1) for z in range(lo[2], hi[2] + 1) for i in s.G.get((x, y, z), ())]
        if not I: return False
        T = s.T[np.unique(I)]; e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-10
        T, e1, e2, p, det = T[ok], e1[ok], e2[ok], p[ok], det[ok]; t_ = o - T[:, 0]; u = (t_ * p).sum(1) / det; q = np.cross(t_, e1); v = (q @ d) / det; t = (e2 * q).sum(1) / det
        return bool(np.any((u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t >= 0) & (t <= RUN)))


def main(D):
    D = Path(D); names, shown, every = [], [], []
    for n, t in load(D / "viewer/house.glb"):
        if "granite" in n and "sill" not in n and "granite_in" not in n: continue
        every.append(t)
        if "glass" not in n: names += [n] * len(t); shown.append(t)
    for n, t in load(D / "pieces/pieces.glb"):
        if "granite" in n and "smooth" not in n: every.append(t); names += ["stone:" + n] * len(t); shown.append(t)
    T = np.concatenate(shown); rays = Rays(np.concatenate(every)); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(N, axis=1); ok = a > 4e-3
    T, N, names = T[ok], N[ok] / a[ok, None], np.array(names)[ok]; W = (N * T.mean(1)).sum(1); G = defaultdict(list)
    for i, n in enumerate(N): G[tuple(np.round(n * 50).astype(int))].append(i)
    out = defaultdict(list)
    for key, I in G.items():
        n = np.array(key, float); n /= np.linalg.norm(n); u = np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(n, u); I = np.array(I); I = I[np.argsort(W[I])]; w = W[I]
        poly = polygons(np.stack([T[I] @ u, T[I] @ v], 2)); a, b = STRtree(poly).query(poly, predicate="intersects"); k = (a < b) & (abs(w[a] - w[b]) < TOL) & (names[I[a]] != names[I[b]]); a, b = a[k], b[k]
        if not len(a): continue
        g = intersection(poly[a], poly[b])
        for x, y, h, s in zip(a, b, g, area(g)):
            if s <= .005: continue
            x0, y0, x1, y1 = h.bounds; xs, ys = np.meshgrid(np.arange(x0 + .05, x1, .2), np.arange(y0 + .05, y1, .2)); P = np.c_[xs.ravel(), ys.ravel()]
            P = P[contains_xy(h, P[:, 0], P[:, 1])] if len(P) else P; c = h.representative_point(); P = np.vstack([P, (c.x, c.y)])
            seen = [p for p in P if (u * p[0] + v * p[1] + n * w[x])[2] > GROUND and not rays.blocked(u * p[0] + v * p[1] + n * (max(w[x], w[y]) + OFF), n)]
            if seen: p, q = sorted((str(names[I[x]]), str(names[I[y]]))); out[p, q, key].append((s * len(seen) / len(P), h, u * seen[0][0] + v * seen[0][1] + n * w[x]))
    R = []
    for (p, q, key), L in out.items():
        U = union_all([h for _, h, _ in L]).area; U = min(U, sum(s for s, _, _ in L)); R.append((U, p, q, key, [tuple(float(x) for x in np.round(c, 2)) for _, _, c in sorted(L, key=lambda e: -e[0])][:3]))
    R = [r for r in sorted(R, key=lambda e: -e[0]) if r[0] > .05]
    for U, p, q, key, c in R: print(f"{U:7.2f} sq ft  {p} | {q}  facing {tuple(float(x) for x in np.round(np.array(key) / 50, 1))}  at {c}")
    print("faces in one plane that can be seen:", len(R), "pairs,", round(sum(r[0] for r in R), 2), "sq ft")
    if R: print("CHECK FAILED: flicker")
    return 1 if R else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else __import__("os").environ.get("RH_OUT") or Path(__import__("os").environ.get("RH_MAIN", Path(__file__).resolve().parents[2])) / "out/house_v3"))
