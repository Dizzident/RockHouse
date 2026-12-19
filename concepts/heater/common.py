"""Shared kit for the masonry-heater concept studies (Blender, background only). Nothing here touches the house model.

    blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater/a_chimney_mass.py -- [--quick] [--view hall|detail|rec|roof] [--save]

Each concept script opens the built house (out/rockhouse.blend: the real hall with its bare ashlar, gallery, glass and light), clears the hall's
seating, builds one heater on the west cross wall with its chimney through the rec room to a stack astride the ridge, sets new seating facing
it, and renders. Design inputs are feet in house coordinates (x east, y north, z up; hall face of the west cross wall x = 38, main floor z = 0);
Blender is metres. Stones are separate mesh islands (the house's photo ashlar takes its own patch of texture per island) over a mortar core,
so the joints are real. Quantities are tallied from the design envelopes, not from the rendered skin."""
import json
import math
import sys
import time
from math import cos, sin, pi
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import sizing as SZ                                                          # noqa: E402

F = 0.3048
OUT = Path("/games/Projects/RockHouse/out/heater_concepts"); TEX = Path("/games/Projects/RockHouse/out/textures_photo")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; QUICK = "--quick" in ARGS
W0, CEIL, DECK0, DECK1, ATTIC = 38.0, 24.0, 12.1, 14.0, 28.0                # cross-wall face, hall ceiling, gallery deck soffit / floor, attic floor
J = .03                                                                    # joint between dressed faces (3/8 in), as the hall's bare stone


def arg(n, d=None): return ARGS[ARGS.index(n) + 1] if n in ARGS else d


# ------------------------------------------------------------------ materials (the house's own where there is one)
MAT = {}


def _m(name):
    m = bpy.data.materials.get(name)
    if m is None: m = bpy.data.materials.new(name); m.use_nodes = True
    MAT[name] = m; return m


