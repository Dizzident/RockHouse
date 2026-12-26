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
import yaml
from .model import House, ROOT, FT
from .stone import fixes

M3 = FT ** 3
REJECT = yaml.safe_load((ROOT / "kit/stones.yaml").read_text())["reject"]


def waste_rules(t):
    """What the quarry-waste rules (kit/stones.yaml: reject) let this type do: `reject` if it can be cut from a rejected block (it works in
    compression only and fits the block; "colour": from a sound block refused for its colour alone, which may bend and be long), `split_ft2` the area of its faces nobody sees and nothing bears on, left as split."""
    out = {}; d = sorted(t["dims"]); env = sorted(v / FT for v in REJECT["block_m"]); k = t["kind"]
    if k in REJECT["colour"]["kinds"]: return dict(reject="colour")
    if any(w in t["name"].lower() for w in REJECT["not"]): return out                      # a lintel bends
    if k in REJECT["kinds"] and all(a <= e for a, e in zip(d, env)): out["reject"] = True
    elif k in REJECT["colour"].get("long", []): out["reject"] = "colour"
    r = REJECT["split"].get(k)
    if r:
        z = r["course"]; z = min(d) if z == "least" else min(d, key=lambda q: abs(q - z / 12)); p = list(d); p.remove(z)
        if "depth" in r: p = [r["depth"] / 12]                                                 # the two ends of a wall block: course x wall thickness
        out["split_ft2"] = round(2 * z * sum(p) * r["share"], 2)
    return out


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


def cuts(m, tol=.02, taper=.053):
    """(through passes, positioned faces, run) of a solid. Its planar faces are sorted about the axis that leaves the fewest
    positioned: a face along the axis (or within 3 degrees of it: the taper of a key) that runs at least 80% of the length is one pass of the saw,
    a face square to the axis at an end is a cross-cut, anything else stops inside the piece. run: the length along that axis."""
    g = m.to_mesh(); t = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    F = [list(f) for f in t.facets]; used = {i for f in F for i in f}; F += [[i] for i in range(len(t.faces)) if i not in used]; best = None
    for ax in range(3):
        lo, hi = t.vertices[:, ax].min(), t.vertices[:, ax].max(); L = hi - lo; thru = 0
        for f in F:
            n = t.face_normals[f[0]]; v = t.vertices[np.unique(t.faces[f])][:, ax]
            thru += (abs(n[ax]) < taper and v.max() - v.min() > .8 * L) or (abs(n[ax]) > 1 - tol and (v.max() < lo + tol * L or v.min() > hi - tol * L))
        if best is None or (len(F) - thru, -L) < best[:2]: best = (len(F) - thru, -L, thru)
    return best[2], best[0], -best[1]


TURNS = [R for R in (np.array([[s * (j == q) for j in range(3)] for q, s in zip(perm, sg)], float) for perm in itertools.permutations(range(3)) for sg in itertools.product((1, -1), repeat=3)) if np.linalg.det(R) > 0]


def same(a, b, mirror=False):
    """True if solid b, turned any way about its axes (and mirrored first, if asked), is solid a."""
    if abs(a.volume() - b.volume()) > 1e-6 * a.volume(): return False
    home = lambda m: m.translate(tuple(-v for v in m.bounding_box()[:3])); a = home(a); b = b.mirror((1, 0, 0)) if mirror else b; ea = np.array(a.bounding_box()[3:])
    for R in TURNS:
        c = home(b.transform(np.c_[R, np.zeros(3)]))
        if np.abs(ea - np.array(c.bounding_box()[3:])).max() < 1e-6 and (a ^ c).volume() > a.volume() * (1 - 1e-7): return True
    return False


TRIM = [31]                                                                 # roof stones trimmed round the heater's stack (Shell.trimmed), set by pieces()

FEET = [0]                                                                 # m2 of lime bed under the feet of the plates of bay-long roof bars
LIME = [0, 0]                                                              # m2 of lime bed and m3 of levelling layer under the footings, set by pieces()


