"""blender -b -P blender/build_scene.py  ->  out/rockhouse.blend, out/rockhouse.glb
Loads solids made by rockhouse.scene (feet) and adds materials, furniture, landscape and light. Scene units: metres."""
import json
import math
import random
import sys
from pathlib import Path
import bpy
import mathutils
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
        w, h_, ax = joints; br = g.n("ShaderNodeTexBrick", i_Scale=1.0); br.inputs["Mortar Size"].default_value = .004; br.inputs["Brick Width"].default_value = w; br.inputs["Row Height"].default_value = h_; br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (.78, .78, .8, 1); br.inputs["Mortar"].default_value = (.12, .12, .12, 1)
        sx = g.n("ShaderNodeSeparateXYZ"); g.l(v, sx.inputs[0]); ad = g.n("ShaderNodeMath", operation="ADD"); g.l(sx.outputs[0], ad.inputs[0]); g.l(sx.outputs[1], ad.inputs[1])    # on an upright face (the attic
        cw = g.n("ShaderNodeCombineXYZ"); g.l(ad.outputs[0], cw.inputs[0]); g.l(sx.outputs[2], cw.inputs[1]); geo = g.n("ShaderNodeNewGeometry"); nz = g.n("ShaderNodeSeparateXYZ"); g.l(geo.outputs["Normal"], nz.inputs[0])   # showers' lining) the
        ab = g.n("ShaderNodeMath", operation="ABSOLUTE"); g.l(nz.outputs[2], ab.inputs[0]); up = g.n("ShaderNodeMath", operation="GREATER_THAN", i_1=.5); g.l(ab.outputs[0], up.inputs[0])            # joints run along it and up,
        mv = g.n("ShaderNodeMix", data_type="VECTOR"); g.l(up.outputs[0], mv.inputs[0]); g.l(cw.outputs[0], mv.inputs[4]); g.l(v, mv.inputs[5]); g.l(mv.outputs[1], br.inputs["Vector"]); c = g.mix(c, br.outputs["Color"], 1.0, "MULTIPLY")   # not in streaks
    return g.set(c, rough)


def sorted_granite(name, grey, rough, spk=220):
    """v2's roof: the granite's grain as granite() draws it, under each stone's tone (the point attribute rj_tone) and marks (roof_rejects.py)."""
    g = granite(name, [(0, grey), (1, grey)], rough, island=False, spk=spk); T = g.node_tree; sock = next(n for n in T.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]; base = sock.links[0].from_socket
    a = T.nodes.new("ShaderNodeAttribute"); a.attribute_name = "rj_tone"; mul = T.nodes.new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"; T.links.new(base, mul.inputs[0]); T.links.new(a.outputs["Vector"], mul.inputs[1])
    import roof_rejects; T.links.new(roof_rejects.draw(T, mul.outputs[0]), sock)


def sorted_roof(o, rj):
    """A roof part whose stones carry their own tone (rockhouse.scene roof_stones). The material is made here, not in mats(): v3 and v4 run this script's text
    for its materials and never come this way."""
    sys.path.append(str(ROOT / "blender")); import roof_rejects
    if "granite_sorted" not in MAT: sorted_granite("granite_sorted", (.333, .330, .325), .48)      # the walls' granite; each stone's tone is near 1
    roof_rejects.write(o.data, rj); o.data.materials[0] = MAT["granite_sorted"]


def v2_mats():
    """v2's own materials, made or repainted after mats(): v3 and v4 run this script's text for mats() and never come this way."""
    MAT["granite"] = granite("granite_even", [(0, (.326, .323, .318)), (1, (.340, .337, .332))], .42)      # one mid grey granite for everything people see, walls and roof (owner, 2026-12-25)
    MAT["granite_smooth"] = granite("granite_smooth_even", [(0, (.326, .323, .318)), (1, (.340, .337, .332))], .35, island=False)
    for a in "xyz":                                   # the windows' oak in the light floor's tone (owner, 2026-12-26): the floor's colours, a little paler
        m = MAT["oak_window_" + a] = MAT["oak_" + a].copy(); m.name = "oak_window_" + a      # than the floor's own numbers, as frames stand in shaded reveals
        for e, c in zip(next(x for x in m.node_tree.nodes if x.type == "VALTORGB").color_ramp.elements, ((.38, .25, .148), (.555, .388, .237))): e.color = (*c, 1)
    def paint(n, c, rough):
        b = next(x for x in MAT[n].node_tree.nodes if x.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough
    for n in ("flags", "flags_out"): next(x for x in MAT[n].node_tree.nodes if x.type == "TEX_BRICK").inputs["Color2"].default_value = (.95, .95, .95, 1)      # not a chequer of two tones
    paint("theater_wall", (.075, .075, .075), .9); paint("dark_panel", (.075, .075, .075), .9); paint("carpet", (.055, .055, .058), 1.0)
    for n, c, rough in (("porc_wall", (.42, .405, .375), .35), ("porc_floor", (.30, .287, .265), .42), ("porc_wall_grout", (.17, .163, .15), .8), ("porc_floor_grout", (.13, .125, .115), .8)): N(n).set(c, rough)      # the attic baths' stone-look porcelain (owner, 2026-12-25: plainer attic and basement)


def theater_faces():
    """Every wall face that looks into the theater is its dark grey, the partitions' too (the panels that hid them are gone)."""
    x0, y0, x1, y1 = next(r for r in M["rooms"] if r["name"] == "Movie theater")["rects"][0]; z0, z1 = LV["basement"], LV["main"]
    for o in bpy.data.objects:
        if not o.name.startswith(("partitions_basement", "drywall_shell")): continue
        me = o.data; me.materials.append(MAT["theater_wall"]); k = len(me.materials) - 1; b = bmesh.new(); b.from_mesh(me)
        for ax, q in ((0, x0), (0, x1), (1, y0), (1, y1)): co = [0., 0., 0.]; co[ax] = q * F; no = [0., 0., 0.]; no[ax] = 1.; bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=co, plane_no=no, dist=1e-5)
        b.normal_update()
        for f in b.faces:
            p = (f.calc_center_median() + f.normal * .02) / F
            if abs(f.normal.z) < .3 and x0 < p.x < x1 and y0 < p.y < y1 and z0 < p.z < z1: f.material_index = k
        b.to_mesh(me); b.free()


def mats():
    granite("granite", [(0, (.52, .50, .49)), (.3, (.66, .62, .59)), (.55, (.44, .44, .46)), (.8, (.74, .60, .54)), (1, (.58, .56, .56))], .42)
    granite("granite_roof", [(0, (.20, .21, .23)), (.5, (.28, .28, .30)), (.8, (.36, .31, .30)), (1, (.24, .25, .27))], .48)
    granite("granite_smooth", [(0, (.6, .58, .57)), (1, (.5, .5, .5))], .35, island=False); granite("counter", [(0, (.30, .31, .33)), (1, (.46, .46, .48))], .12, island=False, spk=260); granite("detail", [(0, (.55, .53, .53)), (1, (.45, .45, .47))], .5, island=False, spk=160)
    granite("flags", [(0, (.62, .60, .58)), (1, (.74, .72, .70))], .3, island=False, joints=(.91, .61, "xy")); granite("flags_out", [(0, (.34, .33, .32)), (1, (.44, .43, .42))], .6, island=False, joints=(1.2, .9, "xy"))
    g = N("sandstone"); v = g.coord(); s = g.n("ShaderNodeSeparateXYZ"); g.l(v, s.inputs[0]); ad = g.n("ShaderNodeMath", operation="ADD"); g.l(s.outputs[0], ad.inputs[0]); g.l(s.outputs[1], ad.inputs[1]); cb = g.n("ShaderNodeCombineXYZ"); g.l(ad.outputs[0], cb.inputs[0]); g.l(s.outputs[2], cb.inputs[1])
    br = g.n("ShaderNodeTexBrick", i_Scale=1.0); br.inputs["Brick Width"].default_value = 1.1; br.inputs["Row Height"].default_value = .6; br.inputs["Mortar Size"].default_value = .004; br.inputs["Color1"].default_value = (0.706, 0.626, 0.541, 1); br.inputs["Color2"].default_value = (0.829, 0.754, 0.659, 1); br.inputs["Mortar"].default_value = (0.37, 0.327, 0.285, 1); g.l(cb.outputs[0], br.inputs["Vector"])
    nz = g.n("ShaderNodeTexNoise", i_Scale=3.0, i_Detail=8.0); g.l(g.coord((1, 1, 9)), nz.inputs["Vector"]); c = g.mix(br.outputs["Color"], g.ramp(nz.outputs["Fac"], [(.3, (.72, .68, .64)), (.7, (1.0, .98, .95))]), .8, "MULTIPLY"); g.bump(nz.outputs["Fac"], .25, .01); g.set(c, .85)
    g = N("ashlar"); ph = OUT / "textures_photo" / "P_ashlar.jpg"                  # exposed walls: dressed faces, one stone per mesh island (rockhouse.scene bare_faces)
    geo = g.n("ShaderNodeNewGeometry"); tc = g.n("ShaderNodeTexCoord"); mp = g.n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 3.0,) * 3; g.l(tc.outputs["Object"], mp.inputs["Vector"])
    vm = g.n("ShaderNodeVectorMath", operation="MULTIPLY"); vm.inputs[1].default_value = (7.31, 3.17, 5.73); g.l(geo.outputs["Random Per Island"], vm.inputs[0]); g.l(vm.outputs[0], mp.inputs["Location"])   # each stone its own piece of the tile
    tint = g.ramp(geo.outputs["Random Per Island"], [(0, (.76, .74, .72)), (.25, (.87, .85, .82)), (.5, (.95, .94, .92)), (.75, (1.0, .97, .93)), (1, (.84, .84, .85))])
    if ph.exists():
        def img(f, nc=False):
            t = g.n("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(f), check_existing=True); t.projection = "BOX"; t.projection_blend = .2; g.l(mp.outputs["Vector"], t.inputs["Vector"])
            if nc: t.image.colorspace_settings.name = "Non-Color"
            return t.outputs["Color"]
        c = img(ph); rg = g.n("ShaderNodeMath", operation="MULTIPLY", i_1=1.05); g.l(img(ph.with_name("P_ashlar_r.jpg"), True), rg.inputs[0]); g.l(rg.outputs[0], g.b.inputs["Roughness"])
        g.bump(c, .25, .004); g.l(g.mix(c, tint, 1.0, "MULTIPLY"), g.b.inputs["Base Color"])
    else: nz = g.n("ShaderNodeTexNoise", i_Scale=3.0, i_Detail=8.0); g.l(mp.outputs["Vector"], nz.inputs["Vector"]); g.bump(nz.outputs["Fac"], .2, .01); g.set(g.mix(g.ramp(nz.outputs["Fac"], [(.3, (0.694, 0.638, 0.572)), (.7, (0.829, 0.772, 0.702))]), tint, 1.0, "MULTIPLY"), .85)
    g = N("mortar"); nz = g.n("ShaderNodeTexNoise", i_Scale=40.0, i_Detail=4.0); g.bump(nz.outputs["Fac"], .3, .005); g.set(g.ramp(nz.outputs["Fac"], [(.3, (.26, .23, .19)), (.7, (.32, .28, .23))]), .95)     # lime mortar, raked back
    def wood(name, a, b, rough, plank=None, axis=(1, 14, 14)):
        g = N(name); nz = g.n("ShaderNodeTexNoise", i_Scale=2.2, i_Detail=6.0, i_Distortion=.6); g.l(g.coord(axis), nz.inputs["Vector"]); c = g.ramp(nz.outputs["Fac"], [(.3, a), (.7, b)])
        if plank:
            br = g.n("ShaderNodeTexBrick", i_Scale=1.0); br.inputs["Brick Width"].default_value = 2.1; br.inputs["Row Height"].default_value = .18; br.inputs["Mortar Size"].default_value = .0015; br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (.74, .72, .70, 1); br.inputs["Mortar"].default_value = (.2, .15, .1, 1); g.l(g.coord(), br.inputs["Vector"]); c = g.mix(c, br.outputs["Color"], 1.0, "MULTIPLY")
        g.set(c, rough)
    wood("oak_floor", (.36, .21, .10), (.52, .33, .17), .32, plank=True); [wood("oak_" + a, (.38, .22, .11), (.54, .34, .18), .4, axis=x) for a, x in (("x", (1, 12, 12)), ("y", (12, 1, 12)), ("z", (12, 12, 1)))]; [wood("wood_" + a, (.26, .14, .07), (.38, .22, .12), .35, axis=x) for a, x in (("x", (1, 12, 12)), ("y", (12, 1, 12)), ("z", (12, 12, 1)))]; MAT["oak"] = MAT["oak_x"]; wood("oak_door", (.30, .16, .07), (.42, .24, .12), .4, axis=(14, 14, 1)); wood("lumber", (.62, .46, .28), (.78, .62, .42), .7); MAT["wood"] = MAT["wood_x"]
    N("drywall").set((.83, .81, .77), .9); N("theater_wall").set((.10, .11, .155), .95); N("ceiling").set((.88, .87, .85), .95); N("dark_panel").set((.055, .055, .07), .9); N("carpet").set((.10, .075, .115), 1.0); N("cabinet").set((.055, .085, .09), .42); N("cabinet_light").set((.70, .67, .60), .5)
    [wood("pine_" + a, (.62, .46, .28), (.78, .62, .42), .7, axis=x) for a, x in (("x", (1, 12, 12)), ("y", (12, 1, 12)), ("z", (12, 12, 1)))]      # bought racks in the reserve cellar
    g = N("brushed_steel"); nz = g.n("ShaderNodeTexNoise", i_Scale=6.0, i_Detail=12.0); g.l(g.coord((900, 900, 2.5)), nz.inputs["Vector"]); g.bump(nz.outputs["Fac"], .06, .002)      # brushed stainless: stairs, rods, guard shoes, caps, rails
    g.set((.62, .66, .72), .38, 1.0, Anisotropic=.55)      # a touch cool and more brushed: at .3 it mirrored the sandstone and read gold in the game (owner 2026-12-20: silver)
    granite("granite_tread", [(0, (.16, .16, .17)), (.5, (.22, .22, .23)), (.8, (.27, .25, .25)), (1, (.19, .19, .21))], .62, spk=260); N("carborundum").set((.05, .05, .055), .95)     # dark flamed granite fins; grit line
    N("stainless").set((.62, .63, .65), .27, 1.0); N("painted_steel").set((.34, .36, .37), .5); N("duct").set((.56, .57, .58), .38, 1.0); N("black_steel").set((.025, .025, .028), .38, .7); N("bronze").set((.06, .05, .045), .4, .8); N("brass").set((.75, .52, .22), .25, 1.0); N("black").set((.01, .01, .01), .35); N("white_ceramic").set((.84, .84, .83), .12); N("chrome").set((.80, .81, .83), .07, 1.0); N("mirror").set((.88, .89, .89), .02, 1.0); N("display").set((.03, .10, .12), .15); N("wine").set((.012, .035, .018), .05)
    for n, c in (("fabric", (.46, .42, .36)), ("fabric_grey", (.07, .072, .076)), ("fabric_blue", (.10, .16, .24)), ("linen", (.80, .77, .71)), ("linen_green", (.20, .27, .22)), ("leather", (.16, .05, .03)), ("leather_green", (.025, .075, .05)), ("rug", (.24, .17, .12)), ("rug_grey", (.50, .49, .47)), ("bark", (.10, .07, .05)), ("book1", (.35, .08, .06)), ("book2", (.08, .15, .25)), ("book3", (.45, .36, .2)), ("food", (.6, .45, .2))): g = N(n); nz = g.n("ShaderNodeTexNoise", i_Scale=120.0); g.bump(nz.outputs["Fac"], .15, .003); g.set(c, .4 if n.startswith("leather") else .9)
    g = N("needles"); geo = g.n("ShaderNodeObjectInfo"); g.set(g.ramp(geo.outputs["Random"], [(0, (.012, .035, .014)), (1, (.035, .07, .022))]), .8)
    g = N("ground"); nz = g.n("ShaderNodeTexNoise", i_Scale=.12, i_Detail=10.0); g.l(g.coord(), nz.inputs["Vector"]); n2 = g.n("ShaderNodeTexNoise", i_Scale=6.0, i_Detail=8.0); g.l(g.coord(), n2.inputs["Vector"]); gr = g.ramp(n2.outputs["Fac"], [(.3, (.035, .06, .015)), (.7, (.10, .13, .04))]); rk = g.ramp(n2.outputs["Fac"], [(.3, (.16, .15, .145)), (.7, (.32, .29, .28))]); g.bump(n2.outputs["Fac"], .5, .06); g.set(g.mix(gr, rk, g.ramp(nz.outputs["Fac"], [(.55, (0, 0, 0)), (.60, (1, 1, 1))])), .95)
    g = N("water"); nz = g.n("ShaderNodeTexNoise", i_Scale=.6, i_Detail=5.0); g.l(g.coord(), nz.inputs["Vector"]); g.bump(nz.outputs["Fac"], .12, .1); g.set((.01, .03, .04), .05)
    # glass: clear to shadow rays so daylight gets in
    m = bpy.data.materials.new("glass"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputMaterial"); gl = t.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.0; tr = t.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (.93, .96, .95, 1); fr = t.nodes.new("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.35; lp = t.nodes.new("ShaderNodeLightPath"); mu = t.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mx = t.nodes.new("ShaderNodeMixShader")
    t.links.new(fr.outputs[0], mu.inputs[0]); t.links.new(lp.outputs["Is Camera Ray"], mu.inputs[1]); t.links.new(mu.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(gl.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); MAT["glass"] = m
    def em(n, c, s): g = N(n); g.set((0, 0, 0), 1); g.b.inputs["Emission Color"].default_value = (*c, 1); g.b.inputs["Emission Strength"].default_value = s; return g
    em("lamp", (1, .90, .79), 14); em("downlight", (1, .93, .85), 9); g = em("screen", (.25, .45, .8), .55); im = OUT / "stills" / "exterior_south.png"
    if im.exists(): t = g.n("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(im)); t.image.pack(); g.l(t.outputs[0], g.b.inputs["Emission Color"])
    em("flame", (.15, .35, 1.0), 6)
    # the heater's fire (2026-12-20; rockhouse.textures.fire and embers_logs): flame cards showing a frame of the flipbook, their brightness as alpha;
    # a bed of embers and charred logs whose colour is also their glow. Not in the light bake (bake_light.lamps_on): Unreal draws a live fire
    def burn(name, img, es, rough, tile=None):
        g = N(name); t = g.n("ShaderNodeTexImage"); f = OUT / "textures" / img
        if f.exists(): t.image = bpy.data.images.load(str(f), check_existing=True)
        if tile: t.projection = "BOX"; t.projection_blend = .3; g.l(g.coord((1 / tile,) * 3), t.inputs["Vector"])
        else: g.l(g.n("ShaderNodeTexCoord").outputs["UV"], t.inputs["Vector"])
        g.l(t.outputs["Color"], g.b.inputs["Emission Color"]); g.set((0, 0, 0) if not tile else t.outputs["Color"], rough, Emission_Strength=es); return g, t
    g, t = burn("fire", "fire.png", 5.0, 1.0); bw = g.n("ShaderNodeRGBToBW"); g.l(t.outputs["Color"], bw.inputs[0]); a = g.n("ShaderNodeMath", operation="MULTIPLY", use_clamp=True, i_1=3.0)
    g.l(bw.outputs[0], a.inputs[0]); g.l(a.outputs[0], g.b.inputs["Alpha"])
    if hasattr(g.m, "surface_render_method"): g.m.surface_render_method = "BLENDED"
    burn("embers", "embers.jpg", 3.0, .9, .6); burn("logs", "logs.jpg", 2.0, .85, .6)
    # the heater (rockhouse.heater): oiled soapstone, grey-green with pale talc veins, satin; darker in the joints (mesh attribute jt) and the flute bottoms (cav)
    g = N("soapstone"); tc = g.n("ShaderNodeTexCoord"); cl = g.n("ShaderNodeTexNoise", i_Scale=1.6, i_Detail=6.0, i_Roughness=.6); g.l(tc.outputs["Object"], cl.inputs["Vector"])
    vn = g.n("ShaderNodeTexNoise", i_Scale=2.5, i_Detail=8.0, i_Distortion=1.5); g.l(tc.outputs["Object"], vn.inputs["Vector"]); vr = g.n("ShaderNodeMath", operation="SUBTRACT", i_0=.5); g.l(vn.outputs["Fac"], vr.inputs[1])
    va = g.n("ShaderNodeMath", operation="ABSOLUTE"); g.l(vr.outputs[0], va.inputs[0]); vm = g.n("ShaderNodeMapRange", i_2=.005, i_3=.4, i_4=0.0); g.l(va.outputs[0], vm.inputs[0])
    base = g.mix(g.ramp(cl.outputs["Fac"], [(.25, (.085, .12, .13)), (.8, (.20, .26, .27))]), (.27, .33, .34), vm.outputs[0])
    jt = g.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="jt"); cv = g.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="cav")
    c = g.mix(g.mix(base, (.35, .35, .35), jt.outputs["Fac"], "MULTIPLY"), (.62, .64, .64), cv.outputs["Fac"], "MULTIPLY")
    ph = OUT / "textures_photo" / "P_soapstone.jpg"; rough = None                    # the 4K stone the game uses (rockhouse.photo_textures.soapstone), box-mapped on a 2 m tile
    if ph.exists():
        mp = g.n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.5, .5, .5); g.l(tc.outputs["Object"], mp.inputs["Vector"])
        def img(f, nc=False):
            t = g.n("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(f), check_existing=True); t.projection = "BOX"; t.projection_blend = .25; g.l(mp.outputs["Vector"], t.inputs["Vector"])
            if nc: t.image.colorspace_settings.name = "Non-Color"
            return t.outputs["Color"]
        base = img(ph); rough = img(ph.with_name("P_soapstone_r.jpg"), True); c = g.mix(g.mix(base, (.35, .35, .35), jt.outputs["Fac"], "MULTIPLY"), (.62, .64, .64), cv.outputs["Fac"], "MULTIPLY")
    fn = g.n("ShaderNodeTexNoise", i_Scale=60.0, i_Detail=4.0); g.l(tc.outputs["Object"], fn.inputs["Vector"]); g.bump(fn.outputs["Fac"], .05, .002); g.set(c, .4, Coat_Weight=.22, Coat_Roughness=.18)
    if rough: g.l(rough, g.b.inputs["Roughness"])
    N("firebrick").set((.42, .27, .17), .9); N("fabric_dk").set((.37, .31, .25), .95)
    # the basement bar and wine room (owner 2026-12-20): honed black granite, backlit onyx, bottles, the arcade's screens and marquees
    granite("honed_black", [(0, (.035, .035, .04)), (.6, (.07, .07, .075)), (1, (.11, .105, .11))], .3, island=False, spk=300)
    g = N("onyx"); nz = g.n("ShaderNodeTexNoise", i_Scale=1.3, i_Detail=9.0, i_Distortion=2.2); g.l(g.coord((1, 1, 3)), nz.inputs["Vector"]); c = g.ramp(nz.outputs["Fac"], [(.3, (1.0, .52, .16)), (.48, (1.0, .80, .48)), (.55, (.98, .93, .80)), (.7, (.85, .45, .14))])
    g.set(c, .25); g.l(c, g.b.inputs["Emission Color"]); g.b.inputs["Emission Strength"].default_value = 2.2
    N("amber").set((.16, .06, .012), .05); N("bottle_clear").set((.55, .60, .58), .05)
    em("arcade_screen", (.12, .35, 1.0), 1.1); em("marquee", (1.0, .35, .08), 1.6); em("fridge_glow", (.85, .92, 1.0), 2.0)
    arcade_mats(em)


# ------------------------------------------------------------ geometry helpers (feet in)
def mesh(name, v, f, mat, c="house", uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata((np.asarray(v) * F).tolist(), [], np.asarray(f).tolist() if not isinstance(f, list) else f); me.materials.append(MAT[mat]); me.update(); o = bpy.data.objects.new(name, me); col(c).objects.link(o); return o


def bx(name, mat, x0, y0, z0, x1, y1, z1, bev=.02, c="furniture", seg=2):
    if mat in ("oak", "wood", "pine"): d = (x1 - x0, y1 - y0, z1 - z0); mat += "_" + "xyz"[d.index(max(d))]         # grain runs along the piece
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; o = mesh(name, v, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], mat, c)
    if bev:
        b = o.modifiers.new("b", "BEVEL"); b.width = min(bev, .45 * min(x1 - x0, y1 - y0, z1 - z0)) * F; b.segments = seg
        if bev > .06: [setattr(p, "use_smooth", True) for p in o.data.polygons]
    return o


def cyl(name, mat, x, y, z0, z1, r, r1=None, n=20, c="furniture", axis="z"):
    r1 = r if r1 is None else r1; A = [2 * math.pi * i / n for i in range(n)]; P = [(r * math.cos(a), r * math.sin(a), z0) for a in A] + [(r1 * math.cos(a), r1 * math.sin(a), z1) for a in A]
    P = [(x + p[0], y + p[1], p[2]) for p in P] if axis == "z" else ([(p[2], x + p[0], y + p[1]) for p in P] if axis == "x" else [(x + p[0], p[2], y + p[1]) for p in P])
    Fc = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    if axis == "y": Fc = [q[::-1] for q in Fc]                            # (x, z, y) is a mirror image: the loops turned back, or the solid is inside out
    o = mesh(name, P, Fc, mat, c)
    for p in o.data.polygons[2:]: p.use_smooth = True
    return o


def light(x, y, z, sx, sy, power, color=(1, .92, .83), rot=(0, 0, 0), c="lights"):
    d = bpy.data.lights.new("area", "AREA"); d.shape = "RECTANGLE"; d.size, d.size_y = sx * F, sy * F; d.energy = power; d.color = color; o = bpy.data.objects.new("area", d); o.location = (x * F, y * F, z * F); o.rotation_euler = rot; o.visible_camera = o.visible_glossy = False; col(c).objects.link(o); return o


def globe_lights(x, y, z, top, power, color):
    """The light of an attic pendant: an opal glass shade, open at the top; the owner chose lamps that light the stone above (2026-12-25), so that the bare
    sandstone reads one colour. An area light down as before, one up out of the open top, and a faint point each side for the glow through the glass (no brown
    band at lamp height). top: the planks above; a lamp close under them sends little up, or it would burn a spot there. watts: what the game's live lamp takes."""
    n = min(1, max(0, (top - z) / 5)); light(x, y, z - .4, 1.4, 1.4, (1 - .35 * n) * power, color)["watts"] = power
    light(x, y, z + .1, 1.4, 1.4, .45 * n * power, color, rot=(math.pi, 0, 0)).name = "globe_light_up"
    for dx in (-.36, .36):
        d = bpy.data.lights.new("globe_light", "POINT"); d.energy = .175 * n * power; d.color = color; d.shadow_soft_size = .06 * F; o = bpy.data.objects.new("globe_light", d); o.location = ((x + dx) * F, y * F, (z - .15) * F)
        o.visible_camera = o.visible_glossy = False; col("lights").objects.link(o)


def many(name, mat, boxes, c="furniture"):
    """Many plain boxes (feet, (x0, y0, z0, x1, y1, z1)) as one mesh."""
    if not boxes: return None
    V, Fc = [], []
    for x0, y0, z0, x1, y1, z1 in boxes:
        k = len(V); V += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; Fc += [[k + a for a in q] for q in ([3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7])]
    return mesh(name, V, Fc, mat, c)


def rods(name, mat, R, n=8, c="furniture"):
    """Many cylinders as one mesh. R: (p0, p1, r, e1, e2): ends, radius and two unit vectors across the axis; capped at p1."""
    if not R: return None
    V, Fc = [], []; A = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    for p0, p1, r, e1, e2 in R:
        k = len(V)
        for p in (p0, p1): V += [tuple(p[j] + r * (a * e1[j] + b * e2[j]) for j in range(3)) for a, b in A]
        q = [[k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i] for i in range(n)] + [[k + n + i for i in range(n)]]
        Fc += q if np.dot(np.cross(e1, e2), np.subtract(p1, p0)) > 0 else [f[::-1] for f in q]      # e1, e2 and the axis left-handed: turned back, or the rod is inside out and the game shows its inner side (the reserve cellar's bottles, 2026-12-26)
    o = mesh(name, V, Fc, mat, c)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o


# ------------------------------------------------------------ the model: everything below is placed from out/model.json
P = M["p"]; L, D = P["plan"]["length"], P["plan"]["depth"]; FIN = P["wall"]["finish"]; LV = {k: P["levels"][k] for k in ("basement", "main", "second", "attic")}
RIB = np.array(M["rib"], float); CROSS = M["cross_lines"]; OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}
CIRC = {"Vestibule", "Corridor", "Gallery west", "Gallery east", "Bridge", "Entry", "Great hall", "Theater lobby"}           # rooms one passes through
fx = None                                                                                                       # blender/fixtures.py, loaded in main()


def plank(y): return float(np.interp(y, RIB[:, 0], RIB[:, 2]))           # underside of the roof planks: the attic ceiling
def item(name): return next((i for i in M["items"] if i["name"] == name), None)
def items(pre, level=None): return [i for i in M["items"] if i["name"].startswith(pre) and level in (None, i["level"])]
def B(i): return i["x0"], i["y0"], i["x1"], i["y1"]
def mid(i): return (i["x0"] + i["x1"]) / 2, (i["y0"] + i["y1"]) / 2
def room(name, level=None): return next((r for r in M["rooms"] if r["name"] == name and level in (None, r["level"])), None)
def rooms(name, level=None): return [r for r in M["rooms"] if r["name"] == name and level in (None, r["level"])]
def ov(a, b, m=0.): return a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m
def inside(a, q, m=.05): return a[0] >= q[0] - m and a[1] >= q[1] - m and a[2] <= q[2] + m and a[3] <= q[3] + m


def room_at(x, y, level):
    for r in M["rooms"]:
        if r["level"] == level:
            for q in r["rects"]:
                if q[0] - .01 <= x <= q[2] + .01 and q[1] - .01 <= y <= q[3] + .01: return r, q
    return None, None


def doorways(level, reach=3.0):
    """Floor kept clear each side of every doorway on a level."""
    out = []
    for d in M["doors"]:
        if d["level"] == level: h = d["w"] / 2 + .3; out.append((d["x"] - h, d["y"] - reach, d["x"] + h, d["y"] + reach) if d["axis"] == "x" else (d["x"] - reach, d["y"] - h, d["x"] + reach, d["y"] + h))
    for o in M["openings"]:
        if o["level"] != level: continue
        h = o["w"] / 2 + .3
        if o["kind"] in ("xdoor", "arch"): x = CROSS[0] if o["wall"] == "CW" else CROSS[1]; out.append((x - 1.7 - reach, o["c"] - h, x + 1.7 + reach, o["c"] + h))
        elif o["kind"] == "door" and o["wall"] in "WE": x = 0 if o["wall"] == "W" else L; out.append((x - FIN - reach, o["c"] - h, x + FIN + reach, o["c"] + h))
        elif o["kind"] == "door": y = D if o["wall"] == "N" else 0; out.append((o["c"] - h, y - FIN - reach, o["c"] + h, y + FIN + reach))
    return out


def stair_boxes(level):
    out = []
    for s in M["stairs"]:
        if level not in s["levels"]: continue
        if "rect" in s: out.append(tuple(s["rect"]))
        elif s["kind"] == "spiral": (x, y), r = s["c"], s["r"] + .3; out.append((x - r, y - r, x + r, y + r))
        else:
            (x, y) = s["c"]; A = np.radians(np.linspace(*sorted((s["a0"], s["a1"])), 24)); X = np.r_[x + s["r0"] * np.cos(A), x + s["r1"] * np.cos(A)]; Y = np.r_[y + s["r0"] * np.sin(A), y + s["r1"] * np.sin(A)]; out.append((X.min(), Y.min(), X.max(), Y.max()))
    return out


def solids(level):
    """Plan boxes of what stands on a level's floor: the model's items and the service chases (rockhouse.services), so nothing is set against a chase."""
    sys.path.insert(0, str(ROOT)); from rockhouse import services as SV
    return [B(i) for i in M["items"] if i["level"] == level and i["z1"] - i["z0"] > .1 and "rug" not in i["name"]] + [tuple(c["box"]) for c in SV.CHASES.values() if any(abs(z0 - LV[level]) < .5 for z0, _ in c["z"])]


def clip(level, box, axis, keep=1.0, reach=3.0):
    """The parts of a run along x (axis 0) or y (1) that leave the doorways clear."""
    segs = [(box[axis], box[axis + 2])]
    for d in doorways(level, reach):
        if ov(box, d): segs = [s for a, b in segs for s in ((a, min(b, d[axis])), (max(a, d[axis + 2]), b)) if s[1] - s[0] > 1e-6]
    return [s for s in segs if s[1] - s[0] >= keep]


def footprint(q, side, a0, a1, depth): return {"N": (a0, q[3] - depth, a1, q[3]), "S": (a0, q[1], a1, q[1] + depth), "W": (q[0], a0, q[0] + depth, a1), "E": (q[2] - depth, a0, q[2], a1)}[side]


def windows(level, side, q, below=3.2):
    """Floor in front of windows in room rect q's `side` wall whose sill is lower than `below` above the floor."""
    if not {"N": q[3] > D - 1, "S": q[1] < 1, "W": q[0] < 1, "E": q[2] > L - 1}[side]: return []
    return [footprint(q, side, o["c"] - o["w"] / 2 - .2, o["c"] + o["w"] / 2 + .2, 3) for o in M["openings"] if o["wall"] == side and o["level"] == level and o["z0"] - LV[level] < below]


def open_sides(level, q, side, depth):
    """Where rect q's `side` opens, with no wall, into another rect of the same room (an alcove, the arm of an L): footprints along that side, so
    nothing is hung or stood there (2026-12-20: a picture hung across the breakfast room's window alcove)."""
    r = next((r for r in M["rooms"] if r["level"] == level and any(list(x) == list(q) for x in r["rects"])), None); out = []
    if not r: return out
    ax = 0 if side in "NS" else 1; k = {"E": (2, 0), "W": (0, 2), "N": (3, 1), "S": (1, 3)}[side]
    for q2 in r["rects"]:
        if list(q2) == list(q) or abs(q2[k[1]] - q[k[0]]) > .6: continue
        a0, a1 = max(q[ax], q2[ax]), min(q[ax + 2], q2[ax + 2])
        if a1 > a0: out.append(footprint(q, side, a0, a1, depth))
    return out


def spot(level, q, side, length, depth, start=0, taken=(), below=3.2, step=.5, margin=.4, hi=None):
    """First free stretch of room rect q's `side` wall, searched from its low (start 0) or high (1) end: (a0, a1, footprint) or None."""
    ax = 0 if side in "NS" else 1; lo, up = q[ax] + margin, (q[ax + 2] if hi is None else hi) - margin; bad = doorways(level) + solids(level) + stair_boxes(level) + list(taken) + windows(level, side, q, below)
    bad += open_sides(level, q, side, depth)
    a = lo if start == 0 else up - length
    while lo - 1e-6 <= a <= up - length + 1e-6:
        r = footprint(q, side, a, a + length, depth)
        if not any(ov(r, b) for b in bad): return a, a + length, r
        a += step if start == 0 else -step
    return None


BARE = [r["air"][0] for r in M.get("bare", [])]                                    # rooms whose sandstone is bare (rockhouse.scene bare_air): their stone faces


def face(q, side, z):
    """The face of room rect q's `side` wall at height z: the rect edge, or the stone FIN behind it where the sandstone is bare."""
    v = {"N": q[3], "S": q[1], "W": q[0], "E": q[2]}[side]; k, s_ = {"W": (0, -1), "S": (1, -1), "E": (3, 1), "N": (4, 1)}[side]; ax = 0 if side in "WE" else 1
    for b in BARE:
        if b[2] - .1 <= z <= b[5] and abs(b[k] - (v + s_ * FIN)) < .05 and b[1 - ax] < q[3 - ax] and b[4 - ax] > q[1 - ax]: return b[k]
    return v


def wall_at(q, side, a, z):
    """fixtures.Wall on room rect q's `side` wall at position a along it, facing into the room (on the stone where it is bare)."""
    f = face(q, side, z); x, y = {"N": (a, f), "S": (a, f), "W": (f, a), "E": (f, a)}[side]; return fx.Wall(x, y, z, OPP[side])


def wb(w, u0, v0, z0, u1, v1, z1):
    """Wall-coordinate box -> world box."""
    a, b = w.p(u0, v0, z0), w.p(u1, v1, z1); return (*[min(p) for p in zip(a, b)], *[max(p) for p in zip(a, b)])


def backs(i, q, long_side):
    """Compass side of room rect q that item i stands against: one of its long sides (vanity, tub, shelving) or its short ends (wc)."""
    along_x = i["x1"] - i["x0"] >= i["y1"] - i["y0"]; keys = ("S", "N") if along_x == long_side else ("W", "E")
    d = {"S": i["y0"] - q[1], "N": q[3] - i["y1"], "W": i["x0"] - q[0], "E": q[2] - i["x1"]}; return min(keys, key=d.get)


def facing(i, x, y):
    """Side of item i turned away from (x, y): where a sofa's back or a stool's back goes."""
    cx, cy = mid(i)
    if i["x1"] - i["x0"] >= i["y1"] - i["y0"]: return "N" if cy > y else "S"
    return "E" if cx > x else "W"


# ------------------------------------------------------------ house
def heater_column():
    """The fluted soapstone skin of the heater (rockhouse.heater.Column), in place of the scene's plain solid: joints and flute bottoms as attributes."""
    sys.path.insert(0, str(ROOT)); from rockhouse import heater as HT
    cl = HT.Column(); V, T, jt, cav = cl.mesh(); me = bpy.data.meshes.new("heater_column"); me.vertices.add(len(V)); me.vertices.foreach_set("co", (V * F).astype("f4").ravel())
    me.loops.add(3 * len(T)); me.polygons.add(len(T)); me.loops.foreach_set("vertex_index", T.astype("i4").ravel()); me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype="i4")); me.update()
    for n, a in (("jt", jt), ("cav", cav)): at = me.attributes.new(n, "FLOAT", "POINT"); at.data.foreach_set("value", a.astype("f4"))
    me.materials.append(MAT["soapstone"]); me.shade_smooth(); o = bpy.data.objects.new("heater_column", me); col("house").objects.link(o)
    o["grid_nt"] = int(cl.sk.rho.shape[1]); return o                     # rows of grid_nt vertices round the axis: export_viewer.grid_uv maps it without seams


