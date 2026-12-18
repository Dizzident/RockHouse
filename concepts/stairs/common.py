"""Shared kit for the spiral-stair concept studies (Blender, background only).

Scene units are metres; design inputs are feet (F converts).  Local origin = stair centre on the
main-floor level (z 0 = main floor top), +x east, +y north, matching the house plan axes.
Every concept script builds one stair as a list of "steps" (angle span + top height), the neutral
hall context around it (slabs with the round well, gallery tip, bridge, attic floor, walls, windows),
mirrors it to the east side of the hall, audits it (headroom, run, width, clashes) and renders two views.
"""
import json
import math
import sys
import time
from math import cos, sin, radians, pi
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

F = 0.3048
IN = 0.0254
TEX = Path("/games/Projects/RockHouse/out/textures_photo")
OUT = Path("/games/Projects/RockHouse/out/stair_concepts")
STOREY = 14 * F
RISERS = 22                                               # 22 x 7.64 in (194 mm); 21 x 8 in fails headroom at 10.5/turn
RISE = STOREY / RISERS
LV = dict(base=-14 * F, main=0.0, second=14 * F, ceil=24 * F, attic=28 * F, attic_ceil=35.5 * F)
SLAB = 2 * F                                              # floor depth at main and second floor
HALL = dict(x0=38.7, x1=73.3, y0=0.7, y1=49.3)            # feet, house coords
GAL_W = (38.7, 44.7); GAL_TIP = 29.5; BRIDGE = (22.0, 28.0)
OBC = dict(rise_max=0.240, run_min=0.190, width_min=0.860, head_min=1.980)   # ASSUMED OBC 9.8.4.7 values

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "--quick" in ARGS