def lime(h, S):
    """m2 of thin bed (params bedding; stone_fixes.lime) under every indoor wall stone and rib stone, and m3 of levelling layer on the rock under every footing block (stone_fixes.pad), by the stone's own width and mean length."""
    def area(*kinds): k = [p for p in S.P if p.kind in kinds]; b = np.array([p.m.bounding_box() for p in k]); return float((np.array([p.m.volume() for p in k]) / (b[:, 5] - b[:, 2])).sum()) * FT ** 2
    fx = fixes(h); return [round(area("sandstone_wall", "sandstone_rib")) if "lime" in fx else 0, round(area("footing") * h.p["bedding"]["pad_mm"] / 1000, 1) if "pad" in fx else 0]


def pieces(h):
    from .pieces import Shell
    S = Shell(h); TRIM[0] = S.trimmed; LIME[:] = lime(h, S); K = S.kit; FEET[0] = round(sum(p.part == "granite_struts" for p in S.P) * K.R.plate_w * K.R.strut * .0254 ** 2, 1) if K.bay else 0; n = defaultdict(int); types = defaultdict(lambda: dict(n=0, hands=set())); steel_ft3 = floor_ft3 = 0; out = []
    for p in S.P:
        if p.code: n[p.code] += 1; continue
        v, a, f, I, s, dims = shape(p.m); floor = p.kind == "steel" and p.key[0] == 1       # pieces.Shell.steel: 1 = floors, posts and curbs; the roof has none since 2026-12-22
        steel_ft3 += v if p.kind != "granite_stack" else 0; floor_ft3 += v if floor else 0; k = (p.kind, p.mat, round(v, 2), round(a, 1), tuple(np.round(I / max(I.max(), 1e-9), 3)), floor)
        t = types[k]; t.update(kind=p.kind, mat=p.mat, ft3=v, ft2=a, faces=f, dims=dims, grade="floor" if floor else "frame"); t["n"] += 1
        if s: t["hands"].add(s)
    for code in sorted(n, key=lambda c: (K.types[c]["kind"], -n[c], c)):
        t = K.types[code]; m = K.solid(code).scale((1 / 12,) * 3); v, a, f, I, s, dims = shape(m); thru, pos, run = cuts(m)
        out.append(dict(id=code, code=code, name=t["name"], kind=t["kind"], mat=t["mat"], count=n[code], ft3=round(v, 3), ft2=round(a, 2), faces=f, passes=int(thru), positioned=int(pos), run_ft=round(float(run), 2),
                        dims=[round(d, 2) for d in dims], chiral=False)); out[-1].update(waste_rules(out[-1]))
    for i, q in enumerate(out):                                           # the other hand in the same stone; the same shape in the other stone
        for r in out[:i]:
            if q["mat"] == r["mat"] and "mirror" not in r and same(K.solid(q["code"]), K.solid(r["code"]), True) and not same(K.solid(q["code"]), K.solid(q["code"]), True): q["mirror"], r["mirror"] = r["code"], q["code"]
            elif "shape_of" not in q and same(K.solid(q["code"]), K.solid(r["code"])): q["shape_of"] = r.get("shape_of", r["code"])
    hs = 0
    for i, (k, t) in enumerate(sorted(types.items(), key=lambda kv: -kv[1]["n"])):
        if t["kind"] == "granite_stack": hs += 1                                     # the heater's stack: bespoke granite, named for the catalogue
        out.append(dict(id=f"S{i:03d}", kind=t["kind"], **(dict(grade=t["grade"]) if t["kind"] == "steel" else {}), **({"code": f"HS{hs}", "name": f"Heater stack piece, {' x '.join(f'{d:.1f}' for d in t['dims'])} ft"} if t["kind"] == "granite_stack" else {}), mat=t["mat"], count=t["n"], ft3=round(t["ft3"], 3), ft2=round(t["ft2"], 2), faces=t["faces"], dims=[round(d, 2) for d in t["dims"]], chiral=len(t["hands"]) > 1))
    return out, steel_ft3, floor_ft3