def heater_flames():
    """The flame cards (rockhouse.heater.flame_cards) as quads with their flipbook cells as uv, in place of the scene's thin slabs, and the fire's light."""
    sys.path.insert(0, str(ROOT)); from rockhouse import heater as HT
    Q = HT.flame_cards(); V = [tuple(c * F for c in p) for P, _ in Q for p in P]; me = bpy.data.meshes.new("heater_fire"); me.from_pydata(V, [], [tuple(range(4 * k, 4 * k + 4)) for k in range(len(Q))])
    uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [c for _, U in Q for q in U for c in q]); me.materials.append(MAT["fire"]); me.update()
    o = bpy.data.objects.new("heater_fire", me); col("house").objects.link(o)
    d = bpy.data.lights.new("heater_fire_light", "POINT"); d.energy = 60; d.color = (1, .55, .24); d.shadow_soft_size = .25        # a warm point in the flames (off in the bake)
    L = bpy.data.objects.new("heater_fire_light", d); L.location = (HT.C[0] * F, HT.C[1] * F, (HT.FB["zf"] + 1.0) * F); col("lights").objects.link(L); return o


def house():
    for p in sorted((OUT / "scene").glob("*.npz")):
        if p.stem == "heater_column": heater_column(); continue
        if p.stem == "heater_fire": heater_flames(); continue
        d = np.load(p, allow_pickle=False); c = "detail" if p.stem.startswith("detail") else ("site" if str(d["mat"]) == "flags_out" else "house"); mt = str(d["mat"]); mt = ("oak_z" if "trim" in p.stem or p.stem.startswith("window_") and p.stem[-2] != "_" else "oak_y" if "stringer" in p.stem or p.stem.endswith("_y") else "oak_x") if mt == "oak" else mt; mt = mt.replace("oak", "oak_window") if p.stem.startswith(("window_frames_in", "window_liners")) else mt; o = mesh(p.stem, *(grid_cut(d["v"], d["f"]) if p.stem.startswith(("drywall", "partitions", "theater_walls", "ceilings")) else (d["v"], d["f"])), mt, c)
        if "rj" in d.files: sorted_roof(o, d["rj"])
    for s in "LR":                                                       # front door pulls move with the leaves
        o = bpy.data.objects.get("door_front_" + s)
        if o is None: continue
        V = np.array([v.co for v in o.data.vertices]) / F; (x0, y0, _), (x1, y1, _) = V.min(0), V.max(0); x = x1 - .35 if s == "L" else x0 + .35
        for y, yy in ((y0 - .19, y0), (y1 + .19, y1)): [setattr(q, "parent", o) for q in [tube([(x, y, 2.4), (x, y, 5.4)], .045, "bronze")] + [tube([(x, yy, z), (x, y, z)], .035, "bronze") for z in (2.7, 5.1)]]
    o = bpy.data.objects.get("door_mud")
    if o is not None:
        V = np.array([v.co for v in o.data.vertices]) / F; (x0, y0, _), (x1, y1, _) = V.min(0), V.max(0)
        for x, xx in ((x0 - .16, x0), (x1 + .16, x1)): q = tube([(xx, y1 - .3, 3.2), (x, y1 - .3, 3.2), (x, y1 - .75, 3.2)], .035, "bronze"); q.parent = o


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


def porcelain():
    """The attic baths' porcelain (owner, 2026-12-25: plainer attic and basement): 24 x 48 in on the shower walls, 24 in square on the floors and the
    bench, 3/16 in joints, set out in each bath from the shower's back corner. The faces are cut along the joints and the strips take the grout."""
    J = .0156
    for o in bpy.data.objects:
        n = o.name.split(".")[0]
        if n not in ("attic_shower_lining", "floor_porc", "shower_floor", "niche_shelf", "bench_top", "bench_plinth"): continue
        mod = (4.0, 4.0, 2.0) if n in ("attic_shower_lining", "niche_shelf") else (2.0, 2.0, 2.0); me = o.data; me.materials.append(MAT[("porc_floor" if me.materials[0].name.startswith("porc_floor") else "porc_wall") + "_grout"]); gi = len(me.materials) - 1
        org = [(b["shower"][2] if b["east"] else b["shower"][0], b["shower"][3], LV["attic"]) for b in M["attic_baths"]]
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.dissolve_limit(b, angle_limit=math.radians(.2), verts=b.verts, edges=b.edges)
        for ax in range(3):
            c = [p.co[ax] / F for p in b.verts]; lo, hi = min(c), max(c); no = [0., 0., 0.]; no[ax] = 1.
            for g in org:
                for k in range(math.floor((lo - g[ax]) / mod[ax]), math.ceil((hi - g[ax]) / mod[ax]) + 1):
                    for q in (g[ax] + k * mod[ax] - J / 2, g[ax] + k * mod[ax] + J / 2):
                        if lo + 1e-3 < q < hi - 1e-3: co = [0., 0., 0.]; co[ax] = q * F; bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=co, plane_no=no, dist=1e-5)
        b.normal_update()
        for f in b.faces:
            c = f.calc_center_median() / F; g = min(org, key=lambda g: abs(g[0] - c[0])); nn = max(range(3), key=lambda k: abs(f.normal[k]))
            if any(abs((c[k] - g[k] + mod[k] / 2) % mod[k] - mod[k] / 2) < J / 2 - 1e-4 for k in range(3) if k != nn): f.material_index = gi
        b.to_mesh(me); b.free()


# ------------------------------------------------------------ furniture builders (feet)
def prism_obj(name, mat, poly, z0, z1, bev=0.0, c="furniture"):
    """A plan polygon (feet) extruded from z0 to z1, its edges bevelled (upholstery)."""
    n = len(poly); V = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]; A = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    bot, top = (list(range(n))[::-1], list(range(n, 2 * n))) if A > 0 else (list(range(n)), list(range(n, 2 * n))[::-1])
    sides = [[i, (i + 1) % n, n + (i + 1) % n, n + i] if A > 0 else [(i + 1) % n, i, n + i, n + (i + 1) % n] for i in range(n)]
    o = mesh(name, V, [bot, top] + sides, mat, c)
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev * F; b.segments = 4; b.limit_method = "ANGLE"; [setattr(p, "use_smooth", True) for p in o.data.polygons]
    return o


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


def table(x0, y0, x1, y1, z, floor=0., top="wood", leg="wood", t=.18, r=.14):
    bx("ttop", top, x0, y0, z - t, x1, y1, z, .03)
    for x in (x0 + .4, x1 - .4):
        for y in (y0 + .4, y1 - .4): bx("tleg", leg, x - r, y - r, floor, x + r, y + r, z - t, .02)


def chair(x, y, face, mat="fabric_blue", z=0.):
    """face: the way the sitter looks."""
    bx("cseat", mat, x - .75, y - .75, z + 1.35, x + .75, y + .75, z + 1.6, .07, seg=3); d = {"E": (-.75, -.75, -.6, .75), "W": (.6, -.75, .75, .75), "N": (-.75, -.75, .75, -.6), "S": (-.75, .6, .75, .75)}[face]; bx("cback", mat, x + d[0], y + d[1], z + 1.5, x + d[2], y + d[3], z + 3.1, .06, seg=3)
    for a, b in ((-.6, -.6), (.6, -.6), (-.6, .6), (.6, .6)): bx("cleg", "wood", x + a - .06, y + b - .06, z, x + a + .06, y + b + .06, z + 1.4, .01)


