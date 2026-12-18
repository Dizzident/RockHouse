"""Bill of quantities for any version of the house: what the cost model prices.

  uv run python -m rockhouse.bill [out/v2/bill.json]

Pieces are grouped into shape types. Two pieces share a type when their volume, surface area and principal moments
of inertia agree, so a type is a shape that can be cut from one CNC program. A piece and its mirror image count as one
type here; `chiral` says how many types have a distinct left and right hand (those need two programs)."""
import json
import sys
from collections import defaultdict
import numpy as np
import trimesh
from .model import House, ROOT, FT

M3 = FT ** 3


def shape(m):
    """(volume ft3, area ft2, faces, principal moments, chirality sign) of a manifold."""
    g = m.to_mesh(); t = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    flat = sum(len(f) for f in t.facets); faces = len(t.facets) + len(t.faces) - flat
    t2 = t.copy(); t2.apply_translation(-t.center_mass); I, V = np.linalg.eigh(t2.moment_inertia)
    # handedness: turn each principal axis so the surface's third moment along it is positive, then read the sign of the
    # frame. A shape with a mirror plane has a zero third moment on some axis and is its own mirror image (s = 0).
    c = t2.triangles_center @ V; w = t2.area_faces; m3 = (w[:, None] * c ** 3).sum(0); size = np.sqrt(np.abs(I).max() / max(t.mass, 1e-9))
    if np.any(np.abs(m3) < 1e-3 * t.area * size ** 3): s = 0
    else: s = int(np.sign(np.linalg.det(V * np.sign(m3))))
    dims = sorted(np.asarray(t.bounding_box_oriented.primitive.extents, float))
    return float(m.volume()), float(t.area), faces, I, s, dims


def pieces(h):
    from .pieces import Shell
    types = defaultdict(lambda: dict(n=0, hands=set())); steel_ft3 = 0
    for p in Shell(h).P:
        v, a, f, I, s, dims = shape(p.m)
        if p.kind == "steel": steel_ft3 += v
        k = (p.kind, p.mat, round(v, 2), round(a, 1), tuple(np.round(I / max(I.max(), 1e-9), 3)))
        t = types[k]; t.update(kind=p.kind, mat=p.mat, ft3=v, ft2=a, faces=f, dims=dims); t["n"] += 1
        if s: t["hands"].add(s)
    out = []
    for i, (k, t) in enumerate(sorted(types.items(), key=lambda kv: (kv[0][0], -kv[1]["n"]))):
        out.append(dict(id=f"T{i:04d}", kind=t["kind"], mat=t["mat"], count=t["n"], ft3=round(t["ft3"], 3), ft2=round(t["ft2"], 2), faces=t["faces"],
                        dims=[round(d, 2) for d in t["dims"]], chiral=len(t["hands"]) > 1))
    return out, steel_ft3


def rest(h):
    """Everything that is not a stone piece."""
    area = defaultdict(float)
    for r in h.rooms: area[f'{r.level}:{r.finish}'] += r.area
    glaze = sum(o.w * o.h for o in h.openings if o.kind in ("window", "bigwindow"))
    ext_doors = sum(1 for o in h.openings if o.kind == "door"); int_doors = len(h.doors)
    out_w, out_d = h.L + 2 * h.tw + 2, h.D + 2 * h.tw + 2                     # dig 1 ft past the granite all round
    top, rock, base = h.lv["grade"], h.lv["rock"], h.lv["basement"] - 2
    soil = out_w * out_d * (top - rock); rock_cut = out_w * out_d * (rock - base)
    return dict(floor_ft2=dict(area), glazing_ft2=glaze, ext_doors=ext_doors, int_doors=int_doors,
                soil_ft3=soil, rock_ft3=rock_cut, footprint_ft2=out_w * out_d)


def build(h=None):
    h = h or House(); P, steel = pieces(h)
    return dict(version=h.p["project"].get("version", "v1"), pieces=P, steel_ft3=steel, **rest(h))


if __name__ == "__main__":
    out = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "out/bill.json"); out.parent.mkdir(parents=True, exist_ok=True)
    b = build(); out.write_text(json.dumps(b, indent=1))
    n = sum(t["count"] for t in b["pieces"]); stone = sum(t["count"] * t["ft3"] for t in b["pieces"] if t["kind"] != "steel")
    print(f"{n} pieces, {len(b['pieces'])} types ({sum(t['chiral'] for t in b['pieces'])} handed), stone {stone:.0f} ft3, steel {b['steel_ft3']:.0f} ft3")