def rest(h):
    """Everything that is not a stone piece."""
    area = defaultdict(float)
    for r in h.rooms: area[f'{r.level}:{r.finish}'] += r.area
    glaze = sum(o.w * o.h for o in h.openings if o.kind in ("window", "bigwindow")); tall = sum(o.w * o.h for o in h.openings if o.kind == "bigwindow")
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
        from . import heater as HT_
        hp = math.pi * (HT_.ROUND["r1"] ** 2 - HT_.ROUND["r0"] ** 2) + (HT_.HEARTH_PIER[2] - HT_.HEARTH_PIER[0]) * (HT_.HEARTH_PIER[3] - HT_.HEARTH_PIER[1])   # the round wall and the hearth pier
        out["floor"] = round((h.L * h.D - hp) * B["slab_cg_in"] / 12, 1)
    nf = sum(q.area for q in h.rooms if q.level == "basement"); tb = 2.0 - (B["slab_cg_in"] + B["gravel_in"]) / 12 if B else 0          # the basement floor's stone and gravel: missing from the bill until 2026-12-23
    if r.get("eave_break_in"): out["eave_break"] = round(2 * (h.roof_zones[-1][1] - h.roof_zones[0][1] + h.roof_zones[0][1] - h.roof_zones[0][0]) * (r["eave_break_in"] + .375) / 12 * r["plank_in"] / 12 / c, 1)
    from .calcs.stairs import run as stair_run
    return dict(stair_extra_t=round(stair_run(h)["extra_t"], 2), stone_roof=dict(frame=1, gable_ties=72) if h.p.get("deck") else {}, floor_ft2=dict(area), glazing_ft2=glaze, ext_doors=ext_doors, int_doors=int_doors,
                **(dict(glazing_tall_ft2=tall, side_doors=ext_doors - 1) if h.p.get("windows") else {}),      # the rest of the glass and the two side doors come from a maker's range (owner, 2026-12-25)
                soil_ft3=soil, basement_floor_ft3=round(nf * tb, 1), basement_gravel_ft3=round(nf * B["gravel_in"] / 12, 1) if B else 0, rock_ft3=rock_cut, footprint_ft2=out_w * out_d, cg_ft3=out,
                outlet_drain_m=round((2 * (h.L + h.D + 4 * h.tw + 34 + h.p["pier"]["hall_depth"] + h.p["pier"]["depth"]) + 2 * math.hypot(36, 34)) * .3048, 1))   # the loop, and two outlets as far as G-002 draws them: the run to the low point is unknown


def heater(h):
    """The masonry heater's own stone and fittings (rockhouse.heater; its stack is shell stone, in the pieces as granite_stack), ft3 by material."""
    from .calcs.heater import volumes, run
    from . import heater as HT
    V = volumes(); ft3 = defaultdict(float)
    for n, (mat, v) in V.items(): ft3[mat] += v
    R = run(h); col = R["soapstone_ft3"]; L = HT.LANDING
    return dict(soapstone_ft3=round(col, 1), sandstone_ft3=round(ft3["sandstone"] + ft3["ashlar"], 1), black_granite_ft3=round(ft3["granite_tread"] + ft3["counter"], 1),
                sandstone_pit_ft3=round(ft3["flags"], 1), firebrick_ft3=round(ft3["firebrick"], 1), soapstone_blocks=4 * len(HT.JOINTS) + 4, sofa_quadrants=4,
                glass_guard_ft=round(2 * math.pi * L["guard"] + 2 * math.pi * L["r"] * .5, 1), roof_trims=TRIM[0], mass_t=R["mass_t"],
                round_wall_stones=len(RS := HT.round_stones()), round_wall_types=len({d["code"] for d in RS}), round_table_stools=len(HT.ROUND_TABLE["stools"]))