def stool(x, y, z, back=None, h=2.2, mat="leather"):
    """Bar stool, seat h above z; back: side of the low backrest or None."""
    bx("stool_seat", mat, x - .65, y - .62, z + h - .05, x + .65, y + .62, z + h + .2, .1, seg=3)
    if back: d = {"W": (-.72, -.6, -.55, .6), "E": (.55, -.6, .72, .6), "S": (-.6, -.72, .6, -.55), "N": (-.6, .55, .6, .72)}[back]; bx("stool_back", mat, x + d[0], y + d[1], z + h + .3, x + d[2], y + d[3], z + h + 1.0, .07, seg=3)
    for a, b in ((-.5, -.5), (.5, -.5), (-.5, .5), (.5, .5)): cyl("leg", "black_steel", x + a, y + b, z, z + h, .045, n=8)
    bx("foot", "black_steel", x - .5, y - .52, z + .7, x + .5, y - .48, z + .75, 0); bx("foot", "black_steel", x - .5, y + .48, z + .7, x + .5, y + .52, z + .75, 0)


def lamp(x, y, z, h=2.2):
    cyl("lamp_base", "brushed_steel", x, y, z, z + .08, .3); cyl("lamp_stem", "brushed_steel", x, y, z, z + h - .7, .04); cyl("lamp_shade", "linen", x, y, z + h - .8, z + h, .5, .36, n=28); cyl("lamp_bulb", "lamp", x, y, z + h - .78, z + h - .6, .2)


def desk(i, monitor=False):
    """Desk with its back to the nearest wall; the chair faces the wall, the lamp stands at a back corner, a rug under both. Returns the room rect."""
    lv = i["level"]; z = LV[lv]; x0, y0, x1, y1 = B(i); table(x0, y0, x1, y1, i["z1"], z); q = room_at(*mid(i), lv)[1]; d = {"S": y0 - q[1], "N": q[3] - y1, "W": x0 - q[0], "E": q[2] - x1}; sd = min(d, key=d.get)
    v0 = d[sd]; dep, a = ((y1 - y0), (x1 - x0) / 2) if sd in "NS" else ((x1 - x0), (y1 - y0) / 2); w = wall_at(q, sd, (x0 + x1) / 2 if sd in "NS" else (y0 + y1) / 2, z); t = i["z1"] - z
    p = w.p(0, v0 + dep + .9, 0); chair(p[0], p[1], sd, "leather", z); p = w.p(a - .9, v0 + .7, 0); lamp(p[0], p[1], i["z1"], 1.6); bx("rug", "rug_grey", *wb(w, -a - 1.5, v0 + .3, 0, a + 1.5, v0 + dep + 3.5, .04), 0)
    if monitor: bx("monitor", "black", *wb(w, -1.1, v0 + .45, t + .4, 1.1, v0 + .55, t + 1.7), .02)
    return q


def pendant(x, y, top, low, shade="brushed_steel", r=.55):
    cyl("pend_cord", "black", x, y, low + .7, top, .015, n=6); cyl("pend_shade", shade, x, y, low, low + .7, r, .12, n=32); cyl("pend_bulb", "lamp", x, y, low - .02, low + .1, .2)


def rug(i, mat=None): bx("rug", mat or i["mat"] if (mat or i["mat"]) in MAT else "rug", *B(i)[:2], i["z0"], *B(i)[2:], i["z0"] + .04, 0)


def frame(ax, c, at, z, w, h, cols, pins=False):
    """Picture on a wall: ax 'x' for a wall along x, 'y' along y; at = (wall face, +1/-1 into the room). pins: on bare stone it hangs by two bronze
    wires from pins set in the bed joint above it (the courses are 21 in from every floor), not screwed into the face."""
    s = 1 if at[1] > 0 else -1; P = (lambda u, v, zz: (u, at[0] + s * v, zz)) if ax == "x" else (lambda u, v, zz: (at[0] + s * v, u, zz))
    for i, (g, m) in enumerate(((0, "black"), (.12, "linen"), (.45, cols))):
        d = .05 + .02 * i; a, b = c - w / 2 + g, c + w / 2 - g; lo, hi = sorted((at[0], at[0] + s * d))
        if ax == "x": bx("art", m, a, lo, z + g, b, hi, z + h - g, 0)
        else: bx("art", m, lo, a, z + g, hi, b, z + h - g, 0)
    if pins:
        zj = math.ceil((z + h + .25) / 1.75) * 1.75
        for u in (c - w * .3, c + w * .3): tube([P(u, -.05, zj), P(u, .1, zj), P(u, .1, zj + .04)], .025, "bronze"); tube([P(u, .08, zj - .02), P(c + (u - c) * .8, .04, z + h - .15)], .006, "bronze")


def shelf_unit(level, q, side, a0, a1, z, depth, top, fill="books", taken=()):
    """Open shelving against a wall from a0 to a1, filled with books, jars or crates."""
    w = wall_at(q, side, (a0 + a1) / 2, z); h = (a1 - a0) / 2; mats = {}
    bx("shelf_back", "wood", *wb(w, -h, 0, 0, h, .12, top), 0)
    for u in np.r_[np.arange(-h, h, 5.2), h - .07]: bx("upright", "wood", *wb(w, u, 0, 0, u + .07, depth, top), 0)
    zs = np.arange(.3, top - .5, 1.3)
    for k, zz in enumerate(zs):
        bx("shelf", "wood", *wb(w, -h, 0, zz, h, depth, zz + .07), 0); u = -h + .1
        while u < h - .3 and zz < top - 1:
            if fill == "books": t = random.uniform(.08, .2); m = random.choice(["book1", "book2", "book3", "linen", "black"]); mats.setdefault(m, []).append(wb(w, u, .2, zz + .07, u + t, depth - .15, zz + random.uniform(.75, 1.15))); u += t + (.0 if random.random() < .93 else .5)
            else:
                t = random.uniform(.25, .55); hh = random.uniform(.45, .95); m = random.choice(["food", "white_ceramic", "book1", "linen", "book3", "stainless"]); p0 = w.p(u + t / 2, depth / 2, zz + .07); mats.setdefault(m, []).append((p0, (p0[0], p0[1], p0[2] + hh), t * .46, (1, 0, 0), (0, 1, 0))); u += t + random.uniform(.03, .3)
    for m, L_ in mats.items(): (many if fill == "books" else rods)(f"{fill}_{m}", m, L_)


# ------------------------------------------------------------ kitchen and pantry
def kitchen():
    rk = room("Kitchen", "main"); q = rk["rects"][0]; e = q[2]; z = LV["main"]; ceil = z + rk["ceiling"]; warm_ = (1, .93, .85)
    def round_sink(x0, y0, x1, y1):
        """A cabinet body, cut out round the sink let into it (it used to close the bowl like a lid)."""
        k = next((B(i) for i in items("integral granite sink", "main") if ov(B(i), (x0, y0, x1, y1))), None)
        if not k: return [(x0, y0, .33, x1, y1, 2.83)]
        a, b, c, d = max(k[0] - .1, x0), max(k[1] - .1, y0), min(k[2] + .1, x1), min(k[3] + .1, y1)
        R = [(x0, y0, .33, x1, y1, 1.95), (x0, y0, 1.95, a, y1, 2.83), (c, y0, 1.95, x1, y1, 2.83), (a, y0, 1.95, c, b, 2.83), (a, d, 1.95, c, y1, 2.83)]
        return [q for q in R if q[3] - q[0] > .01 and q[4] - q[1] > .01]
    def fronts(a, b, own, ax):
        """A run's fronts from a to b: (from, to, the item with a front of its own or None), the rest shared out at about 2 ft."""
        out = []
        for i in sorted(own, key=lambda i: B(i)[ax]) + [None]:
            c = B(i)[ax] if i else b; n = max(1, round((c - a) / 2.05)) if c - a > .3 else 0; out += [(a + (c - a) * k / n, a + (c - a) * (k + 1) / n, None) for k in range(n)]
            if i: out.append((c, B(i)[ax + 2], i)); a = B(i)[ax + 2]
        return out
    def run_x(x0, x1, y0, y1, fx1):                                      # run on the south wall, fronts face north; fx1: end of the fronts (blind corner beyond)
        bx("toe", "black", x0, y0, 0, x1, y1 - .25, .33, 0); [bx("carcass", "oak_z", *b, 0) for b in round_sink(x0, y0, x1, y1 - .08)]
        for a, b_, dw in fronts(x0, fx1, [i for i in items("dishwasher", "main") if inside(B(i), (x0, y0, x1, y1))], 0):
            if dw: bx("dishwasher", "stainless", a + .02, y1 - .08, .36, b_ - .02, y1 + .01, 2.8, .015); bx("dw_handle", "brushed_steel", a + .2, y1 + .08, 2.55, b_ - .2, y1 + .14, 2.61, .02); [bx("dw_post", "brushed_steel", u, y1, 2.56, u + .05, y1 + .1, 2.6, 0) for u in (a + .3, b_ - .35)]; continue
            bx("door", "oak_z", a + .02, y1 - .08, .36, b_ - .02, y1, 2.1, .015); bx("drawer", "oak_z", a + .02, y1 - .08, 2.14, b_ - .02, y1, 2.8, .015); bx("pull", "brushed_steel", (a + b_) / 2 - .25, y1, 2.45, (a + b_) / 2 + .25, y1 + .07, 2.49, .01)
    def run_y(x1, y0, y1, n, z0=.33, z1=2.83, dep=2.0, sgn=-1, drawers=True, mat="oak_z"):      # fronts face west (sgn -1) or east
        w = (y1 - y0) / n; xf = x1 + sgn * dep; a, b = sorted((x1, xf - sgn * .08)); bx("carcass", mat, a, y0, z0, b, y1, z1, 0)
        if z0 < 1: bx("toe", "black", *((a + .2, y0, 0, b, y1, z0) if sgn < 0 else (a, y0, 0, b - .2, y1, z0)), 0)
        for i in range(n):
            p, q_ = sorted((xf, xf - sgn * .08)); ya, yb = y0 + i * w + .02, y0 + (i + 1) * w - .02
            if drawers: bx("door", mat, p, ya, z0 + .03, q_, yb, 2.1, .015); bx("drawer", mat, p, ya, 2.14, q_, yb, z1 - .03, .015); zz = 2.45
            else: bx("door", mat, p, ya, z0 + .02, q_, yb, z1 - .02, .015); zz = z0 + .3
            p, q_ = sorted((xf, xf + sgn * .07)); bx("pull", "brushed_steel", p, (ya + yb) / 2 - .25, zz, q_, (ya + yb) / 2 + .25, zz + .04, .01)
    def top_with_sink(x0, y0, x1, y1, s, z0=2.83, z1=3.0):
        a, b, c, d = s
        for r in ((x0, y0, a, y1), (c, y0, x1, y1), (a, y0, c, b), (a, d, c, y1)): bx("counter", "counter", r[0], r[1], z0, r[2], r[3], z1, 0)
        bx("sink_floor", "counter", a, b, 2.0, c, d, 2.08, 0)
        for r in ((a - .08, b - .08, a, d + .08), (c, b - .08, c + .08, d + .08), (a, b - .08, c, b), (a, d, c, d + .08)): bx("sink_wall", "counter", r[0], r[1], 2.0, r[2], r[3], z0, 0)
        cyl("drain", "stainless", (a + c) / 2, (b + d) / 2, 2.08, 2.1, .14)
    def faucet(x, y, dx, dy):
        cyl("faucet", "brushed_steel", x, y, 3.0, 4.25, .045)
        for i in range(8):
            a0, a1 = math.pi * i / 8, math.pi * (i + 1) / 8; P_ = [(x + dx * .3 * (1 - math.cos(a)), y + dy * .3 * (1 - math.cos(a)), 4.25 + .3 * math.sin(a)) for a in (a0, a1)]; tube(P_, .04, "brushed_steel")
        cyl("faucet", "brushed_steel", x + dx * .6, y + dy * .6, 3.95, 4.26, .045)
    east = lambda i: i["x1"] > e - .1 and i["y1"] - i["y0"] > i["x1"] - i["x0"]
    base = items("base cabinet", "main"); ex = [i for i in base if east(i)]
    for i in base:
        if east(i): run_y(i["x1"], i["y0"], i["y1"], max(1, round((i["y1"] - i["y0"]) / 2)))
        else: run_x(i["x0"], i["x1"], i["y0"], i["y1"], min([j["x0"] for j in ex if j["y0"] < i["y1"] + 1] or [i["x1"]]))
    for i in items("upper cabinet", "main"): run_y(i["x1"], i["y0"], i["y1"], max(1, round((i["y1"] - i["y0"]) / 1.6)), i["z0"], i["z1"], i["x1"] - i["x0"], drawers=False)
    ups = [i for i in items("upper cabinet", "main") if i["z0"] < 5]
    for i in ups:                                                       # LED strip under each upper cabinet, at its front edge, washing the counter and the splash
        x0, y0, x1, y1 = B(i); bx("counter_led", "lamp", x0 + .12, y0 + .15, i["z0"] - .03, x0 + .2, y1 - .15, i["z0"], 0); light(x0 + .3, (y0 + y1) / 2, i["z0"] - .06, .25, y1 - y0 - .4, 1.5 * (y1 - y0), (1, .93, .85))
    for i in items("upper glass cabinet", "main"):                      # the second row: framed glass doors, glass shelves, lit from the top; a rail for the ladder under its doors
        x0, y0, x1, y1 = B(i); z0, z1 = i["z0"], i["z1"]; n = max(1, round((y1 - y0) / 1.6)); w = (y1 - y0) / n; t = .06; xd = x0 + .08
        many("glass_carcass", "oak_z", [(x1 - t, y0, z0, x1, y1, z1), (xd, y0, z0, x1 - t, y1, z0 + t), (xd, y0, z1 - .25, x1 - t, y1, z1), (xd, y0, z0 + t, x1 - t, y0 + t, z1 - .25), (xd, y1 - t, z0 + t, x1 - t, y1, z1 - .25)])
        fr_ = []; gl_ = []; sh_ = [(xd + .05, y0 + t, z0 + zz, x1 - t, y1 - t, z0 + zz + .03) for zz in (1.1, 2.15)]
        for k in range(n):
            a, b_ = y0 + k * w + .02, y0 + (k + 1) * w - .02; s_ = .17; fr_ += [(x0, a, z0 + .02, xd, a + s_, z1 - .02), (x0, b_ - s_, z0 + .02, xd, b_, z1 - .02), (x0, a + s_, z0 + .02, xd, b_ - s_, z0 + .02 + s_), (x0, a + s_, z1 - .02 - s_, xd, b_ - s_, z1 - .02)]
            gl_.append((x0 + .03, a + s_, z0 + .02 + s_, x0 + .05, b_ - s_, z1 - .02 - s_)); bx("pull", "brushed_steel", x0 - .07, (a + b_) / 2 - .25, z0 + .09, x0, (a + b_) / 2 + .25, z0 + .13, .01)
            for zz in (t, 1.13, 2.18):                                 # dishes and glasses
                for q_ in (.3, .5, .7): u = a + q_ * (b_ - a); cyl("dish", "white_ceramic", (xd + x1) / 2, u, z0 + zz, z0 + zz + (.28 if zz < 2 else .4), .1, .15 if zz < 2 else .11, n=16)
        many("glass_door_frame", "oak_z", fr_); many("glass_door", "glass", gl_); many("glass_shelf", "glass", sh_)
        bx("cabinet_led", "lamp", xd + .06, y0 + .1, z1 - .28, xd + .12, y1 - .1, z1 - .25, 0); light((xd + x1) / 2, (y0 + y1) / 2, z1 - .3, .5, y1 - y0 - .4, .8 * (y1 - y0), (1, .93, .85))
        tube([(x0 - .2, y0 + .05, z0 - .02), (x0 - .2, y1 - .05, z0 - .02)], .035, "brushed_steel"); [bx("rail_post", "brushed_steel", x0 - .2, y - .03, z0 - .04, x0, y + .03, z0, 0) for y in (y0 + .2, (y0 + y1) / 2, y1 - .2)]
    run = min(items("upper glass cabinet", "main"), key=lambda i: i["y0"], default=None)
    if run:                                                             # the rolling ladder, parked at the corner end of the long run; it lifts off to hook on the other rail
        xt, zt = run["x0"] - .2, run["z0"] - .02; xb = xt - 1.65; a, b_ = run["y0"] + .7, run["y0"] + 2.1; X = lambda z_: xb + (xt - xb) * z_ / zt
        for y in (a, b_): tube([(X(.15), y, .15), (X(zt + .25), y, zt + .25)], .055, "oak_z"); cyl("ladder_wheel", "black", X(.12), .12, y - .04, y + .04, .12, axis="y", n=20); tube([(xt - .02, y, zt + .16), (xt + .05, y, zt + .1), (xt + .05, y, zt - .03)], .025, "brushed_steel")
        for k in range(1, 9): z_ = k * zt / 9; bx("ladder_tread", "oak", X(z_) - .16, a, z_ - .05, X(z_) + .16, b_, z_ + .03, .01)
    sinks = items("integral granite sink", "main"); tops = items("granite counter", "main") + [t for t in [item("island granite top")] if t]
    for t in tops:
        s = next((k for k in sinks if inside(B(k), B(t))), None)
        if s:
            top_with_sink(*B(t), (s["x0"], s["y0"], s["x1"], s["y1"]), t["z0"], t["z1"]); sx, sy = mid(s)
            wall = {k: v for k, v in (("S", t["y0"] - q[1]), ("N", q[3] - t["y1"]), ("W", t["x0"] - q[0]), ("E", q[2] - t["x1"])) if v < .3}           # tap at the wall, or else away from the near edge
            side = next(iter(wall), None) or min((("S", s["y0"] - t["y0"]), ("N", t["y1"] - s["y1"]), ("W", s["x0"] - t["x0"]), ("E", t["x1"] - s["x1"])), key=lambda kv: kv[1])[0]
            if not wall: side = OPP[side]
            faucet(*{"S": (sx, s["y0"] - .08, 0, 1), "N": (sx, s["y1"] + .08, 0, -1), "W": (s["x0"] - .15, sy, 1, 0), "E": (s["x1"] + .15, sy, -1, 0)}[side])
        else: bx("counter", "counter", *B(t)[:2], t["z0"], *B(t)[2:], t["z1"], 0)
    et = [t for t in tops if east(t)]
    if et: bx("splash", "counter", e - .06, min(t["y0"] for t in et), 3.0, e, max(t["y1"] for t in et), 4.6, 0)
    hd = item("range hood")
    if et and hd: bx("range_slab", "counter", e - .06, hd["y0"] - .1, 4.6, e, hd["y1"] + .1, hd["z0"] + .3, 0)                 # one slab from the range up behind the hood (2026-12-22)
    ib, it = item("island base"), item("island granite top")
    if ib and it:
        s = next((k for k in sinks if inside(B(k), B(it))), None); de = (mid(s)[0] if s else ib["x1"]) >= mid(ib)[0]; x0, y0, x1, y1 = B(ib)
        [bx("island_core", "oak_z", *b, 0) for b in round_sink(x0 + (0 if de else .08), y0, x1 - (.08 if de else 0), y1)]; bx("island_toe", "black", x0 + .2, y0 + .2, 0, x1 - .3, y1 - .2, .33, 0)
        xd = x1 - .08 if de else x0
        own = items("dishwasher (island)") + items("waste pull-out") + [dict(s, y0=s["y0"] - .3, y1=s["y1"] + .3)] * bool(s)
        for a, b_, i_ in fronts(y0, y1, own, 1):
            y, w = a, b_ - a; bx("ipanel", "oak_z", *((x0 - .08, y + .1, .45, x0, y + w - .1, 2.7) if de else (x1, y + .1, .45, x1 + .08, y + w - .1, 2.7)), .015); px = xd + .08 if de else xd - .07; nm = i_["name"] if i_ else ""
            if nm.startswith("dishwasher"): bx("dishwasher", "stainless", xd, y + .02, .36, xd + .09, y + w - .02, 2.8, .015); bx("dw_handle", "brushed_steel", px + .07, y + .2, 2.55, px + .13, y + w - .2, 2.61, .02); [bx("dw_post", "brushed_steel", px, u, 2.56, px + .1, u + .05, 2.6, 0) for u in (y + .3, y + w - .35)]; continue
            if nm.startswith("waste"): bx("idoor", "oak_z", xd, y + .02, .36, xd + .08, y + w - .02, 2.8, .015); bx("pull", "brushed_steel", px, y + w / 2 - .45, 2.6, px + .07, y + w / 2 + .45, 2.64, .01); continue
            if nm: [(bx("idoor", "oak_z", xd, u + .02, .36, xd + .08, u + w / 2 - .02, 2.8, .015), bx("pull", "brushed_steel", px, u + w / 4 - .25, 2.6, px + .07, u + w / 4 + .25, 2.64, .01)) for u in (y, y + w / 2)]; continue      # under the sink
            bx("idoor", "oak_z", xd, y + .02, .36, xd + .08, y + w - .02, 2.1, .015); bx("idrawer", "oak_z", xd, y + .02, 2.14, xd + .08, y + w - .02, 2.8, .015); bx("pull", "brushed_steel", px, y + w / 2 - .25, 2.45, px + .07, y + w / 2 + .25, 2.49, .01)
        tx, ty = mid(it); h = (it["y1"] - it["y0"]) / 2
        for y in (ty - h * .55, ty, ty + h * .55): pendant(tx, y, ceil, 6.7, "brushed_steel")
        x, y = it["x0"] + 2, it["y1"] - 2.8; cyl("bowl", "white_ceramic", x, y, 3.0, 3.3, .3, .55, n=32); [cyl("apple", "food", x + a, y + b, 3.25, 3.45, .13, .09) for a, b in ((0, 0), (.22, .1), (-.2, .12), (.02, -.23))]
        for s_ in items("stool", "main"): x, y = mid(s_); stool(x, y, 0, facing(s_, *mid(it)), mat="wood")
    r = next((i for i in M["items"] if "range" in i["name"] and "hood" not in i["name"]), None)
    if r:
        xf, y0, x1, y1 = B(r); bx("range", "stainless", xf, y0 + .02, .3, x1, y1 - .02, 2.95, .03); bx("range_top", "black", xf + .15, y0 + .1, 2.95, x1 - .1, y1 - .1, 3.0, 0); bx("range_back", "stainless", x1 - .12, y0 + .02, 2.95, x1, y1 - .02, 3.6, .02)
        hw = (y1 - y0 - .2) / 2
        for a0, a1 in ((y0 + .2, y0 + .2 + hw), (y0 + .2 + hw, y1 - .2)): bx("oven", "black", xf - .04, a0 + .2, .9, xf, a1 - .2, 1.9, .02); bx("ohandle", "stainless", xf - .2, a0 + .1, 2.15, xf - .13, a1 - .1, 2.22, .03)
        for i in range(10): cyl("knob", "brushed_steel", y0 + .45 + i * (y1 - y0 - .9) / 9, 2.6, xf - .12, xf, .09, axis="x", n=14)
        for i in range(4):
            for a in (.62, 1.6):
                x, y = xf + a, y0 + .65 + i * (y1 - y0 - 1.3) / 3; cyl("burner", "black", x, y, 3.0, 3.06, .22)
                for t in (-.35, 0, .35): bx("grate", "black_steel", x - .45, y + t - .025, 3.1, x + .45, y + t + .025, 3.15, 0); bx("grate", "black_steel", x + t - .025, y - .5, 3.1, x + t + .025, y + .5, 3.15, 0)
    if hd:
        x0, y0, x1, y1 = B(hd); z0, z1 = hd["z0"], hd["z1"]; yc = (y0 + y1) / 2; cw = 1.65        # the chimney cover holds the 12 in exhaust duct (services D-K) with a margin; no drywall box over it
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z0 + .6), (x1, y0, z0 + .6), (x1, y1, z0 + .6), (x0, y1, z0 + .6), (x1 - cw, yc - 1, z1 + .1), (x1, yc - 1, z1 + .1), (x1, yc + 1, z1 + .1), (x1 - cw, yc + 1, z1 + .1), (x1 - cw, yc - 1, ceil), (x1, yc - 1, ceil), (x1, yc + 1, ceil), (x1 - cw, yc + 1, ceil)]; f = [[3, 2, 1, 0]]
        for b in (0, 4, 8): f += [[b + i, b + (i + 1) % 4, b + 4 + (i + 1) % 4, b + 4 + i] for i in range(4)]
        mesh("hood", v, f, "stainless", "furniture"); [cyl("hood_spot", "downlight", x0 + .8, y, z0 - .02, z0, .12, n=16) for y in (yc - 1.6, yc + 1.6)]; light(x0 + .8, yc, z0 - .06, .3, 3.4, 8, warm_)
    fr = item("refrigerator")
    if fr:
        xr, y0, x1, y1 = B(fr); h = fr["z1"]; m = (y0 + y1) / 2; bx("fridge", "stainless", xr + .1, y0, .1, x1, y1, h, .02)
        for a0, a1, h_ in ((y0 + .02, m - .02, m - .25), (m + .02, y1 - .02, m + .15)): bx("fridge_door", "stainless", xr, a0, 2.3, xr + .12, a1, h - .05, .03); bx("fridge_drawer", "stainless", xr, a0, .25, xr + .12, a1, 2.25, .03); bx("fhandle", "stainless", xr - .17, h_, 3.2, xr - .1, h_ + .09, 6.2, .03); bx("fhandle2", "stainless", xr - .17, a0 + .4, 1.9, xr - .1, a1 - .4, 1.98, .03)
    for i in items("pantry shelving", "main"):
        r_, q_ = room_at(*mid(i), "main"); side = backs(i, q_, True); ax = 0 if side in "NS" else 1
        for a0, a1 in clip("main", B(i), ax, 1.0): shelf_unit("main", q_, side, a0, a1, 0, min(i["x1"] - i["x0"], i["y1"] - i["y0"]), i["z1"], "jars")
    pantry()


