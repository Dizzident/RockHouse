"""v3 house: pictures of the freestanding house on v2's lot, with v2's materials, furniture helpers and landscape. Never opens a window.
  blender -b -P concepts/v3_house/scene.py -- build [summer|autumn|snow]                    out/v3_house/v3_SEASON.blend, from scene.npz (export.py)
  blender -b out/v3_house/v3_summer.blend -P concepts/v3_house/scene.py -- [size%] [samples] NAME ...      out/v3_house/pics/NAME_SEASON.png
Lengths in feet, x east from the middle of the house, y north from the lake face. RH_MAIN: the checkout that holds out/landscape and out/textures_photo."""
import json, math, os, random, sys
from pathlib import Path
import bmesh, bpy
import numpy as np
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[2]; MAIN = Path(os.environ.get("RH_MAIN", ROOT)); FRONT = os.environ.get("RH_FRONT", "mirror"); DEEP = FRONT in ("open", "mirror"); D = ROOT / ("out/v3_house" + ("" if FRONT == "mirror" else "_" + FRONT)); F = .3048; X0 = 56.                      # x of the middle of the house on v2's lot
A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; M_ = .36 / .3048; X = lambda m: (m - 30) * M_; Y = Z = lambda m: m * M_
# name: eye, target, lens mm, exposure, sun (height, bearing it comes from: 180 = south) or None for the scene's own
SHOTS = dict(lake=((-50, -74, 5.2), (3, 6, 14.5), 27, .35, (40, 222)), front=((0, -96, 6), (0, 0, 17), 28, .35, (44, 205)), entrance=((40, 96, 5.2), (-1, 33, 14.5), 27, .7, (34, 292)), street=((3, 128, 5.6), (0, 33, 15.5), 30, .7, (34, 300)), door=((13, 62, 5.4), (-1.5, 30, 8.6), 26, .7, (34, 300)), dusk=((3, 128, 5.6), (0, 33, 15.5), 30, 2.4, (-2.0, 292)), porch=((-9, 60, 5.4), (1.0, 30, 9.0), 24, .7, (34, 300)), aerial=((-74, -104, 52), (2, 12, 10), 30, .25, (40, 238)),
             great=((-6.4, 3.0, 5.7), (5.2, 24.0, 8.6), 15.5, .9, None), fire=((-30.6, 9.0, 5.5), (6, 8.9, 5.3), 19, 1.0, None), kitchen=((-10.4, 3.2, 5.5), (-33, 11.4, 4.9), 17, .8, None), landing=((6.6, 28.6, 17.2), (-3.5, 2, 9.6), 16, .9, None), stairs=((13.0, 19.4, 5.6), (19.0, 30.0, 8.0), 16, 1.2, None))


def v2(path, stop, extra=()):
    """The names of one of v2's Blender scripts, without running its last part. build_scene.py is this checkout's own text (its solids are v3's too)."""
    s = ((Path(__file__).resolve().parents[2] if path == "blender/build_scene.py" else MAIN) / path).read_text(); k = s.rindex(stop); g = {"__file__": str(MAIN / path), "__name__": "v2"}; exec(compile(s[:k], path, "exec"), g); return g


sys.path.insert(0, str(Path(__file__).resolve().parent)); import plain as PF