def fitout(h):
    """The basement lounge, bar and wine walls (owner 2026-12-20; H walkway, A-403): their stone in ft3 by material, and the counts the fit-out is priced by.
    From the model's items; the pieces follow blender/build_scene.py (bar, back bar, vaults, coffee table; a tasting plinth if the model has one)."""
    I = {i.name: i for i in h.items if i.level == "basement"}; V = lambda x0, y0, z0, x1, y1, z1: (x1 - x0) * (y1 - y0) * (z1 - z0); soap = gran = sand = 0.0; t = .17
    if "bar counter" in I:
        b = I["bar counter"]; h_ = b.z1 - b.z0; gran += V(b.x0, b.y0, 0, b.x1, b.y1, t) + 2 * V(0, b.y0, 0, t, b.y1, h_ - t); soap += V(b.x0 + t, b.y0 + .8, .4, b.x1 - t, b.y1 - .06, h_ - t)
    if "back bar" in I:
        b = I["back bar"]; w, d, top = b.x1 - b.x0, b.y1 - b.y0, b.z1 - b.z0; gran += w * d * .15 + w * .06 * .6 + 2 * 5 * (w - 2.55) / 2 * .91 * .15     # top, splash, ten shelves
        soap += 2.55 * 1.15 * (top - 4.0) + (w + .2) * 1.35 * 1.0 + 1.8 * 1.4 * .8 * .35                                                 # pilasters, cornice, the sink block (hollowed)
    vaults = [i for n, i in I.items() if n.startswith("wine vault")]
    for v in vaults:
        L_, d, top = max(v.x1 - v.x0, v.y1 - v.y0), min(v.x1 - v.x0, v.y1 - v.y0), v.z1 - v.z0; nb = max(1, round((L_ - .8) / 4.2)); sand += L_ * d * 1.55 + (nb + 1) * .8 * d * (top - 1.55)
        gran += (L_ - (nb + 1) * .8) * d * .15
    if "tasting table" in I: b = I["tasting table"]; sand += V(b.x0 + .3, b.y0 + .3, .3, b.x1 - .3, b.y1 - .3, b.z1 - b.z0 - t); gran += V(b.x0, b.y0, 0, b.x1, b.y1, t)
    c = next((i for n, i in I.items() if n.endswith("coffee table") and i.mat == "soapstone"), None)
    if c: soap += V(c.x0, c.y0, 0, c.x1, c.y1, .2) + V(c.x0 + .45, c.y0 + .45, 0, c.x1 - .45, c.y1 - .45, c.z1 - c.z0 - .2)
    glass = sum(max(v.x1 - v.x0, v.y1 - v.y0) * (v.z1 - v.z0 - 1.55) for v in vaults)
    return dict(soapstone_ft3=round(soap, 1), black_granite_ft3=round(gran, 1), sandstone_ft3=round(sand, 1), vault_glass_ft2=round(glass, 1), vault_ft=round(sum(max(v.x1 - v.x0, v.y1 - v.y0) for v in vaults), 1),
                arcade=sum(1 for n in I if n.startswith("arcade cabinet")), popcorn=int("popcorn machine" in I), cellar_units=2)


def heater_flue(h):
    from .calcs import heater as CH
    return CH.run(h)["flue"]