def pantry():
    """The open walk-in pantry (rockhouse.model House.pantry, owner 2026-12-20): the work counter under W31 (base cabinets, a granite top below the
    sill, nothing over it up to the window head), and the walk-in cooler and freezer: brushed-stainless insulated panel boxes, white inside, with
    a heated-frame sliding door each on the aisle (the freezer's slid open), wire shelving, a unit cooler under the roof panel and a vapour-proof light."""
    P = M.get("pantry")
    if not P: return
    x0, y0, x1, y1 = P["counter"]; n = max(1, round((x1 - x0) / 2.2)); w = (x1 - x0) / n                  # fronts face south, into the work aisle
    bx("toe", "black", x0, y0 + .25, 0, x1, y1, .33, 0); bx("carcass", "oak_z", x0, y0 + .08, .33, x1, y1, 2.83, 0)
    for i in range(n):
        a, b = x0 + i * w + .02, x0 + (i + 1) * w - .02; bx("door", "oak_z", a, y0, .36, b, y0 + .08, 2.1, .015); bx("drawer", "oak_z", a, y0, 2.14, b, y0 + .08, 2.8, .015); bx("pull", "brushed_steel", (a + b) / 2 - .25, y0 - .07, 2.45, (a + b) / 2 + .25, y0, 2.49, .01)
    bx("counter", "counter", x0, y0 - .06, 2.83, x1, y1, 3.0, .01)
    for k, (xa, h_) in enumerate(((x0 + 1.2, .5), (x0 + 2.0, .7), (x1 - 2.4, .45))): cyl("crock", "white_ceramic", xa, y0 + .9, 3.0, 3.0 + h_, .28, .24, n=20)
    T = .42                                                                                                       # panel thickness
    for nm, q in P["walkins"].items():
        a, b, c, d = q["box"]; H = q["h"]; dy, dw = q["door"]; frz = "freezer" in nm; e = .02
        bx("walkin_roof", "stainless", a, b, H - T, c, d, H, .01); bx("walkin_E", "stainless", c - T, b, 0, c, d, H - T, 0)
        bx("walkin_S", "stainless", a, b, 0, c - T, b + T, H - T, 0); bx("walkin_N", "stainless", a, d - T, 0, c - T, d, H - T, 0)
        ya, yb = dy - dw / 2, dy + dw / 2
        bx("walkin_W", "stainless", a, b + T, 0, a + T, ya, H - T, 0); bx("walkin_W", "stainless", a, yb, 0, a + T, d - T, H - T, 0); bx("walkin_W", "stainless", a, ya, 7.0, a + T, yb, H - T, 0)
        bx("walkin_floor", "white_ceramic", a + T, b + T, 0, c - T, d - T, .05, 0)
        for r in ((a + T, b + T, .05, a + T + e, d - T, H - T), (c - T - e, b + T, .05, c - T, d - T, H - T), (a + T, b + T, .05, c - T, b + T + e, H - T), (a + T, d - T - e, .05, c - T, d - T, H - T), (a + T, b + T, H - T - e, c - T, d - T, H - T)):
            bx("walkin_liner", "white_ceramic", *r, 0)                                            # white-coated steel inside
        bx("walkin_frame", "stainless", a - .06, ya - .12, 0, a + .02, ya, 7.1, .01); bx("walkin_frame", "stainless", a - .06, yb, 0, a + .02, yb + .12, 7.1, .01); bx("walkin_frame", "stainless", a - .06, ya - .12, 7.0, a + .02, yb + .12, 7.12, .01)
        # sliding leaf (owner 2026-12-20: a swung leaf blocked the aisle): it runs on a top track on the box's face, the freezer's shown slid open
        # along the wall north of its doorway, the cooler's closed; 2 1/2 in off the face, a flush pull, so the aisle keeps its 4 ft
        op = 1 if frz else 0; sgn = 1 if (d - T - yb) >= dw else -1                                  # slide toward the longer stretch of wall
        y_0 = ya - .04 + op * sgn * dw; y_1 = yb + .04 + op * sgn * dw
        bx("walkin_door", "stainless", a - .30, y_0, .05, a - .10, y_1, 7.0, .02)
        bx("walkin_handle", "black", a - .31, (y_1 - .45) if sgn < 0 else (y_0 + .3), 3.2, a - .29, (y_1 - .3) if sgn < 0 else (y_0 + .45), 4.0, .01)
        t0, t1 = min(ya, ya + sgn * dw) - .1, max(yb, yb + sgn * dw) + .1
        bx("walkin_track", "stainless", a - .32, max(t0, b), 7.0, a - .02, min(t1, d), 7.25, .01)
        bx("walkin_plate", "stainless", a - .05, ya - .6, 4.6, a, ya - .2, 5.0, .01); bx("walkin_gauge", "black", a - .07, ya - .55, 4.65, a - .05, ya - .25, 4.95, .005)     # thermometer and alarm by the door
        bx("unit_cooler", "painted_steel", c - T - 1.4, b + 1.0, H - T - 1.25, c - T - .02, d - 1.0, H - T - .05, .03)     # the evaporator on the east panel, under the roof
        many("unit_cooler_fan", "black", [(c - T - 1.42, b + 1.3 + k * 1.5, H - T - 1.05, c - T - 1.4, b + 2.3 + k * 1.5, H - T - .25) for k in range(max(1, int((d - b - 2.6) / 1.5)))])
        for ya_, yb_, side in ((b + T, b + T + 1.5, "S"), (d - T - 1.5, d - T, "N")):                       # wire shelving each side, 4 tiers
            for zz in (.5, 2.0, 3.5, 5.0, 6.5):
                bx("walkin_shelf", "chrome", a + T + .1, ya_, zz, c - T - .1, yb_, zz + .04, 0)
                for k in range(4): xa = a + T + .5 + k * (c - a - 2 * T - 1.4) / 3; cyl("tub", "white_ceramic" if not frz else "linen", xa, (ya_ + yb_) / 2, zz + .04, zz + .5 + .2 * (k % 2), .32, .3, n=12)
            for xp in (a + T + .1, c - T - .14):
                for yp in (ya_, yb_ - .04): bx("walkin_post", "chrome", xp, yp, .05, xp + .04, yp + .04, 7.2, 0)
        bx("walkin_lamp", "white_ceramic", (a + c) / 2 - .6, (b + d) / 2 - .2, H - T - .12, (a + c) / 2 + .6, (b + d) / 2 + .2, H - T - .01, .03)
        light((a + c) / 2, (b + d) / 2, H - T - .2, 2.2, 1.2, 25, (.95, .97, 1.0))                              # 4000 K vapour-proof light, on the door switch (over 0.6 m: not a ceiling light to the audit)


# ------------------------------------------------------------ main floor rooms
def great_hall():
    g = room("Great hall", "main"); q = g["rects"][0]; gw, ge, br = room("Gallery west", "second"), room("Gallery east", "second"), room("Bridge", "second"); top = LV["main"] + g["ceiling"]
    for i in [i for i in M["items"] if i["level"] == "main" and "rug" in i["name"]]: rug(i)
    for i in M["items"]:
        if "sofa" not in i["name"] or i["level"] not in ("main", "attic"): continue
        z = i["z0"]; rg = [r for r in M["items"] if r["level"] == i["level"] and "rug" in r["name"] and ov(B(r), B(i), 1.5)]; q = room_at(*mid(i), i["level"])[1]; cx, cy = mid(rg[0]) if rg else ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2); back = facing(i, cx, cy); lx = back in "NS"
        mat = {"den sofa": "fabric_blue", "family sofa": "linen_green", "rec sofa": "leather"}.get(i["name"], "fabric"); sofa(i["x0"], i["y0"], i["x1"], i["y1"], z, back, mat, 3 if max(i["x1"] - i["x0"], i["y1"] - i["y0"]) > 7 else 2)
        if lx and i["x1"] - i["x0"] > 7:                                   # side tables and lamps at the ends of the long sofas
            ya, yb = (i["y1"] - 1.4, i["y1"] - .2) if back == "N" else (i["y0"] + .2, i["y0"] + 1.4)
            for xa in (i["x0"] - 1.2, i["x1"] + .2): bx("stable", "wood", xa, ya, z, xa + 1.0, yb, z + 1.7, .02); lamp(xa + .5, (ya + yb) / 2, z + 1.7)
        ct = item("coffee table")
        if not (ct and ct["level"] == i["level"] and ov(B(ct), (*[a - 4 for a in B(i)[:2]], *[a + 4 for a in B(i)[2:]]))):
            if lx: a, b = (i["y0"] - 3.6, i["y0"] - 1.4) if back == "N" else (i["y1"] + 1.4, i["y1"] + 3.6); c = (i["x0"] + i["x1"]) / 2; box = (c - 2.25, a, c + 2.25, b)
            else: a, b = (i["x0"] - 3.6, i["x0"] - 1.4) if back == "E" else (i["x1"] + 1.4, i["x1"] + 3.6); c = (i["y0"] + i["y1"]) / 2; box = (a, c - 2.25, b, c + 2.25)
            bx("ctable", "wood", box[0], box[1], z + 1.15, box[2], box[3], z + 1.35, .02); [bx("cleg", "black_steel", x, y, z, x + .15, y + .15, z + 1.15, 0) for x in (box[0] + .2, box[2] - .35) for y in (box[1] + .2, box[3] - .35)]
    ct = item("coffee table")
    if ct:
        x0, y0, x1, y1 = B(ct); bx("ctable", ct["mat"], x0, y0, ct["z1"] - .2, x1, y1, ct["z1"], .02); [bx("cleg", "black_steel", x, y, LV[ct["level"]], x + .15, y + .15, ct["z1"] - .2, 0) for x in (x0 + .3, x1 - .45) for y in (y0 + .3, y1 - .45)]
        [bx("book", m, x0 + 1 + .02 * k, y0 + 1 + .03 * k, ct["z1"] + .12 * k, x0 + 2.1, y0 + 1.8, ct["z1"] + .11 + .12 * k, .01) for k, m in enumerate(("book1", "book2", "book3"))]
    H = M.get("heater")
    if H:                                                                # the heater's sunken ring (the ring chandelier came down, 2026-12-19): quadrant sofas on stone toes
        sys.path.insert(0, str(ROOT)); from rockhouse import heater as HT
        for k, (mat, poly, z0, z1, bev) in enumerate(HT.sofa_parts()): prism_obj("pit_sofa", mat, poly, z0, z1, bev)
        cx, cy = H["c"]; L = H["landing"]; r = L["well"] + .25; zt = L["deck"][2] + .03
        for i in range(8):                                               # eight uplights in the honed ring round the oculus graze the flutes to the collar
            a = math.radians(22.5 + 45 * i); x, y = cx + r * math.cos(a), cy + r * math.sin(a); cyl("uplight_trim", "bronze", x, y, zt - .01, zt + .005, .09, n=16, c="lights")
            d = bpy.data.lights.new("heater_up", "SPOT"); d.energy = 22; d.spot_size = math.radians(26); d.spot_blend = .6; d.shadow_soft_size = .02; d.color = (1, .86, .7)
            o = bpy.data.objects.new("heater_up", d); o.location = (x * F, y * F, (zt + .02) * F); col("lights").objects.link(o)
            t = mathutils.Vector(((cx + 1.7 * math.cos(a)) * F, (cy + 1.7 * math.sin(a)) * F, 23.0 * F)); o.rotation_euler = (t - o.location).to_track_quat("-Z", "Y").to_euler()
    if BARE:                                                             # services off the bare stone: scene keypads on bronze plates on the stone each side
        for g_ in [x for x in M["frames"] if q[0] < x < q[2]]:           # of the front door (wires run in a bed joint from the floor zone), brass floor boxes in the flags for the lamps
            bx("keypad_plate", "bronze", g_ - .55, D - .05, 3.7, g_ + .55, D + .005, 4.5, .01); bx("keypad", "black", g_ - .12, D - .07, 3.85, g_ + .12, D - .05, 4.35, .005)
        for i in [i for i in M["items"] if i["level"] == "main" and i["name"].startswith("sofa") and i["x1"] - i["x0"] > 7]:
            for x in (i["x0"] - 1.75, i["x1"] + 1.75): bx("floor_box", "brushed_steel", x - .22, i["y1"] - .6, -.01, x + .22, i["y1"] - .16, .012, .01)
    en = room("Entry", "main")
    if en:                                                               # entry rug between the stair feet
        e = en["rects"][0]; fd = next((o for o in M["openings"] if o["id"] == "D01"), None); x = fd["c"] if fd else (e[0] + e[2]) / 2; y = (e[1] + e[3]) / 2 + 1; bx("rug", "rug_grey", x - 4, y - 4, 0, x + 4, y + 4, .04, 0)


def dining():
    for t in [i for i in M["items"] if i["name"].endswith("table") and i["name"] not in ("coffee table", "tasting table", "pool table") and i["level"] == "main"]:
        x0, y0, x1, y1 = B(t); z = LV[t["level"]]; table(x0, y0, x1, y1, t["z1"], z); cx, cy = mid(t); r, q = room_at(cx, cy, t["level"]); top = z + (r["ceiling"] if r else 12)
        ch = [c for c in items("chair", t["level"]) if ov(B(c), B(t), 1.5)]
        for c in ch: x, y = mid(c); chair(x, y, ("E" if x < cx else "W") if abs(x - cx) > abs(y - cy) else ("N" if y < cy else "S"), "fabric_blue", z)
        if not ch:                                                       # two each side of the long axis
            if x1 - x0 >= y1 - y0: [chair(x, y, f, "fabric_blue", z) for x in (x0 + 1.2, x1 - 1.2) for y, f in ((y0 - .7, "N"), (y1 + .7, "S"))]
            else: [chair(x, y, f, "fabric_blue", z) for y in (y0 + 1.2, y1 - 1.2) for x, f in ((x0 - .7, "E"), (x1 + .7, "W"))]
        n = 3 if max(x1 - x0, y1 - y0) > 8 else 1; along = x1 - x0 > y1 - y0
        for k in range(n):
            f = (k + .5) / n; x, y = (x0 + f * (x1 - x0), cy) if along else (cx, y0 + f * (y1 - y0)); cyl("pc", "black", x, y, top - 5.1, top, .012, n=6); cyl("ps", "white_ceramic", x, y, top - 5.7, top - 5.1, .35, .12, n=28); cyl("pb", "lamp", x, y, top - 5.72, top - 5.64, .16)


def west_wing():
    lv = "main"
    for sh in items("library shelves", lv) + items("study shelves", lv):
        r, q = room_at(*mid(sh), lv); side = backs(sh, q, True); ax = 0 if side in "NS" else 1
        for a0, a1 in clip(lv, B(sh), ax, 1.5): shelf_unit(lv, q, side, a0, a1, 0, min(sh["x1"] - sh["x0"], sh["y1"] - sh["y0"]), sh["z1"])
    dk = item("library desk")
    if dk:
        desk(dk)
    ds = item("den sofa")
    if ds:
        r, q = room_at(*mid(ds), lv)
        if not any("rug" in i["name"] and ov(B(i), B(ds)) for i in M["items"]): bx("rug", "rug_grey", max(q[0] + 1, ds["x0"] - 1.5), max(q[1] + 1, ds["y0"] - 9), 0, min(q[2] - 1, ds["x1"] + 2), ds["y1"] - 1, .04, 0)
        art_on(lv, q, "W", 4.5, 3.4, "rug", z=4.2)
    mr = room("Mudroom", lv)
    if mr:
        q = mr["rects"][0]; sd, s = next(((k, v) for k in "WES" for v in [spot(lv, q, k, 7, 1.6, 0, margin=2.5)] if v), ("W", None))      # the door took the west wall (2026-12-22)
        if s:
            a0, a1, _ = s; w = wall_at(q, sd, (a0 + a1) / 2, 0); h = (a1 - a0) / 2; bx("mudbench", "wood", *wb(w, -h, 0, 0, h, 1.55, 1.5), .02); bx("mudback", "wood", *wb(w, -h, 0, 1.5, h, .1, 7), 0)
            for k in range(5): u = -h + k * (2 * h - .08) / 4; bx("cubby", "wood", *wb(w, u, 0, 1.5, u + .08, 1.25, 7), 0)
            bx("mudshelf", "wood", *wb(w, -h, 0, 6.9, h, 1.25, 7.0), 0)
            for k in range(4): u = -h + (k + .5) * (2 * h) / 4; tube([w.p(u, .1, 5.6), w.p(u, .35, 5.6), w.p(u, .4, 5.75)], .03, "bronze"); bx("coat", random.choice(["fabric", "fabric_blue", "linen_green"]), *wb(w, u - .55, .12, 3.0, u + .55, .55, 5.55), .1, seg=3)