def photo(name, key, size, tint=(1, 1, 1), rough=.5, gamma=1.0, rough_img=False, bump=.15, coat=0.0, spec=.5):
    """Box-projected photo texture, a random patch per stone (mesh island); tint and gamma darken a grey granite into black diabase."""
    m = bpy.data.materials.new(name); m.use_nodes = True; MAT[name] = m; t = m.node_tree; N = t.nodes; L = t.links.new; b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size,) * 3; L(tc.outputs["Object"], mp.inputs["Vector"])
    geo = N.new("ShaderNodeNewGeometry"); vm = N.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY"; vm.inputs[1].default_value = (7.31, 3.17, 5.73); L(geo.outputs["Random Per Island"], vm.inputs[0]); L(vm.outputs[0], mp.inputs["Location"])
    im = N.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(str(TEX / f"P_{key}.jpg"), check_existing=True); im.projection = "BOX"; im.projection_blend = .25; L(mp.outputs["Vector"], im.inputs["Vector"])
    c = im.outputs["Color"]
    if gamma != 1.0: g = N.new("ShaderNodeGamma"); g.inputs[1].default_value = gamma; L(c, g.inputs[0]); c = g.outputs[0]
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0; mx.inputs[7].default_value = (*tint, 1); L(c, mx.inputs[6]); L(mx.outputs[2], b.inputs["Base Color"])
    if rough_img:
        r = N.new("ShaderNodeTexImage"); r.image = bpy.data.images.load(str(TEX / f"P_{key}_r.jpg"), check_existing=True); r.image.colorspace_settings.name = "Non-Color"; r.projection = "BOX"; L(mp.outputs["Vector"], r.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs[3].default_value = rough * .6; mr.inputs[4].default_value = rough * 1.4; L(r.outputs["Color"], mr.inputs[0]); L(mr.outputs[0], b.inputs["Roughness"])
    else: b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    if coat: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .03
    if bump: bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .002; L(im.outputs["Color"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def brick(name, c1, c2, mortar, w=.23, h=.065, rough=.85):
    """Firebrick: 9 x 2.5 in faces (metres) on a buff ground, soot-dark toward the top of the firebox."""
    m = bpy.data.materials.new(name); m.use_nodes = True; MAT[name] = m; t = m.node_tree; N = t.nodes; L = t.links.new; b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sx.inputs[0]); ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L(sx.outputs[0], ad.inputs[0]); L(sx.outputs[1], ad.inputs[1])
    cb = N.new("ShaderNodeCombineXYZ"); L(ad.outputs[0], cb.inputs[0]); L(sx.outputs[2], cb.inputs[1])
    br = N.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = w; br.inputs["Row Height"].default_value = h; br.inputs["Mortar Size"].default_value = .003
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c2, 1); br.inputs["Mortar"].default_value = (*mortar, 1); L(cb.outputs[0], br.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 30.0; L(tc.outputs["Object"], nz.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = .35; L(br.outputs["Color"], mx.inputs[6]); L(nz.outputs["Color"], mx.inputs[7])
    L(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .3; L(br.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def emit(name, color, strength, soft=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; MAT[name] = m; t = m.node_tree; N = t.nodes; L = t.links.new; b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = strength
    if soft:                                                                 # flame: fades at grazing angles, so the tongues read soft
        out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .45; tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
        L(lw.outputs["Facing"], mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs["Surface"])
    return m


def plain(name, color, rough=.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; MAT[name] = m; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; return m


def materials():
    for n in ("ashlar", "mortar", "sandstone", "flags", "glass", "black_steel", "brushed_steel", "fabric", "linen", "leather", "rug", "rug_grey", "wood_x", "wood_y", "oak_x", "oak_y", "lamp", "brass", "granite", "granite_roof", "drywall", "oak_floor", "book1", "book2", "book3", "cabinet", "counter"):
        if bpy.data.materials.get(n): MAT[n] = bpy.data.materials[n]
    photo("black_polished", "granite_d", .9, (.16, .16, .17), .06, 1.9, bump=0.0, coat=.0, spec=.6)       # quartz-free black diabase, polished: reflects the room
    photo("black_honed", "granite_d", .9, (.17, .17, .18), .42, 1.9, bump=.08)                          # same stone, honed: soft sheen, dark charcoal
    photo("black_flamed", "granite_d", .9, (.22, .22, .23), .75, 1.6, bump=.4)                          # flamed: grey-black, for the hearth floor and treads
    photo("soapstone", "counter", 1.2, (.42, .47, .45), .38, 1.25, bump=.05)                            # grey-green Finnish soapstone (vuolukivi), honed
    if "ashlar" not in MAT: photo("ashlar", "ashlar", 3.0, rough=.8, rough_img=True)
    if "mortar" not in MAT: plain("mortar", (.27, .24, .2), .95)
    brick("firebrick", (.46, .33, .22), (.40, .28, .18), (.52, .46, .38)); plain("mortar_dark", (.045, .043, .042), .9)
    emit("fire", (1.0, .26, .03), 1.5, soft=True); emit("fire_core", (1.0, .46, .09), 2.6, soft=True); emit("ember", (1.0, .28, .05), 6)
    plain("char", (.025, .02, .018), .9); plain("log", (.20, .13, .08), .8); plain("bark", (.09, .065, .05), .9)
    if "glass" not in MAT: plain("glass", (.9, .95, .95), 0.0)


# ------------------------------------------------------------------ geometry (feet), collected per material, one object each
def sub(b, h):
    """Box b minus box h: up to six boxes (axis aligned, (x0, y0, z0, x1, y1, z1))."""
    if not all(b[i] < h[i + 3] - 1e-6 and h[i] < b[i + 3] - 1e-6 for i in range(3)): return [b]
    x0, y0, z0, x1, y1, z1 = b; out = []
    if x0 < h[0]: out.append((x0, y0, z0, h[0], y1, z1)); x0 = h[0]
    if h[3] < x1: out.append((h[3], y0, z0, x1, y1, z1)); x1 = h[3]
    if y0 < h[1]: out.append((x0, y0, z0, x1, h[1], z1)); y0 = h[1]
    if h[4] < y1: out.append((x0, h[4], z0, x1, y1, z1)); y1 = h[4]
    if z0 < h[2]: out.append((x0, y0, z0, x1, y1, h[2]))
    if h[5] < z1: out.append((x0, y0, h[5], x1, y1, z1))
    return out


def sub_all(b, holes):
    P = [b]
    for h in holes: P = [q for p in P for q in sub(p, h)]
    return [p for p in P if min(p[3] - p[0], p[4] - p[1], p[5] - p[2]) > .02]


class Acc:
    """Geometry per material; each stone its own island. Quantities (ft3) are tallied separately with env()/void()."""
    def __init__(s): s.d = {}; s.q = {}; s.holes = []; s.masses = []
    def raw(s, mat, V, Fc):
        e = s.d.setdefault(mat, ([], [])); o = len(e[0]); e[0].extend(V); e[1].extend([[i + o for i in f] for f in Fc])
    def box(s, mat, b, j=J, holes=None):
        for p in sub_all(b, s.holes if holes is None else holes):
            x0, y0, z0, x1, y1, z1 = p; g = j / 2; x0, y0, z0, x1, y1, z1 = x0 + g, y0 + g, z0 + g, x1 - g, y1 - g, z1 - g
            s.raw(mat, [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]])
    def prism(s, mat, poly, a0, a1, axis="x", j=J):
        """Polygon (u, v) in the plane across `axis`, extruded a0..a1 along it: x -> (y, z), y -> (x, z), z -> (x, y)."""
        P = _shrink(poly, j / 2) if j else list(poly); n = len(P); a0, a1 = a0 + j / 2, a1 - j / 2
        f = {"x": lambda a, u, v: (a, u, v), "y": lambda a, u, v: (u, a, v), "z": lambda a, u, v: (u, v, a)}[axis]
        V = [f(a0, *p) for p in P] + [f(a1, *p) for p in P]; s.raw(mat, V, [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)])
    def hexa(s, mat, C):
        """Eight corners: bottom four then top four, both in the same order round."""
        s.raw(mat, C, [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    def build(s, coll="heater", bevel=None):
        bevel = bevel or {}; objs = []
        c = bpy.data.collections.get(coll) or bpy.data.collections.new(coll)
        if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
        for mat, (V, Fc) in s.d.items():
            me = bpy.data.meshes.new(f"{coll}.{mat}"); me.from_pydata([(x * F, y * F, z * F) for x, y, z in V], [], Fc); me.validate()
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(f"{coll}.{mat}", me); ob.data.materials.append(MAT[mat]); c.objects.link(ob); objs.append(ob)
            w = bevel.get(mat, .006 if mat in ("ashlar", "sandstone", "soapstone", "black_honed", "black_flamed") else .002 if mat == "black_polished" else 0)
            if w: m = ob.modifiers.new("bev", "BEVEL"); m.width = w; m.segments = 2; m.limit_method = "ANGLE"; m.angle_limit = math.radians(40)
            if mat in ("fire", "fire_core", "ember"): ob.visible_shadow = False
        s.d = {}; return objs


def _shrink(P, d):
    """Offset a simple polygon inward by d (miter), so neighbouring stones leave a joint."""
    n = len(P); A = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)); sg = 1 if A > 0 else -1; out = []
    for i in range(n):
        a, b, c = Vector(P[i - 1]), Vector(P[i]), Vector(P[(i + 1) % n]); e1, e2 = (b - a).normalized(), (c - b).normalized()
        n1, n2 = Vector((-e1.y, e1.x)) * sg, Vector((-e2.y, e2.x)) * sg; m = n1 + n2
        out.append(tuple(b + m.normalized() * d / max(m.normalized().dot(n1), .3)) if m.length > 1e-6 else tuple(b + n1 * d))
    return out


def clip_z(P, z0, z1):
    """Clip a polygon (u, v) to the band z0 <= v <= z1 (Sutherland-Hodgman)."""
    def cl(P, f, keep):
        out = []
        for i in range(len(P)):
            a, b = P[i - 1], P[i]; ka, kb = keep(a), keep(b)
            if kb:
                if not ka: out.append(f(a, b))
                out.append(b)
            elif ka: out.append(f(a, b))
        return out
    at = lambda z: (lambda a, b: (a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]), z))
    P = cl(P, at(z0), lambda p: p[1] >= z0 - 1e-9); return cl(P, at(z1), lambda p: p[1] <= z1 + 1e-9) if P else []


def runs(a, b, k, lens=(3.0, 2.25, 3.5, 2.75, 3.25), seed=0, minl=1.0):
    """Stone lengths filling [a, b] in running bond: course k starts half a stone along."""
    L = b - a; out = []; x = a; i = seed + k * 2
    if L < minl * 1.5: return [(a, b)] if L > .05 else []
    if k % 2: f = lens[i % len(lens)] / 2; out.append((x, x + f)); x += f; i += 1
    while x < b - 1e-6:
        l = lens[i % len(lens)]; i += 1
        if b - (x + l) < minl: l = b - x
        out.append((x, x + l)); x += l
    if len(out) > 1 and out[-1][1] - out[-1][0] < minl: q = out.pop(); out[-1] = (out[-1][0], q[1])
    return out


def courses(z0, z1, c=1.75, base=0.0):
    zs = sorted({z0, z1} | {base + i * c for i in range(-40, 80) if z0 < base + i * c < z1}); return [(a, b) for a, b in zip(zs, zs[1:]) if b - a > .05]


def mass(acc, mat, b, d=1.25, sides="NS", c=1.75, base=0.0, lens=(3.0, 2.25, 3.5, 2.75, 3.25), seed=0, core=True, top=False, front=True):
    """A coursed mass against the cross wall: box b = (x0, y0, z0, x1, y1, z1), dressed stones d deep on its east face (front) and on the
    sides named (S at y0, N at y1); corners bond (quoins alternate). A mortar core fills behind, so every joint reads. top: a face course on top."""
    x0, y0, z0, x1, y1, z1 = b; S, Nn = "S" in sides, "N" in sides; acc.masses.append(b)
    for k, (za, zb) in enumerate(courses(z0, z1, c, base)):
        q = (k + seed) % 2; fy0, fy1 = (y0 + d * S * q, y1 - d * Nn * q); xs1 = x1 if (q or not front) else x1 - d
        if front: [acc.box(mat, (x1 - d, a, za, x1, e, zb)) for a, e in runs(fy0, fy1, k + seed, lens, seed)]
        for on, (ya, yb) in ((S, (y0, y0 + d)), (Nn, (y1 - d, y1))):
            if on: [acc.box(mat, (a, ya, za, e, yb, zb)) for a, e in runs(x0, xs1, k + seed + 1, lens, seed + 3)]
    if core: acc.box("mortar_dark" if mat.startswith("black") else "mortar", (x0, y0 + .02 * S, z0, x1 - .02 * front, y1 - .02 * Nn, z1 - (.02 if top else 0)), j=0)          # fills the joints to 1/4 in behind the face
    if top: [acc.box(mat, (x0, a, z1 - .5, x1, e, z1)) for a, e in runs(y0, y1, 1, (2.5, 3.0, 2.0), seed)]


def slab_face(acc, mat, b, cuts_y=(), cuts_z=(), j=.012):
    """A wall of big slabs (black granite): box b split at the given y and z lines."""
    x0, y0, z0, x1, y1, z1 = b; Y = [y0, *cuts_y, y1]; Z = [z0, *cuts_z, z1]
    for a, e in zip(Y, Y[1:]):
        for za, zb in zip(Z, Z[1:]): acc.box(mat, (x0, a, za, x1, e, zb), j=j)


def arch(acc, mat, xf, depth, yc, zs, R, t, n=11, key=(.35, .08), mat_key=None, keystone=True, alt=None):
    """Semicircular voussoir arch on the face plane x = xf (ring depth into the mass), centre (yc, zs): intrados R, ring t, n voussoirs;
    the keystone stands key[0] above the ring and key[1] proud (keystone=False: plain ring, as the inner rings of a barrel vault)."""
    for i in range(n):
        a0, a1 = pi - i * pi / n, pi - (i + 1) * pi / n; k = keystone and i == n // 2; ro = R + t + (key[0] if k else 0); m = 6
        A = [a0 + (a1 - a0) * s / m for s in range(m + 1)]
        P = [(yc + R * cos(a), zs + R * sin(a)) for a in A] + [(yc + ro * cos(a), zs + ro * sin(a)) for a in A[::-1]]
        if k: P = [(yc + R * cos(a), zs + R * sin(a)) for a in A] + [(yc + ro * cos(a1), zs + ro * sin(a0)), (yc + ro * cos(a0), zs + ro * sin(a0))]
        acc.prism(mat_key or mat if k else alt if (alt and i % 2) else mat, P, xf - depth, xf + (key[1] if k else 0), "x"); acc.prism("mortar", P, xf - depth, xf - .02, "x", j=0)
    return R + t


def spandrels(acc, mat, xf, depth, yc, zs, Ro, ztop, c=1.75, base=0.0, key=.35, n=11, y_out=None):
    """The coursed stones round an arch (arch() with the same n and key), from its springing up to ztop, out to y_out on each side."""
    a0 = pi / 2 + pi / n / 2; kr = Ro + key; zk = zs + kr * sin(a0); yl, yr = y_out or (yc - Ro, yc + Ro)
    for sg, ye in ((-1, yl), (1, yr)):
        arc = [(yc + sg * abs(Ro * cos(a)), zs + Ro * sin(a)) for a in [a0 + (pi - a0) * s / 24 for s in range(25)]]       # extrados, from the keystone out to the springing
        P = [(ye, zs), (ye, ztop), (yc, ztop)] + ([(yc, zk)] if ztop > zk + .01 else []) + [(yc + sg * abs(kr * cos(a0)), zk)] + arc
        Q = []
        for p in P:
            if not Q or math.dist(p, Q[-1]) > 1e-4: Q.append(p)
        if math.dist(Q[0], Q[-1]) < 1e-4: Q.pop()
        for za, zb in courses(zs, ztop, c, base):
            R_ = clip_z(Q, za, zb)
            if len(R_) >= 3 and abs(sum(R_[i][0] * R_[(i + 1) % len(R_)][1] - R_[(i + 1) % len(R_)][0] * R_[i][1] for i in range(len(R_)))) > .02: acc.prism(mat, R_, xf - depth, xf, "x"); acc.prism("mortar", R_, xf - depth, xf - .02, "x", j=0)


def tympanum(acc, mat, x0, x1, yc, zs, R, k=24, notch=None):
    """The semicircle inside an arch, as a panel; notch = (half width, top): a slot left for the fire door rising through its base."""
    P = [(yc + R * cos(pi * s / k), zs + R * sin(pi * s / k)) for s in range(k + 1)]
    if notch: P += [(yc - notch[0], zs), (yc - notch[0], notch[1]), (yc + notch[0], notch[1]), (yc + notch[0], zs)]
    acc.prism(mat, P, x0, x1, "x", j=.02)


def flat_arch(acc, mat, xf, depth, y0, y1, z0, z1, n=5, splay=.18):
    """A joggled flat arch (lintel of wedge voussoirs) on the face x = xf, y0..y1, z0..z1: radiating joints, the key in the middle."""
    yc = (y0 + y1) / 2; ys = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
    for a, b in zip(ys, ys[1:]):
        da, db = (a - yc) * splay / ((y1 - y0) / 2), (b - yc) * splay / ((y1 - y0) / 2)
        acc.prism(mat, [(a, z0), (b, z0), (b + db, z1), (a + da, z1)], xf - depth, xf, "x", j=.02)


# ------------------------------------------------------------------ the fire
def firebox(acc, xf, yc, zf, w=1.75, d=1.67, h=3.0, front=.67, door=(1.5, 1.75), dz=.25, frame_mat="black_steel", logs=True):
    """Firebrick-lined firebox behind a glass door in the face x = xf: inner w x d x h, floor at zf; door (w, h) dz above the floor.
    Registers its void (lining and door tunnel) as a hole, builds the lining, door, logs and flames and a light. Returns the door box."""
    t = .21; x1 = xf - front; x0 = x1 - d; y0, y1 = yc - w / 2, yc + w / 2; dzb = zf + dz; dw, dh = door
    acc.holes += [(x0 - t, y0 - t, zf - t, x1 + .01, y1 + t, zf + h + t), (x1 - .01, yc - dw / 2, dzb, xf + .3, yc + dw / 2, dzb + dh)]
    for b in [(x0 - t, y0 - t, zf - t, x1, y1 + t, zf), (x0 - t, y0 - t, zf + h, x1, y1 + t, zf + h + t), (x0 - t, y0 - t, zf, x0, y1 + t, zf + h), (x0, y0 - t, zf, x1, y0, zf + h), (x0, y1, zf, x1, y1 + t, zf + h)]:
        acc.box("firebrick", b, j=0, holes=[])
    for b in sub_all((x1 - .01, y0, zf, x1 + .01, y1, zf + h), [(x1 - .5, yc - dw / 2, dzb, x1 + .5, yc + dw / 2, dzb + dh)]): acc.box("firebrick", b, j=0, holes=[])
    for b in sub_all((x1, yc - dw / 2 - .02, dzb - .02, xf - .05, yc + dw / 2 + .02, dzb + dh + .02), [(x1 - 1, yc - dw / 2, dzb, xf + 1, yc + dw / 2, dzb + dh)]): acc.box("black_steel", b, j=0, holes=[])   # tunnel lining: the cast frame
    fw = .14; fb = (xf - .06, yc - dw / 2 - fw, dzb - fw, xf + .03, yc + dw / 2 + fw, dzb + dh + fw)                  # door: a black steel frame round ceramic glass, a lever handle
    for b in sub_all(fb, [(xf - 1, yc - dw / 2 + .03, dzb + .03, xf + 1, yc + dw / 2 - .03, dzb + dh - .03)]): acc.box(frame_mat, b, j=0, holes=[])
    acc.box("glass", (xf - .035, yc - dw / 2 + .02, dzb + .02, xf - .02, yc + dw / 2 - .02, dzb + dh - .02), j=0, holes=[])
    acc.box(frame_mat, (xf + .03, yc + dw / 2 - .02, dzb + dh * .45, xf + .09, yc + dw / 2 + .06, dzb + dh * .55), j=0, holes=[]); acc.box(frame_mat, (xf + .09, yc + dw / 2 - .02, dzb + dh * .48, xf + .13, yc + dw / 2 + .45, dzb + dh * .52), j=0, holes=[])
    xm = (x0 + x1) / 2
    if logs:
        for i, (dx, dzl, r) in enumerate(((-.25, .12, .16), (.2, .12, .15), (0.0, .38, .14), (-.05, .6, .12))):        # split logs laid across, a bed of embers
            cyl_y(acc, "bark", xm + dx, y0 + .12, y1 - .12, zf + dzl, r, 10)
        for i in range(26): u, v = (i * .618) % 1, (i * .381) % 1; acc.box("ember", (x0 + .1 + u * (d - .3), y0 + .1 + v * (w - .3), zf, x0 + .2 + u * (d - .3), y0 + .2 + v * (w - .3), zf + .06 + .04 * ((i * 7) % 3)), j=0, holes=[])
        for k, (dy, hh, r) in enumerate(((-.42, .95, .17), (-.14, 1.35, .21), (.17, 1.15, .2), (.45, .8, .15), (.02, .7, .3))):  # flame tongues over the logs
            flame(acc, "fire" if k < 4 else "fire_core", xm + .05 * (k % 2), yc + dy, zf + .35, hh, r)
    L = bpy.data.lights.new("fire", "POINT"); L.energy = 6 if logs else 0; L.color = (1.0, .5, .2); L.shadow_soft_size = .12
    o = bpy.data.objects.new("fire_light", L); o.location = (xm * F, yc * F, (zf + .9) * F); bpy.context.scene.collection.objects.link(o)
    L2 = bpy.data.lights.new("fire_spill", "AREA"); L2.energy = 30 if logs else 0; L2.color = (1.0, .48, .18); L2.size = dw * F * .9; L2.size_y = dh * F * .8; L2.shape = "RECTANGLE"
    o2 = bpy.data.objects.new("fire_spill", L2); o2.location = ((xf + .1) * F, yc * F, (dzb + dh / 2) * F); o2.rotation_euler = (0, math.radians(-90), 0); o2.visible_camera = False; bpy.context.scene.collection.objects.link(o2)
    return (xf, yc - dw / 2, dzb, xf, yc + dw / 2, dzb + dh)


def cyl_y(acc, mat, x, y0, y1, z, r, n=12):
    V = [(x + r * cos(2 * pi * i / n), y, z + r * sin(2 * pi * i / n)) for y in (y0, y1) for i in range(n)]
    acc.raw(mat, V, [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)])


def cyl_z(acc, mat, x, y, z0, z1, r, n=16):
    V = [(x + r * cos(2 * pi * i / n), y + r * sin(2 * pi * i / n), z) for z in (z0, z1) for i in range(n)]
    acc.raw(mat, V, [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)])


def flame(acc, mat, x, y, z0, h, r, n=10, m=8):
    """A flame tongue: a teardrop of revolution, flattened across the firebox, its tip leaning back."""
    R = [r * math.sin(pi * (k / m) ** .55) * (1 - k / m) ** .35 for k in range(m + 1)]; V = []; rings = []
    for k in range(m + 1):
        z = z0 + h * k / m; lean = -.12 * (k / m) ** 2; wy = .09 * sin(2.3 * k / m * pi + 7 * y) * (k / m) ** 1.5
        if R[k] < 1e-4: rings.append([len(V)]); V.append((x + lean, y + wy, z)); continue
        rings.append(list(range(len(V), len(V) + n))); V += [(x + lean + .6 * R[k] * cos(2 * pi * i / n), y + wy + R[k] * sin(2 * pi * i / n), z) for i in range(n)]
    Fc = []
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1: Fc += [[a[0], b[(i + 1) % n], b[i]] for i in range(n)]
        elif len(b) == 1: Fc += [[a[i], a[(i + 1) % n], b[0]] for i in range(n)]
        else: Fc += [[a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]] for i in range(n)]
    acc.raw(mat, V, Fc)