def services(h):
    """Building services quantities (rockhouse.calcs.mep, rockhouse.services) for the itemized price in rockhouse.cost."""
    from .calcs.mep import run
    from . import services as SV
    R = run(h); g, b, e = R["gshp"], R["battery"], R["elec"]; FTM = .3048
    duct = sum(SV.length(r) for r in SV.RUNS if r["kind"] == "duct") * FTM; pipe = sum(SV.length(r) for r in SV.RUNS if r["kind"] != "duct") * FTM
    lk = R["leak"]; hr = heater_flue(h)
    return dict(air_barrier_m2=round(3600 * lk["C"] * 50 ** h.p["thermal"]["air"]["n_exp"] / lk["q50_m3h_m2"]), humidifier_kg_h=R["humid"]["unit"], makeup_ls=R["hood"]["makeup"], co_alarms=h.p["mep"]["co_alarms"], radon_m2=round(sum(r.area for r in h.rooms if r.level == "basement") * FTM ** 2),
                liner_m=hr["len_m"], vaporizer_kg_h=R["propane"]["vaporizer"], septic_eca=int(R["septic"]["Q"] > R["septic"]["limit"]),
                gshp_kw=g["modules"] * g["module_kw"], bore_m=round(g["n"] * g["depth"]), bores=g["n"], radiant_m2=round(sum(z["A"] * z["active"] for z in R["zones"]), 1),
                doas_ls=round(R["doas"]["boost"]), fancoils=sum(z.get("fancoil_n", 0) for z in R["fancoils"]), duct_m=round(duct, 1), trunk_m=round(pipe, 1),
                slot_m=round(sum((q[2] - q[0]) for q in SV.SLOTS) * FTM, 1), fixtures=len(R["fixtures"]["list"]), dhw_tanks=R["dhw"]["tanks"], well_m=R["well"]["depth"],
                septic_lpd=R["septic"]["Q"], bed_fill_m2=round(R["septic"]["fill"], 1), service_a=e["service"], gen_kw=R["generator"]["kw"], propane_usg=R["generator"]["tank_usg"],
                ess_kwh=round(b["whole_nominal"]), ess_kwh_essentials=round(b["ess_nominal"]), pcs_kw=b["pcs_kw"], sleeves=len(SV.SLEEVES), chases=sum(len(c["z"]) for c in SV.CHASES.values()))


def kitchen(h):
    """What the kitchen has over the fit-out allowance (owner, 2026-12-22)."""
    I = [i for i in h.items if i.level == "main"]; hd = next((i for i in I if i.name == "range hood"), None); up = [i for i in I if i.name.startswith(("upper glass", "upper cabinet over"))]
    return dict(upper_ft=round(sum(i.y1 - i.y0 for i in up), 2), slab_ft2=round((hd.y1 - hd.y0 + .2) * (hd.z0 + .3 - 3.0), 1)) if hd and up else {}


def build(h=None):
    h = h or House(); P, steel, floor = pieces(h)
    return dict(**({"lime_bed_m2": LIME[0]} if LIME[0] else {}), **({"footing_pad_m3": LIME[1]} if LIME[1] else {}), **({"plate_bed_m2": FEET[0]} if FEET[0] else {}), version=h.p["project"].get("version", "v1"), pieces=P, steel_ft3=steel, steel_floor_ft3=floor, heater=heater(h), services=services(h), fitout=fitout(h), kitchen=kitchen(h), **rest(h))


if __name__ == "__main__":
    out = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "out/bill.json"); out.parent.mkdir(parents=True, exist_ok=True)
    b = build(); out.write_text(json.dumps(b, indent=1))
    st = [t for t in b["pieces"] if t["kind"] != "steel"]; n = sum(t["count"] for t in st); stone = sum(t["count"] * t["ft3"] for t in st)
    print(f"{n} stones of {len(st)} types, {sum('shape_of' not in t for t in st)} programs ({sum('mirror' in t for t in st) // 2} left and right pairs), stone {stone:.0f} ft3, steel {b['steel_ft3']:.0f} ft3 in {sum(t['count'] for t in b['pieces']) - n} members")
    print(f"faces per stone: {sum(t['faces'] * t['count'] for t in st) / n:.1f}, of them through passes {sum(t.get('passes', 6) * t['count'] for t in st) / n:.1f}, positioned {sum(t.get('positioned', 0) * t['count'] for t in st) / n:.1f}")