def study():
    """Study / laundry (owner, 2026-12-20: "blend the washing machine and dryer into the room, and make this dual purpose, like a study"). The laundry is
    a run of oak joinery on the south partition, closed by full-height flush oak doors in pairs, one pair a bay: hanging rail and ironing board; washer
    and heat-pump dryer under a folding shelf (fixtures.install draws the machines); deep basin; supplies. The leaves are objects of their own,
    laundry_door_<bay>_<0 west | 1 east>, so a view can swing a pair open about its hinges (the outer edges of the bay). The study: a partners' desk
    with its end on the north wall between two windows, three chairs, books on the cross wall, a reading chair and lamp by the west wall, a picture."""
    lv = "main"; z = LV[lv]; r = room("Study / laundry", lv)
    if not r: return
    J = sorted([i for i in M["items"] if i["level"] == lv and (i["name"].startswith("laundry cabinet") or i["name"] == "washer dryer")], key=lambda i: i["x0"])
    if J:
        y0, y1, top = J[0]["y0"], J[0]["y1"], J[0]["z1"]; t, ft, g, pl = .06, .07, .012, .36; yf = y1 - ft; X = [i["x0"] for i in J] + [J[-1]["x1"]]
        many("joinery_carcass", "cabinet_light", [(x - (0 if k == 0 else t / 2), y0, z, x + (t if k == 0 else 0 if k == len(X) - 1 else t / 2), yf, z + top) for k, x in enumerate(X)]
             + [(X[0], y0, z + top - t, X[-1], yf, z + top)])
        bx("joinery_back", "cabinet_light", X[0], y0, z + pl, X[-1], y0 + .05, z + top - t, 0)
        for i in J:
            a, b_ = i["x0"] + (t if i is J[0] else t / 2), i["x1"] - (t if i is J[-1] else t / 2); wd = i["name"] == "washer dryer"; tag = {"washer dryer": "wd"}.get(i["name"], i["name"].split(", ")[-1].split()[0])
            if not wd: bx("joinery_plinth", "black", a, y0, z, b_, yf - .1, z + pl, 0); bx("joinery_bottom", "cabinet_light", a, y0, z + pl, b_, yf, z + pl + t, 0)
            m = (a + b_) / 2; zl = z + (.04 if wd else pl + .02)
            for k, (u0, u1) in enumerate(((a + g, m - g / 2), (m + g / 2, b_ - g))):                                   # a pair of flush leaves, the bay's full height
                bx(f"laundry_door_{tag}_{k}", "oak_door", u0, yf, zl, u1, y1, z + top - .04, .008)
                e = u1 - .12 if k == 0 else u0 + .06; bx(f"laundry_door_{tag}_{k}_pull", "bronze", e, y1, z + 3.2, e + .06, y1 + .06, z + 4.6, .01)
            if tag == "hanging":                                                                                         # hanging rail, clothes, the ironing board on its hooks
                ym = y0 + 1.3; tube([(a, ym, z + 6.6), (b_, ym, z + 6.6)], .035, "chrome"); bx("joinery_shelf", "cabinet_light", a, y0, z + 7.0, b_, yf, z + 7.06, 0)
                for k_, u in enumerate(np.arange(a + .25, b_ - .2, .32)): bx("clothes", ["linen", "fabric_blue", "linen_green", "fabric"][k_ % 4], u, ym - .8, z + 4.0 - .5 * (k_ % 2), u + .14, ym + .8, z + 6.55, .04)
                bx("ironing_board", "linen", b_ - .14, y0 + .2, z + .6, b_ - .04, y0 + 1.45, z + 5.0, .03)
            elif tag == "deep":                                                                                          # deep soapstone basin in a granite top, shelves over it
                ct = z + 3.0; bx("basin_base", "cabinet_light", a, y0, z + pl, b_, yf - .05, ct - .17, 0); bx("basin_top", "counter", a, y0, ct - .17, b_, yf - .02, ct, .01)
                sx0, sx1, sy0, sy1 = a + .3, b_ - .3, y0 + .55, yf - .3; e = .07
                many("laundry_basin", "soapstone", [(sx0, sy0, ct - 1.2, sx1, sy1, ct - 1.1), (sx0 - e, sy0 - e, ct - 1.2, sx1 + e, sy0, ct + .02), (sx0 - e, sy1, ct - 1.2, sx1 + e, sy1 + e, ct + .02), (sx0 - e, sy0, ct - 1.2, sx0, sy1, ct + .02), (sx1, sy0, ct - 1.2, sx1 + e, sy1, ct + .02)])
                tube([(m, y0 + .25, ct), (m, y0 + .25, ct + 1.1), (m, y0 + .85, ct + 1.1), (m, y0 + .85, ct + .9)], .035, "chrome")
                for zz in (5.2, 6.6): bx("joinery_shelf", "cabinet_light", a, y0, z + zz, b_, y0 + 1.1, z + zz + .06, 0)
            elif tag == "supplies":
                for k_, zz in enumerate((1.6, 3.0, 4.4, 5.8, 7.0)):
                    bx("joinery_shelf", "cabinet_light", a, y0, z + zz, b_, yf - .05, z + zz + .06, 0)
                    for u in np.arange(a + .1, b_ - .7, .85): bx("basket", "linen" if (k_ + int(u)) % 2 else "fabric", u, y0 + .3, z + zz + .06, u + .75, y0 + 1.7, z + zz + .7, .06, seg=3)
    dk = item("study desk")
    if dk: partners_desk(dk, z)
    ex = item("study executive chair")
    if ex: exec_chair(ex, "E" if mid(ex)[0] < dk["x0"] else "W", z)
    for ch in items("study chair", lv):
        cx, cy = mid(ch); chair(cx, cy, "E" if cx < dk["x0"] else "W" if cx > dk["x1"] else "N", "leather", z)
    rc = item("study reading chair")
    if rc: club(rc, "W", "leather"); bx("side_table", "wood", rc["x0"] + .1, rc["y1"] + .15, z, rc["x0"] + 1.0, rc["y1"] + 1.05, z + 1.9, .02); lamp(rc["x0"] + .55, rc["y1"] + .6, z + 1.9, 1.9)
    q = r["rects"][0]; art_on(lv, q, "E", 4.0, 3.0, "linen_green", z=z + 4.4)


def partners_desk(i, z):
    """A partners' desk along y: oak top with a green leather inset, a drawer pedestal at each end on each side (three drawers a face, brass
    pulls), a modesty panel down the middle of the kneehole, a banker's lamp at the window end, a few books and a blotter."""
    x0, y0, x1, y1 = B(i); top = i["z1"]; t = .12; pd = 1.6; xm = (x0 + x1) / 2; o = .07
    bx("desk_top", "oak", x0, y0, top - t, x1, y1, top, .02); bx("desk_leather", "leather_green", x0 + .3, y0 + .55, top, x1 - .3, y1 - .55, top + .012, .005)
    for a, b_ in ((y0 + o, y0 + o + pd), (y1 - o - pd, y1 - o)):                                       # the two pedestals, each worked from both sides
        bx("desk_plinth", "wood", x0 + o + .06, a + .06, z, x1 - o - .06, b_ - .06, z + .3, 0); bx("desk_pedestal", "oak", x0 + o, a, z + .3, x1 - o, b_, top - t, .01)
        h = (top - t - z - .36) / 3
        for k in range(3):
            zz = z + .33 + k * h
            for xf, s in ((x0 + o, -1), (x1 - o, 1)):
                p, q = sorted((xf, xf + s * .04)); bx("desk_drawer", "oak", p, a + .04, zz + .02, q, b_ - .04, zz + h - .02, .008)
                p, q = sorted((xf + s * .04, xf + s * .09)); bx("desk_pull", "brushed_steel", p, (a + b_) / 2 - .22, zz + h / 2 - .025, q, (a + b_) / 2 + .22, zz + h / 2 + .025, .01)
    bx("desk_modesty", "oak", xm - .03, y0 + o + pd, z + 1.0, xm + .03, y1 - o - pd, top - t, 0)
    bx("desk_rail", "oak", x0 + o, y0 + o + pd, top - t - .25, x1 - o, y1 - o - pd, top - t, 0)          # the apron over the kneehole (the centre drawer's carcass)
    cyl("bankers_base", "brushed_steel", x0 + .55, y1 - .55, top, top + .08, .22); cyl("bankers_stem", "brushed_steel", x0 + .55, y1 - .55, top + .08, top + 1.05, .03, n=10)
    bx("bankers_shade", "linen_green", x0 + .3, y1 - 1.15, top + 1.0, x0 + .8, y1 - .1, top + 1.22, .08, seg=3); bx("bankers_bulb", "lamp", x0 + .38, y1 - 1.05, top + .98, x0 + .72, y1 - .2, top + 1.0, 0)
    for k, (u, v) in enumerate(((x1 - .9, y1 - 1.5), (x1 - .85, y0 + .7))):
        for j in range(3 - k): bx("desk_book", ["book1", "book3", "linen"][(j + k) % 3], u, v, top + j * .1, u + .55, v + .8, top + j * .1 + .09, .01)
    bx("desk_blotter", "black", x0 + .45, (y0 + y1) / 2 - 1.0, top + .012, x0 + 1.5, (y0 + y1) / 2 + .2, top + .02, 0)


def exec_chair(i, face, z):
    """Executive desk chair with arms in its item box: five-star base on casters, gas column, a deep leather seat, a tall buttoned back with a
    headrest, padded arms. face: the way the sitter looks."""
    x0, y0, x1, y1 = B(i); cx, cy = mid(i); s = {"E": (1, 0), "W": (-1, 0), "N": (0, 1), "S": (0, -1)}[face]
    for k in range(5):
        a = 2 * math.pi * k / 5 + .3; ex, ey = cx + .95 * math.cos(a), cy + .95 * math.sin(a); tube([(cx, cy, z + .3), (ex, ey, z + .22)], .05, "black_steel"); cyl("caster", "black", ex, ey, z, z + .2, .09, n=12)
    cyl("chair_column", "black_steel", cx, cy, z + .3, z + 1.3, .09, n=16)
    P = lambda u, v: (cx + s[0] * u - s[1] * v, cy + s[1] * u + s[0] * v)                                # u toward the desk, v across
    def bxu(n, m, u0, v0, z0, u1, v1, z1, bev):
        a, b = P(u0, v0), P(u1, v1); bx(n, m, min(a[0], b[0]), min(a[1], b[1]), z + z0, max(a[0], b[0]), max(a[1], b[1]), z + z1, bev, seg=4)
    bxu("chair_seat", "leather", -.85, -.85, 1.3, .9, .85, 1.75, .14); bxu("chair_back", "leather", -1.05, -.8, 1.6, -.75, .8, 4.0, .16)
    bxu("chair_head", "leather", -1.0, -.55, 3.7, -.7, .55, 4.25, .12)
    for v in (-.95, .8): bxu("chair_arm", "leather", -.6, v, 2.25, .55, v + .15, 2.45, .05); bxu("chair_arm_post", "black_steel", -.1, v + .04, 1.7, .05, v + .11, 2.25, .01)


def east_wing():
    fs = item("family sofa")
    if fs:
        z = LV[fs["level"]]; r, q = room_at(*mid(fs), fs["level"]); cx = (fs["x0"] + fs["x1"]) / 2
        art_on(fs["level"], q, "E", 5, 3.4, "linen_green", z=z + 4.2)


def art_on(level, q, side, w, h, cols, z=None, start=1):
    """A picture centred on the first free stretch of a wall."""
    s = spot(level, q, side, w + 1, .3, start, below=99)
    if not s: return
    a0, a1, _ = s; zz = LV[level] + 4.4 if z is None else z; f = face(q, side, zz); at = (f, {"N": -1, "S": 1, "W": 1, "E": -1}[side]); frame("x" if side in "NS" else "y", (a0 + a1) / 2, at, zz, w, h, cols, f != {"N": q[3], "S": q[1], "W": q[0], "E": q[2]}[side])


# ------------------------------------------------------------ second floor
def bedrooms():
    cols = ["linen_green", "fabric_blue", "rug", "linen_green"]
    for k, bd in enumerate(items("bed ", "second") + items("bed ", "attic")):
        lv = bd["level"]; z = LV[lv]; r, q = room_at(*mid(bd), lv); x0, y0, x1, y1 = B(bd); along_y = y1 - y0 >= x1 - x0
        d = {"S": y0 - q[1], "N": q[3] - y1, "W": x0 - q[0], "E": q[2] - x1}; hs = min(("S", "N") if along_y else ("W", "E"), key=d.get)
        W_ = (x1 - x0) if along_y else (y1 - y0); Lb = (y1 - y0) if along_y else (x1 - x0); a = W_ / 2; v0 = d[hs]; w = wall_at(q, hs, (x0 + x1) / 2 if along_y else (y0 + y1) / 2, z)
        bx("headboard", "wood", *wb(w, -a - .1, v0 - .15, 0, a + .1, v0 + .15, 4.3), .05); bx("bedframe", "wood", *wb(w, -a, v0 + .15, .4, a, v0 + Lb, 1.0), .04); bx("mattress", "linen", *wb(w, -a + .1, v0 + .3, 1.0, a - .1, v0 + Lb - .1, 2.0), .15, seg=4)
        bx("duvet", cols[k % 4] if cols[k % 4] != "rug" else "fabric_blue", *wb(w, -a - .05, v0 + 2.4, 1.25, a + .05, v0 + Lb + .05, 2.2), .2, seg=5)
        for s in (-1, 1): u0 = .25 if s > 0 else -a + .35; bx("pillow", "linen", *wb(w, u0, v0 + .45, 2.0, u0 + a - .6, v0 + 2.05, 2.55), .25, seg=5)
        taken = [wb(w, -a - .3, 0, 0, a + .3, v0 + Lb + 2.5, 1)]
        for s in (-1, 1): u0 = a + .2 if s > 0 else -a - 1.9; bx("night", "wood", *wb(w, u0, v0 - .1, 0, u0 + 1.7, v0 + 1.5, 1.9), .02); p = w.p(u0 + .85, v0 + .7, 1.9); lamp(p[0], p[1], p[2], 1.7); taken.append(wb(w, u0, 0, 0, u0 + 1.7, v0 + 1.6, 1))
        bx("bench", "fabric", *wb(w, -a + .6, v0 + Lb + .4, 0, a - .6, v0 + Lb + 1.9, 1.5), .08, seg=3)
        frame("x" if hs in "NS" else "y", (x0 + x1) / 2 if along_y else (y0 + y1) / 2, {"N": (q[3], -1), "S": (q[1], 1), "W": (q[0], 1), "E": (q[2], -1)}[hs], z + 5.0, 4.6, 3.2, ["linen_green", "fabric_blue", "rug", "book3"][k % 4])
        sides = [s for s in (("W", "E") if hs in "NS" else ("S", "N")) if not {"W": q[0] < 1, "E": q[2] > L - 1, "S": q[1] < 1, "N": q[3] > D - 1}[s]] or list(("W", "E") if hs in "NS" else ("S", "N"))
        far = 0 if hs in "NE" else 1                                         # search from the end away from the headboard
        for s in sides:
            sp = spot(lv, q, s, 5.0, 1.7, far, taken)
            if sp: a0, a1, fp = sp; ww = wall_at(q, s, (a0 + a1) / 2, z); bx("dresser", "wood", *wb(ww, -2.5, 0, 0, 2.5, 1.6, 2.8), .03); [bx("dpull", "brushed_steel", *wb(ww, u - .3, 1.6, h, u + .3, 1.66, h + .05), .01) for u in (-1.2, 1.2) for h in (.6, 1.4, 2.2)]; break
    for r in rooms("Walk-in closet"):
        q = r["rects"][0]; lv = r["level"]; z = LV[lv]; along_x = q[2] - q[0] >= q[3] - q[1]
        for side in (("S", "N") if along_x else ("W", "E")):
            ax = 0 if along_x else 1; box = footprint(q, side, q[ax] + .1, q[ax + 2] - .1, 1.9)
            for a0, a1 in clip(lv, box, ax, 1.5, 2.0):
                w = wall_at(q, side, (a0 + a1) / 2, z); h = (a1 - a0) / 2; bx("closet_shelf", "oak", *wb(w, -h, 0, 6.0, h, 1.9, 6.08), 0); tube([w.p(-h, 1.0, 5.6), w.p(h, 1.0, 5.6)], .03, "chrome"); u = -h + .2; M_ = {}
                while u < h - .3: t = random.uniform(.22, .42); M_.setdefault(random.choice(["linen", "fabric", "fabric_blue", "linen_green", "rug", "black", "rug_grey"]), []).append(wb(w, u, .25, random.uniform(2.6, 4.0), u + t * .7, 1.75, 5.55)); u += t
                for m, b_ in M_.items(): many("clothes_" + m, m, b_)
                for u in np.arange(-h + .3, h - 1, 1.6): bx("box", random.choice(["linen", "cabinet_light", "fabric"]), *wb(w, u, .2, 6.08, u + 1.3, 1.6, 6.08 + random.uniform(.6, 1.0)), .03)


# ------------------------------------------------------------ attic
def attic():
    A = LV["attic"]
    pt = item("pool table")
    if pt:
        x0, y0, x1, y1 = B(pt); h = pt["z1"]
        bx("pool_body", "wood", x0 + .3, y0 + .3, h - .9, x1 - .3, y1 - .3, h - .25, .04); bx("pool_cloth", "linen_green", x0 + .45, y0 + .45, h - .25, x1 - .45, y1 - .45, h - .2, 0)
        for r in ((x0, y0, x1, y0 + .45), (x0, y1 - .45, x1, y1), (x0, y0, x0 + .45, y1), (x1 - .45, y0, x1, y1)): bx("pool_rail", "wood", r[0], r[1], h - .3, r[2], r[3], h, .04)
        for x in (x0 + .9, x1 - .9):
            for y in (y0 + .8, y1 - .8): cyl("pool_leg", "wood", x, y, A, h - .9, .22, .17, n=16)
        for x in (x0 + .4, (x0 + x1) / 2, x1 - .4):
            for y in (y0 + .4, y1 - .4): cyl("pocket", "black", x, y, h - .22, h + .005, .2, n=16)
        for k, (a, b) in enumerate(((.3, .5), (.35, .42), (.7, .55), (.62, .3), (.25, .3))): cyl("ball", ["white_ceramic", "book1", "book2", "brushed_steel", "black"][k], x0 + a * (x1 - x0), y0 + b * (y1 - y0), h - .2, h - .01, .095, .095, n=12)
        cx, cy = mid(pt)
        for k in range(3): x = x0 + (k + .5) * (x1 - x0) / 3; pendant(x, cy, plank(cy) - .1, h + 3.4, "black_steel", .45)
    for i in [i for i in M["items"] if i["level"] == "attic" and ("rug" in i["name"] or i["name"].endswith("mat"))]: rug(i, "rug" if "rug" in i["name"] else "rug_grey")
    od = item("office desk")
    if od:
        q = desk(od, True)
        s = spot("attic", q, "E", 7, 1.2, 0, below=7.2)
        if s: shelf_unit("attic", q, "E", s[0], s[1], A, 1.2, 7.0)
    gm = next((i for i in M["items"] if i["level"] == "attic" and i["name"].endswith("mat")), None)
    if gm:
        x0, y0, x1, y1 = B(gm); cx, cy = mid(gm)
        bx("bench_pad", "leather", cx - .6, cy - 2.2, A + 1.4, cx + .6, cy + 2.2, A + 1.75, .08, seg=3); [bx("bench_leg", "black_steel", cx - .5, y, A, cx + .5, y + .2, A + 1.4, .01) for y in (cy - 1.8, cy + 1.6)]
        for y in (cy - 2.6, cy + 2.6): bx("upright", "black_steel", cx - .1, y - .1, A, cx + .1, y + .1, A + 5.2, .01)
        tube([(cx, cy - 3.6, A + 4.2), (cx, cy + 3.6, A + 4.2)], .06, "chrome"); [cyl("plate", "black", cx, A + 4.2, y - .1, y + .1, .75, axis="y", n=24) for y in (cy - 3.1, cy + 3.1)]
        tx = x0 + 1.5; bx("tread_base", "black", tx - 1.3, y1 + 1.0, A, tx + 1.3, y1 + 6.5, A + .7, .08); bx("tread_belt", "black_steel", tx - 1.0, y1 + 1.2, A + .7, tx + 1.0, y1 + 6.3, A + .74, 0); [bx("tread_post", "black_steel", tx + s * 1.1 - .08, y1 + 6.1, A, tx + s * 1.1 + .08, y1 + 6.3, A + 4.3, .02) for s in (-1, 1)]; bx("tread_console", "black", tx - 1.2, y1 + 5.9, A + 4.2, tx + 1.2, y1 + 6.5, A + 4.7, .05)
        r, q = room_at(cx, cy, "attic"); xr = q[2] - .1                     # dumbbell rack against the east wall, under the mirror
        for k in range(6): y = y0 + 2 + k * .9; cyl("dumbbell", "black_steel", xr - .6, y, A + 2.4, A + 2.6, .25, n=12)
        bx("db_rack", "black_steel", xr - 1.2, y0 + 1.5, A, xr, y0 + 7, A + 2.4, .02); s = spot("attic", q, "E", 12, .3, 0, below=99)
        if s: w = wall_at(q, "E", (s[0] + s[1]) / 2, A); bx("gym_mirror", "mirror", *wb(w, -(s[1] - s[0]) / 2, 0, .6, (s[1] - s[0]) / 2, .06, 6.6), 0)
    st = room("Studio", "attic")
    if st:
        q = st["rects"][0]; cx = (q[0] + q[2]) / 2; cy = (q[1] + q[3]) / 2; x0 = q[0] + .1; table(x0, cy - 3.5, x0 + 3.5, cy + 2.5, A + 3.0, A, "lumber", "black_steel")      # worktable against the west wall
        for k, m in enumerate(("linen", "book2", "rug")): bx("paper", m, x0 + .4 + k * .9, cy - 2.8 + k * 1.6, A + 3.0, x0 + 1.5 + k * .9, cy - 1.6 + k * 1.6, A + 3.02, 0)
        stool(x0 + 4.6, cy - .5, A, None, 2.4, "wood"); ex, ey = q[2] - 6, cy + 6
        for dx, dy in ((-1, -.6), (1, -.6), (0, .9)): tube([(ex + dx * .9, ey + dy * .9, A), (ex, ey, A + 6.4)], .05, "wood")
        bx("canvas", "linen", ex - 1.6, ey - .55, A + 2.6, ex + 1.6, ey - .45, A + 5.2, .02); bx("canvas_paint", "fabric_blue", ex - 1.3, ey - .58, A + 3.0, ex + .6, ey - .55, A + 4.4, 0); bx("ledge", "wood", ex - 1.7, ey - .8, A + 2.5, ex + 1.7, ey - .4, A + 2.6, 0)
    rs = item("rec sofa")
    if rs:
        q = room_at(*mid(rs), "attic")[1]; art_on("attic", q, "W", 5, 3.4, "book3", z=A + 2.0)


