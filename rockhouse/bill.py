"""Bill of quantities for any version of the house: what the cost model prices.

  uv run python -m rockhouse.bill [out/v2/bill.json]

A stone type is a catalogue code (rockhouse.stone.Kit): every piece of the build is one of those solids turned and moved
into place, so a type is a shape cut from one program. Left and right hands are separate codes; `mirror` names the other
hand where the catalogue has one, and `shape_of` the code whose program also cuts this type (the same shape in the other
stone). Each type's planar faces are split by how they are cut:
  passes      faces a blade or wire makes in one pass through the whole piece (the profile of a bar and its end cuts);
  positioned  faces that stop inside the piece, so the tool is set on that piece alone (kerfs, seats, stopped legs).
Steel is grouped by shape as before. Bills written before the kit have no codes: there two pieces share a type when
their volume, area and principal moments agree, and `chiral` says the type has a left and a right hand."""
import itertools
import json
import math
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


def cuts(m, tol=.02):
    """(through passes, positioned faces) of a solid. Its planar faces are sorted about the axis that leaves the fewest
    positioned: a face along the axis that runs at least 80% of the length is one pass of the saw, a face square to the
    axis at an end is a cross-cut, anything else stops inside the piece."""
    g = m.to_mesh(); t = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    F = [list(f) for f in t.facets]; used = {i for f in F for i in f}; F += [[i] for i in range(len(t.faces)) if i not in used]; best = None
    for ax in range(3):
        lo, hi = t.vertices[:, ax].min(), t.vertices[:, ax].max(); L = hi - lo; thru = 0
        for f in F:
            n = t.face_normals[f[0]]; v = t.vertices[np.unique(t.faces[f])][:, ax]
            thru += (abs(n[ax]) < tol and v.max() - v.min() > .8 * L) or (abs(n[ax]) > 1 - tol and (v.max() < lo + tol * L or v.min() > hi - tol * L))
        if best is None or (len(F) - thru, -L) < best[:2]: best = (len(F) - thru, -L, thru)
    return best[2], best[0]


TURNS = [R for R in (np.array([[s * (j == q) for j in range(3)] for q, s in zip(perm, sg)], float) for perm in itertools.permutations(range(3)) for sg in itertools.product((1, -1), repeat=3)) if np.linalg.det(R) > 0]


def same(a, b, mirror=False):
    """True if solid b, turned any way about its axes (and mirrored first, if asked), is solid a."""
    if abs(a.volume() - b.volume()) > 1e-6 * a.volume(): return False
    home = lambda m: m.translate(tuple(-v for v in m.bounding_box()[:3])); a = home(a); b = b.mirror((1, 0, 0)) if mirror else b; ea = np.array(a.bounding_box()[3:])
    for R in TURNS:
        c = home(b.transform(np.c_[R, np.zeros(3)]))
        if np.abs(ea - np.array(c.bounding_box()[3:])).max() < 1e-6 and (a ^ c).volume() > a.volume() * (1 - 1e-7): return True
    return False