def arg(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def coll(name):
    sc = bpy.context.scene
    if name not in bpy.data.collections:
        c = bpy.data.collections.new(name); sc.collection.children.link(c)
    return bpy.data.collections[name]


# ------------------------------------------------------------------ materials
MAT = {}


def _bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; MAT[name] = m
    return m, m.node_tree, _bsdf(m)


def photo(name, key, size, rough=None, rough_scale=1.0, bump=0.25, tint=(1, 1, 1), island=True, img_path=None):
    """Box-projected photo texture in world (object) coordinates; size = metres per texture tile.
    Each mesh island gets its own texture offset, so repeated stone pieces don't share a pattern."""
    m, t, b = new_mat(name); N = t.nodes; L = t.links.new
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size,) * 3
    L(tc.outputs["Object"], mp.inputs["Vector"])
    if island:
        geo = N.new("ShaderNodeNewGeometry"); vm = N.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY"
        vm.inputs[1].default_value = (7.31, 3.17, 5.73); L(geo.outputs["Random Per Island"], vm.inputs[0]); L(vm.outputs[0], mp.inputs["Location"])
    def img(path, non_color=False):
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(path), check_existing=True)
        if non_color: n.image.colorspace_settings.name = "Non-Color"
        n.projection = "BOX"; n.projection_blend = 0.3; L(mp.outputs["Vector"], n.inputs["Vector"]); return n
    col = img(img_path or TEX / f"P_{key}.jpg")
    c = col.outputs["Color"]
    if tint != (1, 1, 1):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
        mx.inputs[7].default_value = (*tint, 1); L(c, mx.inputs[6]); c = mx.outputs[2]
    L(c, b.inputs["Base Color"])
    rp = TEX / f"P_{key}_r.jpg"
    if rough is None and rp.exists() and img_path is None:
        r = img(rp, True); mt = N.new("ShaderNodeMath"); mt.operation = "MULTIPLY"; mt.inputs[1].default_value = rough_scale
        L(r.outputs["Color"], mt.inputs[0]); L(mt.outputs[0], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rough if rough is not None else 0.7
    if bump:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.002
        L(col.outputs["Color"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def plain(name, color, rough=0.5, metal=0.0, **kw):
    m, t, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m


def glass(name="glass", tint=(0.93, 0.98, 0.96)):
    """Clear low-iron glass; shadow rays pass (no caustics in Cycles, so glass must not black out the light)."""
    m, t, b = new_mat(name); N = t.nodes; L = t.links.new
    b.inputs["Base Color"].default_value = (*tint, 1); b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.0; b.inputs["IOR"].default_value = 1.5
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    lp = N.new("ShaderNodeLightPath"); tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (*tint, 1)
    mx = N.new("ShaderNodeMixShader"); L(lp.outputs["Is Shadow Ray"], mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs["Surface"])
    return m


def emit(name, color, strength):
    m, t, b = new_mat(name)
    b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = strength
    return m


def clean_sandstone():
    """Joint-free sandstone (a block interior mirrored into a seamless tile), for curved stonework where the
    ashlar joints of the photo would run the wrong way."""
    p = OUT / "tex" / "sandstone_clean.png"
    if p.exists(): return p
    import numpy as np
    im = bpy.data.images.load(str(TEX / "P_sandstone.jpg")); w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    y0, x0 = int(h * 0.62), int(w * 0.655); c = a[y0:y0 + 300, x0:x0 + 300]          # inside one block (rows from bottom)
    tile = np.concatenate([np.concatenate([c, c[:, ::-1]], 1), np.concatenate([c[::-1], c[::-1, ::-1]], 1)], 0)
    p.parent.mkdir(parents=True, exist_ok=True)
    out = bpy.data.images.new("sandstone_clean", 600, 600); out.pixels[:] = tile.ravel(); out.filepath_raw = str(p); out.file_format = "PNG"; out.save()
    return p


def materials():
    photo("granite_tread", "granite_a", 1.1, rough_scale=1.15, bump=0.35, tint=(1.08, 1.08, 1.08))    # flamed light grey
    photo("granite_warm", "granite_b", 1.1, rough_scale=1.1, bump=0.3)
    photo("granite_dark", "granite_d", 0.8, rough_scale=1.1, bump=0.35)
    photo("sandstone_wall", "sandstone", 3.0, rough=0.85, bump=0.15, island=False)
    photo("sandstone", "sandstone", 1.2, rough=0.8, bump=0.2, img_path=clean_sandstone())
    photo("flags", "flags", 1.82, bump=0.2, island=False)
    photo("oak_floor", "oak_floor", 2.6, bump=0.05, island=False)
    plain("plaster", (0.80, 0.78, 0.74), 0.9)
    plain("ceiling", (0.86, 0.85, 0.82), 0.9)
    plain("bronze", (0.46, 0.31, 0.18), 0.34, 1.0)
    plain("bronze_dark", (0.30, 0.20, 0.12), 0.45, 1.0)
    plain("stainless", (0.80, 0.80, 0.80), 0.18, 1.0)
    plain("carborundum", (0.07, 0.07, 0.075), 0.95)
    plain("frame", (0.25, 0.18, 0.12), 0.4, 1.0)
    glass()
    emit("sky", (0.80, 0.88, 1.0), 1.0)
    emit("oculus", (1.0, 0.97, 0.92), 3.0)


# ------------------------------------------------------------------ mesh kit
class Acc:
    """Collects geometry per (group, material) so each group becomes a few objects (for clash audits)."""
    def __init__(s): s.d = {}
    def add(s, group, mat, vf):
        v, f = vf; e = s.d.setdefault((group, mat), ([], [])); o = len(e[0]); e[0].extend(v); e[1].extend([[i + o for i in q] for q in f])
    def build(s, collection="stair"):
        objs = []
        for (g, m), (v, f) in s.d.items():
            me = bpy.data.meshes.new(f"{g}.{m}"); me.from_pydata([tuple(p) for p in v], [], f); me.validate(clean_customdata=False)
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(f"{g}.{m}", me); ob.data.materials.append(MAT[m]); ob["group"] = g
            coll(collection).objects.link(ob); objs.append(ob)
        s.d = {}
        return objs


def closed_grid(A, B, wrap_u=False):
    """Closed solid between two nu x nv point grids A (one skin) and B (the opposite skin)."""
    nu, nv = len(A), len(A[0]); V = [p for row in A for p in row] + [p for row in B for p in row]; off = nu * nv
    ia = lambda i, j: (i % nu) * nv + j; ib = lambda i, j: off + (i % nu) * nv + j
    Fc = []; iu = nu if wrap_u else nu - 1
    for i in range(iu):
        for j in range(nv - 1):
            Fc.append([ia(i, j), ia(i + 1, j), ia(i + 1, j + 1), ia(i, j + 1)])
            Fc.append([ib(i, j), ib(i, j + 1), ib(i + 1, j + 1), ib(i + 1, j)])
        for j in (0, nv - 1):
            Fc.append([ia(i, j), ib(i, j), ib(i + 1, j), ia(i + 1, j)])
    if not wrap_u:
        for i in (0, nu - 1):
            for j in range(nv - 1):
                Fc.append([ia(i, j), ia(i, j + 1), ib(i, j + 1), ib(i, j)])
    return V, Fc


def box(x0, y0, z0, x1, y1, z1):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    return V, [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]


def obox(p0, p1, w, z0, z1, side=0.0):
    """Box along the plan segment p0->p1, width w across it (centred, or offset by side*w/2), z0..z1."""
    d = Vector((p1[0] - p0[0], p1[1] - p0[1])); n = Vector((-d.y, d.x)).normalized() * (w / 2)
    o = n * side; a, b = Vector(p0[:2]) + o, Vector(p1[:2]) + o
    q = [a - n, b - n, b + n, a + n]
    V = [(p.x, p.y, z) for z in (z0, z1) for p in q]
    return V, [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]


def lathe(profile, n=48, cx=0.0, cy=0.0):
    """Solid of revolution of a (r, z) profile running from the axis (r=0) at the bottom to the axis at the top."""
    V, Fc, rings = [], [], []
    for r, z in profile:
        if r <= 1e-9: rings.append([len(V)]); V.append((cx, cy, z))
        else:
            rings.append(list(range(len(V), len(V) + n))); V.extend((cx + r * cos(2 * pi * k / n), cy + r * sin(2 * pi * k / n), z) for k in range(n))
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1: continue
        if len(a) == 1: Fc.extend([[a[0], b[k], b[(k + 1) % n]] for k in range(n)])
        elif len(b) == 1: Fc.extend([[a[k], a[(k + 1) % n], b[0]] for k in range(n)])
        else: Fc.extend([[a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]] for k in range(n)])
    return V, Fc


def cyl(cx, cy, z0, z1, r, n=32, chamfer=0.0):
    c = min(chamfer, r * 0.3, (z1 - z0) * 0.3)
    if c: return lathe([(0, z0), (r - c, z0), (r, z0 + c), (r, z1 - c), (r - c, z1), (0, z1)], n, cx, cy)
    return lathe([(0, z0), (r, z0), (r, z1), (0, z1)], n, cx, cy)


def angles(a0, a1, step_deg=2.0):
    n = max(1, int(math.ceil(abs(a1 - a0) / radians(step_deg))))
    return [a0 + (a1 - a0) * k / n for k in range(n + 1)]


def sector(r_list, a0, a1, top, bot, step_deg=2.0):
    """Annular-sector solid; top(r, a) and bot(r, a) give the surfaces."""
    As = angles(a0, a1, step_deg)
    A = [[(r * cos(a), r * sin(a), top(r, a)) for r in r_list] for a in As]
    B = [[(r * cos(a), r * sin(a), bot(r, a)) for r in r_list] for a in As]
    return closed_grid(A, B)


def ribbon(r0, r1, a0, a1, zb, zt, step_deg=2.0, wrap=False):
    """Cylindrical band between radii r0..r1, bottom zb(a), top zt(a) (helical guards, stringers, rings)."""
    As = angles(a0, a1, step_deg)
    if wrap: As = As[:-1]
    A = [[(r0 * cos(a), r0 * sin(a), zb(a)), (r0 * cos(a), r0 * sin(a), zt(a))] for a in As]
    B = [[(r1 * cos(a), r1 * sin(a), zb(a)), (r1 * cos(a), r1 * sin(a), zt(a))] for a in As]
    return closed_grid(A, B, wrap_u=wrap)


def tube(P, r, m=12, cap=True):
    """Round bar swept along a polyline."""
    P = [Vector(p) for p in P]; V, Fc = [], []
    for k, p in enumerate(P):
        t = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        n1 = t.cross(up).normalized(); n2 = n1.cross(t)
        V.extend(tuple(p + r * (cos(2 * pi * j / m) * n1 + sin(2 * pi * j / m) * n2)) for j in range(m))
    for k in range(len(P) - 1):
        a, b = k * m, (k + 1) * m
        Fc.extend([[a + j, a + (j + 1) % m, b + (j + 1) % m, b + j] for j in range(m)])
    if cap:
        Fc.append(list(range(m))[::-1]); Fc.append(list(range((len(P) - 1) * m, len(P) * m)))
    return V, Fc


def helix_pts(r, a0, a1, z, step_deg=2.0):
    return [(r * cos(a), r * sin(a), z(a)) for a in angles(a0, a1, step_deg)]


# ------------------------------------------------------------------ stair bookkeeping
class Steps:
    """Ordered list of steps: dict(a0, a1, z, kind) with a0 = nosing angle, ascending with increasing angle."""
    def __init__(s): s.L = []
    def add(s, a0, a1, z, kind="tread"): s.L.append(dict(a0=a0, a1=a1, z=z, kind=kind)); s._pts = None
    def pts(s):
        """Pitch-line vertices: every nosing; across a landing the line stays flat, then ramps over the last
        tread-width so it meets the next nosing without a jump (guards and stringers stay continuous)."""
        if getattr(s, "_pts", None) is None:
            P = []
            for k, st in enumerate(s.L):
                P.append((st["a0"], st["z"]))
                if st["kind"] in ("landing", "base", "top"):
                    nxt = s.L[k + 1]["a1"] - s.L[k + 1]["a0"] if k + 1 < len(s.L) else 0.0
                    P.append((st["a1"] - nxt, st["z"]))
            s._pts = P
        return s._pts
    def nosing_z(s, a):
        P = s.pts()
        if a <= P[0][0]: return P[0][1] - (P[0][0] - a) / (s.L[0]["a1"] - s.L[0]["a0"]) * RISE * (s.L[0]["kind"] == "tread")
        for (x0, z0), (x1, z1) in zip(P, P[1:]):
            if a <= x1: return z0 + (z1 - z0) * (a - x0) / max(1e-9, x1 - x0)
        return P[-1][1]
    def smooth_z(s, w=radians(6)):
        def f(a):
            k = 9; return sum(s.nosing_z(a + w * (i / (k - 1) * 2 - 1)) for i in range(k)) / k
        return f
    def guard_spans(s, kinds=("approach", "floor", "landing", "top", "base"), pad=0.0):
        """Angle ranges for a continuous outer guard, interrupted where you step off at each floor."""
        spans = []; f = s.L[0]; start = f["a0"] - (f["a1"] - f["a0"]) if f["kind"] == "tread" else f["a0"]
        for st in s.L:
            if st["kind"] in kinds:
                if st["a0"] - pad > start + radians(3): spans.append((start, st["a0"] - pad))
                start = st["a1"] + pad
        return spans


def uniform_steps(per_turn, land, land_level=2, approach=1):
    """Uniform treads from the basement floor to the attic (RISERS per storey); the floor-level tread of
    land_level (1 main, 2 second, 3 attic) is centred on `land`; `approach` treads before each floor-level
    tread are also open to the floor (wider step-off)."""
    th = 2 * pi / per_turn; st = Steps(); n_total = 3 * RISERS
    phi0 = land - th / 2 - (land_level * RISERS - 1) * th
    for i in range(1, n_total + 1):
        a0 = phi0 + (i - 1) * th; z = LV["base"] + i * RISE; k = i % RISERS
        kind = "top" if i == n_total else ("floor" if k == 0 else ("approach" if k >= RISERS - approach else "tread"))
        st.add(a0, a0 + th, z, kind)
    return st


def gaps_for(steps, da, pad=radians(2)):
    """Step-off openings in the well guards at main / second / attic: from the first approach tread to the floor tread."""
    out, cur = {}, None; lv = iter(("main", "second", "attic"))
    for s in steps.L:
        if s["kind"] in ("approach",) and cur is None: cur = s["a0"]
        if s["kind"] in ("floor", "top", "landing"):
            out[next(lv)] = ((cur if cur is not None else s["a0"]) - pad, s["a1"] + da + pad); cur = None
    return out


def inlays(acc, a0, z, r0, r1, offs=(0.030, 0.062), w=0.012, mat="bronze", group="inlays", depth=0.004, proud=0.0012):
    """Anti-slip inlay strips parallel to the nosing edge (the radial line at angle a0)."""
    u = (cos(a0), sin(a0)); t = (-sin(a0), cos(a0))
    for d in offs:
        p0 = (r0 * u[0] + d * t[0], r0 * u[1] + d * t[1]); p1 = (r1 * u[0] + d * t[0], r1 * u[1] + d * t[1])
        acc.add(group, mat, obox(p0, p1, w, z - depth, z + proud))


# ------------------------------------------------------------------ context
class Site:
    """Places the stair in hall coordinates. cx, cy in feet (house coords), r_open = well radius (m),
    gaps = {"main"|"second"|"attic": (a0, a1)} step-off openings (rad) in the well guards."""
    def __init__(s, cx, cy, r_open, gaps):
        s.cx, s.cy, s.r, s.gaps = cx, cy, r_open, gaps
        s.mx = (56.0 - cx) * F                        # hall centre line (mirror plane), local x
    def x(s, xf): return (xf - s.cx) * F
    def y(s, yf): return (yf - s.cy) * F
    def in_gallery(s, px, py):
        return (s.x(GAL_W[0]) <= px <= s.x(GAL_W[1]) and py <= s.y(GAL_TIP)) or \
            (s.x(GAL_W[1]) <= px <= s.x(112 - GAL_W[1]) and s.y(BRIDGE[0]) <= py <= s.y(BRIDGE[1]))


def _cutter(name, r, z0, z1, x=0.0):
    me = bpy.data.meshes.new(name); V, Fc = cyl(x, 0, z0, z1, r, 128); me.from_pydata(V, [], Fc)
    ob = bpy.data.objects.new(name, me); coll("cutters").objects.link(ob); ob.hide_render = True; ob.hide_viewport = True
    return ob


def _slab(name, mat, x0, y0, z0, x1, y1, z1, holes=(), group="context"):
    me = bpy.data.meshes.new(name); V, Fc = box(x0, y0, z0, x1, y1, z1); me.from_pydata(V, [], Fc)
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(MAT[mat]); ob["group"] = group; coll("context").objects.link(ob)
    for h in holes:
        md = ob.modifiers.new("hole", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = h; md.solver = "EXACT"
    return ob


def guard_ring(acc, r, a_ranges, z, h=1.07, group="guard_floor"):
    """Glass guard around a floor well (on the slab edge) with a bronze cap rail; a_ranges = list of (a0, a1)."""
    for a0, a1 in a_ranges:
        acc.add(group, "glass", ribbon(r, r + 0.012, a0, a1, lambda a: z, lambda a: z + h))
        acc.add(group, "bronze", ribbon(r - 0.012, r + 0.024, a0, a1, lambda a: z - 0.0, lambda a: z + 0.05))       # base shoe
        acc.add(group + "_rail", "bronze", tube(helix_pts(r + 0.006, a0, a1, lambda a: z + h + 0.022), 0.022))


def ranges_where(pred, a_from=-pi, a_to=pi, step=radians(1)):
    out, cur = [], None; n = int((a_to - a_from) / step)
    for k in range(n + 1):
        a = a_from + k * step; ok = pred(a)
        if ok and cur is None: cur = a
        if (not ok or k == n) and cur is not None: out.append((cur, a - (step if not ok else 0))); cur = None
    return out


def subtract_range(ranges, g0, g1):
    out = []
    for a0, a1 in ranges:
        if g1 <= a0 or g0 >= a1: out.append((a0, a1)); continue
        if g0 > a0: out.append((a0, g0))
        if g1 < a1: out.append((g1, a1))
    return [r for r in out if r[1] - r[0] > radians(2)]


def build_context(S, floor_guards=True, eye_light=True):
    """Neutral hall slice around the stair (and the mirrored east well)."""
    r = S.r; X, Y = S.x, S.y; acc = Acc(); mxx = 2 * S.mx              # mirror stair centre at x = 2*mx
    hx0, hx1, hy0, hy1 = X(HALL["x0"]), X(HALL["x1"]), Y(HALL["y0"]), Y(HALL["y1"])
    base, ceil, att, attc = LV["base"], LV["ceil"], LV["attic"], LV["attic_ceil"]
    # wells: main floor, second-floor gallery tip, hall ceiling / attic floor (both stairs)
    cuts = [_cutter("cut_w", r, -20, 30), _cutter("cut_e", r, -20, 30, mxx)]
    _slab("basement_floor", "flags", hx0 - 1, hy0 - 1, base - 0.3, hx1 + 1, hy1 + 1, base)
    def layered(name, top_mat, x0, y0, z0, x1, y1, z1, fin=0.03):       # finish layer on top, plaster underneath
        _slab(name, top_mat, x0, y0, z1 - fin, x1, y1, z1, cuts); _slab(name + "_body", "ceiling", x0, y0, z0, x1, y1, z1 - fin, cuts)
    layered("main_floor", "flags", hx0, hy0, -SLAB, hx1, hy1, 0.0)
    zs = LV["second"]
    layered("gallery_w", "oak_floor", X(GAL_W[0]), hy0, zs - SLAB, X(GAL_W[1]), Y(GAL_TIP), zs)
    layered("gallery_e", "oak_floor", X(112 - GAL_W[1]), hy0, zs - SLAB, X(112 - GAL_W[0]), Y(GAL_TIP), zs)
    layered("bridge", "oak_floor", X(GAL_W[1]), Y(BRIDGE[0]), zs - SLAB, X(112 - GAL_W[1]), Y(BRIDGE[1]), zs)
    layered("attic_floor", "oak_floor", hx0, hy0, ceil, hx1, hy1, att)
    _slab("attic_ceiling", "ceiling", hx0 - 1, hy0 - 1, attc, hx1 + 1, hy1 + 1, attc + 0.3)
    # walls: west cross wall in sandstone, others plaster; north wall with entry glazing; south wall glazed to the view
    W = 0.45; zlo, zhi = base - 0.3, attc + 0.3
    acc.add("walls", "sandstone_wall", box(hx0 - W, hy0 - W, zlo, hx0, hy1 + W, zhi))
    acc.add("walls", "sandstone_wall", box(hx1, hy0 - W, zlo, hx1 + W, hy1 + W, zhi))
    # north wall: openings for a 24 ft glazed entry screen around the door axis (x 56) and two tall side lights
    ox = [(X(50.0), X(62.0), 0.0, ceil - 0.6)]
    def wall_with_openings(y0, y1, opens, mat):
        xs = sorted({hx0, hx1} | {o[0] for o in opens} | {o[1] for o in opens})
        for a, b in zip(xs, xs[1:]):
            o = next((o for o in opens if o[0] <= a + 1e-6 and b <= o[1] + 1e-6), None)
            if not o: acc.add("walls", mat, box(a, y0, zlo, b, y1, zhi)); continue
            acc.add("walls", mat, box(a, y0, zlo, b, y1, o[2])); acc.add("walls", mat, box(a, y0, o[3], b, y1, zhi))
            acc.add("windows", "glass", box(a, y0 + (y1 - y0) / 2 - 0.006, o[2], b, y0 + (y1 - y0) / 2 + 0.006, o[3]))
            acc.add("windows", "sky", box(a - 0.5, y1 + 2.5, o[2] - 1, b + 0.5, y1 + 2.6, o[3] + 1) if y0 > 0 else box(a - 0.5, y0 - 2.6, o[2] - 1, b + 0.5, y0 - 2.5, o[3] + 1))
            n = max(1, int(round((b - a) / 1.0)))                     # bronze mullions + transoms
            for k in range(n + 1):
                xm = a + (b - a) * k / n; acc.add("windows", "frame", box(xm - 0.03, y0 + 0.05, o[2], xm + 0.03, y1 - 0.05, o[3]))
            for zt in (o[2], (o[2] + o[3]) / 2, o[3]):
                acc.add("windows", "frame", box(a, y0 + 0.05, zt - 0.03, b, y1 - 0.05, zt + 0.03))
    wall_with_openings(hy1, hy1 + W, ox, "plaster")
    wall_with_openings(hy0 - W, hy0, [(X(42.0), X(70.0), 1.0, ceil - 0.6)], "plaster")
    # attic: rec-room floor on top, attic windows (dormers) for a little daylight
    for xx in (X(45), X(67)):
        acc.add("windows", "sky", box(xx - 1.2, hy0 - 0.6, att + 0.6, xx + 1.2, hy0 - 0.5, attc - 0.3))
    acc.add("walls", "plaster", box(hx0, hy0 - W, att + 0.0, hx1, hy0, att + 0.6))
    # gallery/bridge guards (glass with bronze rail) along open edges
    zg = LV["second"]
    def edge_guard(p0, p1):
        """Straight deck-edge guard, clipped where it would cross either well (the well's ring guard takes over)."""
        P0, P1 = Vector(p0), Vector(p1); L = (P1 - P0).length; ts = [k / 400 for k in range(401)]
        inside = [any(((P0 + (P1 - P0) * t) - Vector((c, 0))).length < r + 0.04 for c in (0.0, mxx)) for t in ts]
        runs, cur = [], None
        for t, ins in zip(ts, inside):
            if not ins and cur is None: cur = t
            if (ins or t == 1.0) and cur is not None:
                if (t - cur) * L > 0.05: runs.append((cur, t))
                cur = None
        for t0, t1 in runs:
            q0, q1 = P0 + (P1 - P0) * t0, P0 + (P1 - P0) * t1
            acc.add("guard_edges", "glass", obox(q0, q1, 0.012, zg, zg + 1.07)); acc.add("guard_edges", "bronze", obox(q0, q1, 0.05, zg + 1.07, zg + 1.11))
    gx1 = X(GAL_W[1]); yt = Y(GAL_TIP); yb0, yb1 = Y(BRIDGE[0]), Y(BRIDGE[1])
    ycut = -math.sqrt(max(0.0, r * r - gx1 * gx1)) if abs(gx1) < r else yt
    for sx in (1, -1):                                             # west gallery, then east (mirrored)
        f = (lambda p: p) if sx == 1 else (lambda p: (mxx - p[0], p[1]))
        edge_guard(f((gx1 + 0.03, hy0)), f((gx1 + 0.03, yb0)))
        if ycut - 0.02 > yb1: edge_guard(f((gx1 + 0.03, yb1)), f((gx1 + 0.03, min(ycut, yt) - 0.02)))
    edge_guard((gx1, yb0 + 0.03), (mxx - gx1, yb0 + 0.03)); edge_guard((gx1, yb1 - 0.03), (mxx - gx1, yb1 - 0.03))
    # floor-well guards (west well; the east well gets the mirrored copy)
    def cut(ranges, lvl):
        g0, g1 = S.gaps[lvl]
        for k in (-2, -1, 0, 1, 2): ranges = subtract_range(ranges, g0 + 2 * pi * k, g1 + 2 * pi * k)
        return ranges
    if floor_guards:
        guard_ring(acc, r + 0.05, cut([(-pi, pi)], "main"), 0.0)
        guard_ring(acc, r + 0.05, cut([(-pi, pi)], "attic"), att)
        gal = ranges_where(lambda a: S.in_gallery((r + 0.2) * cos(a), (r + 0.2) * sin(a)))
        guard_ring(acc, r + 0.05, cut(gal, "second"), zg)
        # well lining through the 4 ft hall ceiling / attic floor sandwich
    acc.add("lining", "sandstone", ribbon(r - 0.025, r + 0.01, 0, 2 * pi, lambda a: ceil - 0.08, lambda a: att - 0.002, 3, wrap=True))
    acc.add("lining", "sandstone", ribbon(r - 0.025, r + 0.01, 0, 2 * pi, lambda a: -SLAB - 0.08, lambda a: -0.002, 3, wrap=True))
    objs = acc.build("context")
    # lights: daylight through the glazing, hall downlights, attic, basement, oculus over the stair
    def area(name, loc, size, power, rot=(0, 0, 0), color=(1, 0.96, 0.9), shape="RECTANGLE"):
        ld = bpy.data.lights.new(name, "AREA"); ld.energy = power; ld.color = color; ld.shape = shape
        ld.size = size[0]; ld.size_y = size[1] if len(size) > 1 else size[0]
        ob = bpy.data.objects.new(name, ld); ob.location = loc; ob.rotation_euler = rot; coll("lights").objects.link(ob); return ob
    area("north_day", (X(56), hy1 + 2.0, 3.5), (3.6, 7.0), 2500, (radians(90), 0, radians(180)), (0.85, 0.9, 1.0))
    area("south_day", (X(56), hy0 - 2.0, 3.8), (8.5, 6.5), 5000, (radians(90), 0, 0), (1.0, 0.93, 0.82))
    for xx in (X(48), X(56), X(64)):
        for yy in (Y(12), Y(26), Y(40)):
            area("hall_down", (xx, yy, ceil - 0.15), (0.6,), 40, (0, 0, 0), (1, 0.85, 0.68))
    for xx in (X(44), X(56), X(68)):
        area("attic", (xx, Y(25), attc - 0.1), (2.5, 6.0), 220, (0, 0, 0), (1, 0.9, 0.78))
    for xx in (X(44), X(56), X(68)):
        area("basement", (xx, Y(30), -SLAB - 0.1), (2.0, 4.0), 160, (0, 0, 0), (1, 0.88, 0.72))
    if eye_light:
        for cx in (0.0, mxx):
            ob = area("oculus", (cx, 0, attc - 0.02), (1.1,), 250, (0, 0, 0), (0.95, 0.97, 1.0), "DISK")
            me = bpy.data.meshes.new("oculus"); V, Fc = cyl(cx, 0, attc - 0.01, attc + 0.0, 0.6, 48); me.from_pydata(V, [], Fc)
            o = bpy.data.objects.new("oculus", me); o.data.materials.append(MAT["oculus"]); coll("context").objects.link(o)
    return objs


def mirror_stair(S):
    """Linked mirrored copy of everything in the 'stair' collection at the east position."""
    M = Matrix.Translation((2 * S.mx, 0, 0)) @ Matrix.Scale(-1, 4, (1, 0, 0))
    for ob in list(coll("stair").objects):
        c = ob.copy(); c.matrix_world = M @ ob.matrix_world; coll("stair_east").objects.link(c)


# ------------------------------------------------------------------ audit
def audit(name, steps, inner_r, outer_r, clear_inner, clear_outer, notes, skip_pairs=()):
    """Headroom by ray casts over the walking width, run at 300 mm from the narrow edge, clear width,
    and triangle clashes between groups that are not meant to touch."""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); sc.frame_set(0)
    tr = [s for s in steps.L if s["kind"] == "tread"]
    risers = [b["z"] - a["z"] for a, b in zip(steps.L, steps.L[1:])]
    th = tr[len(tr) // 2]; dth = th["a1"] - th["a0"]
    run300 = (clear_inner + 0.300) * dth; run_mid = (clear_inner + clear_outer) / 2 * dth
    # headroom: from each tread's nosing line upward, at several radii across the clear width
    stair_objs = [o for o in coll("stair").objects] + [o for o in coll("context").objects if o.type == "MESH"]
    head_walk, head_all, worst = 9.9, 9.9, None
    for st in steps.L:
        if st["kind"] not in ("tread", "floor", "landing"): continue
        for rr in [clear_inner + 0.05, clear_inner + 0.3, (clear_inner + clear_outer) / 2, clear_outer - 0.05]:
            for f in (0.15, 0.5, 0.85):
                a = st["a0"] + f * (st["a1"] - st["a0"]); o = Vector((rr * cos(a), rr * sin(a), st["z"] + 0.005))
                hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, o, Vector((0, 0, 1)), distance=4.0)
                h = (loc.z - steps.nosing_z(a)) if hit else 4.0                  # measured from the pitch line
                if ob is not None and ".glass" in ob.name: continue
                if abs(rr - (clear_inner + 0.3)) < 1e-6 and h < head_walk: head_walk = h
                if h < head_all: head_all, worst = h, (round(st["z"] / F, 2), round(rr, 3), ob.name if hit else None)
    # clashes between groups
    groups = {}
    for ob in coll("stair").objects:
        groups.setdefault(ob["group"], []).append(ob)
    for ob in coll("context").objects:
        if ob.type == "MESH" and "group" in ob.keys(): groups.setdefault(ob["group"], []).append(ob)
    stair_groups = {ob["group"] for ob in coll("stair").objects}
    trees = {g: [(o.name, BVHTree.FromObject(o, dg)) for o in obs] for g, obs in groups.items()}
    clashes = {}
    gl = sorted(trees)
    for i, a in enumerate(gl):
        for b in gl[i + 1:]:
            if a not in stair_groups and b not in stair_groups: continue
            if (a, b) in skip_pairs or (b, a) in skip_pairs: continue
            for na, ta in trees[a]:
                for nb, tb in trees[b]:
                    ov = ta.overlap(tb)
                    if ov:
                        oa = bpy.data.objects[na]; pa = oa.data.polygons[ov[0][0]].center if not oa.modifiers else None
                        clashes[f"{na} x {nb}"] = [len(ov), [round(v, 3) for v in pa] if pa else None]
    rep = dict(concept=name, riser_mm=round(1000 * max(risers), 1), risers_total=len(steps.L), treads_per_turn=round(2 * pi / dth, 2),
               run_at_300mm_mm=round(1000 * run300, 0), run_mid_width_mm=round(1000 * run_mid, 0),
               clear_width_mm=round(1000 * (clear_outer - clear_inner), 0), headroom_walkline_mm=round(1000 * head_walk, 0),
               headroom_min_mm=round(1000 * head_all, 0), headroom_worst_at=worst, clashes=clashes,
               obc_pass=dict(rise=max(risers) <= OBC["rise_max"] + 1e-6, run=run300 >= OBC["run_min"], width=clear_outer - clear_inner >= OBC["width_min"],
                             headroom=head_walk >= OBC["head_min"]), **notes)
    OUT.mkdir(parents=True, exist_ok=True); (OUT / f"{name}_audit.json").write_text(json.dumps(rep, indent=1))
    print("AUDIT", json.dumps(rep, indent=1))
    return rep


# ------------------------------------------------------------------ render
def setup_render():
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; c = sc.cycles
    pr = bpy.context.preferences.addons["cycles"].preferences; dev = None
    for t in ("OPTIX", "CUDA"):
        try:
            pr.compute_device_type = t; pr.get_devices()
            if any(d.type == t for d in pr.devices): dev = t; break
        except TypeError: pass
    if dev:
        for d in pr.devices: d.use = d.type == dev
        c.device = "GPU"
    c.samples = 24 if QUICK else 512; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.01 if not QUICK else 0.08
    c.use_denoising = True; c.denoiser = "OPTIX" if dev == "OPTIX" else "OPENIMAGEDENOISE"
    c.max_bounces = 10; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transmission_bounces = 12; c.transparent_max_bounces = 16
    c.sample_clamp_indirect = 6; c.caustics_reflective = c.caustics_refractive = False
    r = sc.render; r.resolution_x, r.resolution_y = (800, 450) if QUICK else (1600, 900); r.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.0
    w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.55, 0.62, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.15; sc.world = w
    print("render device", dev)


def camera(loc, target, lens=18, shift_y=0.0):
    sc = bpy.context.scene
    if "cam" not in bpy.data.objects:
        cd = bpy.data.cameras.new("cam"); cd.clip_start = 0.05; cd.clip_end = 200; ob = bpy.data.objects.new("cam", cd); sc.collection.objects.link(ob); sc.camera = ob
    ob = bpy.data.objects["cam"]; ob.data.lens = lens; ob.data.shift_y = shift_y; ob.location = loc
    d = Vector(target) - Vector(loc); ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def render(name, view, loc, target, lens=18, shift_y=0.0, exposure=0.0):
    want = arg("--view", "all")
    if want not in ("all", view): return
    camera(loc, target, lens, shift_y); sc = bpy.context.scene; sc.view_settings.exposure = exposure
    p = OUT / f"{name}_{view}{'_quick' if QUICK else ''}.png"; sc.render.filepath = str(p); t = time.time()
    bpy.ops.render.render(write_still=True); print(f"RENDERED {p} in {time.time() - t:.1f}s")


def views(name, S, hero=((4.3, 4.1), (-0.3, -0.5, 3.8), 15), exposure=-0.6):
    """The two standard views: from the entry floor near the front door at 5.5 ft eye height looking up, and
    from the west gallery (south of the stair) at 5.5 ft above the gallery looking north at the step-off."""
    (hx, hy), tgt, lens = hero
    render(name, "hero", (hx, hy, 5.5 * F), tgt, lens, exposure=exposure)
    zs = LV["second"]
    render(name, "gallery", (S.x(40.6), S.y(22.5), zs + 5.5 * F), (S.x(44.0) * 0.5, 0.0, zs + 1.0), 16, exposure=exposure)


def save(name):
    if "--save" in ARGS:
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{name}.blend"), compress=True)
