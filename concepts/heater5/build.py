"""Round 5: the hearth column in one material, oiled soapstone, coursed, with a carved texture that is easy to make (forms5.py):
S1 twisting flutes, S2 repeating root relief, S3 tooled field and polished bands. Round 3's layout stays: the sunken ring of quadrant sofas,
the round landing on the bridge, the fire seen through glass north and south, the chimney route.

    blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater5/build.py -- --variant S1 [--quick] [--view entry|seated|upstairs|ceiling|detail|night] [--spp 64]
"""
import json
import sys
import time
from math import cos, sin, radians
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent / "heater3"), str(HERE.parent / "heater2"), str(HERE.parent / "heater4"), str(HERE)]
import common2 as K                                                         # noqa: E402
C = K.C; bpy = C.bpy; F = C.F
VID = C.arg("--variant", "S1")
_args = list(C.ARGS)                                                        # round 3's builder reads --variant as a number when imported: lend it variant 1
if "--variant" in C.ARGS: C.ARGS[C.ARGS.index("--variant") + 1] = "1"
import build as B3                                                          # noqa: E402  (concepts/heater3/build.py: the pit, the landing)
C.ARGS[:] = _args
import forms5 as FS                                                         # noqa: E402
C.OUT = Path("/games/Projects/RockHouse/out/heater_concepts5")
V = FS.variant(VID); NAME = V["name"]; CX, CY = FS.C0; NIGHT_EXP = 2.0