# ------------------------------------------------------------ basement
def basement():
    Bz = LV["basement"]
    sc = item("screen")
    if sc:
        x0, y0, x1, y1 = B(sc); z0, z1 = sc["z0"], sc["z1"]; bx("screen_frame", "black", x0 - .08, y0 - .3, z0 - .3, x0 + .05, y1 + .3, z1 + .3, 0); v = [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]; o = mesh("screen", v, [[0, 1, 2, 3]], "screen", "furniture"); uv = o.data.uv_layers.new(); [setattr(uv.data[i], "uv", q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
        for a, b in ((y0 - 3.2, y0 - .5), (y1 + .5, y1 + 3.0)): bx("speaker", "black", x0 - .05, a, Bz, x0 + 1.25, b, Bz + 4.5, .03)
        th = room_at(*mid(sc), "basement")
        if th[0]:
            q = th[1]
            for side in ("S", "N"):
                for x in np.arange(q[0] + 3.3, q[2] - 4, 5.2):
                    box = footprint(q, side, x, x + 4, .16)
                    if any(ov(box, d) for d in doorways("basement", 1.0)): continue
                    w = wall_at(q, side, x - .6, Bz); p = w.p(0, .25, 6.2); cyl("sconce", "lamp", p[0], p[1], Bz + 6.2, Bz + 7, .1); bx("sconce_arm", "brushed_steel", *wb(w, -.03, 0, 6.45, .03, .18, 6.53), 0)      # painted walls (owner, 2026-12-25: plainer attic and basement)
    for i in items("riser", "basement"):
        x0, y0, x1, y1 = B(i); bx("riser", "carpet", x0, y0, i["z0"], x1, y1, i["z1"], .02); bx("strip", "lamp", x0 - .03, y0 + .1, i["z1"] - .12, x0, y1 - .1, i["z1"] - .08, 0)
    for i in items("recliner", "basement"):
        x0, y0, x1, y1 = B(i); z = i["z0"]; back = "E" if sc is None or mid(sc)[0] < x0 else "W"; s = 1 if back == "E" else -1; xa, xb = (x0, x1) if s > 0 else (x1, x0)
        X_ = lambda u0, u1: sorted((xa + s * u0, xa + s * u1)); part = lambda n, u0, u1, v0, v1, z0, z1, bev: bx(n, "fabric_grey", X_(u0, u1)[0], v0, z0, X_(u0, u1)[1], v1, z1, bev, seg=2)      # a plain recliner
        bx("rbase", "black", X_(.15, 2.5)[0], y0 + .2, z, X_(.15, 2.5)[1], y1 - .2, z + .32, 0)
        part("seat", 0, 2.4, y0 + .38, y1 - .38, z + .3, z + 1.5, .1); part("sback", 2.1, 2.85, y0 + .38, y1 - .38, z + .3, z + 3.4, .12)
        for qy in (y0, y1 - .4): part("sarm", -.05, 2.85, qy, qy + .4, z + .3, z + 1.95, .08)
    lobby(); wine_room(); bar(); lounge()
    wine_cellar(); storage(); mechanical()
    round_room()


def round_room():
    """The round room under the heater's pit (rockhouse.heater ROUND, owner 2026-12-20): leather stools on bronze stems round the table that wraps
    the hearth pier (the table and the wall are scene solids), a glass at each place, the cove of warm LED on the ledge under the ring beam, the
    downlights in the basin's soffit and the strip in each niche's head (rockhouse.heater.round_room_lights)."""
    H = M.get("heater")
    if not H or "round" not in H: return
    sys.path.insert(0, str(ROOT)); from rockhouse import heater as HT
    (cx, cy), T, Rw = H["c"], H["round_table"], H["round"]; zt = T["z"]
    for i in items("round room stool", "basement"):
        x, y = mid(i); z = i["z0"]; h = T["stool_h"]; a = math.atan2(y - cy, x - cx); gx, gy = cx + (T["r"] - .55) * math.cos(a), cy + (T["r"] - .55) * math.sin(a)
        cyl("rstool_seat", "leather", x, y, z + h - .22, z + h, .55, .52, n=24); cyl("rstool_stem", "bronze", x, y, z + .04, z + h - .22, .07, n=10); cyl("rstool_foot", "bronze", x, y, z, z + .04, .42, n=24)
        cyl("rstool_ring", "bronze", x, y, z + .6, z + .64, .4, n=24)
        cyl("glass_foot", "glass", gx, gy, zt, zt + .02, .1, n=12); cyl("glass_stem", "glass", gx, gy, zt + .02, zt + .3, .015, n=6); cyl("glass_bowl", "glass", gx, gy, zt + .3, zt + .62, .11, .13, n=14)
    rc0, rc1, z0 = Rw["r0"] + .04, Rw["r0"] + .18, Rw["top"]; n = 96; A = [2 * math.pi * k / n for k in range(n)]     # the cove's LED band on the ledge
    V = [(cx + r * math.cos(a), cy + r * math.sin(a), z) for z in (z0, z0 + .04) for r in (rc0, rc1) for a in A]; Fc = []
    for k in range(n):
        k1 = (k + 1) % n; b = lambda zi, ri, kk: zi * 2 * n + ri * n + kk
        Fc += [[b(1, 0, k), b(1, 1, k), b(1, 1, k1), b(1, 0, k1)], [b(0, 0, k), b(1, 0, k), b(1, 0, k1), b(0, 0, k1)], [b(0, 1, k), b(0, 1, k1), b(1, 1, k1), b(1, 1, k)]]
    mesh("cove_led", V, Fc, "lamp", "lights")
    for l in HT.round_room_lights():
        a = math.radians(l["a"]); t = (-math.sin(a), math.cos(a))
        if l["kind"] == "cove": light(l["x"], l["y"], l["z"] + .02, *l["size"], l["w"], (1, .80, .56), (math.pi, 0, a + math.pi / 2))      # facing up: the beam's face and the soffit
        elif l["kind"] == "downlight": light(l["x"], l["y"], l["z"] - .15, *l["size"], l["w"], (1, .92, .83)); cyl("dl", "downlight", l["x"], l["y"], l["z"] - .02, l["z"], .22, n=16, c="lights")
        else:
            light(l["x"], l["y"], l["z"], *l["size"], l["w"], (1, .82, .6), (0, 0, a + math.pi / 2)); hw = l["size"][0] / 2 - .15; rr = Rw["r0"] + .15
            p0, p1 = [(cx + rr * math.cos(a) + s_ * hw * t[0], cy + rr * math.sin(a) + s_ * hw * t[1], Rw["niche"]["z"][1] - .04) for s_ in (-1, 1)]
            rods("niche_led", "lamp", [(p0, p1, .025, (0, 0, 1), (math.cos(a), math.sin(a), 0))], 8, "lights")


def reeds(name, mat, a0, a1, c, z0, z1, ax="x", pitch=.26, r=.09):
    """Vertical reeds (flutes) along a face: centres on the face line c, so half of each stands proud. The heater's soapstone flutes, in small."""
    R = [(((a, c, z0), (a, c, z1)) if ax == "x" else ((c, a, z0), (c, a, z1))) for a in np.arange(a0 + pitch / 2, a1 - pitch / 2 + 1e-6, pitch)]
    return rods(name, mat, [(p0, p1, r, (1, 0, 0), (0, 1, 0)) for p0, p1 in R], 10)


def bottles_standing(name, w, u0, u1, v, z, pitch=.33, mats_=("wine", "amber", "bottle_clear", "wine", "amber")):
    """A row of bottles standing on a shelf in wall coordinates (Wall w), labels to the room."""
    B_ = {}; e1, e2 = (1, 0, 0), (0, 1, 0)
    for u in np.arange(u0 + pitch / 2, u1 - pitch / 2 + 1e-6, pitch):
        if random.random() < .12: continue
        hb = random.uniform(.62, .82); m = random.choice(mats_); p = w.p(u, v, z)
        B_.setdefault(m, []).extend([(p, (p[0], p[1], p[2] + hb), .12, e1, e2), ((p[0], p[1], p[2] + hb), (p[0], p[1], p[2] + hb + .32), .045, e1, e2)])
        B_.setdefault("black", []).append(((p[0], p[1], p[2] + hb + .22), (p[0], p[1], p[2] + hb + .33), .05, e1, e2))
    for m, R in B_.items(): rods(f"{name}_{m}", m, R, 8)


def vault(i):
    """A climate-controlled wine vault against a wall (rockhouse.services CELLAR: 13 C behind insulated low-iron glass): dressed sandstone plinth, piers and
    head; brushed stainless rails with the bottles lying neck out; an eye-level black granite shelf of bottles standing label out; frameless glass
    doors, an LED line under the head."""
    Bz = LV["basement"]; r, q = room_at(*mid(i), "basement"); side = backs(i, q, True); ax = 0 if side in "NS" else 1
    a0, a1 = (i["x0"], i["x1"]) if ax == 0 else (i["y0"], i["y1"]); w = wall_at(q, side, (a0 + a1) / 2, Bz); f = face(q, side, Bz)
    dep = abs({"N": i["y0"], "S": i["y1"], "W": i["x1"], "E": i["x0"]}[side] - f); h = (a1 - a0) / 2; top = i["z1"] - i["z0"]; hd = 1.0; pl = .55
    nb = max(1, round((2 * h - .8) / 4.2)); pw = .8; bw = (2 * h - (nb + 1) * pw) / nb; e1, e2 = (1, 0, 0), (0, 0, 1)
    st = [wb(w, -h, 0, 0, h, dep, pl), wb(w, -h, 0, top - hd, h, dep, top)] + [wb(w, -h + k * (pw + bw), 0, pl, -h + k * (pw + bw) + pw, dep, top - hd) for k in range(nb + 1)]
    many("vault_stone", "ashlar", st); gl, stl, led, back, shelf = [], [], [], [], []; lie = {"wine": [], "amber": [], "black": []}; ev = tuple(w.v) + (0,)
    for k in range(nb):
        u0 = -h + pw + k * (pw + bw); u1 = u0 + bw; uc = (u0 + u1) / 2
        back.append(wb(w, u0, 0, pl, u1, .08, top - hd)); gl.append(wb(w, u0 + .02, dep - .07, pl + .02, u1 - .02, dep - .03, top - hd - .02))
        stl += [wb(w, uc - .02, dep - .08, pl, uc + .02, dep - .02, top - hd)]; led.append(wb(w, u0, dep - .38, top - hd - .05, u1, dep - .28, top - hd))
        shelf.append(wb(w, u0, .08, 4.35, u1, dep - .12, 4.5)); bottles_standing(f"vault_show{k}", w, u0, u1, (dep - .12) / 2 + .1, Bz + 4.5 - Bz)
        for s_ in (-1, 1): p0, p1 = w.p(uc + s_ * .22, dep + .1, 3.4), w.p(uc + s_ * .22, dep + .1, 6.4); rods("vault_handle", "brushed_steel", [(p0, p1, .03, (1, 0, 0), (0, 1, 0))], 8)
        for zc in [z_ for z_ in np.arange(pl + .22, top - hd - .2, .3) if not 4.1 < z_ < 5.75]:
            p0, p1 = w.p(u0, dep - .34, zc - .14), w.p(u1, dep - .34, zc - .14); stl.append(wb(w, u0, dep - .35, zc - .145, u1, dep - .33, zc - .135))
            for u in np.arange(u0 + .17, u1 - .12, .29):
                if random.random() < .08: continue
                b0, b1, b2, b3 = w.p(u, dep - 1.45, zc), w.p(u, dep - .7, zc), w.p(u, dep - .4, zc), w.p(u, dep - .28, zc)
                lie["wine" if random.random() < .75 else "amber"] += [(b0, b1, .122, e1, e2), (b1, b2, .045, e1, e2)]; lie["black"].append((b2, b3, .05, e1, e2))
        p = w.p(uc, dep / 2, top - hd - .1); light(p[0], p[1], p[2], bw if ax == 0 else max(dep * .9, 2.0), dep * .6 if ax == 0 else bw, 14, (1, .80, .58))   # a strip the bay's width: not a ceiling light (audit c)
    many("vault_back", "black", back); many("vault_glass", "glass", gl); many("vault_steel", "brushed_steel", stl); many("vault_led", "lamp", led); many("vault_shelf", "honed_black", shelf)
    for m, R in lie.items(): rods(f"vault_bottles_{m}", m, R, 7)


def wine_room():
    """The lounge's glass wine walls (owner 2026-12-20; H walkway, 2026-12-20): glass-fronted vaults on the north wall between the stairs and on the
    west cross wall either side of the reserve cellar's door (the lobby's south of it), in dressed sandstone frames."""
    for i in items("wine vault", "basement"): vault(i)


def club(i, back, mat="fabric"):
    """A low club chair in its item box; back: the side of its backrest."""
    x0, y0, x1, y1 = B(i); z = i["z0"]; lx = back in "NS"
    bx("club_base", mat, x0 + .05, y0 + .05, z + .3, x1 - .05, y1 - .05, z + 1.25, .12, seg=3)
    r = {"N": (x0, y1 - .5, x1, y1), "S": (x0, y0, x1, y0 + .5), "E": (x1 - .5, y0, x1, y1), "W": (x0, y0, x0 + .5, y1)}[back]; bx("club_back", mat, r[0], r[1], z + .5, r[2], r[3], z + 2.5, .16, seg=4)
    for s_ in (0, 1):
        if lx: a = x0 if s_ == 0 else x1 - .4; bx("club_arm", mat, a, y0, z + .3, a + .4, y1, z + 2.0, .14, seg=4)
        else: a = y0 if s_ == 0 else y1 - .4; bx("club_arm", mat, x0, a, z + .3, x1, a + .4, z + 2.0, .14, seg=4)
    bx("club_cush", mat, x0 + (.4 if lx else .05), y0 + (.05 if lx else .4), z + 1.2, x1 - (.4 if lx else .05), y1 - (.05 if lx else .4), z + 1.6, .14, seg=4)
    for x, y in ((x0 + .25, y0 + .25), (x1 - .25, y0 + .25), (x0 + .25, y1 - .25), (x1 - .25, y1 - .25)): cyl("club_leg", "black_steel", x, y, z, z + .3, .05, n=8)


def bar():
    """The bar on the lounge's east cross wall (owner 2026-12-20; H walkway, 2026-12-20). It is drawn as if its back bar stood on a north wall (_bar)
    and turned onto the wall it stands on: every object it makes is rotated about the back bar's middle."""
    bb = item("back bar")
    if not bb: return
    z = bb["z0"]; r, q = room_at(*mid(bb), "basement"); side = backs(bb, q, True); px, py = mid(bb); f = face(q, side, z)
    ang = math.pi / 2 * {"N": 0, "E": 1, "S": 2, "W": -1}[side]                             # turns the world so this wall lies north
    def turn(x, y, a):
        c, s_ = math.cos(a), math.sin(a); return px + c * (x - px) - s_ * (y - py), py + s_ * (x - px) + c * (y - py)
    def rot(i):
        if i is None: return None
        P = [turn(x, y, ang) for x in (i["x0"], i["x1"]) for y in (i["y0"], i["y1"])]; j = dict(i)
        j.update(x0=min(p[0] for p in P), x1=max(p[0] for p in P), y0=min(p[1] for p in P), y1=max(p[1] for p in P)); return j
    fx_, fy_ = {"N": (px, f), "S": (px, f), "E": (f, py), "W": (f, py)}[side]; fN = turn(fx_, fy_, ang)[1]
    before = set(bpy.data.objects)
    _bar(lambda n: rot(item(n)), lambda pre: [rot(i) for i in items(pre, "basement")], fN)
    R = mathutils.Matrix.Translation((px * F, py * F, 0)) @ mathutils.Matrix.Rotation(-ang, 4, "Z") @ mathutils.Matrix.Translation((-px * F, -py * F, 0))
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH" and o.matrix_basis == mathutils.Matrix.Identity(4) and o.data.users == 1: o.data.transform(R)
        else: o.matrix_basis = R @ o.matrix_basis


def _bar(item, items, f):
    """The bar drawn with its back bar on a north wall whose face is at y f: a monolithic bar of fluted oiled soapstone under a honed black granite top
    with waterfall ends, a brushed stainless foot rail and an LED line under the overhang, three stools; the back bar: base cabinets with two glass-door
    refrigerators and an ice maker, a black granite top with an integral soapstone sink, backlit onyx between fluted soapstone pilasters, floating
    black granite shelves of bottles, a soapstone cornice. item / items: the model's items, turned to match."""
    items_ = items; items = lambda pre, lv=None: items_(pre)
    Bz = LV["basement"]; bc = item("bar counter")
    if bc:
        x0, y0, x1, y1 = B(bc); z = bc["z0"]; h = bc["z1"] - z; t = .17; fy = y0 + .8
        many("bar_granite", "honed_black", [(x0, y0, z + h - t, x1, y1, z + h), (x0, y0, z, x0 + t, y1, z + h - t), (x1 - t, y0, z, x1, y1, z + h - t)])
        bx("bar_body", "soapstone", x0 + t, fy, z + .4, x1 - t, y1 - .06, z + h - t, 0); bx("bar_toe", "black", x0 + t, fy + .3, z, x1 - t, y1 - .3, z + .4, 0)
        reeds("bar_reeds", "soapstone", x0 + t, x1 - t, fy, z + .4, z + h - t - .01, "x", .26, .095); bx("bar_back", "cabinet", x0 + t, y1 - .07, z + .4, x1 - t, y1 - .01, z + h - t, 0)
        bx("bar_led", "lamp", x0 + t + .1, fy - .16, z + h - t - .04, x1 - t - .1, fy - .1, z + h - t, 0); light((x0 + x1) / 2, fy - .3, z + h - t - .06, x1 - x0 - .8, .3, 10, (1, .90, .79))
        tube([(x0 + .5, y0 + .42, z + .62), (x1 - .5, y0 + .42, z + .62)], .06, "brushed_steel")
        for x in (x0 + .9, (x0 + x1) / 2, x1 - .9): tube([(x, y0 + .42, z + .62), (x, fy - .1, z + .62)], .035, "brushed_steel")
        bx("bar_shelf", "stainless", x0 + t + .1, y1 - .95, z + 2.55, x1 - t - .1, y1 - .07, z + 2.62, 0)
        for i in items("bar stool", "basement"): stool(*mid(i), z, "S", 2.6)
        for x in np.linspace(x0 + 1.4, x1 - 1.4, 3): pendant(x, (y0 + y1) / 2, z + 12.0, z + h + 2.6, "black_steel", .45)
        for k, x in enumerate((x0 + 1.5, x0 + 2.0, x1 - 2.2)): cyl("bglass", "glass", x, y0 + .45 + .2 * k, z + h, z + h + .45, .11, .14, n=14)
    bb = item("back bar")
    if bb:
        x0, y0, x1, y1 = B(bb); z = bb["z0"]; top = bb["z1"] - z; hw = (x1 - x0) / 2; dp = f - y0
        sk = item("bar sink, integral soapstone"); ap = [B(i) for i in items("under-counter refrigerator", "basement") + items("ice maker", "basement")]
        bx("bb_toe", "black", x0, y0 + .25, z, x1, f, z + .3, 0); xs = sorted([x0] + [v for a in ap for v in (a[0], a[2])] + [x1])
        for a, b_ in zip(xs[::2], xs[1::2]):
            if b_ - a > .3: bx("bb_cab", "cabinet", a, y0 + .04, z + .3, b_, f, z + 2.85, .01); [bx("bb_pull", "brushed_steel", u - .5, y0 + .0, z + 2.5, u + .5, y0 + .04, z + 2.55, 0) for u in np.arange(a + .9, b_ - .5, 1.8)]
        for a in items("under-counter refrigerator", "basement"):
            ax0, ay0, ax1, ay1 = B(a); bx("fridge_shell", "stainless", ax0, ay0 + .6, z, ax1, f, z + 2.83, .01)
            many("fridge_frame", "stainless", [(ax0, ay0, z, ax0 + .1, ay0 + .6, z + 2.83), (ax1 - .1, ay0, z, ax1, ay0 + .6, z + 2.83), (ax0, ay0, z, ax1, ay0 + .6, z + .35), (ax0, ay0, z + 2.68, ax1, ay0 + .6, z + 2.83)])
            bx("fridge_glow", "fridge_glow", ax0 + .1, ay0 + .55, z + .35, ax1 - .1, ay0 + .6, z + 2.68, 0); bx("fridge_glass", "glass", ax0 + .1, ay0 + .01, z + .35, ax1 - .1, ay0 + .04, z + 2.68, 0)
            many("fridge_shelf", "glass", [(ax0 + .1, ay0 + .06, z + zz, ax1 - .1, ay0 + .55, z + zz + .03) for zz in (.4, 1.15, 1.9)])
            for zz in (.43, 1.18, 1.93):
                for x in np.arange(ax0 + .3, ax1 - .2, .3): rods("fridge_bottle", random.choice(["wine", "amber", "bottle_clear"]), [((x, ay0 + .3, z + zz), (x, ay0 + .3, z + zz + .55), .1, (1, 0, 0), (0, 1, 0)), ((x, ay0 + .3, z + zz + .55), (x, ay0 + .3, z + zz + .68), .04, (1, 0, 0), (0, 1, 0))], 8)
            bx("fridge_handle", "brushed_steel", ax0 + .3, ay0 - .1, z + 2.45, ax1 - .3, ay0 - .04, z + 2.52, 0)
        for a in items("ice maker", "basement"):
            ax0, ay0, ax1, ay1 = B(a); bx("ice_maker", "stainless", ax0, ay0, z, ax1, f, z + 2.83, .01); bx("ice_grille", "black", ax0 + .1, ay0 - .01, z + .1, ax1 - .1, ay0 + .01, z + .4, 0); bx("ice_handle", "brushed_steel", ax0 + .2, ay0 - .1, z + 2.45, ax1 - .2, ay0 - .04, z + 2.52, 0)
        if sk:
            sx0, sy0, sx1, sy1 = B(sk); sz0 = sk["z0"]; e = .1; T = z + 2.85
            many("bb_top", "honed_black", [(x0, y0 - .05, T, sx0 - e, f, T + .15), (sx1 + e, y0 - .05, T, x1, f, T + .15), (sx0 - e, y0 - .05, T, sx1 + e, sy0 - e, T + .15), (sx0 - e, sy1 + e, T, sx1 + e, f, T + .15)])
            many("bar_sink", "soapstone", [(sx0, sy0, sz0, sx1, sy1, sz0 + .1), (sx0 - e, sy0 - e, sz0, sx1 + e, sy0, T + .15), (sx0 - e, sy1, sz0, sx1 + e, sy1 + e, T + .15), (sx0 - e, sy0, sz0, sx0, sy1, T + .15), (sx1, sy0, sz0, sx1 + e, sy1, T + .15)])
            cyl("sink_drain", "brushed_steel", (sx0 + sx1) / 2, (sy0 + sy1) / 2, sz0 + .1, sz0 + .11, .1, n=16); cx_ = (sx0 + sx1) / 2
            tube([(cx_, f - .25, T + .15), (cx_, f - .25, T + 1.25), (cx_, f - .7, T + 1.25), (cx_, f - .7, T + .95)], .04, "brushed_steel")
        else: bx("bb_top", "honed_black", x0, y0 - .05, z + 2.85, x1, f, z + 3.0, .01)
        bx("bb_splash", "honed_black", x0, f - .06, z + 3.0, x1, f, z + 3.6, 0)
        xm = (x0 + x1) / 2; pil = [(x0, x0 + .85), (xm - .42, xm + .42), (x1 - .85, x1)]; hd = top - 1.0
        for a, b_ in pil: bx("bb_pilaster", "soapstone", a, f - 1.15, z + 3.0, b_, f, z + hd, 0); reeds("bb_pil_reeds", "soapstone", a, b_, f - 1.15, z + 3.0, z + hd, "x", .2, .07)
        bx("bb_cornice", "soapstone", x0 - .1, f - 1.35, z + hd, x1 + .1, f, z + top, .02); bx("bb_cornice_led", "lamp", x0 + .9, f - 1.3, z + hd - .04, x1 - .9, f - 1.2, z + hd, 0)
        for b_, a in zip([p[1] for p in pil[:-1]], [p[0] for p in pil[1:]]):
            bx("bb_onyx", "onyx", b_, f - .09, z + 3.6, a, f - .02, z + hd, 0)
            for zz in (4.7, 6.0, 7.3, 8.6, 9.85):
                bx("bb_shelf", "honed_black", b_, f - 1.0, z + zz - .15, a, f - .09, z + zz, 0); wsh = fx.Wall((b_ + a) / 2, f, z, "S")
                bottles_standing("bb_bottles", wsh, -(a - b_) / 2 + .05, (a - b_) / 2 - .05, .5, zz, .34, ("amber", "amber", "bottle_clear", "wine", "amber", "bottle_clear"))
            light((b_ + a) / 2, f - .6, z + hd - .1, a - b_ - .2, .6, 12, (1, .90, .79))


def lounge():
    """A seating group between the stairs, on the front door's axis (H walkway, 2026-12-20): leather sofa, club chairs, a fluted soapstone table."""
    ls = item("lounge sofa")
    if ls:
        z = ls["z0"]; sofa(*B(ls)[:2], *B(ls)[2:], z, "S", "leather", 3); bx("side_table", "soapstone", ls["x1"] + .15, ls["y0"] + .3, z, ls["x1"] + 1.15, ls["y0"] + 1.3, z + 1.8, .03); lamp(ls["x1"] + .65, ls["y0"] + .8, z + 1.8, 1.9)
    for i in items("lounge chair", "basement"): club(i, "N", "fabric_dk")
    ct = item("soapstone coffee table")
    if ct:
        x0, y0, x1, y1 = B(ct); z = ct["z0"]; h = ct["z1"] - z
        bx("ct_top", "soapstone", x0, y0, z + h - .2, x1, y1, z + h, .03); bx("ct_base", "soapstone", x0 + .45, y0 + .45, z, x1 - .45, y1 - .45, z + h - .2, 0)
        for c_ in (y0 + .45, y1 - .45): reeds("ct_reeds", "soapstone", x0 + .45, x1 - .45, c_, z, z + h - .2, "x", .2, .07)
        cyl("ct_bowl", "brushed_steel", (x0 + x1) / 2 + .5, (y0 + y1) / 2, z + h, z + h + .25, .45, .55, n=28)
    lr = item("lounge rug")
    if lr: rug(lr, "rug_grey")


ART = [((.50, .04, .05), (.03, .03, .035), (1.0, .78, .25)), ((.05, .09, .30), (.95, .45, .08), (.35, .85, 1.0)),
       ((.04, .30, .30), (.90, .86, .74), (1.0, .35, .55)), ((.24, .06, .30), (.95, .70, .15), (.45, 1.0, .45))]     # the four cabinets: side colour, art colour, screen accent


def arcade_mats(em):
    """The arcade (owner 2026-12-20): per cabinet a laminate side with a sweeping stripe, a back-lit marquee of bands and stars, a screen of a
    pixel-block playfield; a red enamel and chrome for the popcorn cart, its lit header, popcorn. No names, logos or game art."""
    for k, (a, b, c) in enumerate(ART):
        g = N(f"arcade_side_{k}"); wv = g.n("ShaderNodeTexWave", i_Scale=1.1, i_Distortion=2.0 + k, i_Detail=1.0); g.l(g.coord((1, 1, 1.6 + .3 * k)), wv.inputs["Vector"])
        g.set(g.ramp(wv.outputs["Fac"], [(.0, a), (.58, a), (.62, b), (.74, b), (.78, a)]), .32); g.b.inputs["Base Color"].default_value = (*a, 1)
        g = N(f"marquee_{k}"); gr = g.n("ShaderNodeTexWave", i_Scale=3.0 + k, i_Distortion=4.0, i_Detail=2.0); g.l(g.coord((1, 1, 6)), gr.inputs["Vector"]); vo = g.n("ShaderNodeTexVoronoi", i_Scale=40.0); g.l(g.coord(), vo.inputs["Vector"])
        st = g.ramp(vo.outputs["Distance"], [(.0, (1, 1, 1)), (.06, (0, 0, 0))]); col_ = g.mix(g.ramp(gr.outputs["Fac"], [(.2, a), (.5, b), (.8, c)]), (1, 1, .95), st, "ADD")
        g.set((0, 0, 0), .3); g.l(col_, g.b.inputs["Emission Color"]); g.b.inputs["Emission Strength"].default_value = 1.0; g.b.inputs["Base Color"].default_value = (*b, 1)
        g = N(f"arcade_screen_{k}"); br = g.n("ShaderNodeTexBrick", i_Scale=1.0); br.inputs["Brick Width"].default_value = .05; br.inputs["Row Height"].default_value = .035; br.inputs["Mortar Size"].default_value = .004
        br.inputs["Color1"].default_value = (*c, 1); br.inputs["Color2"].default_value = (.02, .02, .08, 1); br.inputs["Mortar"].default_value = (.01, .01, .03, 1); g.l(g.coord(), br.inputs["Vector"])
        g.set((0, 0, 0), .1); g.l(br.outputs["Color"], g.b.inputs["Emission Color"]); g.b.inputs["Emission Strength"].default_value = .65; g.b.inputs["Base Color"].default_value = (*c, 1)
    em("coin_lit", (1.0, .18, .05), 3.0); N("red_enamel").set((.52, .025, .02), .22, Coat_Weight=.6, Coat_Roughness=.08)
    em("popcorn_sign", (1.0, .78, .3), 2.0)                                                                    # the lit header field behind red letters
    g = N("popcorn"); nz = g.n("ShaderNodeTexNoise", i_Scale=180.0, i_Detail=3.0); g.bump(nz.outputs["Fac"], .6, .004); g.set(g.ramp(nz.outputs["Fac"], [(.35, (.95, .86, .62)), (.7, (1.0, .95, .80))]), .85); g.b.inputs["Base Color"].default_value = (.97, .90, .70, 1)


def extrude_vz(name, mat, w, prof, u0, u1):
    """A profile in a wall's vertical plane (v out from the wall, z up; Wall w) extruded along the wall from u0 to u1: cabinet sides, bodies, slabs."""
    import bmesh
    n = len(prof); V = [w.p(u0, v, z) for v, z in prof] + [w.p(u1, v, z) for v, z in prof]
    o = mesh(name, V, [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], mat, "furniture")
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o


def on_line(P0, P1, s, off=0.0):
    """Point s along the profile line P0 -> P1 (v, z), off along its outward normal."""
    dv, dz = P1[0] - P0[0], P1[1] - P0[1]; L = math.hypot(dv, dz); return (P0[0] + dv * s + dz / L * off, P0[1] + dz * s - dv / L * off)


def slab(name, mat, w, u0, u1, P0, P1, s0, s1, o0, o1):
    """A thin plate on the profile line P0 -> P1, from s0 to s1 along it and o0 to o1 out from it, u0 to u1 along the wall."""
    return extrude_vz(name, mat, w, [on_line(P0, P1, s0, o0), on_line(P0, P1, s1, o0), on_line(P0, P1, s1, o1), on_line(P0, P1, s0, o1)], u0, u1)


def word(name, mat, text, P, W, wmax, hmax, depth=.025):
    """Raised letters (Blender's bundled font) centred on P (ft), standing up z, their faces out along the unit horizontal W, read from outside;
    scaled to fit wmax x hmax."""
    cu = bpy.data.curves.new(name, "FONT"); cu.body = text; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = .5
    o = bpy.data.objects.new(name, cu); SC.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    v = np.array([q.co[:] for q in me.vertices]); f = [list(q.vertices) for q in me.polygons]; bpy.data.objects.remove(o); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)
    lo, hi = v.min(0), v.max(0); k = min(wmax / (hi[0] - lo[0]), hmax / (hi[1] - lo[1])); c = (lo + hi) / 2
    P, W, Z = np.asarray(P, float), np.asarray(W, float), np.array([0., 0., 1.]); U = np.cross(Z, W)
    V = P + (v[:, :1] - c[0]) * k * U + (v[:, 1:2] - c[1]) * k * Z + (v[:, 2:3] - lo[2]) / (hi[2] - lo[2]) * depth * W
    return mesh(name, V, f, mat, "furniture")


def puffs(name, mat, pts, rng=(.03, .05)):
    """Popped kernels: a lumpy little icosphere at each point (ft), one mesh."""
    import bmesh
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=1, radius=1.0); tv = np.array([q.co[:] for q in b.verts]); tf = [[q.index for q in fc.verts] for fc in b.faces]; b.free()
    V, Fc = [], []
    for p in pts:
        r = random.uniform(*rng); sc = np.array([random.uniform(.8, 1.25) for _ in range(3)]) * r; Fc += [[j + len(V) for j in fc] for fc in tf]
        V += (np.asarray(p) + tv * sc * (1 + .25 * np.sin(7 * tv[:, :1] + 5 * tv[:, 1:2] + random.uniform(0, 6)))).tolist()
    return mesh(name, V, Fc, mat, "furniture")