def pieces(h):
    from .pieces import Shell
    S = Shell(h); K = S.kit; n = defaultdict(int); types = defaultdict(lambda: dict(n=0, hands=set())); steel_ft3 = 0; out = []
    for p in S.P:
        if p.code: n[p.code] += 1; continue
        v, a, f, I, s, dims = shape(p.m); steel_ft3 += v; k = (p.kind, p.mat, round(v, 2), round(a, 1), tuple(np.round(I / max(I.max(), 1e-9), 3)))
        t = types[k]; t.update(kind=p.kind, mat=p.mat, ft3=v, ft2=a, faces=f, dims=dims); t["n"] += 1
        if s: t["hands"].add(s)
    for code in sorted(n, key=lambda c: (K.types[c]["kind"], -n[c], c)):
        t = K.types[code]; m = K.solid(code).scale((1 / 12,) * 3); v, a, f, I, s, dims = shape(m); thru, pos = cuts(m)
        out.append(dict(id=code, code=code, name=t["name"], kind=t["kind"], mat=t["mat"], count=n[code], ft3=round(v, 3), ft2=round(a, 2), faces=f, passes=int(thru), positioned=int(pos),
                        dims=[round(d, 2) for d in dims], chiral=False))
    for i, q in enumerate(out):                                           # the other hand in the same stone; the same shape in the other stone
        for r in out[:i]:
            if q["mat"] == r["mat"] and "mirror" not in r and same(K.solid(q["code"]), K.solid(r["code"]), True) and not same(K.solid(q["code"]), K.solid(q["code"]), True): q["mirror"], r["mirror"] = r["code"], q["code"]
            elif "shape_of" not in q and same(K.solid(q["code"]), K.solid(r["code"])): q["shape_of"] = r.get("shape_of", r["code"])
    for i, (k, t) in enumerate(sorted(types.items(), key=lambda kv: -kv[1]["n"])):
        out.append(dict(id=f"S{i:03d}", kind=t["kind"], mat=t["mat"], count=t["n"], ft3=round(t["ft3"], 3), ft2=round(t["ft2"], 2), faces=t["faces"], dims=[round(d, 2) for d in t["dims"]], chiral=len(t["hands"]) > 1))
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
    i0, i1 = h.ins; m = (i0 + i1) / 2; r = h.p["roof"]; c = math.cos(h.pitch)          # cellular glass (owner, 2026-12-18): walls footing to plank, less the openings; roof eave to eave
    B = h.p["thermal"].get("base", {}); zb = -15.75 if B else h.lv["rock"]                    # 2026-12-19: down to the footings, thicker below the rock bench, and under the floor
    cg_wall = 2 * (h.L + h.D + 4 * m) * (h.z_plank(-i1) - zb) * (i1 - i0) - sum(o.w * o.h for o in h.openings if o.wall in "SNWE") * (i1 - i0)
    cg_roof = sum((x1 - x0) * (yn - ys) / c for x0, x1, ys, yn in h.roof_zones) * r.get("cg_in", 0) / 12
    out = dict(wall=round(cg_wall, 1), roof=round(cg_roof, 1))
    if B:
        t = B["wall_cg_in"] / 12; ex = t - (i1 - i0); per = 2 * (h.L + h.D + 4 * (i0 + t)); fo = h.tw + .5
        out["basement"] = round(per * (B["thick_below"] - zb) * ex + (per * (fo - i0 - t) * t + 2 * (h.L + h.D + 4 * fo) * (18.0 - 15.75 + t) * t if B.get("foot_wrap") else 0), 1)
        out["floor"] = round(h.L * h.D * B["slab_cg_in"] / 12, 1)
    if r.get("eave_break_in"): out["eave_break"] = round(2 * (h.roof_zones[-1][1] - h.roof_zones[0][1] + h.roof_zones[0][1] - h.roof_zones[0][0]) * (r["eave_break_in"] + .375) / 12 * r["plank_in"] / 12 / c, 1)
    return dict(floor_ft2=dict(area), glazing_ft2=glaze, ext_doors=ext_doors, int_doors=int_doors,
                soil_ft3=soil, rock_ft3=rock_cut, footprint_ft2=out_w * out_d, cg_ft3=out)


def build(h=None):
    h = h or House(); P, steel = pieces(h)
    return dict(version=h.p["project"].get("version", "v1"), pieces=P, steel_ft3=steel, **rest(h))


if __name__ == "__main__":
    out = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "out/bill.json"); out.parent.mkdir(parents=True, exist_ok=True)
    b = build(); out.write_text(json.dumps(b, indent=1))
    st = [t for t in b["pieces"] if t["kind"] != "steel"]; n = sum(t["count"] for t in st); stone = sum(t["count"] * t["ft3"] for t in st)
    print(f"{n} stones of {len(st)} types, {sum('shape_of' not in t for t in st)} programs ({sum('mirror' in t for t in st) // 2} left and right pairs), stone {stone:.0f} ft3, steel {b['steel_ft3']:.0f} ft3 in {sum(t['count'] for t in b['pieces']) - n} members")
    print(f"faces per stone: {sum(t['faces'] * t['count'] for t in st) / n:.1f}, of them through passes {sum(t.get('passes', 6) * t['count'] for t in st) / n:.1f}, positioned {sum(t.get('positioned', 0) * t['count'] for t in st) / n:.1f}")