# ------------------------------------------------------------ materials
def photo(b, name, file, tile, tint=None, rough=1., bump=.3, gain=1., dist=.004, warm=(1, 1, 1), noise=None, sat=1., tool=0., calm=None):
    """A photo of the stone or wood, box mapped, every block its own piece of it (a little lighter or darker by `tint`)."""
    g = b["N"](name); p = MAIN / "out/textures_photo" / (file + ".jpg"); geo = g.n("ShaderNodeNewGeometry"); tc = g.n("ShaderNodeTexCoord"); mp = g.n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3 if not isinstance(tile, tuple) else tuple(1 / t for t in tile); g.l(tc.outputs["Object"], mp.inputs["Vector"])
    vm = g.n("ShaderNodeVectorMath", operation="MULTIPLY"); vm.inputs[1].default_value = (7.31, 3.17, 5.73); g.l(geo.outputs["Random Per Island"], vm.inputs[0]); g.l(vm.outputs[0], mp.inputs["Location"])
    def img(f, nc=False):
        t = g.n("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(f), check_existing=True); t.projection = "BOX"; t.projection_blend = .2; g.l(mp.outputs["Vector"], t.inputs["Vector"])
        if nc: t.image.colorspace_settings.name = "Non-Color"
        return t.outputs["Color"]
    c = img(p); hs = g.n("ShaderNodeHueSaturation", i_Saturation=sat); g.l(c, hs.inputs["Color"]); c = hs.outputs[0]; r = g.n("ShaderNodeMath", operation="MULTIPLY", i_1=rough, use_clamp=True); g.l(img(p.with_name(file + "_r.jpg"), True), r.inputs[0]); g.l(r.outputs[0], g.b.inputs["Roughness"]); h = c
    if tint: c = g.mix(c, g.ramp(geo.outputs["Random Per Island"], tint), 1., "MULTIPLY")
    if calm: c = g.mix(c, calm[:3], calm[3], "MIX")                     # less contrast between the grains
    if gain != 1. or warm != (1, 1, 1): c = g.mix(c, tuple(gain * w for w in warm), 1., "MULTIPLY")
    if noise:                                                            # natural, split faces
        n1 = g.n("ShaderNodeTexNoise", i_Scale=noise, i_Detail=9., i_Roughness=.62); g.l(tc.outputs["Object"], n1.inputs["Vector"]); g.bump(n1.outputs["Fac"], 1., dist)
    elif tool:                                                           # sawn, then brushed: a fine grain over the photo
        n1 = g.n("ShaderNodeTexNoise", i_Scale=55., i_Detail=6., i_Roughness=.7); g.l(tc.outputs["Object"], n1.inputs["Vector"]); n2 = g.n("ShaderNodeTexNoise", i_Scale=4., i_Detail=7.); g.l(tc.outputs["Object"], n2.inputs["Vector"]); ad = g.n("ShaderNodeMath", operation="ADD"); g.l(n1.outputs["Fac"], ad.inputs[0]); g.l(n2.outputs["Fac"], ad.inputs[1]); g.bump(ad.outputs[0], tool, .006); c = g.mix(c, g.ramp(n2.outputs["Fac"], [(.3, (.84, .83, .81)), (.7, (1.05, 1.05, 1.05))]), 1., "MULTIPLY")
    elif bump: g.bump(h, bump, dist)
    g.l(c, g.b.inputs["Base Color"]); return g


def frosted(b):
    """Switchable glass without power: white, lets most of the light through, shows no shapes. And the board behind the plant room's blind window, with a small lamp."""
    m = bpy.data.materials.new("frosted"); m.use_nodes = True; m.use_fake_user = True; t = m.node_tree; t.nodes.clear(); n = lambda k: t.nodes.new(k); o = n("ShaderNodeOutputMaterial"); tr = n("ShaderNodeBsdfTranslucent"); tr.inputs[0].default_value = (.94, .96, .96, 1); di = n("ShaderNodeBsdfDiffuse"); di.inputs[0].default_value = (.80, .83, .84, 1); gl = n("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .08; lw = n("ShaderNodeFresnel"); lw.inputs[0].default_value = 1.45
    a, c = n("ShaderNodeMixShader"), n("ShaderNodeMixShader"); a.inputs[0].default_value = .22; t.links.new(tr.outputs[0], a.inputs[1]); t.links.new(di.outputs[0], a.inputs[2]); t.links.new(lw.outputs[0], c.inputs[0]); t.links.new(a.outputs[0], c.inputs[1]); t.links.new(gl.outputs[0], c.inputs[2]); t.links.new(c.outputs[0], o.inputs[0]); b["MAT"]["frosted"] = m
    g = b["N"]("board_lit"); g.b.inputs["Base Color"].default_value = (.8, .78, .74, 1); g.b.inputs["Emission Color"].default_value = (1, .90, .78, 1); g.b.inputs["Emission Strength"].default_value = .12


def materials(b):
    b["mats"](); frosted(b); GR = [(0, (.92, .88, .86)), (.18, (1.12, 1.05, 1.0)), (.36, (.78, .78, .80)), (.55, (1.18, 1.02, .94)), (.75, (.98, .95, .94)), (1, (.86, .84, .85))]; T = lambda a, z, w=0: [(0, (a, a, a - w)), (.3, ((a + z) / 2 + .02,) * 3), (.55, (z, z, z - w)), (.8, ((a + z) / 2 - .03,) * 3), (1, (z - .04, z - .03, z - .05))]
    photo(b, "sandstone_v3", "P_ashlar", 2.6, [(0, (.78, .77, .75)), (.2, (.95, .94, .92)), (.4, (.86, .84, .80)), (.6, (1.02, 1.01, .99)), (.8, (.90, .86, .80)), (1, (.98, .98, .98))], 1.05, 0, warm=(1.0, .99, .975), gain=1.22, sat=.5, tool=.35); photo(b, "granite_v3", "P_granite_a", 1.9, GR, 1.1, .2, warm=(1.05, 1.0, .96), gain=1.15)
    photo(b, "granite_in", "P_granite_a", .75, None, 1.0, .05, warm=(1.02, 1.0, .97), gain=1.0, sat=.3, calm=(.47, .455, .435, .72))
    g = photo(b, "granite_rough", "P_granite_a", 1.9, GR, 1.3, 0, warm=(1.05, 1.0, .95), gain=1.02, noise=7., dist=.02); c = g.b.inputs["Base Color"].links[0].from_socket; tc = g.n("ShaderNodeTexCoord"); sx = g.n("ShaderNodeSeparateXYZ"); g.l(tc.outputs["Object"], sx.inputs[0])      # the part of a stone that stands in a room is sawn, and its grain calmer
    m1 = g.n("ShaderNodeMath", operation="GREATER_THAN", i_1=1.3 * F); g.l(sx.outputs[1], m1.inputs[0]); m2 = g.n("ShaderNodeMath", operation="LESS_THAN", i_1=(28 * M_ - 1.3) * F); g.l(sx.outputs[1], m2.inputs[0]); DEEP and recess_outside(g, sx, m2); m3 = g.n("ShaderNodeMath", operation="MULTIPLY"); g.l(m1.outputs[0], m3.inputs[0]); g.l(m2.outputs[0], m3.inputs[1]); m4 = g.n("ShaderNodeMath", operation="MULTIPLY", i_1=.78); g.l(m3.outputs[0], m4.inputs[0]); g.l(g.mix(c, (.45, .435, .415), m4.outputs[0], "MIX"), g.b.inputs["Base Color"])
    for ax, sc in (("x", (1, 13, 13)), ("y", (13, 1, 13)), ("z", (13, 13, 1))):                          # light oak: straight grain, fine pores, every board its own shade
        g = b["N"]("oak_light_" + ax); geo = g.n("ShaderNodeNewGeometry"); tc = g.n("ShaderNodeTexCoord"); mp = g.n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = sc; vm = g.n("ShaderNodeVectorMath", operation="MULTIPLY"); vm.inputs[1].default_value = (9.7, 5.3, 7.9); g.l(geo.outputs["Random Per Island"], vm.inputs[0]); va = g.n("ShaderNodeVectorMath", operation="ADD"); g.l(tc.outputs["Object"], va.inputs[0]); g.l(vm.outputs[0], va.inputs[1]); g.l(va.outputs[0], mp.inputs["Vector"])
        n1 = g.n("ShaderNodeTexNoise", i_Scale=1.5, i_Detail=5., i_Distortion=.35); g.l(mp.outputs[0], n1.inputs["Vector"]); n2 = g.n("ShaderNodeTexNoise", i_Scale=9., i_Detail=3.); g.l(mp.outputs[0], n2.inputs["Vector"]); c = g.ramp(n1.outputs["Fac"], [(.28, (.50, .375, .245)), (.5, (.60, .465, .325)), (.72, (.67, .535, .39))]); c = g.mix(c, g.ramp(n2.outputs["Fac"], [(.32, (.80, .77, .73)), (.55, (1, 1, 1))]), .7, "MULTIPLY")
        g.bump(n2.outputs["Fac"], .06, .002); g.set(g.mix(c, g.ramp(geo.outputs["Random Per Island"], [(0, (.88, .87, .86)), (.5, (1, 1, 1)), (1, (.94, .92, .90))]), 1., "MULTIPLY"), .42)
    photo(b, "soapstone_v3", "P_soapstone", 2.0, None, 1.0, .1, warm=(1.12, 1.06, 1.04), gain=1.25, sat=.45); M = b["MAT"]; M["soapstone"] = M["soapstone_v3"]
    for k in "xyz": M["oak_" + k] = M["oak_light_" + k]; M["wood_" + k] = M["oak_" + k]
    M["oak"] = M["oak_x"]; M["oak_door"] = M["oak_z"]; M["wood"] = M["oak_x"]; N = b["N"]
    g = N("plaster"); nz = g.n("ShaderNodeTexNoise", i_Scale=5., i_Detail=8.); g.l(g.coord(), nz.inputs["Vector"]); g.bump(nz.outputs["Fac"], .08, .004); g.set(g.ramp(nz.outputs["Fac"], [(.3, (.70, .68, .64)), (.7, (.78, .765, .73))]), .9)          # lime plaster
    g = N("floor"); v = g.coord(); br = g.n("ShaderNodeTexBrick", i_Scale=1.0); br.inputs["Brick Width"].default_value = .9; br.inputs["Row Height"].default_value = .6; br.inputs["Mortar Size"].default_value = .0035; br.inputs["Color1"].default_value = (.40, .385, .36, 1); br.inputs["Color2"].default_value = (.49, .47, .44, 1); br.inputs["Mortar"].default_value = (.25, .24, .22, 1); g.l(v, br.inputs["Vector"])
    nz = g.n("ShaderNodeTexNoise", i_Scale=2.5, i_Detail=9.); g.l(v, nz.inputs["Vector"]); g.set(g.mix(br.outputs["Color"], g.ramp(nz.outputs["Fac"], [(.3, (.84, .83, .81)), (.7, (1.06, 1.05, 1.03))]), 1., "MULTIPLY"), .33)     # honed sandstone flags
    N("wool").set((.62, .59, .54), .95); N("wool_dark").set((.20, .235, .25), .95); N("sofa_v3").set((.58, .54, .48), .95); N("chair_v3").set((.40, .36, .305), .95); N("bed_linen").set((.82, .80, .76), .9); N("throw").set((.27, .33, .34), .95); N("steel_dark").set((.18, .185, .19), .4, .9); N("paper").set((.75, .73, .69), .8); N("lime_joint").set((.50, .485, .46), .95); N("frame_out").set((.085, .088, .092), .42, .75)
    if PF.PLAIN: PF.materials(b)


def recess_outside(g, sx, less):
    """The two walls beside the set-back front door stand in the weather as far as its glass (25 modules from the lake face)."""
    ab = g.n("ShaderNodeMath", operation="ABSOLUTE"); g.l(sx.outputs[0], ab.inputs[0]); lt = g.n("ShaderNodeMath", operation="LESS_THAN", i_1=9. * F); g.l(ab.outputs[0], lt.inputs[0]); mu = g.n("ShaderNodeMath", operation="MULTIPLY", i_1=(3 * M_ - 1.3 - .25) * F); g.l(lt.outputs[0], mu.inputs[0]); ad = g.n("ShaderNodeMath", operation="ADD"); g.l(sx.outputs[1], ad.inputs[0]); g.l(mu.outputs[0], ad.inputs[1]); g.l(ad.outputs[0], less.inputs[0])


# ------------------------------------------------------------ the house
def house(b):
    K = {}; Z_ = np.load(D / "scene.npz")
    for k in Z_.files: n, m, q = k.split("|"); K.setdefault(n, {"mat": m})[q] = Z_[k]
    bev = dict(stones_in_sandstone=.012, stones_in_granite=.012, saddles=.02, stones_roof=.035, stones_frame=.03, stones_in_recess=.02, porch_chimneys=.04, lake_door=.012, lake_door_out=.012, frames=.012, frames_out=.012, fins=.025)
    for n, q in K.items():
        o = b["mesh"](n, q["v"], q["f"], q["mat"])
        if n == "stones_roof" and os.environ.get("RH_ROOF"):             # the roof from off-colour rejects (roof.py)
            sys.path.insert(0, str(Path(__file__).resolve().parent)); import roof; roof.apply({**b, "photo": photo}, o, os.environ["RH_ROOF"])
        if n in bev: e = o.modifiers.new("b", "BEVEL"); e.width = bev[n] * F; e.segments = 2; e.limit_method = "ANGLE"; e.angle_limit = math.radians(28); e.use_clamp_overlap = True


def heater(b, x, y):
    """v2's soapstone column with the twisting flutes, cut to this hall's height, its fire on four sides."""
    sys.path.insert(0, str(MAIN)); from rockhouse import heater as HT
    V, T, jt, cav = HT.Column().mesh(); V = V - np.array([HT.C[0], HT.C[1], 0]); lo, hi = V[:, 2].min(), V[:, 2].max(); H = Z(18) - .95; z = V[:, 2] - lo; k = (H - 9.) / (hi - lo - 9.); V[:, 2] = np.where(z < 9., z, 9. + (z - 9.) * k); s = .86; V[:, :2] *= s
    me = bpy.data.meshes.new("heater_column"); me.from_pydata(((V + (x, y, 0)) * F).tolist(), [], np.asarray(T).tolist()); [setattr(p, "use_smooth", True) for p in me.polygons]
    for n, a in (("jt", jt), ("cav", cav)): me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", np.asarray(a, "f4"))
    me.materials.append(b["MAT"]["soapstone"]); o = bpy.data.objects.new("heater_column", me); b["col"]("house").objects.link(o); b["cyl"]("hearth", "honed_black", x, y, 0, .08, 3.5, n=64)
    f0 = -lo + HT.FB["zf"]                                               # the firebox's floor; the firebox, embers and logs are export.firebox()'s
    if (MAIN / "out/textures/fire.png").exists():                         # v2's flame cards, each on its own cell of the flipbook
        Q = HT.flame_cards(); P = [((p[0] - HT.C[0]) * s + x, (p[1] - HT.C[1]) * s + y, p[2] - lo) for C_, _ in Q for p in C_]; q = b["mesh"]("flame", P, [list(range(4 * k, 4 * k + 4)) for k in range(len(Q))], "fire"); uv = q.data.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [c for _, U in Q for t in U for c in t])
    loft_flue(b, x, y)
    d = bpy.data.lights.new("fire", "POINT"); d.energy = 34; d.color = (1, .52, .22); d.shadow_soft_size = .2; o = bpy.data.objects.new("fire", d); o.location = (x * F, y * F, (f0 + 1.) * F); b["col"]("lights").objects.link(o)


def loft_flue(b, x, y):
    """The flue between the heater's column and the chimney: a plain round soapstone column in the loft on the heater's axis, three drums, up into the lined
    slope; from its head a shallow box under the slope to the ridge at W3, in the lining's plaster, that carries the insulated flue pipe (not drawn: it is inside)."""
    bpy.context.view_layer.update(); lining = bpy.data.objects["lining"]; z0 = Z(18)
    def ceil(px, py):
        hit, p, *_ = lining.ray_cast(Vector((px, py, z0 + .5)) * F, Vector((0, 0, 1))); assert hit, (px, py); return p.z / F
    ya, yb = y - .6, y + .6; za, zb = ceil(x, ya), ceil(x, yb); k = (zb - za) / (yb - ya); plane = lambda py: za + k * (py - ya)       # the south slope
    r, n = .75, 72; A = [(x + r * math.cos(t), y + r * math.sin(t), math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    H = ceil(x, y - r) - z0; rings = [[(px, py, z0) for px, py, _, _ in A]]
    for j in (z0 + H / 3, z0 + 2 * H / 3):                              # two fine joints, slightly recessed
        rings += [[(px - d * c, py - d * sn, j + dz) for px, py, c, sn in A] for dz, d in ((-.006, 0), (-.006, .02), (.006, .02), (.006, 0))]
    rings.append([(px, py, plane(py) + .2) for px, py, _, _ in A])
    def solid(name, rings, mat, smooth):
        m = len(rings[0]); V = [p for q in rings for p in q]; f = [list(range(m)), list(range((len(rings) - 1) * m, len(rings) * m))] + [[j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i] for j in range(len(rings) - 1) for i in range(m)]
        o = b["mesh"](name, V, f, mat, "house"); g = bmesh.new(); g.from_mesh(o.data); bmesh.ops.recalc_face_normals(g, faces=g.faces)
        if smooth:
            for q in g.faces: q.smooth = True
            for e in g.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle() < math.radians(32)
        g.to_mesh(o.data); g.free(); return o
    solid("flue_column", rings, "soapstone", True)
    W, end, ridge = 1.52, Vector((X(37) - .75, Y(14))), I_D[0] / 2            # the box: along a straight line in plan from the column's head to under the chimney
    d = Vector((end.x - x, end.y - y)).normalized(); e = Vector((d.y, -d.x)) * W / 2; p0 = Vector((x, y)) - d * .78
    t1 = (ridge + 1. - y) / d.y; p1 = Vector((x, y)) + d * t1; P = [p0 + e, p1 + e, p1 - e, p0 - e]
    def clip(P, axis, lim):                                              # cut the footprint at the wall's face and at the ridge
        out = []
        for i, a in enumerate(P):
            c = P[(i + 1) % len(P)]; ia, ic = a[axis] <= lim, c[axis] <= lim
            if ia: out.append(a)
            if ia != ic: out.append(a.lerp(c, (lim - a[axis]) / (c[axis] - a[axis])))
        return out
    P = clip(clip(P, 0, X(37) + .05), 1, ridge)
    solid("flue_box", [[(p.x, p.y, plane(p.y) - .35) for p in P], [(p.x, p.y, plane(p.y) + .1) for p in P]], "plaster", False)
    lo, up = 35.42, plane(ridge) + .1                                    # the chimney's foot (export.outside: 35.5 ft, 2.7 ft square) hangs past both faces of W3 under the ridge: boxed in, flat below
    solid("flue_foot_1", [[(q, ridge - (up - lo), lo), (q, ridge + (up - lo), lo), (q, ridge, up)] for q in (X(38) - .02, X(38) + .86)], "plaster", False)     # the attic hall's face; "flue_head" below boxes the loft's
    ch = bpy.data.objects["porch_chimneys"]; low = min(v.co.z / F for v in ch.data.vertices if v.co.z / F > 30 and abs(v.co.y / F - Y(14)) < 2 and abs(v.co.x / F - X(37)) < 2)           # the chimney's foot comes down through the ridge's ceiling
    b["bx"]("flue_head", "plaster", min(p.x for p in P if p.y > ridge - 1.5) - .01, Y(14) - 1.45, low - .1, X(37) + .06, Y(14) + 1.45, low + 1.5, 0, "house")
    for n in ("flue_box", "flue_foot_1", "flue_head"):                    # one solid with the lining: separate, their faces crossed it in ragged hairlines
        m = lining.modifiers.new(n, "BOOLEAN"); m.operation = "UNION"; m.solver = "EXACT"; m.object = bpy.data.objects[n]
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(lining.evaluated_get(bpy.context.evaluated_depsgraph_get())); lining.modifiers.clear(); lining.data = me
    for n in ("flue_box", "flue_foot_1", "flue_head"): bpy.data.objects.remove(bpy.data.objects[n])


I_D = []                                                                 # the house's depth, for loft_flue()


def furnish(b, I):
    I_D[:] = [I["D"]]
    bx, cyl, tube, light, many, sofa, chair, stool, lamp, mesh, MAT = (b[k] for k in ("bx", "cyl", "tube", "light", "many", "sofa", "chair", "stool", "lamp", "mesh", "MAT")); warm = (1, .90, .78); f1, f2 = Z(10), Z(18); rnd = random.Random(3)
    # ---- great hall: the fire on the line of the two arches; sofa with its back to the hall's low bookcase, two chairs by the bare wall
    hx, hy = X(37) - 2.9, Y(7.5); heater(b, hx, hy); bx("rug", "wool", X(24.2), Y(4.2), 0, X(33.2), Y(11.8), .05, 0); sofa(X(25.4), Y(11.9), X(33), Y(14.2), 0, "N", "sofa_v3", 3); bx("lowcase", "oak_x", X(25.2), Y(14.25), 0, X(33.2), Y(14.95), 2.5, .02); bx("ctable", "oak_x", X(27.0), Y(7.0), .95, X(31.0), Y(9.0), 1.2, .03); many("cleg", "steel_dark", [(x, y, 0, x + .12, y + .12, .95) for x in (X(27.2), X(30.7)) for y in (Y(7.2), Y(8.7))])
    [bx("book", m, X(28) + .03 * k, Y(7.6), 1.2 + .11 * k, X(28.9), Y(8.4), 1.3 + .11 * k, .01) for k, m in enumerate(("book2", "paper", "book3"))]; cyl("bowl", "white_ceramic", X(30), Y(8.1), 1.2, 1.45, .3, .5, n=32); sofa(X(34.2), Y(1.9), X(36.7), Y(4.3), 0, "E", "chair_v3", 1); sofa(X(34.2), Y(10.9), X(36.7), Y(13.3), 0, "E", "chair_v3", 1); lamp(X(26), Y(14.6), 2.5); lamp(X(32.4), Y(14.6), 2.5); [bx("book", m, X(28) + .5 * k, Y(14.35), 2.5, X(28) + .5 * k + .42, Y(14.8), 2.62 + .1 * (k % 3), .01) for k, m in enumerate(("book2", "paper", "book3", "throw"))]
    # ---- foyer: bench by the bare wall, rug
    bx("rug", "wool_dark", X(27.2 if DEEP else 28.4), Y(19.8), 0, X(32.8 if DEEP else 33), Y(24.2 if DEEP else 25.6), .05, 0); ye = 25 - 1. * DEEP; bx("bench", "oak_y", X(35.5), Y(20.4), 1.3, X(36.85), Y(ye), 1.5, .03); many("bench_leg", "oak_z", [(x, y, 0, x + .2, y + .2, 1.3) for x in (X(35.6), X(36.6)) for y in (Y(20.6), Y(ye - .4))])
    # ---- dining
    bx("dtable", "oak_y", X(15.6), Y(3.9), 2.28, X(18.4), Y(11.1), 2.48, .03); many("dleg", "oak_z", [(x, y, 0, x + .3, y + .3, 2.28) for x in (X(15.8), X(17.9)) for y in (Y(4.4), Y(10.4))]); [chair(x, Y(4.9 + 1.7 * i), f, "chair_v3") for i in range(4) for x, f in ((X(15.6) - .5, "E"), (X(18.4) + .5, "W"))]; cyl("vase", "white_ceramic", X(17), Y(7.5), 2.48, 3.3, .17, .26, n=28); bx("sideboard", "oak_x", X(13.6), Y(13.35), .4, X(20.4), Y(14.75), 2.7, .02)
    def pend(x, y, low, top, r=.62): cyl("cord", "black", x, y, low + .5, top, .012, n=6, c="lights"); cyl("shade", "linen", x, y, low, low + .5, r, r * .72, n=36, c="lights"); cyl("bulb", "lamp", x, y, low + .06, low + .2, r * .45, n=20, c="lights"); light(x, y, low - .02, r * 1.5, r * 1.5, 12, warm)
    [pend(X(17), Y(v), 6.1, f1 - .95) for v in (5.2, 7.5, 9.8)]; [pend(X(7.45), Y(v), 6.4, f1 - .95, .45) for v in ((5.2, 7.9) if PF.KITCHEN else (4.6, 6.6, 8.6))]
    def gooseneck(x, y):
        """One bent tube: up from the island's top, half a circle over towards the sink, a short way down."""
        r, z = .37, 4.3; P = [(x, y, 3.0), (x, y, z)] + [(x - r + r * math.cos(a), y, z + r * math.sin(a)) for a in np.linspace(0, math.pi, 25)[1:]] + [(x - 2 * r, y, z - .14)]
        o = tube(P, .042, "brushed_steel"); o.data.bevel_resolution = 6; o.data.use_fill_caps = True; cyl("tap_foot", "brushed_steel", x, y, 3.0, 3.09, .085, n=32); bx("tap_lever", "brushed_steel", x - .035, y + .06, 3.3, x + .035, y + .36, 3.37, .02)
    def undercut(a, b, c, d, hole, z=2.0):
        """The island's body, hollow where the sink's bowl hangs."""
        x0, y0, x1, y1 = hole[0] - .09, hole[1] - .09, hole[2] + .09, hole[3] + .09
        bx("island", "oak_z", a, b, .3, c, d, z, .005)
        for q in ((a, b, x0, d), (x1, b, c, d), (x0, b, x1, y0), (x0, y1, x1, d)): bx("island", "oak_z", q[0], q[1], z, q[2], q[3], 2.83, 0)
    def rounded(x0, y0, x1, y1, r, k=8):
        """A rectangle with rounded corners, counterclockwise."""
        return [(cx + r * math.cos(a), cy + r * math.sin(a)) for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 1), (x0 + r, y0 + r, 2), (x1 - r, y0 + r, 3)) for a in np.linspace(a0 * math.pi / 2, (a0 + 1) * math.pi / 2, k)]
    def counter_with_bowl(a, b, c, d, hole):
        """The stone top cut out with a polished edge, and under it a brushed steel bowl .75 ft deep with rounded corners and a drain."""
        x0, y0, x1, y1 = hole; r = .14
        for q in ((a, b, x0, d), (x1, b, c, d), (x0, b, x1, y0), (x0, y1, x1, d)): bx("island_top", "counter", q[0], q[1], 2.83, q[2], q[3], 3.0, 0)
        for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1)):      # the cut-out's round corners
            P = [(cx, cy)] + [(cx + sx * r * (1 - math.sin(t)), cy + sy * r * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 9)]; n = len(P); P = P if sx * sy > 0 else P[::-1]
            mesh("island_top", [(x, y, z) for z in (2.83, 3.0) for x, y in P], [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], "counter", "furniture")
        ring = lambda inset, z: [(x, y, z) for x, y in rounded(x0 + inset, y0 + inset, x1 - inset, y1 - inset, max(r - inset, .03))]
        L = [ring(.11, 2.08), ring(.04, 2.10), ring(.0, 2.17), ring(-.02, 2.83), ring(-.07, 2.83), ring(-.07, 2.80), ring(-.05, 2.80), ring(-.03, 2.17), ring(.08, 2.05)]; n = len(L[0])
        f = [list(range(n)), list(range((len(L) - 1) * n, len(L) * n))[::-1]] + [[k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n] for k in range(len(L) - 1) for i in range(n)]
        o = mesh("sink_bowl", [p for q in L for p in q], f, "brushed_steel", "furniture"); g = bmesh.new(); g.from_mesh(o.data); bmesh.ops.recalc_face_normals(g, faces=g.faces)
        for q in g.faces: q.smooth = True
        for e in g.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle() < math.radians(40)
        g.to_mesh(o.data); g.free()
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2; cyl("drain", "brushed_steel", mx, my, 2.08, 2.092, .17, n=32); cyl("drain_hole", "black", mx, my, 2.092, 2.095, .09, n=32)
    # ---- kitchen: counters west and north, island on the line of the arches
    if PF.KITCHEN: PF.kitchen(b, f1)
    else:
        xw, yn = X(1.72), Y(14.8); d = 2.1
        def run(ax, a, b_, z0=.33, z1=2.85, tall=False, n=None):
            """Cupboards against the west (ax y) or north wall (ax x), from a to b_."""
            n = n or max(1, round((b_ - a) / 2.0)); w = (b_ - a) / n
            (bx("carcass", "oak_z", xw + .02, a, z0, xw + d - .08, b_, z1, 0) if ax == "y" else bx("carcass", "oak_z", a, yn - d + .08, z0, b_, yn - .02, z1, 0)); (bx("toe", "black", xw + .02, a, 0, xw + d - .3, b_, z0, 0) if ax == "y" else bx("toe", "black", a, yn - d + .3, 0, b_, yn - .02, z0, 0))
            for i in range(n):
                u, v = a + i * w + .015, a + (i + 1) * w - .015; L = [(z0 + .02, z1 - .02)] if tall else [(z0 + .02, 2.05), (2.08, z1 - .02)]
                for p, q in L: bx("front", "oak_z", xw + d - .08, u, p, xw + d, v, q, .01) if ax == "y" else bx("front", "oak_z", u, yn - d, p, v, yn - d + .08, q, .01)
                m = (u + v) / 2; h = (3.0, 4.6) if tall else None
                if tall: bx("pull", "brushed_steel", xw + d, v - .16, h[0], xw + d + .07, v - .11, h[1], .01) if ax == "y" else bx("pull", "brushed_steel", v - .16, yn - d - .07, h[0], v - .11, yn - d, h[1], .01)
                else: bx("pull", "brushed_steel", xw + d, m - .3, 2.55, xw + d + .07, m + .3, 2.59, .01) if ax == "y" else bx("pull", "brushed_steel", m - .3, yn - d - .07, 2.55, m + .3, yn - d, 2.59, .01)
        run("y", Y(1.9), Y(10.2)); bx("counter", "counter", xw, Y(1.85), 2.85, xw + d + .08, Y(10.2), 3.0, .01); bx("splash", "counter", xw, Y(1.85), 3.0, xw + .06, Y(10.2), 4.6, 0); bx("fridge", "stainless", xw, Y(10.25), .2, xw + d + .05, Y(12.85), 7.0, .03); bx("fridge_gap", "black", xw + d + .04, Y(11.55) - .015, .25, xw + d + .06, Y(11.55) + .015, 6.95, 0); [bx("fhandle", "brushed_steel", xw + d + .12, Y(11.55) + s, 2.6, xw + d + .2, Y(11.55) + s + .08, 5.4, .02) for s in (-.3, .22)]; run("y", Y(12.9), Y(14.75), tall=True, z1=7.0, n=1); bx("over", "oak_z", xw, Y(10.25), 7.0, xw + d, Y(14.75), 8.2, .01)
        for y in (Y(10.2), Y(12.85)): bx("fridge_end", "oak_z", xw, y, 0, xw + d + .05, y + .05 * M_, 7.0, .004)       # full-height oak on both sides of the fridge: no slot beside it
        x0, x1 = X(4.3), X(7.7); run("x", X(3.55), x0 - .03, n=1); run("x", x1 + .03, X(8.2), n=1); bx("range", "stainless", x0, yn - d - .06, .3, x1, yn - .05, 2.95, .02); bx("oven", "black", x0 + .25, yn - d - .09, .8, x1 - .25, yn - d - .05, 2.0, .02); tube([(x0 + .3, yn - d - .2, 2.2), (x1 - .3, yn - d - .2, 2.2)], .035, "brushed_steel"); [cyl("knob", "brushed_steel", x0 + .45 + .62 * i, 2.62, yn - d - .16, yn - d - .05, .07, axis="y", n=14) for i in range(6)]; bx("range_top", "black", x0 + .05, yn - d + .05, 2.95, x1 - .05, yn - .1, 3.02, .01); bx("hood", "plaster", x0 - .1, yn - 1.9, 5.8, x1 + .1, yn - .01, 6.7, .04); bx("hood", "plaster", x0 + .6, yn - 1.5, 6.7, x1 - .6, yn - .01, f1 - .95, .04); bx("hood_lip", "oak_x", x0 - .15, yn - 1.95, 5.65, x1 + .15, yn - .01, 5.82, .02); light((x0 + x1) / 2, yn - 1., 5.6, 2.4, .5, 8, warm)
        for a, b_ in ((X(3.55), x0), (x1, X(8.2))): bx("counter", "counter", a, yn - d - .08, 2.85, b_, yn - .02, 3.0, .01)
        bx("splash", "counter", X(3.55), yn - .06, 3.0, X(8.2), yn - .01, 5.6, 0); ix0, ix1, iy0, iy1 = X(6.0), X(8.9), Y(3.2), Y(9.9); sink = (ix0 + .5, Y(5.6), ix0 + 1.8, Y(7.4)); undercut(ix0 + .1, iy0 + .15, ix1 - 1.1, iy1 - .15, sink); bx("island_toe", "black", ix0 + .3, iy0 + .3, 0, ix1 - 1.3, iy1 - .3, .3, 0); counter_with_bowl(ix0, iy0, ix1, iy1, sink); [bx("island_end", "oak_z", ix0 + .05, y, 0, ix1 - .05, y + .16, 2.83, .01) for y in (iy0 + .02, iy1 - .18)]; [bx("ifront", "oak_z", ix0 + .03, iy0 + .25 + 1.86 * i, .32, ix0 + .1, iy0 + .25 + 1.86 * i + 1.83, 2.8, .01) for i in range(4)]
        gooseneck(ix0 + 2.0, Y(6.5)); [stool(ix1 + .15, Y(4.1 + 1.6 * i), 0, "E", 2.2, "chair_v3") for i in range(4)]; cyl("bowl", "white_ceramic", X(7.9), Y(8.6), 3.0, 3.35, .35, .65, n=36)
    # ---- landing library: books on the west wall, two chairs, glass guard to the hall
    z = f1; x0, y0, y1 = X(23) + .02, Y(15.4), Y(21.4); w = (y1 - y0) / 3; H = [z + .12 + k * 1.2 for k in range(7)]; S = {}
    if PF.PLAIN: PF.standards(b, x0, y0, y1, z, H, z + 7.4)
    else: many("shelf_side", "oak_z", [(x0, y0 + k * w - .04, z, x0 + 1.05, y0 + k * w + .04, z + 7.4) for k in range(4)]); many("shelf", "oak_y", [(x0, y0, h, x0 + 1.05, y1, h + .08) for h in H])
    for k in range(3):
        for h in H[:-1]:
            y = y0 + k * w + .1
            while y < y0 + (k + 1) * w - .3:
                if rnd.random() < .16: y += rnd.uniform(.3, .9); continue
                t = rnd.uniform(.07, .17); S.setdefault(rnd.choice(("book1", "book2", "book3", "paper", "linen", "fabric", "throw", "paper")), []).append((x0 + .06, y, h + .08, x0 + .06 + rnd.uniform(.55, .72), y + t, h + .08 + rnd.uniform(.62, .86) * 1.1)); y += t + .006
    for m, q in S.items(): many("books", m, q)
    if DEEP: sofa(X(34.4), Y(18.7), X(36.7), Y(21.0), z, "E", "chair_v3", 1); sofa(X(34.4), Y(22.3), X(36.7), Y(24.6), z, "E", "chair_v3", 1); tx, ty = X(35.9), Y(21.65)                       # against the bare wall, clear of the glass
    else: sofa(X(25.4), Y(22.6), X(27.7), Y(24.9), z, "N", "chair_v3", 1); sofa(X(32.3), Y(22.6), X(34.6), Y(24.9), z, "N", "chair_v3", 1); tx, ty = X(30), Y(23.8)
    tr = .55 if DEEP else .71; bx("stable", "oak_x", tx - tr, ty - tr, z + 1.5, tx + tr, ty + tr, z + 1.62, .02); cyl("stem", "steel_dark", tx, ty, z, z + 1.5, .06); lamp(tx, ty, z + 1.62)
    for xh, yh in () if FRONT == "now" else ((1.5, Y(25) + .28 if DEEP else Y(28) - .64), (-14.8, Y(28) - .64)):       # long pulls on the two outer doors
        bx("pull_out", "brushed_steel", xh - .05, yh + .14, 2.2, xh + .05, yh + .22, 5.6, .02); [bx("pull_out", "brushed_steel", xh - .03, yh, q, xh + .03, yh + .16, q + .06, .005) for q in (2.5, 5.2)]
    if FRONT == "mirror":                                               # a pull on each leaf of the lake door, on both faces, by the meeting stiles
        for s, side in ((-1, "w"), (1, "e")):
            for y, out_ in ((.62, -1), (.88, 1)):
                bx("pull_lake_" + side, "brushed_steel", s * .17 - .025, min(y + out_ * .10, y + out_ * .15), 3.0, s * .17 + .025, max(y + out_ * .10, y + out_ * .15), 4.4, .012)
                for q in (3.2, 4.15): bx("pull_lake_" + side, "brushed_steel", s * .17 - .018, min(y, y + out_ * .12), q, s * .17 + .018, max(y, y + out_ * .12), q + .05, .005)
    bx("rug", "wool", X(25), Y(17), z, X(35), Y(24.6), z + .04, 0)
    y = Y(15); bx("guard", "glass", X(23) + .05, y + .06, z + .05, X(37) - .05, y + .1, z + 3.4, 0); bx("guard_shoe", "brushed_steel", X(23) + .02, y + .02, z - .02, X(37) - .02, y + .14, z + .2, .005); bx("guard_rail", "brushed_steel", X(23) + .02, y + .03, z + 3.4, X(37) - .02, y + .13, z + 3.5, .01); bx("fascia", "oak_x", X(23) + .02, y - .05, z - 1.0, X(37) - .02, y + .02, z, .01)
    # ---- stairs: on the open side of the stone fins one raked sheet of laminated glass to each flight, held by a button into every tread, the handrail on top
    RAILS = []                                                          # each flight's rail: (x, y at its foot or head beside the floor, y at its far end, height of the rail at y)
    for k, xa, xb, yf, s, n, z0, z1 in I["flights"]:
        u, v = (X(45) - .06, X(45) - .015) if xa > 40 else (X(41) + .015, X(41) + .06); r = Z(z1 - z0) / (n + 1); T = Y(I["T"])
        ya, yb = Y(yf), Y(yf) + s * (T * n + Y(.06)); line = lambda y, z0=z0, r=r, yf=yf, s=s, T=T: Z(z0) + r + (y - Y(yf)) * s * r / T        # through the treads' front edges
        V = [(x, y, line(y) + dz) for x in (u, v) for y, dz in ((ya, -.35), (yb, -.35), (yb, 2.86), (ya, 2.86))]
        F4 = [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]; F4 = F4 if s > 0 else [f[::-1] for f in F4]
        mesh("guard", V, [f[::-1] for f in F4], "glass", "furniture"); RAILS.append(((u + v) / 2, ya, yb, s, lambda y, line=line: line(y) + 2.91))        # its top 2.96 ft (902 mm) over the nosings
        for i in range(n):
            y = Y(yf) + s * (T * i + .14); cyl("guard_button", "brushed_steel", y, Z(z0) + r * (i + 1) - .12, *((u - .025, X(45) + .05) if xa > 40 else (X(41) - .05, v + .025)), .05, axis="x", n=20)

    def bent(P, R):
        """The corners of the line P rounded, each to its own radius in R."""
        P = [Vector(p) for p in P]; out = [P[0]]
        for a, c, d, R in zip(P, P[1:], P[2:], R):
            p, q = c + (a - c).normalized() * min(R, (a - c).length / 2), c + (d - c).normalized() * min(R, (d - c).length / 2)
            out += [p * (1 - t) ** 2 + c * 2 * t * (1 - t) + q * t * t for t in np.linspace(0, 1, 13)]
        return out + [P[-1]]

    for k, (xa0, ya, xb0, yb), zz in I["land"]:                          # one round rail up a flight, along the landing's edge and up the next; where it ends it turns down into the glass
        (x0, a0, _, s0, z0_), (x1, _, b1, s1, z1_) = RAILS[2 * k], RAILS[2 * k + 1]; yl = Y(ya) + .15
        foot, head = a0 + s0 * .02, b1 - s1 * .07; c0, c1 = (x0, yl, z0_(yl)), (x1, yl, z1_(yl))
        P = bent([(x0, foot, z0_(foot) - .22), (x0, foot, z0_(foot)), c0, c1, (x1, head, z1_(head)), (x1, head, z1_(head) - .22)], (.09, .3, .3, .09))     # the ends turn tight: full height to the first and the top nosing
        o = tube(P, .05, "brushed_steel"); o.data.bevel_resolution = 6; o.data.use_fill_caps = True; o["rail"] = k
        u, v = X(41) + .06, X(45) - .06; top = lambda x: c1[2] + (c0[2] - c1[2]) * (x - x1) / (x0 - x1) - .05
        V = [(x, y, z) for y in (Y(ya) + .13, Y(ya) + .17) for x, z in ((u, Z(zz) + .1), (v, Z(zz) + .1), (v, top(v)), (u, top(u)))]
        mesh("guard", V, [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], "glass", "furniture")
    bx("guard", "glass", X(41), Y(18.07) - .2, z + .05, X(45), Y(18.07) - .16, z + 3.4, 0); bx("guard_rail", "brushed_steel", X(41), Y(18.07) - .23, z + 3.4, X(45), Y(18.07) - .13, z + 3.5, .01)
    if FRONT == "mirror":                                               # the foyer's oak wardrobe opposite the bench; a wash stand and mirror in the main bath, seen when its glass is clear
        yy = [19.25 + 1.78 * k for k in range(4)]; bx("wardrobe", "oak_z", X(23) + .02, Y(19.25), .3, X(24.72), Y(yy[3]), 8.0, .01); bx("wardrobe_toe", "black", X(23) + .02, Y(19.3), 0, X(24.5), Y(yy[3]) - .05, .3, 0)
        for p, q in zip(yy, yy[1:]): bx("wardrobe_door", "oak_z", X(24.72), Y(p) + .012, .32, X(24.72) + .07, Y(q) - .012, 7.98, .008); bx("pull", "brushed_steel", X(24.72) + .07, Y(q) - .2, 3.2, X(24.72) + .13, Y(q) - .16, 4.6, .01)
    # ---- every other room, its doors and the light fittings (rooms.py)
    if FRONT == "mirror": sys.path.insert(0, str(Path(__file__).parent)); import rooms; rooms.rooms(b, I, MAIN)      # the earlier sketches of the front keep their bare rooms