# ---------------------------------------------------------------- soapstone: oiled (satin) and claw-tooled, both darkened in the joints
def add_soap(N, L, rough=.4, coat=.22, tooled=False):
    b = N.new("ShaderNodeBsdfPrincipled"); tc = N.new("ShaderNodeTexCoord")
    cl = N.new("ShaderNodeTexNoise"); cl.inputs["Scale"].default_value = 1.6; cl.inputs["Detail"].default_value = 6.0; cl.inputs["Roughness"].default_value = .6; L(tc.outputs["Object"], cl.inputs["Vector"])
    vn = N.new("ShaderNodeTexNoise"); vn.inputs["Scale"].default_value = 2.5; vn.inputs["Detail"].default_value = 8.0; vn.inputs["Distortion"].default_value = 1.5; L(tc.outputs["Object"], vn.inputs["Vector"])
    vr = N.new("ShaderNodeMath"); vr.operation = "SUBTRACT"; vr.inputs[0].default_value = .5; L(vn.outputs["Fac"], vr.inputs[1]); va = N.new("ShaderNodeMath"); va.operation = "ABSOLUTE"; L(vr.outputs[0], va.inputs[0])
    vm = N.new("ShaderNodeMapRange"); vm.inputs[2].default_value = .005; vm.inputs[3].default_value = .4; vm.inputs[4].default_value = 0.0; L(va.outputs[0], vm.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].position = .25; e[1].position = .8
    if tooled: e[0].color = (.13, .17, .175, 1); e[1].color = (.25, .30, .30, 1)        # tooling bruises the talc pale; oil darkens it less in the scratches
    else: e[0].color = (.085, .12, .13, 1); e[1].color = (.20, .26, .27, 1)
    L(cl.outputs["Fac"], cr.inputs["Fac"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L(vm.outputs[0], mx.inputs[0]); L(cr.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (.27, .33, .34, 1)
    jt = N.new("ShaderNodeAttribute"); jt.attribute_type = "GEOMETRY"; jt.attribute_name = "jt"; jm = N.new("ShaderNodeMix"); jm.data_type = "RGBA"; jm.blend_type = "MULTIPLY"
    L(jt.outputs["Fac"], jm.inputs[0]); L(mx.outputs[2], jm.inputs[6]); jm.inputs[7].default_value = (.35, .35, .35, 1)
    cv = N.new("ShaderNodeAttribute"); cv.attribute_type = "GEOMETRY"; cv.attribute_name = "cav"; cm = N.new("ShaderNodeMix"); cm.data_type = "RGBA"; cm.blend_type = "MULTIPLY"
    L(cv.outputs["Fac"], cm.inputs[0]); L(jm.outputs[2], cm.inputs[6]); cm.inputs[7].default_value = (.62, .64, .64, 1); L(cm.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .18
    fn = N.new("ShaderNodeTexNoise"); fn.inputs["Scale"].default_value = 60.0; fn.inputs["Detail"].default_value = 4.0; L(tc.outputs["Object"], fn.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .05; bp.inputs["Distance"].default_value = .002; L(fn.outputs["Fac"], bp.inputs["Height"])
    if tooled:                                                               # claw tooling: patches of parallel tooth strokes, each patch its own direction
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 11.0; L(tc.outputs["Object"], vo.inputs["Vector"])
        dv = N.new("ShaderNodeVectorMath"); dv.operation = "SUBTRACT"; dv.inputs[1].default_value = (.5, .5, .5); L(vo.outputs["Color"], dv.inputs[0])
        nv = N.new("ShaderNodeVectorMath"); nv.operation = "NORMALIZE"; L(dv.outputs[0], nv.inputs[0])
        dp = N.new("ShaderNodeVectorMath"); dp.operation = "DOT_PRODUCT"; L(tc.outputs["Object"], dp.inputs[0]); L(nv.outputs[0], dp.inputs[1])
        sc = N.new("ShaderNodeMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = 900.0; L(dp.outputs["Value"], sc.inputs[0])
        sn = N.new("ShaderNodeMath"); sn.operation = "SINE"; L(sc.outputs[0], sn.inputs[0]); ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L(sn.outputs[0], ab.inputs[0])
        pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = .4; L(ab.outputs[0], pw.inputs[0])
        b2 = N.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = .8; b2.inputs["Distance"].default_value = .002; L(pw.outputs[0], b2.inputs["Height"]); L(b2.outputs["Normal"], bp.inputs["Normal"])
    L(bp.outputs["Normal"], b.inputs["Normal"]); return b


BUILDERS = dict(soap_oiled=lambda N, L: add_soap(N, L), soap_polished=lambda N, L: add_soap(N, L, .24, .45), soap_tooled=lambda N, L: add_soap(N, L, .8, 0.0, tooled=True))


def material(name, a, b=None, attr=None):
    """A material from one builder, or two mixed by a mesh attribute (0 gives a, 1 gives b)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; C.MAT[name] = m; t = m.node_tree; N = t.nodes; L = t.links.new
    for n in list(N):
        if n.type == "BSDF_PRINCIPLED": N.remove(n)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); ba = BUILDERS[a](N, L)
    if b is None: L(ba.outputs[0], out.inputs["Surface"]); return m
    bb = BUILDERS[b](N, L); at = N.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = attr; ms = N.new("ShaderNodeMixShader")
    L(at.outputs["Fac"], ms.inputs[0]); L(ba.outputs[0], ms.inputs[1]); L(bb.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs["Surface"]); return m


def mats():
    K.setup_hall(); C.photo("pit_flags", "flags", 1.2, (1.0, .97, .93), .6, bump=.05)
    C.plain("boucle", (.46, .39, .31), .95); C.plain("boucle_dk", (.37, .31, .25), .95)
    if VID == "S3": material("hearth", "soap_tooled", "soap_polished", "pol")
    else: material("hearth", "soap_oiled")


def mk_mesh(name, Vft, Fq, mat, attrs=None, coll="heater"):
    me = bpy.data.meshes.new(name); n, nf = len(Vft), len(Fq)
    me.vertices.add(n); me.vertices.foreach_set("co", (np.asarray(Vft, np.float64) * F).astype(np.float32).ravel())
    me.loops.add(nf * 4); me.loops.foreach_set("vertex_index", np.asarray(Fq, np.int32).ravel())
    me.polygons.add(nf); me.polygons.foreach_set("loop_start", np.arange(0, nf * 4, 4, dtype=np.int32))
    try: me.polygons.foreach_set("loop_total", np.full(nf, 4, np.int32))
    except Exception: pass
    me.materials.append(C.MAT[mat]); me.update(calc_edges=True); me.validate(); me.shade_smooth()
    for k, a in (attrs or {}).items(): at = me.attributes.new(k, "FLOAT", "POINT"); at.data.foreach_set("value", np.asarray(a, np.float32).ravel())
    ob = bpy.data.objects.new(name, me); c = bpy.data.collections.get(coll) or bpy.data.collections.new(coll)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    c.objects.link(ob); print("MESH", name, n, "verts", nf, "faces"); return ob


MINE = ("fire", "fire_core", "ember", "halo")


def night():
    for ob in bpy.data.collections["lights"].all_objects:
        if ob.type == "LIGHT": ob.data.energy *= .03
    for m in bpy.data.materials:
        if m.name in MINE or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and n.inputs["Emission Strength"].default_value > 0: n.inputs["Emission Strength"].default_value *= .03
            elif n.type == "EMISSION": n.inputs["Strength"].default_value *= .03
    for n in bpy.context.scene.world.node_tree.nodes:
        if n.type == "BACKGROUND": n.inputs["Strength"].default_value = .004
    for ob in bpy.context.scene.objects:
        if ob.type != "LIGHT": continue
        if ob.name.startswith(("hearth_", "ring_")): ob.data.energy *= .06
        elif ob.name.startswith("up"): ob.data.energy *= 4.0


def main():
    mats(); acc = C.Acc(); t0 = time.time()
    C.clear([(CX - 10, CY - 10, -3, CX + 10, CY + 10, 11.5)]); C.clear([(52.0, 7.5, 15.0, 60.0, 15.5, 24.5)], colls=("furniture",))
    C.clear([(CX - 9.0, CY - 9.0, 21.5, CX + 9.0, CY + 9.0, 26.0)], colls=("lights", "furniture"))
    b0 = FS.FORM["b0"]; K.firebox_y(acc, CX, CY, FS.FB["zf"], FS.FB["w"], FS.FB["d"], FS.FB["h"], {1: CY + b0, -1: CY - b0}, FS.FB["door"], dz=FS.FB["dz"], spill=26, glow=5, nlogs=4)
    B3.pit(acc, "boucle"); B3.landing(acc)
    h = FS.build(VID); print("FORMS", round(time.time() - t0, 1), "s"); sk = h.sk
    Vm, Fm = sk.mesh(); cut = sk.face_mean(h.cut) > .5
    mk_mesh("hearth", Vm, Fm[~cut], "hearth", attrs=dict(jt=h.jt, pol=h.pol, cav=h.cav))
    for i in range(8):                                                      # uplights in the landing's stone collar, grazing the column and the soapstone collar
        a_ = radians(22.5 + 45 * i); L = C.spot(f"up{i}", (CX + 2.6 * cos(a_), CY + 2.6 * sin(a_), 14.25), (CX + 1.9 * cos(a_), CY + 1.9 * sin(a_), 24.0), 22, 26, .6); L.visible_camera = False
    C.spot("hearth_n", (CX, CY + 9.0, 23.7), (CX, CY + 1.0, 0.0), 150, 22); C.spot("hearth_s", (CX, CY - 9.0, 23.7), (CX, CY - 1.0, 0.0), 150, 22)
    C.spot("ring_w", (CX - 7.0, CY, 23.7), (CX - 7.0, CY, -1.0), 120, 50); C.spot("ring_e", (CX + 7.0, CY, 23.7), (CX + 7.0, CY, -1.0), 120, 50)
    objs = acc.build(bevel={"boucle": .035, "boucle_dk": .02, "ashlar": .008, "black_honed": .004})
    for ob in objs:
        if ob.name.split(".", 1)[1] in ("boucle", "boucle_dk"): ob.modifiers["bev"].segments = 5
    B3.smooth_objs([ob for ob in objs if ob.name.split(".", 1)[1] in ("boucle", "boucle_dk", "ashlar", "pit_flags", "black_flamed", "black_honed", "drywall", "oak_x", "brushed_steel", "glass")])
    q = h.quantities(); q["tool_angle_deg"] = h.tool_angle()
    if VID == "S2": q["layout"] = [" ".join(r) for r in h.layout]
    C.OUT.mkdir(parents=True, exist_ok=True); (C.OUT / f"{NAME}.json").write_text(json.dumps(dict(id=VID, name=NAME, **q), indent=1)); print("VOL", json.dumps(q))
    C.setup(); sa = radians(-68); ex, ey = CX + 6.7 * cos(sa), CY + 6.7 * sin(sa); hero = radians(-43)
    C.render(NAME, "entry", (56.0, 47.0, 5.5), (56.0, 10.0, 5.5), 18, .12, .55)
    C.render(NAME, "seated", (ex, ey, 2.0), (CX, CY, 4.6), 16, .0, .45, level=False)
    C.render(NAME, "upstairs", (CX + 4.9 * cos(hero), CY + 4.9 * sin(hero), 19.4), (CX, CY, 19.4), 11, .08, .55)
    C.render(NAME, "ceiling", (CX + 4.4, CY - 3.4, 15.0), (CX - .5, CY + .4, 24.0), 12, .0, .55, level=False)
    C.render(NAME, "detail", (CX + 6.2, CY - 3.6, 4.0), (CX + 1.2, CY - .4, 4.6), 30, .0, .5, level=False)
    if C.arg("--view", "all") in ("all", "night"): night(); C.render(NAME, "night", (56.0, 47.0, 5.5), (56.0, 10.0, 5.5), 18, .12, float(C.arg("--nexp", NIGHT_EXP)))


if __name__ == "__main__":
    main()