# ------------------------------------------------------------------ chimney: through the hall ceiling and the rec room, raked in the cross wall to a stack on the ridge
def chimney(acc, yc, breast, rake_z0, rec_top=None, rec_mat="ashlar", band_mat="black_honed"):
    """breast: (x1, y0, y1) of the breast that carries on above the hall ceiling into the rec room (to rec_top, or a bench-high block
    if rec_top is None). The flue then rakes at 30 degrees inside the cross wall from (yc, rake_z0) to the ridge line y 25 and rises
    to the stack: on the wall face a black band follows it. The stack: granite in house courses, a lapped collar, a drip course, a
    stone cap on four posts (side outlets: rain cannot fall into the flue)."""
    x1, y0, y1 = breast; zr = rec_top or ATTIC + 1.0
    mass(acc, rec_mat, (W0, y0, ATTIC, x1, y1, zr), d=1.0, sides="NS", base=ATTIC, seed=5, top=False)
    acc.box("black_honed", (W0, y0 - .08, zr, x1 + .12, y1 + .08, zr + .33), j=.012)                                 # cap of the rec-room breast: a shelf, or the seat
    if rec_top is None: acc.box("soapstone", (W0 + .2, y0 + .1, zr + .33, x1 + .04, y1 - .1, zr + .5), j=.012)
    yr = 25.0; z1r = rake_z0 + (yr - yc) * math.tan(math.radians(60)); bw = 1.5
    P = [(yc - bw, rake_z0), (yc + bw, rake_z0), (yr + bw, z1r), (yr + bw, 61.5), (yr - bw, 61.5), (yr - bw, z1r)] if yr > yc else None
    if P:                                                                                                                # the band, in stones 3.5 ft along the rake
        s = (yr - yc) / math.cos(math.radians(60)); n = max(1, round(s / 3.5)); dy, dz = (yr - yc) / n, (z1r - rake_z0) / n
        for i in range(n): a = (yc + i * dy, rake_z0 + i * dz); b = (a[0] + dy, a[1] + dz); acc.prism(band_mat, [(a[0] - bw, a[1]), (a[0] + bw, a[1]), (b[0] + bw, b[1]), (b[0] - bw, b[1])], W0 - .02, W0 + .1, "x", j=.02)
        for za, zb in courses(z1r, 61.5, 1.75, 0.0): acc.box(band_mat, (W0 - .02, yr - bw, za, W0 + .1, yr + bw, zb), j=.02)
    st = SZ.STACK; top = SZ.RIDGE_TOP + 3.0; zl = SZ.z_top(st["y0"]) - 1.0
    for k, (za, zb) in enumerate(courses(zl, top, 1.75, 0.0)): mass(acc, "granite", (st["x0"], st["y0"], za, st["x1"], st["y1"], zb), d=1.0, sides="NS", seed=k, core=False)
    acc.box("mortar", (st["x0"] + .05, st["y0"] + .05, zl, st["x1"] - .05, st["y1"] - .05, top), j=0, holes=[])
    acc.box("granite", (st["x0"] - .35, st["y0"] - .35, SZ.RIDGE_TOP + .75, st["x1"] + .35, st["y1"] + .35, SZ.RIDGE_TOP + 1.25), j=.02)          # drip course over the collar
    for sg, ye in ((-1, st["y0"]), (1, st["y1"])):                                                                         # lapped collar stones on each slope, tucked under the drip
        zt = SZ.z_top(ye); acc.prism("granite", [(ye, zt - .1), (ye + sg * 1.6, zt - .1 - 1.6 * SZ.TAN * (1 if sg < 0 else 1)), (ye + sg * 1.6, zt + .45 - 1.6 * SZ.TAN), (ye, SZ.RIDGE_TOP + .75)][::sg], st["x0"] - .35, st["x1"] + .35, "x", j=.02)
    for px, py in ((st["x0"], st["y0"]), (st["x1"] - .8, st["y0"]), (st["x0"], st["y1"] - .8), (st["x1"] - .8, st["y1"] - .8)): acc.box("granite", (px, py, top, px + .8, py + .8, top + st["cap_posts"]), j=.02)
    acc.box("granite", (st["x0"] - .3, st["y0"] - .3, top + st["cap_posts"], st["x1"] + .3, st["y1"] + .3, top + st["cap_posts"] + st["cap_t"]), j=.02)