# ------------------------------------------------------------ the lot
def lot(b, season, I):
    g = v2("landscape/preview.py", "\na = [q for q in"); obj, lmesh, OUT, PL, MJ, SE = (g[k] for k in ("obj", "mesh", "OUT", "PL", "MJ", "SE")); base = bpy.data.objects.new("lot", None); b["col"]("site").objects.link(base); base.location = (-X0 * F, 0, 0)
    def put(me, loc=(0, 0, 0), yaw=0., s=1.):
        o = bpy.data.objects.new(me.name, me); o.location = loc; o.rotation_euler = (0, 0, yaw); o.scale = (s,) * 3; o.parent = base; b["col"]("site").objects.link(o); return o
    sm = lambda s: dict(terrain=lambda: g["ground_mat"](season), water=lambda: g["water_mat"](season), setts=lambda: g["stone_mat"]("setts", season), stone=lambda: g["stone_mat"]("drystone", season), granite=lambda: g["stone_mat"]("bedrock", season), flagstone=lambda: g["stone_mat"]("flagstone", season))[s]()
    for f in ("terrain_near", "terrain_far", "lake", "driveway", "path"): put(lmesh(OUT / f"{f}.glb", (lambda _: g["ground_mat"](season, True)) if f == "terrain_far" else sm))
    MAT = b["MAT"]; MAT["meadow"] = g["ground_mat"](season)
    def ground(name, V, T):
        """A piece of ground in the house's feet, with the terrain's texture scale."""
        o = b["mesh"](name, V, T, "meadow", "site"); me = o.data; uv = me.uv_layers.new(name="UVMap"); co = (np.asarray(V)[:, :2] + (X0, 0)) * F / 4 + (0, 1); ix = np.array([l.vertex_index for l in me.loops]); uv.data.foreach_set("uv", co[ix].astype("f4").ravel()); [setattr(p, "use_smooth", True) for p in me.polygons]; return o
    # what lay under v2's house: lawn between the terraces and the old ground, falling away from the walls
    DN = I["D"]; ter = [(-35.4, -11., 35.4, 0., -.12), (-6.5, DN, 6.5, DN + 7.2, -.12), (-19.5, DN, -12.0, DN + 5., -.12)] if FRONT == "now" else [(-35.4, -11., 35.4, 0., -.12), *([(-19., DN, 19., DN + 4., -.12)] if FRONT == "mirror" else [(-6.5, DN, 6.5, DN + 7.2, -.12)] if FRONT == "lined" else [(-8.2, DN, 8.2, DN + 4., -.12)]), *([(-19.0, DN, -6.5 if FRONT == "lined" else -8.2, DN + 4., -.12)] if FRONT != "mirror" else [])]; wall = (-36.2, -.8, 36.2, DN + .8, 0)
    X_, Y_ = np.linspace(-73.5, 73.5, 100), np.linspace(-28.5, 75.5, 80); dist = lambda x, y: min(math.hypot(max(q[0] - x, 0, x - q[2]), max(q[1] - y, 0, y - q[3])) for q in ter + [wall]); edge = lambda x, y: min(x + 73.5, 73.5 - x, y + 28.5, 75.5 - y); rise = lambda x, y: 1.17 * (lambda t: t * t * (3 - 2 * t))(max(0, min(1, edge(x, y) / 9.))) * max(0, 1 - dist(x, y) / 26.)
    V = [(x, y, -1.60 + rise(x, y) if edge(x, y) > .01 else -2.4) for y in Y_ for x in X_]; n = len(X_); ground("lawn", V, [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(len(Y_) - 1) for i in range(n - 1)])
    for q in ter: b["bx"]("terrace", "flags_out", q[0], q[1], -.75, q[2], q[3], -.06, .02, c="site")
    gz = lambda x, y: -1.60 + rise(x, y) if edge(x, y) > 1.6 else -1.70
    def walk(P, z0, y1, low=0.):
        """Flags laid on the ground along P, (x west, x east, y) at each step; z0: height at the house."""
        V = []; n = len(P)
        for k, (u, v, y) in enumerate(P): t = min(1, k * 1.0 / 4); z = max(gz(u, y), gz(v, y)) * t + (1 - t) * z0 + (.09 - low) * t; V += [(u, y, z), (v, y, z), (u, y, z - 1.2), (v, y, z - 1.2)]
        T = [q for k in range(n - 1) for a in (4 * k,) for q in ([a, a + 1, a + 5, a + 4], [a + 2, a, a + 4, a + 6], [a + 1, a + 3, a + 7, a + 5])]; b["mesh"]("walk", V, T, "flags_out", "site")
    L_ = lambda a, b_, t: a + (b_ - a) * t; yy = [DN + (3.9 if DEEP else 7.1) + 3. * k for k in range(45)]; walk([(L_(-3.4, -4.6, min(1, k / 12)), L_(3.4, 4.6, min(1, k / 12)), y) for k, y in enumerate(yy)], -.13, 170); yy = [DN + 4.9 + 2.6 * k for k in range(12)]; FRONT == "now" and walk([(L_(-17.6, -4.2, (k / 11) ** 1.5), L_(-13.8, -.6, (k / 11) ** 1.5), y) for k, y in enumerate(yy)], -.13, 70, .04)
    b["many"]("steps", "granite_v3", [(-14, -12.2 - 1.1 * k, -1.9, 14, -11.0 - 1.1 * k, -.62 - .5 * k) for k in range(2)], c="site")
    # plants: v2's, less those where the hill is; the near ones detailed
    rng = np.random.default_rng(5); hx, cnt = 60., 0; eye = np.array([-30., -60.]); small = lambda k: "impostor" not in MJ["meshes"][k]["slots"]
    def plant(k, x, y, z, yaw, s, d):
        nonlocal cnt; I_ = MJ["meshes"][k]; sp = I_.get("species")
        if sp is None: l = 0 if d < 90 else 1; q = f"{k}_{l}_{season}"; me = bpy.data.meshes.get(q) or lmesh(OUT / f"{k}_LOD{l}.glb", lambda s_: g["stone_mat"](I_["slots"][s_], season, 1., k), q)
        else:
            tree = not small(k); l = (0 if d < 150 else 1 if d < 260 else 2) if tree or k.startswith("sapling") else (0 if d < 110 else 1); var = None
            if season == "autumn" and not SE[SE[sp].get("same_as", sp)]["evergreen"]: vs = SE[SE[sp].get("same_as", sp)]["autumn"]["variants"]; var = str(rng.choice(list(vs), p=np.array([q["share"] for q in vs.values()]) / sum(q["share"] for q in vs.values())))
            me = g["plant"](k, sp, l, season, var, .12 if season == "autumn" and sp not in ("grass", "wildflowers", "woodfern", "bracken") else 0.)
        put(me, (x * F, y * F, z * F), math.radians(yaw), s); cnt += 1
    for key, L in PL.items():
        far = key.startswith("far_"); k = key[4:] if far else key; sp = MJ["meshes"][k].get("species"); tree = not small(k)
        for x, y, z, yaw, s in L:
            u, v = x - X0, y; d = math.hypot(max(abs(u) - 36, 0), max(-v, 0, v - 34)); r = 9 if tree or k.startswith("sapling") else 1.
            if abs(u) < 37 + r and -16 - r < v < DN + 8 + r or (abs(u) < 74 and -29 < v < 76) or (tree and abs(u) < 60 and 20 < v < 120): continue
            if tree and v < 0 and abs(u) < 60 + .25 * -v and v > -175: continue                                  # the view to the lake
            if d > 210 and not tree and sp is not None: continue
            if far or (tree and d > 420):
                ev = SE[sp]["evergreen"]; rows = 2 if ev else 4; row = dict(summer=0, autumn=0, snow=1)[season] if ev else dict(summer=0, autumn=1, snow=3)[season]; q = f"{k}_imp_{row}"; put(bpy.data.meshes.get(q) or lmesh(OUT / f"{k}_LOD3.glb", lambda _: g["imp_mat"](sp, row, rows), q), (x * F, y * F, z * F), math.radians(yaw), s); cnt += 1; continue
            plant(k, x, y, z, yaw, s, d)
    for x in np.arange(-34.5, 35, 2.6):                                  # low juniper, fern and blueberry along the walls, clear of the doors and the terrace
        if abs(x) < (20 if FRONT == "mirror" else 8 + DEEP) or -20.5 < x < (-11 if FRONT == "now" else 0): continue
        plant(str(rng.choice(["juniper_A", "juniper_B", "blueberry_A", "sweetfern_A", "bracken_A"])), x + X0 + rng.uniform(-.4, .4), DN + 2.4 + rng.uniform(-.4, .8), -.62, rng.uniform(0, 360), rng.uniform(.55, .85), 40)
    for y in np.arange(3, DN - 1, 2.8):
        for s in (-1, 1): plant(str(rng.choice(["juniper_A", "juniper_B", "blueberry_A", "blueberry_B"])), s * (37.9 + rng.uniform(0, .8)) + X0, y + rng.uniform(-.5, .5), -.62, rng.uniform(0, 360), rng.uniform(.5, .8), 40)
    for x, y in rng.uniform((-105, -60), (105, 108), (7600, 2)):                           # rougher grass, thinning out into the lawn
        inn = abs(x) < 73 and -28 < y < 75; o_ = 0 if not inn else 46 - min(46, dist(x, y) * 1.6)
        if dist(x, y) < .8 or (abs(x) < 8 and y > DN) or (FRONT == "now" and -20 < x < -5 and DN < y < 74) or (abs(x) < 15.5 and -14.6 < y < 0) or rng.random() < o_ / 48.: continue
        z = -1.60 + rise(x, y) if inn else -1.73; plant(str(rng.choice(["lawn_A", "lawn_B", "grass_A", "grass_B", "daisy_A"], p=[.36, .36, .12, .12, .04])), x + X0, y, z - .04, rng.uniform(0, 360), rng.uniform(.55, .95), 40)
    print("plants and stones on the lot", cnt)


