"""Areas of what stands in the rooms, from the built model: areas.json for count.py. ft2 by floor: facing up, facing down, facing sideways (a board or a wall has two sides); and the thickness in inches of what lies flat.
python concepts/v2_count/measure.py [rockhouse.glb]"""
import json, os, sys
from pathlib import Path
import numpy as np, trimesh
HERE = Path(__file__).resolve().parent; GLB = sys.argv[1] if len(sys.argv) > 1 else Path(os.environ.get("RH_MAIN", HERE.parents[1])) / "out/rockhouse.glb"
PARTS = ["drywall_shell", "partitions_basement", "partitions_main", "partitions_second", "partitions_attic", "ceilings", "ceiling_theater", "gallery_deck_under", "theater_walls", "rib_casings", "well_linings", "services_chases",
         "floor_flags", "floor_oak", "floor_theater", "thresholds", "gallery_fascia", "gallery_well_fascia", "sandstone_ashlar", "sandstone_planks", "sandstone_ribs", "attic_shower_lining", "bannister_glass", "entry_steps", "areaway_steps"]
LEVELS = dict(basement=-14., main=0., second=14., attic=28.)      # tops of the finished floors, ft
HALL = (23.5, 24.5)                                               # the ceiling over the great hall and entry hangs at 24 ft: also on its own, as ceilings_hall

if __name__ == "__main__":
    s = trimesh.load(GLB); num = lambda x, n=0: round(float(x), n) if n else round(float(x)); at = {g: s.graph[n][0] for n in s.graph.nodes_geometry for g in [s.graph[n][1]]}; out = {}
    for p in PARTS + ["ceilings_hall"]:
        g = "H_" + p.replace("_hall", "")
        if g not in s.geometry: print("not in the model:", g); continue
        m = s.geometry[g]; v = trimesh.transform_points(m.vertices, at[g]) / .3048; f = np.c_[v[:, 0], -v[:, 2], v[:, 1]][m.faces]      # metres, y up -> feet, z up
        c = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]); A = np.linalg.norm(c, axis=1) / 2; n = c[:, 2] / np.maximum(2 * A, 1e-12); z = f[:, :, 2].mean(1); up, dn = n > .7, n < -.7; out[p] = {}
        if p == "ceilings_hall": A = A * ((z > HALL[0]) & (z < HALL[1]))
        for l, z0 in LEVELS.items():
            k = (z >= z0 - 1.6) & ((z < z0 + 12.4) | (l == "attic"))
            if not A[k].sum(): continue
            flat = lambda q: (A[k & q] * z[k & q]).sum() / max(A[k & q].sum(), 1e-9); out[p][l] = dict(up=num(A[k & up].sum()), down=num(A[k & dn].sum()), side=num(A[k & ~up & ~dn].sum()), thick_in=num(12 * (flat(up) - flat(dn)), 1) if A[k & up].sum() and A[k & dn].sum() else 0)
    (HERE / "areas.json").write_text(json.dumps(out, indent=1).replace("\n   ", " ").replace("\n  }", " }") + "\n"); print({p: {l: tuple(d.values()) for l, d in q.items()} for p, q in out.items()})