# ------------------------------------------------------------------ editing the house around a concept
def _bb(o):
    W = [o.matrix_world @ Vector(c) for c in o.bound_box]; return [min(v[i] for v in W) / F for i in range(3)] + [max(v[i] for v in W) / F for i in range(3)]


def _hit(a, b): return all(a[i] < b[i + 3] and b[i] < a[i + 3] for i in range(3))


def clear(boxes, colls=("furniture", "lights"), centre=False):
    """Delete furniture and lights that stand in any of the boxes (feet)."""
    n = 0
    for c in colls:
        cc = bpy.data.collections.get(c)
        if not cc: continue
        for o in list(cc.all_objects):
            b = _bb(o); m = [(b[i] + b[i + 3]) / 2 for i in range(3)]
            if any((all(q[i] <= m[i] <= q[i + 3] for i in range(3)) if centre else _hit(b, q)) for q in boxes): bpy.data.objects.remove(o, do_unlink=True); n += 1
    return n


def carve(box_ft, only=None, skip=("sandstone", "slip", "granite", "lining", "window", "glass", "glass_big", "ceil")):
    """Boolean the box out of the house meshes it touches (left as a modifier: evaluated at render)."""
    me = bpy.data.meshes.new("cutter"); x0, y0, z0, x1, y1, z1 = [v * F for v in box_ft]; V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    me.from_pydata(V, [], [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]); ct = bpy.data.objects.new("cutter", me); bpy.context.scene.collection.objects.link(ct); ct.hide_render = ct.hide_viewport = True
    hit = []
    for o in bpy.data.collections["house"].all_objects if bpy.data.collections.get("house") else []:
        if o.type != "MESH": continue
        if only is not None and o.name not in only: continue
        if only is None and (o.name.startswith(skip) or o.name in ("glass", "glass_big")): continue
        if not _hit(_bb(o), box_ft): continue
        m = o.modifiers.new("cut", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = ct; m.solver = "EXACT"; hit.append(o.name)
    return hit


def trim_gallery(acc, y_end):
    """Take the dead-end south leg of the west gallery back to y_end (no door opens off it): the wall rises clear to the ceiling, the west
    bay of the big window becomes two storeys of glass like the middle one; a fascia and a glass guard close the new end."""
    hit = carve((W0 - .01, -.15, 11.5, 45.05, y_end, 18.2)); clear([(W0, .5, 11.0, 45.2, y_end, 18.5)], centre=True)
    hit += carve((39.4, -.7, 11.4, 48.6, .3, 14.8), only=("spandrels",))
    acc.box("glass", (39.64, -.245, 11.6, 48.36, -.2, 14.65), j=0, holes=[])
    acc.box("oak_x", (W0 + .01, y_end - .04, 11.9, 44.9, y_end + .16, 14.02), j=0, holes=[])
    acc.box("glass", (W0 + .1, y_end + .05, 14.03, 44.6, y_end + .105, 17.43), j=0, holes=[]); acc.box("brushed_steel", (W0 + .05, y_end + .0, 14.0, 44.7, y_end + .16, 14.18), j=0, holes=[])
    acc.box("brushed_steel", (W0 + .05, y_end + .025, 17.4, 44.7, y_end + .135, 17.5), j=0, holes=[])
    return hit


# ------------------------------------------------------------------ seating facing the heater
def _bx(acc, mat, b, j=0): acc.box(mat, b, j=j, holes=[])


def sofa(acc, b, back, mat="fabric"):
    """A low three-seat sofa in box b (x0, y0, x1, y1), backrest on side `back`."""
    x0, y0, x1, y1 = b; _bx(acc, "black_steel", (x0 + .3, y0 + .3, 0, x1 - .3, y1 - .3, .28)); _bx(acc, mat, (x0, y0, .28, x1, y1, 1.0))
    r = {"N": (x0, y1 - .7, x1, y1), "S": (x0, y0, x1, y0 + .7), "E": (x1 - .7, y0, x1, y1), "W": (x0, y0, x0 + .7, y1)}[back]; _bx(acc, mat, (r[0], r[1], .6, r[2], r[3], 2.45))
    ax = back in "NS"
    for s in (0, 1):
        if ax: a = x0 if s == 0 else x1 - .6; _bx(acc, mat, (a, y0, .5, a + .6, y1, 1.85))
        else: a = y0 if s == 0 else y1 - .6; _bx(acc, mat, (x0, a, .5, x1, a + .6, 1.85))
    n = 3; L_ = ((x1 - x0) if ax else (y1 - y0)) - 1.2
    for k in range(n):
        a = (x0 if ax else y0) + .6 + k * L_ / n + .02; e = a + L_ / n - .04
        if ax: yy = (y0, y1 - .7) if back == "N" else (y0 + .7, y1); _bx(acc, mat, (a, yy[0] + .02, 1.0, e, yy[1], 1.45))
        else: xx = (x0, x1 - .7) if back == "E" else (x0 + .7, x1); _bx(acc, mat, (xx[0] + .02, a, 1.0, xx[1], e, 1.45))


def chair(acc, b, back, mat="leather"):
    x0, y0, x1, y1 = b; _bx(acc, "black_steel", (x0 + .2, y0 + .2, 0, x1 - .2, y1 - .2, .3)); _bx(acc, mat, (x0, y0, .3, x1, y1, 1.05))
    r = {"N": (x0, y1 - .55, x1, y1), "S": (x0, y0, x1, y0 + .55), "E": (x1 - .55, y0, x1, y1), "W": (x0, y0, x0 + .55, y1)}[back]; _bx(acc, mat, (r[0], r[1], .7, r[2], r[3], 2.6))
    for s in (0, 1):
        if back in "NS": a = x0 if s == 0 else x1 - .45; _bx(acc, mat, (a, y0, .6, a + .45, y1, 1.75))
        else: a = y0 if s == 0 else y1 - .45; _bx(acc, mat, (x0, a, .6, x1, a + .45, 1.75))


def seating(acc, sofa_b, chairs, table, rug):
    """Sofa facing the heater (back to the east), two lounge chairs at the sides turned to the fire, a low stone table, a rug."""
    _bx(acc, "rug", (*rug[:2], 0.0, *rug[2:], .04)); sofa(acc, sofa_b, "E")
    for b, back in chairs: chair(acc, b, back)
    x0, y0, x1, y1 = table; _bx(acc, "black_honed", (x0, y0, 1.05, x1, y1, 1.3), j=.01)
    for x in (x0 + .25, x1 - .4):
        for y in (y0 + .25, y1 - .4): _bx(acc, "black_steel", (x, y, .04, x + .15, y + .15, 1.05))
    _bx(acc, "book2", (x0 + .6, y0 + .6, 1.3, x0 + 1.6, y0 + 1.35, 1.4)); _bx(acc, "book1", (x0 + .65, y0 + .65, 1.4, x0 + 1.5, y0 + 1.3, 1.48))


def wood_store(acc, b, axis="y"):
    """Split logs stacked in a niche b (x0, y0, z0, x1, y1, z1), ends showing on the face x1."""
    x0, y0, z0, x1, y1, z1 = b; r = .17; ny = max(1, int((y1 - y0) / (2 * r + .02))); nz = max(1, int((z1 - z0) / (2 * r + .02)))
    for i in range(nz):
        for k in range(ny - (i % 2)):
            y = y0 + r + .01 + k * (2 * r + .02) + (r if i % 2 else 0); z = z0 + r + i * (2 * r + .01); V = []
            n = 7; V = [(xx, y + r * cos(2 * pi * q / n + i), z + r * sin(2 * pi * q / n + i) * .95) for xx in (x0 + .1, x1 - .05) for q in range(n)]
            acc.raw("log" if (i + k) % 3 else "bark", V, [list(range(n))[::-1], list(range(n, 2 * n))] + [[q, (q + 1) % n, n + (q + 1) % n, n + q] for q in range(n)])


def basement(acc, pier, bar=None):
    """The load path to rock: a sandstone pier in the theater lobby under the heater, from the basement floor (on the rock bench beside the
    cross-wall footing) to the main floor. The lobby bar moves where the pier takes its place: bar = (y0, y1) along the cross wall."""
    clear([(pier[0] - .2, pier[1] - .2, -14.2, pier[3] + .2, pier[4] + .2, -.1)], colls=("furniture",))
    mass(acc, "sandstone", (pier[0], pier[1], -14.0, pier[3], pier[4], -.25), d=1.0, sides="NS", base=-14.0 + 1.75 * 0, seed=4)
    if bar:
        clear([(38.2, 11.5, -14.2, 41.5, 24.5, -9.0)], colls=("furniture",)); y0, y1 = bar
        _bx(acc, "cabinet", (38.7, y0, -14.0, 41.0, y1, -10.6)); _bx(acc, "counter", (38.6, y0 - .1, -10.6, 41.2, y1 + .1, -10.45))


def spot(name, at, target, power, size_deg=40, blend=.6, color=(1, .86, .70), radius=.15):
    L = bpy.data.lights.new(name, "SPOT"); L.energy = power; L.spot_size = math.radians(size_deg); L.spot_blend = blend; L.color = color; L.shadow_soft_size = radius
    o = bpy.data.objects.new(name, L); o.location = Vector(at) * F; d = (Vector(target) - Vector(at)); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o); return o