def popcorn(i):
    """A theater popcorn cart (owner 2026-12-20): red enamel cabinet with chrome trim on four casters and a push handle; a glass kettle case, four
    glass sides in a chrome frame, the stainless kettle hung inside over a heap of popcorn; a red roof and a lit striped header with chaser bulbs."""
    x0, y0, x1, y1 = B(i); z = i["z0"]; h = i["z1"] - z; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    a0, a1, b0, b1 = x0 + .12, x1 - .3, y0 + .1, y1 - .1; zc0, zc1 = z + .5, z + 2.8                                     # the cart cabinet
    for x, y in ((a0 + .25, b0 + .25), (a1 - .25, b0 + .25), (a0 + .25, b1 - .25), (a1 - .25, b1 - .25)):
        cyl("caster_wheel", "black", x, z + .17, y - .07, y + .07, .17, n=20, axis="y"); cyl("caster_stem", "chrome", x, y, z + .17, zc0, .04, n=10); cyl("caster_plate", "chrome", x, y, zc0 - .04, zc0, .12, n=12)
    bx("pop_cabinet", "red_enamel", a0, b0, zc0, a1, b1, zc1, .05, seg=3)
    many("pop_trim", "chrome", [(a0 - .02, b0 - .02, zc0, a1 + .02, b1 + .02, zc0 + .08), (a0 - .02, b0 - .02, zc1 - .08, a1 + .02, b1 + .02, zc1)] + [(x - .03, y - .03, zc0, x + .03, y + .03, zc1) for x in (a0, a1) for y in (b0, b1)])
    bx("pop_door_line", "black", a1, b0 + .3, zc0 + .2, a1 + .005, b1 - .3, zc1 - .2, 0); bx("pop_door_pull", "chrome", a1, cy - .3, zc1 - .5, a1 + .05, cy + .3, zc1 - .44, .01)
    tube([(a1, b0 + .25, zc1 - .1), (x1 - .04, b0 + .25, zc1 - .1), (x1 - .04, b1 - .25, zc1 - .1), (a1, b1 - .25, zc1 - .1)], .035, "chrome")       # push handle
    cyl("pop_grip", "black", x1 - .04, zc1 - .1, b0 + .45, b1 - .45, .05, n=16, axis="y")
    d0, d1 = zc1, zc1 + .08; bx("pop_deck", "chrome", a0 - .04, b0 - .04, d0, a1 + .04, b1 + .04, d1, .02)
    g0, g1 = d1, z + h - .95; e = .05                                                                            # the glass case
    many("pop_glass", "glass", [(a0 + e, b0, g0, a1 - e, b0 + .015, g1), (a0 + e, b1 - .015, g0, a1 - e, b1, g1), (a0, b0 + e, g0, a0 + .015, b1 - e, g1), (a1 - .015, b0 + e, g0, a1, b1 - e, g1)])
    many("pop_frame", "chrome", [(x - .035, y - .035, g0, x + .035, y + .035, g1) for x in (a0, a1) for y in (b0, b1)] + [(a0 - .035, b0 - .035, zz, a1 + .035, b1 + .035, zz + .06) for zz in (g0, g1 - .06)])
    bx("pop_roof", "red_enamel", a0 - .08, b0 - .08, g1, a1 + .08, b1 + .08, g1 + .14, .04, seg=3)
    s0, s1 = g1 + .14, z + h - .12; bx("pop_header", "red_enamel", a0 + .05, b0 + .05, s0, a1 - .05, b1 - .05, s1, .03)
    many("pop_sign", "popcorn_sign", [(a1 - .05, b0 + .2, s0 + .1, a1 - .03, b1 - .2, s1 - .1), (a0 + .03, b0 + .2, s0 + .1, a0 + .05, b1 - .2, s1 - .1), (a0 + .2, b0 + .03, s0 + .1, a1 - .2, b0 + .05, s1 - .1), (a0 + .2, b1 - .05, s0 + .1, a1 - .2, b1 - .03, s1 - .1)])
    zs = (s0 + s1) / 2; hm = min(.3, s1 - s0 - .26)
    for P, W, wm in (((a1 - .03, cy, zs), (1, 0, 0), b1 - b0 - .5), ((a0 + .03, cy, zs), (-1, 0, 0), b1 - b0 - .5), ((cx, b0 + .03, zs), (0, -1, 0), a1 - a0 - .5), ((cx, b1 - .03, zs), (0, 1, 0), a1 - a0 - .5)):
        word("pop_letters", "red_enamel", "POPCORN", P, W, wm, hm)
    for y in np.linspace(b0 + .15, b1 - .15, 7):
        for zz in (s0 + .05, s1 - .05): cyl("pop_bulb", "lamp", a1 - .02, zz, y - .03, y + .03, .03, n=8, axis="y")
    bx("pop_lamp", "lamp", a0 + .2, b0 + .2, g1 - .03, a1 - .2, b1 - .2, g1, 0)                                  # warming lamp under the roof
    k0, k1 = g1 - .75, g1 - .38; cyl("pop_kettle", "stainless", cx - .1, cy, k0, k1, .3, .33, n=28); cyl("pop_lid", "chrome", cx - .1, cy, k1, k1 + .04, .35, n=28)
    cyl("pop_rod", "chrome", cx - .1, cy, k1, g1, .025, n=8); tube([(cx + .2, cy, k1 - .05), (a1 - .12, cy, k1 + .1)], .02, "black")
    nx, ny = 12, 10; X = np.linspace(a0 + .03, a1 - .03, nx); Y = np.linspace(b0 + .03, b1 - .03, ny); base = d1 + .22; Vh = []      # the popcorn heap
    for y in Y:
        for x in X: r = math.hypot((x - cx + .1) / (a1 - a0), (y - cy) / (b1 - b0)); Vh.append((x, y, base + max(0, .3 - .5 * r) + random.uniform(0, .05)))
    mesh("pop_heap", Vh, [[j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i] for j in range(ny - 1) for i in range(nx - 1)], "popcorn", "furniture")
    bx("pop_heap_base", "popcorn", a0 + .03, b0 + .03, d1, a1 - .03, b1 - .03, base, 0)
    H = lambda x, y: base + max(0, .3 - .5 * math.hypot((x - cx + .1) / (a1 - a0), (y - cy) / (b1 - b0)))
    pts = [(x, y, H(x, y) + .02) for x, y in ((random.uniform(a0 + .07, a1 - .07), random.uniform(b0 + .07, b1 - .07)) for _ in range(260))]
    puffs("pop_kernels", "popcorn", pts + [(x, y, z_ + random.uniform(.05, .1)) for x, y, z_ in random.sample(pts, 60)])


def arcade(i, k):
    """A classic upright arcade cabinet, back to the wall (owner 2026-12-20): profiled side panels in coloured laminate with a T-molding round
    their front edge; a back-lit marquee; a bezel round a recessed, glowing screen under glass; a sloped control panel with sticks and buttons;
    a coin door with lit slots; a chrome kick plate. Each of the four has its own colours; no names, logos or game art."""
    z = i["z0"]; r, q = room_at(*mid(i), "basement"); side = backs(i, q, False if i["x1"] - i["x0"] < i["y1"] - i["y0"] else True); w = wall_at(q, side, mid(i)[0] if side in "NS" else mid(i)[1], z)
    hw = (i["x1"] - i["x0"]) / 2 if side in "NS" else (i["y1"] - i["y0"]) / 2; v0 = abs({"S": i["y0"], "N": i["y1"], "W": i["x0"], "E": i["x1"]}[side] - face(q, side, z))
    wz = fx.Wall(*w.p(0, v0, 0)[:2], z, OPP[side]); t = .06; ui = hw - t; art = f"arcade_side_{k % 4}"; trim = ("chrome", "black", "chrome", "black")[k % 4]
    body = [(0, 0), (2.24, 0), (2.24, 2.98), (2.84, 3.1), (2.84, 3.28), (2.17, 3.5), (1.62, 5.22), (1.98, 5.3), (1.98, 6.06), (1.8, 6.15), (0, 6.15)]
    sidep = [(0, 0), (2.3, 0), (2.3, 2.96), (2.9, 3.08), (2.9, 3.34), (2.26, 3.56), (1.72, 5.2), (2.05, 5.26), (2.05, 6.08), (1.84, 6.2), (0, 6.2)]
    extrude_vz("arcade_body", "black", wz, body, -ui, ui)
    for u0 in (-hw, hw - t): extrude_vz("arcade_sidepanel", art, wz, sidep, u0, u0 + t)
    for u in (-hw + t / 2, hw - t / 2): tube([wz.p(u, v, zz) for v, zz in sidep[1:-1]], .028, trim)
    C0, C1 = (2.84, 3.28), (2.17, 3.5); slab("arcade_cp", art, wz, -ui, ui, C0, C1, 0, 1, 0, .025)                 # the control panel and what is on it
    two = k % 2 == 0; sticks = (-.62, .3) if two else (-.35,); btn = ("book1", "fabric_blue", "book3", "linen_green", "white_ceramic", "book1")
    for su in sticks:
        v_, z_ = on_line(C0, C1, .45, .025); p = wz.p(su, v_, 0); cyl("arcade_stick", "black", p[0], p[1], z + z_, z + z_ + .28, .022, n=8); cyl("arcade_ball", btn[(k + 0) % 6], p[0], p[1], z + z_ + .26, z + z_ + .38, .075, .055, n=14)
        cyl("arcade_dust", "black", p[0], p[1], z + z_, z + z_ + .02, .09, n=14)
        for j, (du, s_) in enumerate(((.28, .35), (.45, .38), (.62, .41), (.3, .6), (.47, .63), (.64, .66))[:3 if two else 6]):
            v_, z_ = on_line(C0, C1, s_, .025); p = wz.p(su + du, v_, 0); cyl("arcade_btn", btn[(j + k) % 6], p[0], p[1], z + z_, z + z_ + .05, .055, n=14); cyl("arcade_btn_ring", "black", p[0], p[1], z + z_, z + z_ + .025, .07, n=14)
    for su in (-.12, .12):
        v_, z_ = on_line(C0, C1, .82, .025); p = wz.p(su, v_, 0); cyl("arcade_start", "white_ceramic", p[0], p[1], z + z_, z + z_ + .03, .04, n=12)
    S0, S1 = (2.17, 3.5), (1.62, 5.22)                                                                            # bezel, recessed screen, glass
    slab("arcade_screen", f"arcade_screen_{k % 4}", wz, -ui + .2, ui - .2, S0, S1, .14, .86, .0, .015)
    for (a_, b_, s0_, s1_) in ((-ui, ui, .0, .14), (-ui, ui, .86, 1.0), (-ui, -ui + .2, .14, .86), (ui - .2, ui, .14, .86)): slab("arcade_bezel", "black", wz, a_, b_, S0, S1, s0_, s1_, 0, .06)
    slab("arcade_glass", "glass", wz, -ui, ui, S0, S1, .0, 1.0, .065, .075)
    M0, M1 = (1.98, 5.3), (1.98, 6.06); slab("arcade_marquee", f"marquee_{k % 4}", wz, -ui + .06, ui - .06, M0, M1, .07, .93, 0, .015)       # back-lit marquee
    for s0_, s1_ in ((0, .07), (.93, 1.0)): slab("arcade_marquee_trim", "chrome", wz, -ui, ui, M0, M1, s0_, s1_, 0, .03)
    slab("arcade_speaker", "black_steel", wz, -ui, ui, (1.62, 5.22), (1.98, 5.3), .1, .9, 0, .01)
    F0, F1 = (2.24, 0), (2.24, 2.98); slab("arcade_kick", "chrome", wz, -ui, ui, F0, F1, 0, .12, 0, .015)               # kick plate, coin door, lit slots
    slab("arcade_coin_door", "black_steel", wz, -.34, .34, F0, F1, .36, .76, 0, .03)
    for su in (-.13, .13): slab("arcade_coin_slot", "coin_lit", wz, su - .045, su + .045, F0, F1, .64, .7, .03, .04); slab("arcade_coin_ret", "chrome", wz, su - .05, su + .05, F0, F1, .45, .5, .03, .05)
    slab("arcade_lock", "chrome", wz, -.03, .03, F0, F1, .55, .57, .03, .05)


def lobby():
    """The theater lobby, open to the wine room (owner 2026-12-20): popcorn cart by the theater door, four arcade cabinets on the south wall, a sofa
    on the bare sandstone cross wall with pictures hung from pins in its bed joints."""
    Bz = LV["basement"]; pm = item("popcorn machine")
    if pm: popcorn(pm)
    for k, i in enumerate(items("arcade cabinet", "basement")): arcade(i, k)
    ls = item("lobby sofa")
    if ls:
        z = ls["z0"]; sofa(*B(ls)[:2], *B(ls)[2:], z, "W", "fabric_blue", 3); r, q = room_at(*mid(ls), "basement")
        for c, cols in ((mid(ls)[1] - 2.0, "book3"), (mid(ls)[1] + 2.0, "linen_green")): frame("y", c, (face(q, "W", z + 3.8), 1), z + 3.8, 3.0, 4.0, cols, face(q, "W", z + 3.8) != q[0])


def wine_cellar():
    Bz = LV["basement"]; bot = {"black": [], "brushed_steel": [], "book1": []}; glass = []
    for i in items("wine racks", "basement"):
        r, q = room_at(*mid(i), "basement"); side = backs(i, q, True); ax = 0 if side in "NS" else 1; dep = min(i["x1"] - i["x0"], i["y1"] - i["y0"]); top = i["z1"] - i["z0"]
        for a0, a1 in clip("basement", B(i), ax, 1.0):
            w = wall_at(q, side, (a0 + a1) / 2, i["z0"]); h = (a1 - a0) / 2      # bought open racks in light pine: posts and shelves (owner, 2026-12-25: plainer attic and basement)
            n = max(1, round((a1 - a0) / 1.0)); cw = (a1 - a0) / n; e1 = tuple(w.u) + (0,); e2 = (0, 0, 1); ev = tuple(w.v) + (0,)
            for k in range(n + 1): u = min(h - .05, max(-h + .05, -h + k * cw)); [bx("rack_post", "pine", *wb(w, u - .05, v, 0, u + .05, v + .1, top), 0) for v in (.1, dep - .1)]
            for zz in np.arange(.35, top - .5, .95):
                bx("rack_shelf", "pine", *wb(w, -h, .1, zz, h, dep, zz + .05), 0)
                for k in range(n):
                    for cu in range(3):
                        for cz in range(3):
                            if random.random() < .18: continue
                            u = -h + k * cw + .06 + (cu + .5) * (cw - .12) / 3; zc = zz + .05 + .135 + cz * .27
                            if zc + .14 > top - .1: continue
                            p0 = w.p(u, .15, zc); p1 = w.p(u, dep - .45, zc); p2 = w.p(u, dep - .08, zc); glass.append((p0, p1, .125, e1, e2)); glass.append((p1, p2, .045, e1, e2)); bot[random.choice(list(bot))].append((w.p(u, dep - .2, zc), w.p(u, dep - .06, zc), .052, e1, e2))
            bx("rack_shelf", "pine", *wb(w, -h, .1, top - .05, h, dep, top), 0)      # the top shelf, where the posts end
    rods("bottles", "wine", glass, 7)
    for m, R in bot.items(): rods("capsules_" + m, m, R, 7)


