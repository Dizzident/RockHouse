"""blender -b -P blender/build_scene.py  ->  out/rockhouse.blend, out/rockhouse.glb
Loads solids made by rockhouse.scene (feet) and adds materials, furniture, landscape and light. Scene units: metres."""
import json
import math
import random
import sys
from pathlib import Path
import bpy
import bmesh
import numpy as np

ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / "out"; F = 0.3048
M = json.loads((OUT / "model.json").read_text()); random.seed(7); rng = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene; COL = {}


def col(n):
    if n not in COL: c = bpy.data.collections.new(n); SC.collection.children.link(c); COL[n] = c
    return COL[n]


# ------------------------------------------------------------ materials
MAT = {}


class N:
    """Small node-graph helper."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = next(n for n in s.t.nodes if n.type == "BSDF_PRINCIPLED"); MAT[name] = s.m
    def n(s, typ, **k):
        x = s.t.nodes.new(typ)
        for a, v in k.items():
            if a.startswith("i_"):
                key = a[2:]; key = int(key) if key.isdigit() else key.replace("_", " "); x.inputs[key].default_value = v
            else: setattr(x, a, v)
        return x
    def l(s, a, b): s.t.links.new(a, b)
    def coord(s, scale=(1, 1, 1), kind="Object"):
        c = s.n("ShaderNodeTexCoord"); mp = s.n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale; s.l(c.outputs[kind], mp.inputs["Vector"]); return mp.outputs["Vector"]
    def ramp(s, fac, stops):
        r = s.n("ShaderNodeValToRGB"); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
        s.l(fac, r.inputs["Fac"]); return r.outputs["Color"]
    def mix(s, a, b, fac, mode="MIX"):
        x = s.n("ShaderNodeMix", data_type="RGBA", blend_type=mode); f, A, B = x.inputs[0], x.inputs[6], x.inputs[7]
        for q, v in ((f, fac), (A, a), (B, b)):
            if hasattr(v, "node"): s.l(v, q)
            else: q.default_value = v if q is f else (*v, 1)
        return x.outputs[2]
    def bump(s, h, strength=.2, dist=.01):
        b = s.n("ShaderNodeBump"); b.inputs["Strength"].default_value = strength; b.inputs["Distance"].default_value = dist; s.l(h, b.inputs["Height"]); s.l(b.outputs["Normal"], s.b.inputs["Normal"])
    def set(s, color=None, rough=.5, metal=0.0, **k):
        if color is not None:
            if hasattr(color, "node"): s.l(color, s.b.inputs["Base Color"])
            else: s.b.inputs["Base Color"].default_value = (*color, 1)
        s.b.inputs["Roughness"].default_value = rough; s.b.inputs["Metallic"].default_value = metal
        for a, v in k.items(): s.b.inputs[a.replace("_", " ")].default_value = v
        return s.m


def granite(name, stops, rough=.5, island=True, joints=None, spk=220):
    g = N(name); v = g.coord(); a = g.n("ShaderNodeTexVoronoi", i_Scale=spk); g.l(v, a.inputs["Vector"]); b = g.n("ShaderNodeTexNoise", i_Scale=spk * .35, i_Detail=4.0); g.l(v, b.inputs["Vector"])
    sp = g.ramp(a.outputs["Color"], [(.05, (.05, .05, .055)), (.22, (.32, .32, .33)), (.6, (.62, .61, .6)), (1, (.86, .84, .82))])
    c = g.mix(sp, g.ramp(b.outputs["Fac"], [(.35, (.35, .35, .36)), (.65, (.75, .73, .71))]), .45)
    if island: geo = g.n("ShaderNodeNewGeometry"); tint = g.ramp(geo.outputs["Random Per Island"], stops)
    else: tint = g.ramp(b.outputs["Fac"], stops)
    c = g.mix(c, tint, 1.0, "MULTIPLY")
    if joints:
        w, h_, ax = joints; br = g.n("ShaderNodeTexBrick", i_Scale=1.0); br.inputs["Mortar Size"].default_value = .004; br.inputs["Brick Width"].default_value = w; br.inputs["Row Height"].default_value = h_; br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (.78, .78, .8, 1); br.inputs["Mortar"].default_value = (.12, .12, .12, 1); g.l(v, br.inputs["Vector"]); c = g.mix(c, br.outputs["Color"], 1.0, "MULTIPLY")
    return g.set(c, rough)


def mats():
    granite("granite", [(0, (.52, .50, .49)), (.3, (.66, .62, .59)), (.55, (.44, .44, .46)), (.8, (.74, .60, .54)), (1, (.58, .56, .56))], .42)
    granite("granite_roof", [(0, (.20, .21, .23)), (.5, (.28, .28, .30)), (.8, (.36, .31, .30)), (1, (.24, .25, .27))], .48)
    granite("granite_smooth", [(0, (.6, .58, .57)), (1, (.5, .5, .5))], .35, island=False); granite("counter", [(0, (.30, .31, .33)), (1, (.46, .46, .48))], .12, island=False, spk=260); granite("detail", [(0, (.55, .53, .53)), (1, (.45, .45, .47))], .5, island=False, spk=160)
    granite("flags", [(0, (.62, .60, .58)), (1, (.74, .72, .70))], .3, island=False, joints=(.91, .61, "xy")); granite("flags_out", [(0, (.34, .33, .32)), (1, (.44, .43, .42))], .6, island=False, joints=(1.2, .9, "xy"))
    g = N("sandstone"); v = g.coord(); s = g.n("ShaderNodeSeparateXYZ"); g.l(v, s.inputs[0]); ad = g.n("ShaderNodeMath", operation="ADD"); g.l(s.outputs[0], ad.inputs[0]); g.l(s.outputs[1], ad.inputs[1]); cb = g.n("ShaderNodeCombineXYZ"); g.l(ad.outputs[0], cb.inputs[0]); g.l(s.outputs[2], cb.inputs[1])
    br = g.n("ShaderNodeTexBrick", i_Scale=1.0); br.inputs["Brick Width"].default_value = 1.1; br.inputs["Row Height"].default_value = .6; br.inputs["Mortar Size"].default_value = .004; br.inputs["Color1"].default_value = (.63, .46, .28, 1); br.inputs["Color2"].default_value = (.74, .58, .38, 1); br.inputs["Mortar"].default_value = (.33, .24, .15, 1); g.l(cb.outputs[0], br.inputs["Vector"])
    nz = g.n("ShaderNodeTexNoise", i_Scale=3.0, i_Detail=8.0); g.l(g.coord((1, 1, 9)), nz.inputs["Vector"]); c = g.mix(br.outputs["Color"], g.ramp(nz.outputs["Fac"], [(.3, (.72, .62, .52)), (.7, (1.0, .95, .88))]), .8, "MULTIPLY"); g.bump(nz.outputs["Fac"], .25, .01); g.set(c, .85)
    def wood(name, a, b, rough, plank=None, axis=(1, 14, 14)):
        g = N(name); nz = g.n("ShaderNodeTexNoise", i_Scale=2.2, i_Detail=6.0, i_Distortion=.6); g.l(g.coord(axis), nz.inputs["Vector"]); c = g.ramp(nz.outputs["Fac"], [(.3, a), (.7, b)])
        if plank:
            br = g.n("ShaderNodeTexBrick", i_Scale=1.0); br.inputs["Brick Width"].default_value = 2.1; br.inputs["Row Height"].default_value = .18; br.inputs["Mortar Size"].default_value = .0015; br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (.74, .72, .70, 1); br.inputs["Mortar"].default_value = (.2, .15, .1, 1); g.l(g.coord(), br.inputs["Vector"]); c = g.mix(c, br.outputs["Color"], 1.0, "MULTIPLY")
        g.set(c, rough)
    wood("oak_floor", (.36, .21, .10), (.52, .33, .17), .32, plank=True); [wood("oak_" + a, (.38, .22, .11), (.54, .34, .18), .4, axis=x) for a, x in (("x", (1, 12, 12)), ("y", (12, 1, 12)), ("z", (12, 12, 1)))]; [wood("wood_" + a, (.26, .14, .07), (.38, .22, .12), .35, axis=x) for a, x in (("x", (1, 12, 12)), ("y", (12, 1, 12)), ("z", (12, 12, 1)))]; MAT["oak"] = MAT["oak_x"]; wood("oak_door", (.30, .16, .07), (.42, .24, .12), .4, axis=(14, 14, 1)); wood("lumber", (.62, .46, .28), (.78, .62, .42), .7); MAT["wood"] = MAT["wood_x"]
    N("drywall").set((.83, .81, .77), .9); N("theater_wall").set((.10, .11, .155), .95); N("ceiling").set((.88, .87, .85), .95); N("dark_panel").set((.055, .055, .07), .9); N("carpet").set((.10, .075, .115), 1.0); N("cabinet").set((.055, .085, .09), .42); N("cabinet_light").set((.70, .67, .60), .5)
    N("stainless").set((.62, .63, .65), .27, 1.0); N("black_steel").set((.025, .025, .028), .38, .7); N("bronze").set((.06, .05, .045), .4, .8); N("brass").set((.75, .52, .22), .25, 1.0); N("black").set((.01, .01, .01), .35); N("white_ceramic").set((.84, .84, .83), .12); N("chrome").set((.80, .81, .83), .07, 1.0); N("mirror").set((.88, .89, .89), .02, 1.0); N("display").set((.03, .10, .12), .15)
    for n, c in (("fabric", (.46, .42, .36)), ("fabric_blue", (.10, .16, .24)), ("linen", (.80, .77, .71)), ("linen_green", (.20, .27, .22)), ("leather", (.16, .05, .03)), ("rug", (.24, .17, .12)), ("rug_grey", (.50, .49, .47)), ("bark", (.10, .07, .05)), ("book1", (.35, .08, .06)), ("book2", (.08, .15, .25)), ("book3", (.45, .36, .2)), ("food", (.6, .45, .2))): g = N(n); nz = g.n("ShaderNodeTexNoise", i_Scale=120.0); g.bump(nz.outputs["Fac"], .15, .003); g.set(c, .9 if n != "leather" else .4)
    g = N("needles"); geo = g.n("ShaderNodeObjectInfo"); g.set(g.ramp(geo.outputs["Random"], [(0, (.012, .035, .014)), (1, (.035, .07, .022))]), .8)
    g = N("ground"); nz = g.n("ShaderNodeTexNoise", i_Scale=.12, i_Detail=10.0); g.l(g.coord(), nz.inputs["Vector"]); n2 = g.n("ShaderNodeTexNoise", i_Scale=6.0, i_Detail=8.0); g.l(g.coord(), n2.inputs["Vector"]); gr = g.ramp(n2.outputs["Fac"], [(.3, (.035, .06, .015)), (.7, (.10, .13, .04))]); rk = g.ramp(n2.outputs["Fac"], [(.3, (.16, .15, .145)), (.7, (.32, .29, .28))]); g.bump(n2.outputs["Fac"], .5, .06); g.set(g.mix(gr, rk, g.ramp(nz.outputs["Fac"], [(.55, (0, 0, 0)), (.60, (1, 1, 1))])), .95)
    g = N("water"); nz = g.n("ShaderNodeTexNoise", i_Scale=.6, i_Detail=5.0); g.l(g.coord(), nz.inputs["Vector"]); g.bump(nz.outputs["Fac"], .12, .1); g.set((.01, .03, .04), .05)
    # glass: clear to shadow rays so daylight gets in
    m = bpy.data.materials.new("glass"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputMaterial"); gl = t.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.0; tr = t.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (.93, .96, .95, 1); fr = t.nodes.new("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.35; lp = t.nodes.new("ShaderNodeLightPath"); mu = t.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mx = t.nodes.new("ShaderNodeMixShader")
    t.links.new(fr.outputs[0], mu.inputs[0]); t.links.new(lp.outputs["Is Camera Ray"], mu.inputs[1]); t.links.new(mu.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(gl.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); MAT["glass"] = m
    def em(n, c, s): g = N(n); g.set((0, 0, 0), 1); g.b.inputs["Emission Color"].default_value = (*c, 1); g.b.inputs["Emission Strength"].default_value = s; return g
    em("lamp", (1, .78, .52), 14); em("downlight", (1, .86, .68), 9); g = em("screen", (.25, .45, .8), .55); im = OUT / "stills" / "exterior_south.png"
    if im.exists(): t = g.n("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(im)); t.image.pack(); g.l(t.outputs[0], g.b.inputs["Emission Color"])
    em("flame", (.15, .35, 1.0), 6)


# ------------------------------------------------------------ geometry helpers (feet in)
def mesh(name, v, f, mat, c="house", uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata((np.asarray(v) * F).tolist(), [], np.asarray(f).tolist() if not isinstance(f, list) else f); me.materials.append(MAT[mat]); me.update(); o = bpy.data.objects.new(name, me); col(c).objects.link(o); return o


def bx(name, mat, x0, y0, z0, x1, y1, z1, bev=.02, c="furniture", seg=2):
    if mat in ("oak", "wood"): d = (x1 - x0, y1 - y0, z1 - z0); mat += "_" + "xyz"[d.index(max(d))]         # grain runs along the piece
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; o = mesh(name, v, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], mat, c)
    if bev:
        b = o.modifiers.new("b", "BEVEL"); b.width = min(bev, .45 * min(x1 - x0, y1 - y0, z1 - z0)) * F; b.segments = seg
        if bev > .06: [setattr(p, "use_smooth", True) for p in o.data.polygons]
    return o


def cyl(name, mat, x, y, z0, z1, r, r1=None, n=20, c="furniture", axis="z"):
    r1 = r if r1 is None else r1; A = [2 * math.pi * i / n for i in range(n)]; P = [(r * math.cos(a), r * math.sin(a), z0) for a in A] + [(r1 * math.cos(a), r1 * math.sin(a), z1) for a in A]
    P = [(x + p[0], y + p[1], p[2]) for p in P] if axis == "z" else ([(p[2], x + p[0], y + p[1]) for p in P] if axis == "x" else [(x + p[0], p[2], y + p[1]) for p in P])
    o = mesh(name, P, [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], mat, c)
    for p in o.data.polygons[2:]: p.use_smooth = True
    return o


def light(x, y, z, sx, sy, power, color=(1, .84, .66), rot=(0, 0, 0), c="lights"):
    d = bpy.data.lights.new("area", "AREA"); d.shape = "RECTANGLE"; d.size, d.size_y = sx * F, sy * F; d.energy = power; d.color = color; o = bpy.data.objects.new("area", d); o.location = (x * F, y * F, z * F); o.rotation_euler = rot; o.visible_camera = o.visible_glossy = False; col(c).objects.link(o); return o


# ------------------------------------------------------------ house
def house():
    for p in sorted((OUT / "scene").glob("*.npz")):
        d = np.load(p, allow_pickle=False); c = "detail" if p.stem.startswith("detail") else ("site" if str(d["mat"]) == "flags_out" else "house"); mt = str(d["mat"]); mt = ("oak_z" if "trim" in p.stem else "oak_y" if "stringer" in p.stem or "stair_rail" in p.stem else "oak_x") if mt == "oak" else mt; mesh(p.stem, *(grid_cut(d["v"], d["f"]) if p.stem.startswith(("drywall", "partitions", "theater_walls", "ceilings")) else (d["v"], d["f"])), mt, c)
    for s, x in (("L", 55.62), ("R", 56.38)):                               # front door pulls move with the leaves
        for y in (35.46, 36.04): yy = 35.65 if y < 35.75 else 35.85; [(setattr(o, "parent", bpy.data.objects["door_front_" + s])) for o in [tube([(x, y, 2.4), (x, y, 5.4)], .045, "bronze")] + [tube([(x, yy, z), (x, y, z)], .035, "bronze") for z in (2.7, 5.1)]]


def grid_cut(v, f, step=3.0):
    """Cut big wall faces on a grid. A long thin triangle mostly behind furniture would otherwise count as hidden in the light bake and come out black."""
    b = bmesh.new(); V = [b.verts.new(p) for p in v]
    for t in f:
        try: b.faces.new([V[i] for i in t])
        except ValueError: pass
    b.normal_update(); bmesh.ops.dissolve_limit(b, angle_limit=math.radians(.2), verts=b.verts, edges=b.edges)
    for ax in range(3):
        c = [p.co[ax] for p in b.verts]; n = [0., 0., 0.]; n[ax] = 1.
        for q in np.arange(math.ceil(min(c) / step) * step + .37, max(c), step): o = [0., 0., 0.]; o[ax] = q; bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=o, plane_no=n, dist=1e-4)
    bmesh.ops.triangulate(b, faces=b.faces); b.verts.index_update(); r = [tuple(p.co) for p in b.verts], [[q.index for q in t.verts] for t in b.faces]; b.free(); return r


def kitchen():
    e = M["p"]["plan"]["length"] - M["p"]["wall"]["finish"]
    def run_x(x0, x1, y0, y1, n, face):                                  # south run, doors face north
        w = (x1 - x0) / n; bx("toe", "black", x0, y0, 0, x1, y1 - .25, .33, 0); bx("carcass", "cabinet", x0, y0, .33, x1, y1 - .08, 2.83, 0)
        for i in range(n): bx("door", "cabinet", x0 + i * w + .02, y1 - .08, .36, x0 + (i + 1) * w - .02, y1, 2.1, .015); bx("drawer", "cabinet", x0 + i * w + .02, y1 - .08, 2.14, x0 + (i + 1) * w - .02, y1, 2.8, .015); bx("pull", "brass", x0 + (i + .5) * w - .25, y1, 2.45, x0 + (i + .5) * w + .25, y1 + .07, 2.49, .01)
    def run_y(x1, y0, y1, n, z0=.33, z1=2.83, dep=2.0, sgn=-1, drawers=True, mat="cabinet"):      # fronts face west (sgn -1) or east
        w = (y1 - y0) / n; xf = x1 + sgn * dep; a, b = sorted((x1, xf - sgn * .08)); bx("carcass", mat, a, y0, z0, b, y1, z1, 0)
        if z0 < 1: bx("toe", "black", *((a + .2, y0, 0, b, y1, z0) if sgn < 0 else (a, y0, 0, b - .2, y1, z0)), 0)
        for i in range(n):
            p, q = sorted((xf, xf - sgn * .08)); ya, yb = y0 + i * w + .02, y0 + (i + 1) * w - .02
            if drawers: bx("door", mat, p, ya, z0 + .03, q, yb, 2.1, .015); bx("drawer", mat, p, ya, 2.14, q, yb, z1 - .03, .015); zz = 2.45
            else: bx("door", mat, p, ya, z0 + .02, q, yb, z1 - .02, .015); zz = z0 + .3
            p, q = sorted((xf, xf + sgn * .07)); bx("pull", "brass", p, (ya + yb) / 2 - .25, zz, q, (ya + yb) / 2 + .25, zz + .04, .01)
    run_x(93, e - 2, .75, 2.7, 8, 1); run_y(e, 2.7, 10.5, 4); run_y(e, 15.5, 19.4, 2); run_y(e, .75, 10.3, 5, 4.6, 8.5, 1.1, drawers=False); run_y(e, 15.7, 19.4, 2, 4.6, 8.5, 1.1, drawers=False)
    # counters with real sink cut-outs
    def top_with_sink(x0, y0, x1, y1, s):
        a, b, c, d = s; z0, z1 = 2.83, 3.0
        for r in ((x0, y0, a, y1), (c, y0, x1, y1), (a, y0, c, b), (a, d, c, y1)): bx("counter", "counter", r[0], r[1], z0, r[2], r[3], z1, 0)
        bx("sink_floor", "counter", a, b, 2.0, c, d, 2.08, 0)
        for r in ((a - .08, b - .08, a, d + .08), (c, b - .08, c + .08, d + .08), (a, b - .08, c, b), (a, d, c, d + .08)): bx("sink_wall", "counter", r[0], r[1], 2.0, r[2], r[3], 2.83, 0)
        cyl("drain", "stainless", (a + c) / 2, (b + d) / 2, 2.08, 2.1, .14)
    top_with_sink(93, .75, e, 2.8, (96.9, 1.05, 100.1, 2.45)); bx("counter", "counter", e - 2.1, 2.8, 2.83, e, 10.5, 3.0, 0); bx("counter", "counter", e - 2.1, 15.5, 2.83, e, 19.4, 3.0, 0); bx("splash", "counter", e - .06, 2.8, 3.0, e, 19.4, 4.6, 0)
    top_with_sink(99, 6.2, 104, 20.8, (101.9, 12.0, 103.5, 14.7))
    def faucet(x, y, dx, dy):
        cyl("faucet", "brass", x, y, 3.0, 4.25, .045)
        for i in range(8):
            a0, a1 = math.pi * i / 8, math.pi * (i + 1) / 8; P = [(x + dx * .3 * (1 - math.cos(a)), y + dy * .3 * (1 - math.cos(a)), 4.25 + .3 * math.sin(a)) for a in (a0, a1)]; tube(P, .04, "brass")
        cyl("faucet", "brass", x + dx * .6, y + dy * .6, 3.95, 4.26, .045)
    faucet(98.5, .92, 0, 1); faucet(101.75, 13.35, 1, 0)
    bx("island_core", "cabinet_light", 100.2, 6.5, .33, 103.72, 20.5, 2.83, 0); bx("island_toe", "black", 100.4, 6.7, 0, 103.5, 20.3, .33, 0)
    for i in range(7):
        y = 6.5 + i * 2; bx("idoor", "cabinet_light", 103.72, y + .02, .36, 103.8, y + 1.98, 2.1, .015); bx("idrawer", "cabinet_light", 103.72, y + .02, 2.14, 103.8, y + 1.98, 2.8, .015); bx("pull", "brass", 103.8, y + .75, 2.45, 103.87, y + 1.25, 2.49, .01); bx("ipanel", "cabinet_light", 100.12, y + .1, .45, 100.2, y + 1.9, 2.7, .015)
    for k in range(5):
        x, y = 98.25, 8.15 + 2.6 * k; bx("stool_seat", "leather", x - .65, y - .62, 2.15, x + .65, y + .62, 2.4, .1, seg=3); bx("stool_back", "leather", x - .72, y - .6, 2.5, x - .55, y + .6, 3.2, .07, seg=3)
        for a, b in ((-.5, -.5), (.5, -.5), (-.5, .5), (.5, .5)): cyl("leg", "black_steel", x + a, y + b, 0, 2.2, .045, n=8)
        bx("foot", "black_steel", x - .5, y - .52, .7, x + .5, y - .48, .75, 0); bx("foot", "black_steel", x - .5, y + .48, .7, x + .5, y + .52, .75, 0); bx("stoolpost", "black_steel", x - .66, y - .05, 2.3, x - .6, y + .05, 2.8, 0)
    # range, hood, refrigerator
    xf = e - 2.3; bx("range", "stainless", xf, 10.52, .3, e, 15.48, 2.95, .03); bx("range_top", "black", xf + .15, 10.6, 2.95, e - .1, 15.4, 3.0, 0); bx("range_back", "stainless", e - .12, 10.52, 2.95, e, 15.48, 3.6, .02)
    for y0, y1 in ((10.7, 12.9), (13.1, 15.3)): bx("oven", "black", xf - .04, y0 + .2, .9, xf, y1 - .2, 1.9, .02); bx("ohandle", "stainless", xf - .2, y0 + .1, 2.15, xf - .13, y1 - .1, 2.22, .03)
    for i in range(10): cyl("knob", "brass", 10.95 + i * .455, 2.6, xf - .12, xf, .09, axis="x", n=14)
    for i in range(4):
        for a in (.62, 1.6):
            x, y = xf + a, 11.15 + i * 1.23; cyl("burner", "black", x, y, 3.0, 3.06, .22)
            for t in (-.35, 0, .35): bx("grate", "black_steel", x - .45, y + t - .025, 3.1, x + .45, y + t + .025, 3.15, 0); bx("grate", "black_steel", x + t - .025, y - .5, 3.1, x + t + .025, y + .5, 3.15, 0)
    v = [(e - 2.0, 10.5, 6), (e, 10.5, 6), (e, 15.5, 6), (e - 2.0, 15.5, 6), (e - 2.0, 10.5, 6.6), (e, 10.5, 6.6), (e, 15.5, 6.6), (e - 2.0, 15.5, 6.6), (e - 1.1, 12, 8.6), (e, 12, 8.6), (e, 14, 8.6), (e - 1.1, 14, 8.6), (e - 1.1, 12, 12), (e, 12, 12), (e, 14, 12), (e - 1.1, 14, 12)]; f = [[3, 2, 1, 0]]
    for b in (0, 4, 8): f += [[b + i, b + (i + 1) % 4, b + 4 + (i + 1) % 4, b + 4 + i] for i in range(4)]
    mesh("hood", v, f, "stainless", "furniture"); xr = e - 2.5
    bx("fridge", "stainless", xr + .1, 19.5, .1, e, 24.5, 7.5, .02)
    for y0, y1, h_ in ((19.52, 21.98, 21.75), (22.02, 24.48, 22.15)): bx("fridge_door", "stainless", xr, y0, 2.3, xr + .12, y1, 7.45, .03); bx("fridge_drawer", "stainless", xr, y0, .25, xr + .12, y1, 2.25, .03); bx("fhandle", "stainless", xr - .17, h_, 3.2, xr - .1, h_ + .09, 6.2, .03); bx("fhandle2", "stainless", xr - .17, y0 + .4, 1.9, xr - .1, y1 - .4, 1.98, .03)
    for y in (9.5, 13.5, 17.5): cyl("pend_cord", "black", 101.5, y, 7.4, 12, .015, n=6); cyl("pend_shade", "brass", 101.5, y, 6.7, 7.4, .55, .12, n=32); cyl("pend_bulb", "lamp", 101.5, y, 6.68, 6.8, .2)
    for k, (x, y, r) in enumerate(((101, 18, .45),)): cyl("bowl", "white_ceramic", x, y, 3.0, 3.3, .3, .55, n=32); [cyl("apple", "food", x + a, y + b, 3.25, 3.45, .13, .09) for a, b in ((0, 0), (.22, .1), (-.2, .12), (.02, -.23))]
    # pantry
    for x0, y0, x1, y1 in ((e - 1.4, 26.9, e, 35.2), (103, 28.9, 104.2, 35.2), (107.5, 25.5, e, 26.9)):
        for z in (.4, 1.7, 3.0, 4.2, 5.4, 6.6, 7.8): bx("shelf", "oak", x0, y0, z, x1, y1, z + .08, .01)
        long_y = y1 - y0 > x1 - x0; a0, a1 = (y0, y1) if long_y else (x0, x1)
        for z in (.48, 1.78, 3.08, 4.28, 5.48, 6.68):
            a = a0 + .2
            while a < a1 - .5:
                w, hh = random.uniform(.25, .55), random.uniform(.45, .95); mt = random.choice(["food", "white_ceramic", "book1", "linen", "book3", "stainless", "glassjar"]); mt = "food" if mt == "glassjar" else mt
                if long_y: cyl("jar", mt, (x0 + x1) / 2, a + w / 2, z, z + hh, w * .46, n=14)
                else: cyl("jar", mt, a + w / 2, (y0 + y1) / 2, z, z + hh, w * .46, n=14)
                a += w + random.uniform(.03, .3)


def tube(P, r, mat, c="furniture"):
    cu = bpy.data.curves.new("tube", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r * F; s = cu.splines.new("POLY"); s.points.add(len(P) - 1)
    for q, p in zip(s.points, P): q.co = (p[0] * F, p[1] * F, p[2] * F, 1)
    cu.materials.append(MAT[mat]); o = bpy.data.objects.new("tube", cu); col(c).objects.link(o); return o


def sofa(x0, y0, x1, y1, z, back, mat="fabric", n=3):
    """back: side of the backrest, one of N S E W."""
    bx("sofa_base", mat, x0 + .08, y0 + .08, z + .28, x1 - .08, y1 - .08, z + 1.0, .1, seg=3); t, e = .75, .04; r = {"N": (x0 + e, y1 - t, x1 - e, y1 - e), "S": (x0 + e, y0 + e, x1 - e, y0 + t), "E": (x1 - t, y0 + e, x1 - e, y1 - e), "W": (x0 + e, y0 + e, x0 + t, y1 - e)}[back]; bx("sofa_back", mat, r[0], r[1], z + .5, r[2], r[3], z + 2.5, .16, seg=4)
    lx = back in "NS"
    for s in (0, 1):
        if lx: a = x0 if s == 0 else x1 - .7; bx("arm", mat, a, y0, z + .25, a + .7, y1, z + 1.9, .15, seg=4)
        else: a = y0 if s == 0 else y1 - .7; bx("arm", mat, x0, a, z + .25, x1, a + .7, z + 1.9, .15, seg=4)
    for k in range(n):
        if lx: w = (x1 - x0 - 1.4) / n; a = x0 + .7 + k * w; y = (y0, y1 - t) if back == "N" else (y0 + t, y1); bx("cush", mat, a + .02, y[0], z + 1.0, a + w - .02, y[1], z + 1.5, .14, seg=4); yb = (y1 - t - .45, y1 - t + .1) if back == "N" else (y0 + t - .1, y0 + t + .45); bx("bcush", mat, a + .05, yb[0], z + 1.4, a + w - .05, yb[1], z + 2.75, .2, seg=4)
        else: w = (y1 - y0 - 1.4) / n; a = y0 + .7 + k * w; x = (x0, x1 - t) if back == "E" else (x0 + t, x1); bx("cush", mat, x[0], a + .02, z + 1.0, x[1], a + w - .02, z + 1.5, .14, seg=4); xb = (x1 - t - .45, x1 - t + .1) if back == "E" else (x0 + t - .1, x0 + t + .45); bx("bcush", mat, xb[0], a + .05, z + 1.4, xb[1], a + w - .05, z + 2.75, .2, seg=4)


def table(x0, y0, x1, y1, z, top="wood", leg="wood", t=.18, r=.14):
    bx("ttop", top, x0, y0, z - t, x1, y1, z, .03)
    for x in (x0 + .4, x1 - .4):
        for y in (y0 + .4, y1 - .4): bx("tleg", leg, x - r, y - r, 0 if z < 12 else 14, x + r, y + r, z - t, .02)


def chair(x, y, face, mat="fabric_blue"):
    bx("cseat", mat, x - .75, y - .75, 1.35, x + .75, y + .75, 1.6, .07, seg=3); d = {"E": (-.75, -.75, -.6, .75), "W": (.6, -.75, .75, .75), "N": (-.75, -.75, .75, -.6), "S": (-.75, .6, .75, .75)}[face]; bx("cback", mat, x + d[0], y + d[1], 1.5, x + d[2], y + d[3], 3.1, .06, seg=3)
    for a, b in ((-.6, -.6), (.6, -.6), (-.6, .6), (.6, .6)): bx("cleg", "wood", x + a - .06, y + b - .06, 0, x + a + .06, y + b + .06, 1.4, .01)


def lamp(x, y, z, h=2.2):
    cyl("lamp_base", "brass", x, y, z, z + .08, .3); cyl("lamp_stem", "brass", x, y, z, z + h - .7, .04); cyl("lamp_shade", "linen", x, y, z + h - .8, z + h, .5, .36, n=28); cyl("lamp_bulb", "lamp", x, y, z + h - .78, z + h - .6, .2)


def rooms():
    L = 112
    bx("rug", "rug", 49, 5, 0, 67, 20, .04, 0); sofa(53, 17, 63, 20.2, 0, "N"); sofa(48.5, 7.5, 51.6, 15.5, 0, "W", "fabric", 2); sofa(64.4, 7.5, 67.5, 15.5, 0, "E", "fabric", 2); bx("ctable", "counter", 55, 10, 1.15, 61, 13.5, 1.35, .02); [bx("cleg", "black_steel", x, y, 0, x + .15, y + .15, 1.15, 0) for x in (55.3, 60.5) for y in (10.3, 13.1)]; [bx("book", m, 56 + .02 * i, 11 + .03 * i, 1.35 + .12 * i, 57.1, 11.8, 1.46 + .12 * i, .01) for i, m in enumerate(("book1", "book2", "book3"))]
    bx("stable", "wood", 51.8, 17.8, 0, 52.8, 19.2, 1.7, .02); lamp(52.3, 18.5, 1.7); bx("stable", "wood", 63.2, 17.8, 0, 64.2, 19.2, 1.7, .02); lamp(63.7, 18.5, 1.7)
    bx("console", "wood", 68, 24.2, 0, 73, 25.4, 2.7, .02); lamp(69, 24.8, 2.7); cyl("vase", "white_ceramic", 72, 24.8, 2.7, 3.7, .22, .32, n=24)
    # chandelier: rings of light
    for r, z in ((3.2, 17.0), (2.2, 18.6)):
        P = [(56 + r * math.cos(2 * math.pi * i / 48), 12 + r * math.sin(2 * math.pi * i / 48), z) for i in range(49)]; tube(P, .09, "black_steel"); tube([(p[0], p[1], p[2] - .11) for p in P], .05, "lamp")
        for i in range(0, 48, 16): tube([P[i], (56, 12, 24)], .012, "black")
    # wall art
    bx("art", "wood", 73.1, 12 - 4, 5, 73.28, 20, 12, 0) if False else None
    table(81.5, 7, 86, 18, 2.5)
    for k in range(4): chair(80.7, 8.6 + 2.6 * k, "E"); chair(86.8, 8.6 + 2.6 * k, "W")
    for y in (9.5, 12.5, 15.5): cyl("pc", "black", 83.75, y, 6.9, 12, .012, n=6); cyl("ps", "white_ceramic", 83.75, y, 6.3, 6.9, .35, .12, n=28); cyl("pb", "lamp", 83.75, y, 6.28, 6.36, .16)
    table(85, 28.5, 90, 32.5, 2.5); [chair(x, y, f) for x, y, f in ((86.2, 27.8, "N"), (88.8, 27.8, "N"), (86.2, 33.2, "S"), (88.8, 33.2, "S"))]
    # library and den
    bx("shelving_back", "wood", 35.1, 2, 0, 35.3, 23, 9, 0)
    for z in (.3, 1.6, 2.9, 4.2, 5.5, 6.8, 8.1, 8.95):
        bx("bshelf", "wood", 34.1, 2, z, 35.2, 23, z + .07, 0); y = 2.1
        while y < 22.6 and z < 8.5: w = random.uniform(.08, .2); bx("bk", random.choice(["book1", "book2", "book3", "linen", "black"]), 34.3, y, z + .07, 35.05, y + w, z + random.uniform(.75, 1.15), 0); y += w + (.0 if random.random() < .93 else .5)
    for y in (2, 7.2, 12.5, 17.8, 22.93): bx("up", "wood", 34.1, y, 0, 35.2, y + .07, 9, 0)
    table(24, 9, 30, 12, 2.5); chair(27, 13.6, "S", "leather"); lamp(25, 10.5, 2.5, 1.6); sofa(4, 14, 12, 17.1, 0, "N", "fabric_blue"); bx("rug", "rug_grey", 2.5, 5, 0, 14, 16, .04, 0)
    bx("bench", "wood", 42.95 + .1, 33.9, 0, 47, 35.2, 1.5, .03) if False else bx("bench", "wood", 64, 33.8, 0, 70, 35.2, 1.5, .03)
    # mudroom; laundry and bathrooms are in fixtures.py
    bx("mudbench", "wood", .75, 27, 0, 2.3, 34, 1.5, .02); [bx("cubby", "wood", .75, 27 + i * 1.75, 1.5, 2.0, 27.08 + i * 1.75, 7, 0) for i in range(5)]
    for m in (0, 1):
        X = (lambda a, b: (a, b)) if not m else (lambda a, b: (L - b, L - a))
        for a, b, hw, lin in ((.9, 7.9, "w", "linen"), (28.1, 35.1, "e", "linen")):
            x0, x1 = X(a, b); west = (hw == "w") != bool(m); z = 14; hx = (x0 - .15, x0 + .15) if west else (x1 - .15, x1 + .15)
            bx("rug", "rug_grey" if hw == "w" else "rug", x0 + (2.5 if west else -2.5), 7.5, z, x1 + (2.5 if west else -2.5), 18, z + .04, 0); bx("headboard", "wood", hx[0], 9, z, hx[1], 16.5, z + 4.3, .05); bx("bedframe", "wood", x0, 9.3, z + .4, x1, 16.2, z + 1.0, .04); bx("mattress", "linen", x0 + .1, 9.5, z + 1.0, x1 - .05, 16.0, z + 2.0, .15, seg=4)
            d0, d1 = (x0 + 2.4, x1 + .05) if west else (x0 - .05, x1 - 2.4); bx("duvet", "linen_green" if hw == "w" else "fabric_blue", d0, 9.35, z + 1.25, d1, 16.15, z + 2.2, .2, seg=5)
            for y in (9.9, 13.0): p0 = x0 + .4 if west else x1 - 2.0; bx("pillow", "linen", p0, y, z + 2.0, p0 + 1.6, y + 2.6, z + 2.55, .25, seg=5)
            for y in (7.2, 16.9): n0 = x0 if west else x1 - 1.7; bx("night", "wood", n0, y, z, n0 + 1.7, y + 1.6, z + 1.9, .02); lamp(n0 + .85, y + .8, z + 1.9, 1.7)
            q = (x1 + 7.2, x1 + 8.7) if west else (x0 - 8.7, x0 - 7.2); bx("dresser", "wood", q[0], 10, z, q[1], 15.5, z + 2.8, .03)


def art():
    def frame(ax, c, at, z, w, h, cols):
        for i, (g, m) in enumerate(((0, "black"), (.12, "linen"), (.45, cols))):
            d = .05 + .02 * i; a, b = c - w / 2 + g, c + w / 2 - g; s = 1 if at[1] > 0 else -1; lo, hi = sorted((at[0], at[0] + s * d))
            if ax == "x": bx("art", m, a, lo, z + g, b, hi, z + h - g, 0)
            else: bx("art", m, lo, a, z + g, hi, b, z + h - g, 0)
    frame("y", 12.75, (.72, 1), 19.4, 5, 3.2, "linen_green"); frame("y", 12.75, (111.28, -1), 19.4, 5, 3.2, "fabric_blue"); frame("x", 10, (24.58, -1), 18.2, 4.5, 3.4, "rug"); frame("x", 102.5, (24.58, -1), 18.2, 4.5, 3.4, "book3")
    frame("y", 12.75, (35.28, -1), 19.4, 5, 3.2, "rug"); frame("y", 12.75, (76.72, 1), 19.4, 5, 3.2, "linen_green"); frame("x", 83, (24.98, -1), 4, 5, 3.6, "fabric_blue") if False else None




def theater():
    B = -14
    bx("screen_frame", "black", .72, 3.7, B + 2.2, .85, 21.8, B + 12.0 - .4, 0); v = [(.9, 4, B + 2.5), (.9, 21.5, B + 2.5), (.9, 21.5, B + 2.5 + 17.5 * 9 / 16), (.9, 4, B + 2.5 + 17.5 * 9 / 16)]; o = mesh("screen", v, [[0, 1, 2, 3]], "screen", "furniture"); uv = o.data.uv_layers.new(); [setattr(uv.data[i], "uv", q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    for s in ((.72, .8, 3.5), (.72, 22.0, 24.5)): bx("speaker", "black", .75, s[1], B, 2.0, s[2], B + 4.5, .03)
    for y in np.arange(1.2, 24, 4.0):
        pass
    for x in np.arange(4, 35, 5.2): bx("apanel", "dark_panel", x, .7, B + 1, x + 4, .86, B + 10, .02); bx("apanel", "dark_panel", x, 24.45, B + 1, x + 4, 24.6, B + 10, .02) if x < 28 else None; cyl("sconce", "lamp", x - .6, .95, B + 6.2, B + 7, .1) if x > 5 else None
    for k, (x0, h) in enumerate(((13, 0), (19.5, 1), (26, 2))):
        if h: bx("riser", "carpet", x0 - 1, 5.2 + .02 * (h == 1), B, 31.2 - .02 * (h == 1), 24.5, B + h, .02); bx("strip", "lamp", x0 - 1.03, 5.3, B + h - .12, x0 - 1.0, 24.5, B + h - .08, 0)
        for j in range(5):
            y = 6.4 + 3.5 * j; z = B + h; bx("seat", "leather", x0, y + .35, z + .3, x0 + 2.4, y + 2.45, z + 1.5, .18, seg=4); bx("sback", "leather", x0 + 2.1, y + .3, z + .8, x0 + 2.9, y + 2.5, z + 3.5, .22, seg=4)
            for q in (y, y + 2.4): bx("sarm", "leather", x0 - .1, q, z + .1, x0 + 2.8, q + .4, z + 2.0, .12, seg=3)
    bx("bar", "wood", 50, 12, B, 52.5, 24, B + 3.4, .03); bx("bartop", "counter", 49.7, 11.8, B + 3.4, 52.8, 24.2, B + 3.55, .02); bx("popcorn", "book1", 50.5, 20, B + 3.55, 52, 21.5, B + 5.6, .03)
    bx("twall", "theater_wall", .7, 24.52, B, 31.5, 24.6, -2, 0); bx("twall", "theater_wall", 34.5, 24.52, B, 35.3, 24.6, -2, 0); bx("twall", "theater_wall", 31.5, 24.52, B + 7.1, 34.5, 24.6, -2, 0)
    # unfinished side
    bx("boiler", "cabinet_light", 108, 4, B, 111, 7, B + 6.5, .04); cyl("tank", "stainless", 109.5, 10, B, B + 6, 1.1); cyl("tank", "stainless", 109.5, 13.5, B, B + 6, 1.1); [tube([(109.5, y, B + 6), (109.5, y, B + 10), (98, y, B + 10), (90, 30, B + 10)], .06, "brass") for y in (10, 13.5)]
    for x in (78, 84, 90): bx("rack", "black_steel", x, 33, B, x + 5, 35, B + .1, 0); [bx("rackshelf", "lumber", x, 33, B + z, x + 5, 35, B + z + .1, 0) for z in (1.5, 3.5, 5.5)]; [bx("crate", random.choice(["lumber", "fabric", "cabinet_light"]), x + .3 + 1.6 * i, 33.3, B + z + .1, x + 1.6 + 1.6 * i, 34.7, B + z + random.uniform(.9, 1.5), .02) for i in range(3) for z in (1.5, 3.5)]


def doors():
    for d in M["doors"]:
        z = {"basement": -14, "main": 0, "second": 14}[d["level"]]; w = d["w"] - .1; t = .14; x, y = d["x"], d["y"]
        if d["axis"] == "x": s = -1 if y < 25 or d["id"] in ("1W-d", "1W-e", "1W-f") else 1; hx = x - d["w"] / 2 + .05; y0, y1 = sorted((y + s * .3, y + s * (.3 + w))); bx("door", "oak_door", hx, y0, z + .04, hx + t, y1, z + 6.95, .01); bx("knob", "brass", hx - .15, (y1 - .25) if s > 0 else (y0 + .2), z + 3.1, hx + t + .15, (y1 - .2) if s > 0 else (y0 + .25), z + 3.25, .02)
        else: s = -1 if x < 56 else 1; hy = y - d["w"] / 2 + .05; x0, x1 = sorted((x + s * .3, x + s * (.3 + w))); bx("door", "oak_door", x0, hy, z + .04, x1, hy + t, z + 6.95, .01)


# ------------------------------------------------------------ site
def site():
    g = M["p"]["levels"]["grade"]; hx = (-16, 128); hy = (-27, 60)
    xs = np.unique(np.r_[np.linspace(-900, -160, 24), np.linspace(-160, 272, 73), np.linspace(272, 1012, 24), hx]); ys = np.unique(np.r_[np.linspace(-1500, -260, 20), np.linspace(-260, 260, 88), np.linspace(260, 1100, 24), hy])
    def hgt(x, y):
        d = np.hypot(max(hx[0] - x, 0, x - hx[1]), max(hy[0] - y, 0, y - hy[1])); n = 2.2 * math.sin(x * .031 + 1) * math.cos(y * .027) + 1.2 * math.sin(x * .083 + y * .06); a = min(1, max(0, (d - 45) / 120)); z = g + n * a
        if y < -130: t = min(1, (-130 - y) / 130); z -= 34 * (3 * t * t - 2 * t ** 3)
        return z + (max(0, (abs(x - 56) - 260)) * .05 if y > -250 else 0)
    V = [(x, y, hgt(x, y)) for y in ys for x in xs]; nx = len(xs); Fc = []
    for j in range(len(ys) - 1):
        for i in range(nx - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if hx[0] < cx < hx[1] and hy[0] < cy < hy[1]: continue
            a = j * nx + i; Fc.append([a, a + 1, a + nx + 1, a + nx])
    o = mesh("terrain", V, Fc, "ground", "site"); [setattr(p, "use_smooth", True) for p in o.data.polygons]
    mesh("lake", [(-4000, -5000, -27), (4200, -5000, -27), (4200, -190, -27), (-4000, -190, -27)], [[0, 1, 2, 3]], "water", "site")
    # far hills
    for k, (yy, hh, sd) in enumerate(((-2400, 130, 1), (-3400, 230, 2), (1500, 160, 3))):
        X = np.linspace(-4000, 4200, 160); H = -27 + hh * (.45 + .3 * np.sin(X * .0017 + sd) + .18 * np.sin(X * .0053 + 2 * sd) + .05 * np.sin(X * .03)); V = [(x, yy, -40) for x in X] + [(x, yy + (-260 if yy < 0 else 260), h_) for x, h_ in zip(X, H)]; mesh(f"hill{k}", V, [[i, i + 1, 160 + i + 1, 160 + i] for i in range(159)], "needles", "site")
    # spruces: ragged stacked cones
    protos = []
    for v in range(4):
        V, Fc = [], []; H = 1.0; n = 22; layers = 13
        for q in range(layers):
            z0 = .10 + .88 * q / layers; r = .20 * (1 - q / layers) ** .85 + .012; base = len(V); V.append((0, 0, z0 + .13 * (1 - .4 * q / layers)))
            for i in range(n): a = 2 * math.pi * i / n + q; rr = r * rng.uniform(.62, 1.12); V.append((rr * math.cos(a), rr * math.sin(a), z0 - .05 * rng.uniform(.2, 1.2)))
            Fc += [[base, base + 1 + i, base + 1 + (i + 1) % n] for i in range(n)]
        me = bpy.data.meshes.new(f"spruce{v}"); me.from_pydata(V, [], Fc); me.materials.append(MAT["needles"]); protos.append(me)
    k = 0; tries = 0
    while k < 900 and tries < 20000:
        tries += 1; x, y = rng.uniform(-420, 530), rng.uniform(-255, 480); d = np.hypot(max(-5 - x, 0, x - 117), max(-18 - y, 0, y - 48))
        if d < 62 or (y < -18 and abs(x - 56) < 75 + .35 * (-18 - y)) or (y > 40 and abs(x - 56) < 26) or (x > 60 and y > 40 and x < 200 and y < 200 and abs((y - 60) - (x - 70) * 1.1) < 45): continue
        h_ = rng.uniform(28, 62); o = bpy.data.objects.new("tree", protos[k % 4]); o.location = (x * F, y * F, (hgt(x, y) - 1) * F); w = h_ * rng.uniform(.85, 1.15); o.scale = (w * F, w * F, h_ * F); o.rotation_euler = (0, 0, rng.uniform(0, 6.28)); col("site").objects.link(o); k += 1
    for i in range(60):                                                  # glacial boulders
        x, y = rng.uniform(-90, 200), rng.uniform(-150, 130); d = np.hypot(max(-5 - x, 0, x - 117), max(-18 - y, 0, y - 48))
        if d < 22 or abs(x - 56) < 14 and y > 0: continue
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rng.uniform(1.2, 4.5) * F, location=(x * F, y * F, (hgt(x, y)) * F)); o = bpy.context.object; o.scale = (1, rng.uniform(.6, 1), rng.uniform(.4, .7)); o.rotation_euler = (0, 0, rng.uniform(0, 6)); o.data.materials.append(MAT["granite_smooth"]); t = bpy.data.textures.new("n", "CLOUDS"); t.noise_scale = .9; dm = o.modifiers.new("d", "DISPLACE"); dm.texture = t; dm.strength = .5; [setattr(p, "use_smooth", True) for p in o.data.polygons]
        for c in o.users_collection: c.objects.unlink(o)
        col("site").objects.link(o)


def lighting():
    w = bpy.data.worlds.new("sky"); SC.world = w; w.use_nodes = True; t = w.node_tree; bg = next(n for n in t.nodes if n.type == "BACKGROUND"); sk = t.nodes.new("ShaderNodeTexSky"); types = [e.identifier for e in sk.bl_rna.properties["sky_type"].enum_items]; sk.sky_type = next(x for x in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "PREETHAM") if x in types)
    for a, v in (("sun_disc", False), ("sun_elevation", math.radians(32)), ("sun_rotation", math.radians(215)), ("air_density", 1.0)):
        if hasattr(sk, a): setattr(sk, a, v)
    hs = t.nodes.new("ShaderNodeHueSaturation"); lp = t.nodes.new("ShaderNodeLightPath"); mr = t.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = .35; mr.inputs[4].default_value = .85      # camera white balance: shade reads neutral, the visible sky stays blue
    t.links.new(lp.outputs["Is Camera Ray"], mr.inputs[0]); t.links.new(mr.outputs[0], hs.inputs["Saturation"]); t.links.new(sk.outputs[0], hs.inputs["Color"]); t.links.new(hs.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .24
    d = bpy.data.lights.new("sun", "SUN"); d.energy = 4.2; d.angle = math.radians(.6); d.color = (1, .91, .79); o = bpy.data.objects.new("sun", d); o.rotation_euler = (math.radians(58), 0, math.radians(-35)); col("lights").objects.link(o)     # from the south-west
    warm = (1, .84, .66); P = 1.0
    def grid(x0, y0, x1, y1, z, nx, ny, pw, dots=True):
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + (i + .5) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny; light(x, y, z - .15, 1.6, 1.6, pw, warm)
                if dots: cyl("dl", "downlight", x, y, z - .02, z, .22, n=16, c="lights")
    grid(43, 2, 73, 24, 24, 4, 3, 70); grid(43, 27, 73, 35, 12, 4, 2, 22); grid(43, 27, 73, 35, 26, 4, 2, 24); grid(77, 2, 93, 24, 12, 3, 4, 20); grid(94, 2, 111, 25, 12, 3, 4, 26); grid(77, 26, 102, 35, 12, 4, 2, 16); grid(104, 27, 110, 35, 12, 1, 2, 26)
    for a, b in ((1, 17.5), (18.5, 35)): grid(a, 2, b, 24, 12, 2, 3, 20); grid(a, 2, b, 24, 26, 2, 3, 20); grid(112 - b, 2, 112 - a, 24, 26, 2, 3, 20)
    for m in (0, 1):
        for r in ((1, 26, 7.5, 35, 26, 1, 2, 18), (9, 31, 17, 35, 26, 2, 1, 12), (13.5, 26, 17.5, 30, 26, 1, 1, 10), (18.5, 31, 36, 35, 26, 3, 1, 12), (18.5, 26, 26, 30, 26, 2, 1, 14), (31.5, 26, 35, 30, 26, 1, 1, 10)): x0, x1 = (r[0], r[2]) if not m else (112 - r[2], 112 - r[0]); grid(x0, r[1], x1, r[3], r[4], r[5], r[6], r[7])
    grid(10, 31, 36, 35, 12, 4, 1, 14); grid(1, 26, 8, 35, 12, 1, 2, 14); grid(21.6, 26, 35, 30, 12, 3, 1, 12); grid(43, 1, 55, 35, -2, 2, 5, 16); grid(2, 2, 35, 24, -2, 4, 3, 15, False); light(.95, 12.75, -6.6, 9.4, 17.2, 60, (.62, .78, 1.0), (0, -math.pi / 2, 0)); grid(57, 1, 73, 35, -2.6, 2, 3, 26, False); grid(77, 1, 111, 35, -2.6, 3, 3, 30, False)
    for x in (44, 56, 68): light(x, -8, 17.5 if x != 56 else 17.5, 1.2, 1.2, 14, warm)
    light(56, 41, 20, 2, 1, 30, warm)


def main():
    mats(); house(); kitchen(); rooms(); sys.path.insert(0, str(ROOT / "blender")); import fixtures; fixtures.install(dict(mesh=mesh, bx=bx, tube=tube, MAT=MAT), M["p"]["plan"]["length"]); art(); theater(); doors(); site(); lighting()
    cd = bpy.data.cameras.new("cam"); cd.clip_start = .05; cd.clip_end = 4000; cd.lens = 22; cam = bpy.data.objects.new("cam", cd); SC.collection.objects.link(cam); SC.camera = cam
    d = col("detail"); bpy.context.view_layer.layer_collection.children["detail"].exclude = True
    SC.render.engine = "CYCLES"; r = SC.render; r.resolution_x, r.resolution_y = 1920, 1080; r.fps = 24; SC.view_settings.view_transform = "AgX"
    c = SC.cycles; c.samples = 48; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = "OPTIX"; c.max_bounces = 7; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False; r.use_persistent_data = True
    print("objects", len(bpy.data.objects)); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "rockhouse.blend"), compress=True)
    if "--glb" in sys.argv:
        for o in list(col("site").objects) + list(col("lights").objects): o.hide_render = o.hide_viewport = True
        bpy.ops.object.select_all(action="DESELECT")
        for o in list(col("house").objects) + list(col("furniture").objects): o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(OUT / "rockhouse.glb"), use_selection=True, export_apply=True)


main()