# ------------------------------------------------------------------ render
def setup():
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; c = sc.cycles; p = bpy.context.preferences.addons["cycles"].preferences
    try:
        p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; c.device = "GPU"
    except Exception as e: print("no OPTIX", e)
    c.samples = 16 if QUICK else int(arg("--spp", 80)); c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = "OPTIX"
    c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 6
    r = sc.render; r.resolution_x, r.resolution_y = (800, 450) if QUICK else (1600, 900); r.resolution_percentage = 100; sc.view_settings.view_transform = "AgX"
    for l in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try: sc.view_settings.look = l; break
        except TypeError: pass


def render(name, view, eye, target, lens=18, shift_y=0.0, exposure=.6, level=True):
    """Camera at eye (feet), looking at target; level keeps verticals straight (the view is raised with shift_y instead of a tilt)."""
    want = arg("--view", "all")
    if want not in ("all", view): return
    v3 = lambda k, d: tuple(float(x) for x in arg(k).split(",")) if arg(k) else d                         # --eye/--target x,y,z, --lens, --shift, --exp: try a camera
    eye, target = v3("--eye", eye), v3("--target", target); lens, shift_y, exposure = float(arg("--lens", lens)), float(arg("--shift", shift_y)), float(arg("--exp", exposure))
    sc = bpy.context.scene; cam = sc.camera
    if cam is None: cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = lens; cam.data.shift_y = shift_y; cam.data.shift_x = 0; cam.data.clip_start = .05; cam.data.clip_end = 2000
    e, t = Vector(eye) * F, Vector(target) * F
    if level: t.z = e.z
    cam.location = e; cam.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler(); sc.view_settings.exposure = exposure
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"{name}_{view}{'_quick' if QUICK else ''}.png"; sc.render.filepath = str(p); t0 = time.time()
    bpy.ops.render.render(write_still=True); print(f"RENDERED {p} in {time.time() - t0:.1f}s")


def report(name, spec):
    """Quantities, weights and the sizing numbers for the write-up: OUT/<name>.json."""
    V = spec.pop("volumes"); kg = {m: round(v * F ** 3 * SZ.GAMMA[m]) for m, v in V.items()}; spec["volumes_ft3"] = {m: round(v, 1) for m, v in V.items()}
    spec["mass_kg"] = kg; spec["mass_t"] = round(sum(kg.values()) / 1000, 1); spec["volume_ft3"] = round(sum(V.values()), 1)
    OUT.mkdir(parents=True, exist_ok=True); (OUT / f"{name}.json").write_text(json.dumps(spec, indent=1)); print("SPEC", json.dumps(spec, indent=1)); return spec


def save(name):
    if "--save" in ARGS: bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{name}.blend"), compress=True)