def storage():
    for r in rooms("AV / storage", "basement"):
        q = r["rects"][0]; z = LV["basement"]; taken = []
        for k in range(3):
            s = spot("basement", q, "W", 5, 2, 1, taken)
            if not s: break
            a0, a1, fp = s; taken.append(fp); w = wall_at(q, "W", (a0 + a1) / 2, z)
            for x in (-2.5, 2.42): bx("rackpost", "black_steel", *wb(w, x, 0, 0, x + .08, 2, 7.0), 0)
            for zz in (.3, 2.2, 4.1, 6.0): bx("rackshelf", "lumber", *wb(w, -2.5, 0, zz, 2.5, 2, zz + .1), 0)
            for zz in (.4, 2.3, 4.2): [bx("crate", random.choice(["lumber", "fabric", "cabinet_light"]), *wb(w, -2.3 + 1.6 * i, .2, zz, -1.0 + 1.6 * i, 1.8, zz + random.uniform(.9, 1.5)), .02) for i in range(3)]
        s = spot("basement", q, "S", 2.2, 2.2, 0)
        if s: a0, a1, fp = s; bx("av_rack", "black", *fp[:2], z, *fp[2:], z + 6.2, .02); [bx("av_led", "display", fp[0] + .3, fp[1] + 2.18, z + h, fp[0] + .5, fp[1] + 2.21, z + h + .05, 0) for h in (2.0, 3.1, 4.2, 5.3)]


def mechanical():
    """The plant room is dressed by the scene: rockhouse.services (equipment, frames, ducts, pipes), built with the house (2026-12-19)."""
    return


# ------------------------------------------------------------ art and doors
def art():
    for nm, s, cs in (("Gallery west", 1, ("linen_green", "rug")), ("Gallery east", -1, ("fabric_blue", "book3"))):        # gallery walls, between the suite doors
        r = room(nm, "second")
        if not r: continue
        q = r["rects"][0]; xw = face(q, "W" if s > 0 else "E", LV["second"] + 4.6); cut = sorted((o["c"] - o["w"] / 2 - .6, o["c"] + o["w"] / 2 + .6) for o in M["openings"] if o["kind"] == "xdoor" and o["level"] == "second" and o["wall"] == ("CW" if s > 0 else "CE"))
        a = q[1] + 1; k = 0
        for c0, c1 in cut + [(q[3] - 1, q[3])]:
            if c0 - a > 5.5: frame("y", (a + c0) / 2, (xw, s), LV["second"] + 4.6, min(5, c0 - a - 1.5), 3.2, cs[k % 2], xw != q[0 if s > 0 else 2]); k += 1
            a = max(a, c1)
    g = room("Great hall", "main"); gw = room("Gallery west", "second")
    if g and gw:                                                         # under the galleries, on the stone cross walls
        q = g["rects"][0]; y1 = gw["rects"][0][3]
        for xw, s, wl in ((face(q, "W", 3.8), 1, "CW"), (face(q, "E", 3.8), -1, "CE")):
            cut = sorted((o["c"] - o["w"] / 2 - .6, o["c"] + o["w"] / 2 + .6) for o in M["openings"] if o["kind"] in ("xdoor", "arch") and o["level"] == "main" and o["wall"] == wl); a = q[1] + 1
            for c0, c1 in cut + [(y1 - .5, y1)]:
                if c0 - a > 5.5: frame("y", (a + c0) / 2, (xw, s), 3.8, min(5, c0 - a - 1.5), 3.8, "rug" if s > 0 else "linen_green", xw != q[0 if s > 0 else 2])
                a = max(a, c1)


def doors():
    placed = []
    for d in M["doors"]:
        if d.get("cased"): continue                                                 # a cased opening: trim only (rockhouse.scene), no leaf
        lv = d["level"]; z = LV[lv]; w = d["w"] - .1; t = .14; x, y = d["x"], d["y"]; blk = solids(lv) + stair_boxes(lv) + placed; best = None
        for s in (1, -1):
            for h in (-1, 1):
                if d["axis"] == "x": sq = (x - d["w"] / 2, min(y + s * .25, y + s * (.3 + w)), x + d["w"] / 2, max(y + s * .25, y + s * (.3 + w))); tp = (x, y + s * 1.5); hx = x + h * (d["w"] / 2 - .05)
                else: sq = (min(x + s * .25, x + s * (.3 + w)), y - d["w"] / 2, max(x + s * .25, x + s * (.3 + w)), y + d["w"] / 2); tp = (x + s * 1.5, y); hx = y + h * (d["w"] / 2 - .05)
                r, q = room_at(*tp, lv); fits = r is not None and inside(sq, q) and not any(ov(sq, b) for b in blk)
                near = q is not None and min(abs(hx - q[0 if d["axis"] == "x" else 1]), abs(hx - q[2 if d["axis"] == "x" else 3])) < 1.5
                sc = 10 * fits + 3 * (r is not None and r["name"] not in CIRC) + near
                if best is None or sc > best[0]: best = (sc, s, h, sq, hx)
        _, s, h, sq, hx = best; placed.append(sq); a, b = sorted((hx, hx - h * t)); c0, c1 = sorted((y + s * .3, y + s * (.3 + w))) if d["axis"] == "x" else sorted((x + s * .3, x + s * (.3 + w))); kn = c1 - .25 if s > 0 else c0 + .2
        if d["axis"] == "x": bx("door", "oak_door", a, c0, z + .04, b, c1, z + d["h"] - .05, .01); bx("knob", "brushed_steel", a - .15, kn, z + 3.1, b + .15, kn + .05, z + 3.25, .02)
        else: bx("door", "oak_door", c0, a, z + .04, c1, b, z + d["h"] - .05, .01); bx("knob", "brushed_steel", kn, a - .15, z + 3.1, kn + .05, b + .15, z + 3.25, .02)


# ------------------------------------------------------------ site
def site():
    g = P["levels"]["grade"]; ap = np.load(OUT / "scene" / "apron.npz")["v"]; hx = (float(ap[:, 0].min()), float(ap[:, 0].max())); hy = (float(ap[:, 1].min()), float(ap[:, 1].max()))
    fd = next((o["c"] for o in M["openings"] if o["id"] == "D01"), L / 2); H = (-5, -18, L + 5, D + 12)          # house, piers and steps
    xs = np.unique(np.r_[np.linspace(-900, -160, 24), np.linspace(-160, 272, 73), np.linspace(272, 1012, 24), hx]); ys = np.unique(np.r_[np.linspace(-1500, -260, 20), np.linspace(-260, 260, 88), np.linspace(260, 1100, 24), hy])
    def hgt(x, y):
        d = np.hypot(max(hx[0] - x, 0, x - hx[1]), max(hy[0] - y, 0, y - hy[1])); n = 2.2 * math.sin(x * .031 + 1) * math.cos(y * .027) + 1.2 * math.sin(x * .083 + y * .06); a = min(1, max(0, (d - 45) / 120)); z = g + n * a
        if y < -130: t = min(1, (-130 - y) / 130); z -= 34 * (3 * t * t - 2 * t ** 3)
        return z + (max(0, (abs(x - fd) - 260)) * .05 if y > -250 else 0)
    V = [(x, y, hgt(x, y)) for y in ys for x in xs]; nx = len(xs); Fc = []
    for j in range(len(ys) - 1):
        for i in range(nx - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if hx[0] < cx < hx[1] and hy[0] < cy < hy[1]: continue
            a = j * nx + i; Fc.append([a, a + 1, a + nx + 1, a + nx])
    o = mesh("terrain", V, Fc, "ground", "site"); [setattr(p, "use_smooth", True) for p in o.data.polygons]
    mesh("lake", [(-4000, -5000, -27), (4200, -5000, -27), (4200, -190, -27), (-4000, -190, -27)], [[0, 1, 2, 3]], "water", "site")
    for k, (yy, hh, sd) in enumerate(((-2400, 130, 1), (-3400, 230, 2), (1500, 160, 3))):         # far hills
        X = np.linspace(-4000, 4200, 160); Hh = -27 + hh * (.45 + .3 * np.sin(X * .0017 + sd) + .18 * np.sin(X * .0053 + 2 * sd) + .05 * np.sin(X * .03)); V = [(x, yy, -40) for x in X] + [(x, yy + (-260 if yy < 0 else 260), h_) for x, h_ in zip(X, Hh)]; mesh(f"hill{k}", V, [[i, i + 1, 160 + i + 1, 160 + i] for i in range(159)], "needles", "site")
    protos = []                                                          # spruces: ragged stacked cones
    for v in range(4):
        V, Fc = [], []; n = 22; layers = 13
        for q in range(layers):
            z0 = .10 + .88 * q / layers; r = .20 * (1 - q / layers) ** .85 + .012; base = len(V); V.append((0, 0, z0 + .13 * (1 - .4 * q / layers)))
            for i in range(n): a = 2 * math.pi * i / n + q; rr = r * rng.uniform(.62, 1.12); V.append((rr * math.cos(a), rr * math.sin(a), z0 - .05 * rng.uniform(.2, 1.2)))
            Fc += [[base, base + 1 + i, base + 1 + (i + 1) % n] for i in range(n)]
        me = bpy.data.meshes.new(f"spruce{v}"); me.from_pydata(V, [], Fc); me.materials.append(MAT["needles"]); protos.append(me)
    YARDS = [(-130, -100, -22, 160), (134, -100, 242, 160), (68, 76, 150, 144)]                  # stone laydown yards (rockhouse/pieces.py YARDS): kept clear
    yd = lambda x, y: min(np.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3])) for r in YARDS)
    k = 0; tries = 0; yn = hy[1]                                         # yn: north edge of the apron, where the walk and drive begin
    while k < 900 and tries < 20000:
        tries += 1; x, y = rng.uniform(-420, 530), rng.uniform(-255, 480 + D - 36); d = np.hypot(max(H[0] - x, 0, x - H[2]), max(H[1] - y, 0, y - H[3]))
        if d < 62 or yd(x, y) < 8 or (y < H[1] and abs(x - fd) < 75 + .35 * (H[1] - y)) or (y > D + 4 and abs(x - fd) < 26) or (x > fd + 4 and y > D + 4 and x < 200 and y < 164 + D and abs((y - yn) - (x - 70) * 1.1) < 45): continue
        h_ = rng.uniform(28, 62); o = bpy.data.objects.new("tree", protos[k % 4]); o.location = (x * F, y * F, (hgt(x, y) - 1) * F); w = h_ * rng.uniform(.85, 1.15); o.scale = (w * F, w * F, h_ * F); o.rotation_euler = (0, 0, rng.uniform(0, 6.28)); col("site").objects.link(o); k += 1
    for i in range(60):                                                  # glacial boulders
        x, y = rng.uniform(-90, 200), rng.uniform(-150, 130 + D - 36); d = np.hypot(max(H[0] - x, 0, x - H[2]), max(H[1] - y, 0, y - H[3]))
        if d < 22 or yd(x, y) < 3 or abs(x - fd) < 14 and y > 0: continue
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rng.uniform(1.2, 4.5) * F, location=(x * F, y * F, (hgt(x, y)) * F)); o = bpy.context.object; o.scale = (1, rng.uniform(.6, 1), rng.uniform(.4, .7)); o.rotation_euler = (0, 0, rng.uniform(0, 6)); o.data.materials.append(MAT["granite_smooth"]); t = bpy.data.textures.new("n", "CLOUDS"); t.noise_scale = .9; dm = o.modifiers.new("d", "DISPLACE"); dm.texture = t; dm.strength = .5; [setattr(p, "use_smooth", True) for p in o.data.polygons]
        for c in o.users_collection: c.objects.unlink(o)
        col("site").objects.link(o)


# ------------------------------------------------------------ light
DENS = {"Great hall": 1.2, "Entry": 1.0, "Kitchen": .8, "Movie theater": .22, "Wine cellar": .4, "Theater lobby": .4, "Lounge, bar and wine wall": .35, "Ensuite": .6, "Powder": .6, "Attic bath": .6, "Pantry": .7}


def lighting():
    w = bpy.data.worlds.new("sky"); SC.world = w; w.use_nodes = True; t = w.node_tree; bg = next(n for n in t.nodes if n.type == "BACKGROUND"); sk = t.nodes.new("ShaderNodeTexSky"); types = [e.identifier for e in sk.bl_rna.properties["sky_type"].enum_items]; sk.sky_type = next(x for x in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "PREETHAM") if x in types)
    for a, v in (("sun_disc", False), ("sun_elevation", math.radians(32)), ("sun_rotation", math.radians(215)), ("air_density", 1.0)):
        if hasattr(sk, a): setattr(sk, a, v)
    hs = t.nodes.new("ShaderNodeHueSaturation"); lp = t.nodes.new("ShaderNodeLightPath"); mr = t.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = .35; mr.inputs[4].default_value = .85      # camera white balance: shade reads neutral, the visible sky stays blue
    t.links.new(lp.outputs["Is Camera Ray"], mr.inputs[0]); t.links.new(mr.outputs[0], hs.inputs["Saturation"]); t.links.new(sk.outputs[0], hs.inputs["Color"]); t.links.new(hs.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .24
    d = bpy.data.lights.new("sun", "SUN"); d.energy = 4.2; d.angle = math.radians(.6); d.color = (1, .91, .79); o = bpy.data.objects.new("sun", d); o.rotation_euler = (math.radians(58), 0, math.radians(-35)); col("lights").objects.link(o)     # from the south-west
    warm = (1, .92, .83)
    def off_well(x, y, z):
        """A ceiling light that would fall in a stair well (the stair passes up through the ceiling there) moves to the well's side; one over the
        heater's basin and ring beam in the basement moves out past the ring (rockhouse.heater)."""
        H = M.get("heater")
        if H and z < -.1:
            (hx, hy), R = H["c"], H["basin"]["ledge"][1] + 1.0; d = math.hypot(x - hx, y - hy)
            if d < R: x, y = (hx + (x - hx) * R / d, hy + (y - hy) * R / d) if d > 1e-3 else (hx + R, hy)
        for s in M["stairs"]:
            up = LV[s["levels"][-1]]
            if s["kind"] == "spiral":                                        # a spiral passes up through every floor above its first: its whole height is a well
                if not s["z0"] < z < s["z1"] + .1: continue
                (cx, cy), r = s["c"], s["r"] + 1.5; d = math.hypot(x - cx, y - cy)
                if d < r: k = r / max(d, 1e-3); x, y = (cx + (x - cx) * k, cy + (y - cy) * k) if d > 1e-3 else (cx + r, cy)
            elif "rect" in s and up - 4.6 <= z <= up + .1:
                q0, r0, q1, r1 = s["rect"]
                if q0 - 1 < x < q1 + 1 and r0 - 1 < y < r1 + 1: x = q0 - 1.5 if x - q0 < q1 - x else q1 + 1.5
        sys.path.insert(0, str(ROOT)); from rockhouse import services as SV
        return SV.off_chase(x, y, z)                                         # and out of the service chases

    def cage(x, y, zb, top):
        """A caged bulb on a cord from a canopy on the subfloor (top), the cage bottom at zb: unfinished basement rooms."""
        cyl("cage_base", "black", x, y, zb, zb + .03, .15, n=16, c="lights"); cyl("bulb", "downlight", x, y, zb + .04, zb + .3, .1, .12, n=16, c="lights")
        cyl("cage_cap", "black", x, y, zb + .32, zb + .4, .1, .07, n=12, c="lights"); cyl("pend_cord", "black", x, y, zb + .4, top, .015, n=6, c="lights"); cyl("canopy", "black", x, y, top - .06, top + .02, .2, n=16, c="lights")
        for k in range(6): a = k * math.pi / 3; ca, sa = math.cos(a), math.sin(a); tube([(x + .15 * ca, y + .15 * sa, zb + .02), (x + .15 * ca, y + .15 * sa, zb + .26), (x + .1 * ca, y + .1 * sa, zb + .34)], .008, "black", c="lights")

    def grid(x0, y0, x1, y1, z, dens, step=8.5, dots=True, hang=None, hall=False):
        """Ceiling downlights over a rectangle; z: ceiling height or a function of y (attic). dens: watts per sq ft.
        hang: no ceiling (unfinished basement): caged bulbs on cords from the subfloor at z hang, between the joists and clear of the steel beams.
        hall: a room one passes through, where a pendant stays up over the door heads."""
        nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step)); pw = dens * (x1 - x0) * (y1 - y0) / (nx * ny)
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + (i + .5) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny
                if callable(z):                                              # attic: hang clear of the ribs, under the sloping planks
                    for f in M["frames"]:                                    # the twin rib leaves stand f +- .5..1.5: the globe (r .28) hangs clear of both
                        if abs(x - f) < 2.2: x = f + (2.2 if x >= f else -2.2)
                    x, y = off_well(x, y, LV["attic"])
                    top = z(y); drop = 1.4 if top - 1.7 - LV["attic"] >= 80 / 12 else .8; zz = min(top - drop, LV["attic"] + 10.5); zz = max(zz, min(LV["attic"] + 9.3, top - .8)) if hall else zz; globe_lights(x, y, zz, top, pw, warm); cyl("pend_cord", "black", x, y, zz, top + .2, .015, n=6, c="lights"); cyl("globe", "downlight", x, y, zz - .3, zz, .28, .2, n=16, c="lights")
                elif hang is not None:
                    x, y = off_well(x, y, z)
                    for f in M["frames"]:                                    # off the beam's bottom flange (and its post)
                        if abs(x - f) < 1.0: x = f + (1.0 if x >= f else -1.0)
                    y = (math.floor(y / 1.333) + .5) * 1.333; zb = z - .3       # midway between joists (16 in centres)
                    light(x, y, zb - .05, .8, .8, pw, warm); cage(x, y, zb, hang)
                else:
                    x, y = off_well(x, y, z)
                    light(x, y, z - .15, 1.6, 1.6, pw, warm)
                    if dots: cyl("dl", "downlight", x, y, z - .02, z, .22, n=16, c="lights")
    g, en, gw, ge, br = room("Great hall", "main"), room("Entry", "main"), room("Gallery west", "second"), room("Gallery east", "second"), room("Bridge", "second")
    special = {id(r) for r in (g, en, gw, ge, br) if r}
    if g and gw and ge and br:
        q = g["rects"][0]; top = LV["main"] + g["ceiling"]; under = 12.1; a, b = gw["rects"][0][2], ge["rects"][0][0]; c0, c1 = br["rects"][0][1], br["rects"][0][3]; tip = gw["rects"][0][3]; e = en["rects"][0] if en else (q[0], q[3], q[2], q[3])
        for r in ((a, q[1], b, c0), (a, c1, b, tip), (q[0], tip, q[2], e[3])): grid(*r, top, DENS["Great hall"] if r[3] <= q[3] else DENS["Entry"], 9)
        for r in ((q[0], q[1], a, tip), (b, q[1], q[2], tip), (a, c0, b, c1)) + tuple(tuple(q_) for r_ in (gw, ge) for q_ in r_["rects"][1:]): grid(*r, under, .7, 7)   # and under the window landings
        for r in (gw, ge, br): grid(*r["rects"][0], LV["second"] + r["ceiling"], .5, 8)
    for r in M["rooms"]:
        if id(r) in special: continue
        lv = r["level"]; z0 = LV[lv]; dn = DENS.get(r["name"], {"main": .6, "second": .45, "attic": .5, "basement": .35}[lv]) * (.8 if r["finish"] == "unfinished" else 1)
        if r["name"] == "Pantry" and M.get("pantry"):                       # over the aisles and the counter, not on the walk-in boxes' roofs (House.pantry)
            for x, y in M["pantry"]["lights"]: grid(x - .5, y - .5, x + .5, y + .5, z0 + r["ceiling"], 60.0, 8.5)
            continue
        for q in r["rects"] if r.get("lit") is None else r["lit"]:         # lit: the rectangles before the round room trimmed them; [] for the round room (round_room())
            if (q[2] - q[0]) * (q[3] - q[1]) < 4: continue
            bare = lv == "basement" and r["finish"] == "unfinished"
            grid(*q, plank if lv == "attic" and r["name"] != "Corridor" else z0 + r["ceiling"], dn, 8.5, not bare, LV["main"] - .17 if bare else None, r["name"] in ("Corridor", "Rec room"))
    sc = item("screen")
    if sc: light(sc["x1"] + .05, (sc["y0"] + sc["y1"]) / 2, (sc["z0"] + sc["z1"]) / 2, sc["z1"] - sc["z0"] + 1.4, sc["y1"] - sc["y0"] - .3, 60, (.62, .78, 1.0), (0, -math.pi / 2, 0))
    for o in M["openings"]:
        if o["kind"] == "bigwindow": light(o["c"], -8, 17.5, 1.2, 1.2, 14, warm)          # porch
        if o["kind"] == "door" and o["wall"] == "W": light(-5, o["c"], 12, 1, 1, 12, warm)
        if o["kind"] == "door" and o["wall"] == "N": light(o["c"], D + 5, 20 if o["w"] > 7 else 12, 2 if o["w"] > 7 else 1, 1, 30 if o["w"] > 7 else 12, warm)


def main():
    global fx
    mats(); v2_mats(); house(); theater_faces(); sys.path.insert(0, str(ROOT / "blender")); import fixtures as fx_; fx = fx_
    fx.G.update(dict(mesh=mesh, bx=bx, cyl=cyl, tube=tube, MAT=MAT, M=M, LV=LV, room_at=room_at, clip=clip, spot=spot, plank=plank, mid=mid, backs=backs, wall_at=wall_at, ov=ov, doorways=doorways))
    kitchen(); great_hall(); dining(); west_wing(); study(); east_wing(); fx.install(); bedrooms(); attic(); basement(); porcelain(); art(); doors(); site(); lighting()
    cd = bpy.data.cameras.new("cam"); cd.clip_start = .05; cd.clip_end = 4000; cd.lens = 22; cam = bpy.data.objects.new("cam", cd); SC.collection.objects.link(cam); SC.camera = cam
    d = col("detail"); bpy.context.view_layer.layer_collection.children["detail"].exclude = True
    SC.render.engine = "CYCLES"; r = SC.render; r.resolution_x, r.resolution_y = 1920, 1080; r.fps = 24; SC.view_settings.view_transform = "AgX"
    c = SC.cycles; c.samples = 48; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = "OPTIX"; c.max_bounces = 7; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False; r.use_persistent_data = True
    for sp in (q for w in bpy.data.screens for r in w.areas for q in r.spaces if q.type == "FILE_BROWSER" and q.params):
        for d in (b"/" + b"-" * 200, b"//"): sp.params.directory = d        # Blender saves the last folder of its file window (the maker's home folder) in this public file; written over, then emptied
    print("objects", len(bpy.data.objects), "lights", sum(o.type == "LIGHT" for o in bpy.data.objects)); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "rockhouse.blend"), compress=True)
    if "--glb" in sys.argv:
        for o in list(col("site").objects) + list(col("lights").objects): o.hide_render = o.hide_viewport = True
        bpy.ops.object.select_all(action="DESELECT")
        for o in list(col("house").objects) + list(col("furniture").objects): o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(OUT / "rockhouse.glb"), use_selection=True, export_apply=True)


main()