def sun(sc, h, az):
    o = bpy.data.objects.get("sun"); o.data.energy = 4.2 if h > 1 else 0.; o.rotation_euler = (math.radians(90 - h), 0, math.radians(180 - az)); sk = next(n for n in sc.world.node_tree.nodes if n.type == "TEX_SKY")
    if hasattr(sk, "sun_elevation"): sk.sun_elevation = math.radians(h); sk.sun_rotation = math.radians(az)


def build(season):
    b = v2("blender/build_scene.py", "\nmain()"); sc = bpy.context.scene; materials(b); I = json.loads((D / "scene.json").read_text()); house(b); furnish(b, I); lot(b, season, I)
    g = v2("landscape/bl.py", "\ndef setup"); w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = next(n for n in t.nodes if n.type == "BACKGROUND"); sk = t.nodes.new("ShaderNodeTexSky"); ty = [e.identifier for e in sk.bl_rna.properties["sky_type"].enum_items]; sk.sky_type = next(x for x in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "PREETHAM") if x in ty)
    if hasattr(sk, "sun_disc"): sk.sun_disc = False
    hs = t.nodes.new("ShaderNodeHueSaturation"); lp = t.nodes.new("ShaderNodeLightPath"); mr = t.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = .4; mr.inputs[4].default_value = .85; t.links.new(lp.outputs["Is Camera Ray"], mr.inputs[0]); t.links.new(mr.outputs[0], hs.inputs["Saturation"]); t.links.new(sk.outputs[0], hs.inputs["Color"]); t.links.new(hs.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .24
    d = bpy.data.lights.new("sun", "SUN"); d.energy = 4.2; d.angle = math.radians(.6); d.color = (1, .92, .81); o = bpy.data.objects.new("sun", d); b["col"]("lights").objects.link(o); sun(sc, 42, 222)
    cd = bpy.data.cameras.new("cam"); cd.clip_start, cd.clip_end = .05, 5000; cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam; sc["season"] = season
    sc.render.engine = "CYCLES"; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.view_settings.view_transform = "AgX"; c = sc.cycles; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = "OPTIX"; c.max_bounces = 9; c.diffuse_bounces = 5; c.glossy_bounces = 3; c.transparent_max_bounces = 160; c.sample_clamp_indirect = 5; c.caustics_reflective = c.caustics_refractive = False; sc.render.use_persistent_data = True
    print("objects", len(bpy.data.objects), "meshes", len(bpy.data.meshes)); bpy.ops.wm.save_as_mainfile(filepath=str(D / f"v3_{season}.blend"), compress=True)


def shoot(size, spp, names):
    S = v2("blender/stills.py", '\nif __name__ == "__main__"'); sc = bpy.context.scene; S["gpu"](); S["look"](sc); sc.render.resolution_percentage = size; sc.cycles.samples = spp; P = D / "pics"; P.mkdir(exist_ok=True); se = sc.get("season", "summer")
    for n in names or SHOTS:
        for o in ("glass_bath", "glass_door"):                                 # NAME_private: the switchable glass without its current
            if o in bpy.data.objects: bpy.data.objects[o].data.materials[0] = bpy.data.materials["frosted"] if n.endswith("_private") else next(m for m in bpy.data.objects["glass"].data.materials)
        e, t, l, x, s = SHOTS[n.removesuffix("_private")]; S["aim"](sc.camera, e, t, l)
        for o in sc.objects:                                                    # the flames are cards: only those that face the camera
            if o.name.startswith("flame"): q = o.matrix_world @ o.data.polygons[0].center; d = sc.camera.location - q; d.z = 0; o.hide_render = abs(o.data.polygons[0].normal.dot(d.normalized())) < .8
        sun(sc, *(s or (38, 215))); sc.view_settings.exposure = x - (.5 if se == "snow" and s else 0); sc.render.filepath = str(P / f"{n}_{se}{'' if size == 100 else '_small'}.png"); bpy.ops.render.render(write_still=True); print("shot", n)


if A and A[0] == "build": build(A[1] if len(A) > 1 else "summer")
elif A: shoot(int(A[0]), int(A[1]), A[2:])
