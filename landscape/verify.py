"""Independent checks on the delivered files: budgets, slots, finite data, clearances, ground contact. uv run python verify.py"""
import json
import numpy as np, trimesh
from scipy.spatial import cKDTree
from world import OUT, WALLS, APRON, WALK, WATER, YARDS, rect_dist, yard_dist, drive_edge, path_edge
from PIL import Image
FT = .3048; P = json.load(open(OUT / "placement.json")); M = json.load(open(OUT / "materials.json")); bad = []
def load(f): s = trimesh.load(OUT / f, process=False); return s, sum(len(g.faces) for g in s.geometry.values())
CAP = dict(tree=(12000, 4000, 1200, 8), shrub=(1200, 1200), grass=(120, 120)); tot = {}
for k, d in M["meshes"].items():
    for l, n in enumerate(d["tris"]):
        s, t = load(f"{k}_LOD{l}.glb"); tot[k] = tot.get(k, []) + [t]; b = s.bounds
        if not np.isfinite(b).all(): bad.append((k, l, "bounds"))
        want = set(d["slots"]); got = {g.visual.material.name for g in s.geometry.values()}
        if not got <= want: bad.append((k, l, "slots", got))
    kind = "tree" if len(tot[k]) == 4 else "grass" if k.startswith("grass") else "shrub" if len(tot[k]) == 2 else None
    if kind: bad += [(k, l, "tris", t) for l, (t, c) in enumerate(zip(tot[k], CAP[kind])) if t > c]
    for s in d["slots"].values():
        for q in s.values():
            if isinstance(q, str):
                w, h = Image.open(OUT / q).size
                if max(w, h) > 2048 or w & (w - 1) or h & (h - 1): bad.append((k, q, w, h))
print("meshes", len(tot), "files", sum(map(len, tot.values())), "problems", bad)
miss = [k for k in P if k.removeprefix("far_") not in M["meshes"]]; print("placement keys without a mesh:", miss)
T = {f: load(f + ".glb") for f in ("terrain_near", "terrain_far", "lake", "driveway", "walls", "path")}; print({k: v[1] for k, v in T.items()})
tm = T["terrain_near"][0].to_geometry(); v = np.c_[tm.vertices[:, 0], -tm.vertices[:, 2], tm.vertices[:, 1]] / FT; near = rect_dist(WALLS, v[:, 0], v[:, 1]) < 60; print("terrain z within 60 ft of walls", v[near, 2].min().round(2), v[near, 2].max().round(2))
tree = {k: np.array(q) for k, q in P.items() if not k.startswith("far_") and (len(tot.get(k, [])) == 4)}; A = np.concatenate(list(tree.values())); r = np.hypot(A[:, 0] - 56, A[:, 1] - 25); print("trees", len(A), "within 700 ft", (r <= 700).sum(), "| min to wall", rect_dist(WALLS, *A.T[:2]).min().round(1), "| <60 ft:", (rect_dist(WALLS, *A.T[:2]) < 60).sum(), "| drive edge", drive_edge(*A.T[:2]).min().round(1), "| path edge", path_edge(*A.T[:2]).min().round(1), "| spacing", cKDTree(A[:, :2]).query(A[:, :2], k=2)[0][:, 1].min().round(1))
def ground(q):
    """Exact height of the terrain triangle under each point (ft)."""
    t = v[tm.faces]; a, b, c = t[:, 0], t[:, 1], t[:, 2]; D = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); out = []
    for x, y in q:
        with np.errstate(all="ignore"): w0 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / D; w1 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / D
        h = np.flatnonzero((w0 >= -1e-6) & (w1 >= -1e-6) & (w0 + w1 <= 1 + 1e-6)); out.append(max((w0[j] * a[j, 2] + w1[j] * b[j, 2] + (1 - w0[j] - w1[j]) * c[j, 2] for j in h), default=np.nan))
    return np.array(out)


Q = np.concatenate([np.array(q) for k, q in P.items() if not k.startswith("far_")]); rg = np.random.default_rng(0)
for nm, B in (("trunk base", A), ("any near instance", Q)): B = B[rg.choice(len(B), 600, False)]; dz = B[:, 2] - ground(B[:, :2]); print(nm, "minus terrain surface, ft (600 sampled, off mesh", int(np.isnan(dz).sum()), "):", np.nanmin(dz).round(2), np.nanmax(dz).round(2))
g0 = Q[:, :2]; print("instances on the apron or walk:", int((rect_dist(APRON, *g0.T) <= 0).sum() + (rect_dist(WALK, *g0.T) <= 0).sum()), "| on the drive:", int((drive_edge(*g0.T) < 0).sum()), "| on the path:", int((path_edge(*g0.T) < 0).sum()), "| in the stone yards:", int((yard_dist(*g0.T) <= 0).sum()))
import ast, re; src = (OUT.parent.parent / "rockhouse" / "pieces.py").read_text(); y = re.search(r"^YARDS = (\{.*\})$", src, re.M)
print("yards match rockhouse/pieces.py:", bool(y) and sorted(tuple(map(float, r)) for v in ast.literal_eval(y.group(1)).values() for r in v) == sorted(YARDS[:3]))
S = np.concatenate([np.array(q) for k, q in P.items() if k.startswith(("sapling", "serviceberry_A"))]); print("saplings + serviceberry_A min to wall", rect_dist(WALLS, *S.T[:2]).min().round(1)); F = [len(q) for k, q in P.items() if k.startswith("far_")]; print("far trees", sum(F), "| all instances", sum(map(len, P.values())))
print("LOD0 tris of near instances if all drawn:", sum(len(q) * tot[k][0] for k, q in P.items() if not k.startswith("far_")) // 10**6, "M")
json.dump(tot, open(OUT / "_build/verified_tris.json", "w"))
