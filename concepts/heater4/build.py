"""Round 4: the hearth carved as tree roots growing to the ceiling, in a complementary blue accent stone. Two concepts, two carving styles
each (forms.py): A1, A2 Shield pine; B1, B2 Banyan lantern. Round 3's layout stays: the sunken ring of quadrant sofas, the round landing
on the bridge, the fire seen through glass north and south, the chimney route.

    blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater4/build.py -- --variant A1 [--quick] [--view entry|seated|upstairs|ceiling|detail|night] [--spp 64]
"""
import json
import math
import sys
import time
from math import cos, sin, radians
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent / "heater3"), str(HERE.parent / "heater2"), str(HERE)]
import common2 as K                                                         # noqa: E402
C = K.C; bpy = C.bpy; F = C.F
VID = C.arg("--variant", "A1")
_args = list(C.ARGS)                                                        # round 3's builder reads --variant as a number when imported: lend it variant 1
if "--variant" in C.ARGS: C.ARGS[C.ARGS.index("--variant") + 1] = "1"
import build as B3                                                          # noqa: E402  (concepts/heater3/build.py: the pit, the landing, the cutting tools)
C.ARGS[:] = _args
import forms as FS                                                          # noqa: E402
C.OUT = Path("/games/Projects/RockHouse/out/heater_concepts4")
V = FS.variant(VID); NAME = V["name"]; CX, CY = FS.C0; NIGHT_EXP = 2.0


# ---------------------------------------------------------------- materials: node builders that add a BSDF into a tree, so a skin can mix two stones
def add_sand(N, L, rough=.72, coat=0.0, bark=0.0, fine=.12, cav=None):
    """Carved sandstone: honey, softly mottled, faint bedding; bark furrows for A1."""
    b = N.new("ShaderNodeBsdfPrincipled"); tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 5.0; L(tc.outputs["Object"], nz.inputs["Vector"])
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"; wv.inputs["Scale"].default_value = 4.0; wv.inputs["Distortion"].default_value = 6.0; L(tc.outputs["Object"], wv.inputs["Vector"])
    mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY_ADD"; mx.inputs[1].default_value = .12; L(wv.outputs["Fac"], mx.inputs[0]); L(nz.outputs["Fac"], mx.inputs[2])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = .3; cr.color_ramp.elements[1].position = .75
    cr.color_ramp.elements[0].color = (.50, .33, .15, 1); cr.color_ramp.elements[1].color = (.64, .45, .22, 1); L(mx.outputs[0], cr.inputs["Fac"])
    col = cr.outputs["Color"]; b.inputs["Roughness"].default_value = rough
    if coat: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .22
    fn = N.new("ShaderNodeTexNoise"); fn.inputs["Scale"].default_value = 80.0; fn.inputs["Detail"].default_value = 4.0; L(tc.outputs["Object"], fn.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = fine; bp.inputs["Distance"].default_value = .002; L(fn.outputs["Fac"], bp.inputs["Height"])
    if bark:
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (16.0, 16.0, 3.0); L(tc.outputs["Object"], mp.inputs["Vector"])
        bn = N.new("ShaderNodeTexNoise"); bn.inputs["Scale"].default_value = 1.0; bn.inputs["Detail"].default_value = 4.0; bn.inputs["Roughness"].default_value = .55; L(mp.outputs["Vector"], bn.inputs["Vector"])
        rd = N.new("ShaderNodeMath"); rd.operation = "SUBTRACT"; rd.inputs[0].default_value = .5; L(bn.outputs["Fac"], rd.inputs[1]); ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L(rd.outputs[0], ab.inputs[0])
        b2 = N.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = bark; b2.inputs["Distance"].default_value = .004; L(ab.outputs[0], b2.inputs["Height"]); L(b2.outputs["Normal"], bp.inputs["Normal"])
        gm = N.new("ShaderNodeMapRange"); gm.inputs[1].default_value = 0.0; gm.inputs[2].default_value = .12; gm.inputs[3].default_value = .8; gm.inputs[4].default_value = 1.0; L(ab.outputs[0], gm.inputs[0])
        dk = N.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"; dk.inputs[0].default_value = 1.0; L(col, dk.inputs[6])
        cc = N.new("ShaderNodeCombineColor"); [L(gm.outputs[0], cc.inputs[i]) for i in range(3)]; L(cc.outputs[0], dk.inputs[7]); col = dk.outputs[2]
    if cav:                                                                  # darken the grooves (dust and shadow gather there)
        at = N.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = cav; cm = N.new("ShaderNodeMix"); cm.data_type = "RGBA"; cm.blend_type = "MULTIPLY"
        L(at.outputs["Fac"], cm.inputs[0]); L(col, cm.inputs[6]); cm.inputs[7].default_value = (.42, .36, .30, 1); col = cm.outputs[2]
    L(col, b.inputs["Base Color"]); L(bp.outputs["Normal"], b.inputs["Normal"]); return b


def add_larv(N, L, scale=24.0):
    """Blue Pearl larvikite, polished: charcoal ground of interlocking feldspar crystals, a third of them flashing silvery blue (schiller)."""
    b = N.new("ShaderNodeBsdfPrincipled"); tc = N.new("ShaderNodeTexCoord"); dn = N.new("ShaderNodeTexNoise"); dn.inputs["Scale"].default_value = 9.0; dn.inputs["Detail"].default_value = 3.0; L(tc.outputs["Object"], dn.inputs["Vector"])
    ds = N.new("ShaderNodeVectorMath"); ds.operation = "MULTIPLY_ADD"; ds.inputs[1].default_value = (.035, .035, .035); L(dn.outputs["Color"], ds.inputs[0]); L(tc.outputs["Object"], ds.inputs[2])
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = scale; L(ds.outputs[0], vo.inputs["Vector"]); sp = N.new("ShaderNodeSeparateColor"); L(vo.outputs["Color"], sp.inputs[0])
    sh = N.new("ShaderNodeTexNoise"); sh.inputs["Scale"].default_value = 70.0; sh.inputs["Detail"].default_value = 2.0; L(tc.outputs["Object"], sh.inputs["Vector"])      # schiller patchy within a crystal
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = .35; L(sh.outputs["Fac"], ad.inputs[0]); L(sp.outputs[1], ad.inputs[2])
    msk = N.new("ShaderNodeMapRange"); msk.inputs[1].default_value = .93; msk.inputs[2].default_value = 1.08; L(ad.outputs[0], msk.inputs[0])
    gn = N.new("ShaderNodeMath"); gn.operation = "MULTIPLY_ADD"; gn.inputs[1].default_value = .6; L(sh.outputs["Fac"], gn.inputs[0]); L(sp.outputs[0], gn.inputs[2])
    gr = N.new("ShaderNodeMapRange"); gr.inputs[2].default_value = 1.6; gr.inputs[3].default_value = .024; gr.inputs[4].default_value = .055; L(gn.outputs[0], gr.inputs[0])
    base = N.new("ShaderNodeCombineColor"); L(gr.outputs[0], base.inputs[0]); mg = N.new("ShaderNodeMath"); mg.operation = "MULTIPLY"; mg.inputs[1].default_value = 1.08; L(gr.outputs[0], mg.inputs[0]); L(mg.outputs[0], base.inputs[1])
    mb = N.new("ShaderNodeMath"); mb.operation = "MULTIPLY"; mb.inputs[1].default_value = 1.3; L(gr.outputs[0], mb.inputs[0]); L(mb.outputs[0], base.inputs[2])
    inten = N.new("ShaderNodeMapRange"); inten.inputs[3].default_value = .45; inten.inputs[4].default_value = 1.0; L(sp.outputs[2], inten.inputs[0])
    fc = N.new("ShaderNodeMix"); fc.data_type = "RGBA"; L(inten.outputs[0], fc.inputs[0]); fc.inputs[6].default_value = (.07, .13, .26, 1); fc.inputs[7].default_value = (.24, .44, .85, 1)
    fl = N.new("ShaderNodeMix"); fl.data_type = "RGBA"; L(msk.outputs[0], fl.inputs[0]); L(base.outputs[0], fl.inputs[6]); L(fc.outputs[2], fl.inputs[7]); L(fl.outputs[2], b.inputs["Base Color"])
    mt = N.new("ShaderNodeMath"); mt.operation = "MULTIPLY"; mt.inputs[1].default_value = .8; L(msk.outputs[0], mt.inputs[0]); L(mt.outputs[0], b.inputs["Metallic"])
    b.inputs["Roughness"].default_value = .22; b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = .04; return b


def add_soap(N, L):
    """Soapstone, oiled: blue-grey-green, soft talc clouding and fine pale veins, a satin sheen."""
    b = N.new("ShaderNodeBsdfPrincipled"); tc = N.new("ShaderNodeTexCoord")
    cl = N.new("ShaderNodeTexNoise"); cl.inputs["Scale"].default_value = 1.6; cl.inputs["Detail"].default_value = 6.0; cl.inputs["Roughness"].default_value = .6; L(tc.outputs["Object"], cl.inputs["Vector"])
    vn = N.new("ShaderNodeTexNoise"); vn.inputs["Scale"].default_value = 2.5; vn.inputs["Detail"].default_value = 8.0; vn.inputs["Distortion"].default_value = 1.5; L(tc.outputs["Object"], vn.inputs["Vector"])
    vr = N.new("ShaderNodeMath"); vr.operation = "SUBTRACT"; vr.inputs[0].default_value = .5; L(vn.outputs["Fac"], vr.inputs[1]); va = N.new("ShaderNodeMath"); va.operation = "ABSOLUTE"; L(vr.outputs[0], va.inputs[0])
    vm = N.new("ShaderNodeMapRange"); vm.inputs[1].default_value = .0; vm.inputs[2].default_value = .007; vm.inputs[3].default_value = 1.0; vm.inputs[4].default_value = 0.0; L(va.outputs[0], vm.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].position = .25; e[0].color = (.085, .12, .13, 1); e[1].position = .8; e[1].color = (.20, .26, .27, 1); L(cl.outputs["Fac"], cr.inputs["Fac"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L(vm.outputs[0], mx.inputs[0]); L(cr.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (.27, .33, .34, 1); L(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .4; b.inputs["Coat Weight"].default_value = .22; b.inputs["Coat Roughness"].default_value = .2; return b


def add_bronze(N, L):
    b = N.new("ShaderNodeBsdfPrincipled"); tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 14.0; nz.inputs["Detail"].default_value = 6.0; L(tc.outputs["Object"], nz.inputs["Vector"])
    k = N.new("ShaderNodeMapRange"); k.inputs[1].default_value = .6; k.inputs[2].default_value = .72; L(nz.outputs["Fac"], k.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L(k.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (.62, .38, .16, 1); mx.inputs[7].default_value = (.22, .48, .40, 1); L(mx.outputs[2], b.inputs["Base Color"])
    iv = N.new("ShaderNodeMath"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1.0; L(k.outputs[0], iv.inputs[1]); L(iv.outputs[0], b.inputs["Metallic"])
    rr = N.new("ShaderNodeMapRange"); rr.inputs[3].default_value = .26; rr.inputs[4].default_value = .75; L(k.outputs[0], rr.inputs[0]); L(rr.outputs[0], b.inputs["Roughness"]); return b


def add_sky(N, L):
    """The canopy's ground: a dusk blue roundel, deepest at the trunk, fading into the white ceiling at its edge."""
    b = N.new("ShaderNodeBsdfPrincipled"); tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sx.inputs[0])
    dx = N.new("ShaderNodeMath"); dx.operation = "SUBTRACT"; dx.inputs[1].default_value = CX * F; L(sx.outputs[0], dx.inputs[0]); dy = N.new("ShaderNodeMath"); dy.operation = "SUBTRACT"; dy.inputs[1].default_value = CY * F; L(sx.outputs[1], dy.inputs[0])
    cb = N.new("ShaderNodeCombineXYZ"); L(dx.outputs[0], cb.inputs[0]); L(dy.outputs[0], cb.inputs[1]); ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(cb.outputs[0], ln.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 3.8 * F; mr.inputs[2].default_value = 8.5 * F; L(ln.outputs["Value"], mr.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].color = (.12, .21, .36, 1); e[1].position = .78; e[1].color = (.36, .46, .58, 1); x = e.new(1.0); x.color = (.78, .77, .74, 1)
    L(mr.outputs[0], cr.inputs["Fac"]); L(cr.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .9; return b


BUILDERS = dict(carve=lambda N, L: add_sand(N, L), carve_polish=lambda N, L: add_sand(N, L, .34, .2, fine=.04), carve_bark=lambda N, L: add_sand(N, L, .82, bark=.5, fine=.2),
                carve_cav=lambda N, L: add_sand(N, L, cav="cav"), carve_polish_cav=lambda N, L: add_sand(N, L, .34, .2, fine=.04, cav="cav"), carve_bark_cav=lambda N, L: add_sand(N, L, .82, bark=.5, fine=.2, cav="cav"),
                larvikite=add_larv, soapstone_oiled=add_soap, bronze=add_bronze, sky=add_sky)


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
    K.setup_hall()
    C.photo("pit_flags", "flags", 1.2, (1.0, .97, .93), .6, bump=.05)
    up = {"A1": ("boucle", (.46, .39, .31), .95), "A2": ("velvet_ink", (.045, .07, .12), .7), "B1": ("cognac", (.34, .15, .07), .5), "B2": ("boucle", (.46, .39, .31), .95)}[VID]
    C.plain(up[0], up[1], up[2]); C.plain(up[0] + "_dk", tuple(c * .8 for c in up[1]), up[2]); V["up"] = up[0]
    for k in ("carve", "carve_polish", "carve_bark", "larvikite", "soapstone_oiled", "bronze"): material(k, k)
    acc = "soapstone_oiled" if V["accent"] == "soapstone" else "larvikite"; material("skin", V["carve"] + "_cav", acc, "acc"); material("canopy", "sky", V["carve"], "rel")
    C.MAT["ceiling"] = bpy.data.materials["ceiling"]


# ---------------------------------------------------------------- meshes from arrays
def mk_mesh(name, Vft, Fq, names, mi, coll="heater", attrs=None):
    me = bpy.data.meshes.new(name); n, nf = len(Vft), len(Fq)
    me.vertices.add(n); me.vertices.foreach_set("co", (np.asarray(Vft, np.float64) * F).astype(np.float32).ravel())
    me.loops.add(nf * 4); me.loops.foreach_set("vertex_index", np.asarray(Fq, np.int32).ravel())
    me.polygons.add(nf); me.polygons.foreach_set("loop_start", np.arange(0, nf * 4, 4, dtype=np.int32))
    try: me.polygons.foreach_set("loop_total", np.full(nf, 4, np.int32))
    except Exception: pass
    for nm in names: me.materials.append(C.MAT[nm])
    me.polygons.foreach_set("material_index", np.asarray(mi, np.int32)); me.update(calc_edges=True); me.validate(); me.shade_smooth()
    for k, a in (attrs or {}).items(): at = me.attributes.new(k, "FLOAT", "POINT"); at.data.foreach_set("value", np.asarray(a, np.float32).ravel())
    ob = bpy.data.objects.new(name, me); c = bpy.data.collections.get(coll) or bpy.data.collections.new(coll)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    c.objects.link(ob); print("MESH", name, n, "verts", nf, "faces", names); return ob


def tubes(tl, default_mat):
    """All swept tubes, one mesh per material."""
    by = {}
    for t in tl:
        Vt, Ft = FS.sweep(t["P"], t["rw"], t["rt"], t.get("nseg", 12), t.get("ex", 2.0), t.get("ref"), t.get("closed", False))
        by.setdefault(t["mat"] if t["mat"] != "carve" else default_mat, []).append((Vt, Ft))
    for mat, L in by.items():
        o = 0; VV, FF = [], []
        for Vt, Ft in L: VV.append(Vt); FF.append(Ft + o); o += len(Vt)
        Fq = np.vstack(FF); mk_mesh(f"roots.{mat}", np.vstack(VV), Fq, [mat], np.zeros(len(Fq)))
    print("TUBES", len(tl), {m: len(L) for m, L in by.items()})


def build_A(o):
    sk, sc = o.sk, o.sc; carve = V["carve"]
    Vm, Fm = sk.mesh(); cut = sk.face_mean(o.door_cut) > .5
    mk_mesh("hearth_skin", Vm, Fm[~cut], ["skin"], np.zeros((~cut).sum()), attrs=dict(acc=o.acc, cav=o.cav))
    Vc, Fc = sc.mesh(); mk_mesh("canopy_skin", Vc, Fc, ["canopy"], np.zeros(len(Fc)), attrs=dict(rel=o.rel))
    tubes(o.tubes, carve)
    q = dict(relief_main_ft3=sk.relief_ft3(), relief_boulder_ft3=sk.relief_ft3(np.broadcast_to((sk.z < 4.4)[:, None], sk.h.shape)), relief_canopy_ft3=sc.relief_ft3(),
             reach_ft3=sum(FS.tube_ft3(t) for t in o.tubes), boulder_swell_ft3=float((sk.extra * (sk.R * sk.dth)[:, None] * np.gradient(sk.m)[:, None]).sum()))
    return q


def build_B(o):
    acc = "soapstone_oiled" if V["accent"] == "soapstone" else "larvikite"; carve = V["carve"]
    Vm, Fm = o.core.mesh(); P = o.core.P(); X, Y, Z = P[..., 0] - CX, P[..., 1] - CY, P[..., 2]; zb, zt = FS.FB["zf"] + FS.FB["dz"], FS.FB["zf"] + FS.FB["dz"] + FS.FB["door"][1]
    cut = o.core.face_mean((np.abs(X) < FS.FB["door"][0] / 2) & (Z > zb) & (Z < zt) & (np.abs(Y) > o.f["b0"] - .3)) > .5
    mk_mesh("core", Vm, Fm[~cut], [acc], np.zeros((~cut).sum()))
    tubes(o.tubes, carve)
    for i, (th, r, z) in enumerate(o.lights):                               # the lantern: small warm lights on the core behind the roots, shining out through them
        p = (CX + (r - .05) * cos(th), CY + (r - .05) * sin(th), z); t = (CX + (r + 3) * cos(th), CY + (r + 3) * sin(th), z + 1.2)
        L = C.spot(f"lantern{i}", p, t, 2.2 if V["style"] == "natural" else 1.6, 160, 1.0, color=(1.0, .70, .42), radius=.015); L.visible_camera = False; L.visible_glossy = False
    return dict(tubes_ft3={m: round(sum(FS.tube_ft3(t) for t in o.tubes if (t["mat"] if t["mat"] != "carve" else carve) == m), 1) for m in {(t["mat"] if t["mat"] != "carve" else carve) for t in o.tubes}},
                n_tubes=len(o.tubes), n_lights=len(o.lights))


# ---------------------------------------------------------------- night
MINE = ("fire", "fire_core", "ember", "halo")


def night():
    for ob in bpy.data.collections["lights"].all_objects:
        if ob.type == "LIGHT": ob.data.energy *= .03
    for m in bpy.data.materials:
        if m.name in MINE or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and n.inputs["Emission Strength"].default_value > 0: n.inputs["Emission Strength"].default_value *= .03
            elif n.type == "EMISSION": n.inputs["Strength"].default_value *= .03
    w = bpy.context.scene.world
    for n in w.node_tree.nodes:
        if n.type == "BACKGROUND": n.inputs["Strength"].default_value = .004
    for ob in bpy.context.scene.objects:
        if ob.type != "LIGHT": continue
        if ob.name.startswith(("hearth_", "ring_")): ob.data.energy *= .06
        elif ob.name.startswith("up"): ob.data.energy *= 4.0
        elif ob.name.startswith("lantern"): ob.data.energy *= 3.5


def main():
    mats(); acc = C.Acc(); up = V["up"]; t0 = time.time()
    C.clear([(CX - 10, CY - 10, -3, CX + 10, CY + 10, 11.5)]); C.clear([(52.0, 7.5, 15.0, 60.0, 15.5, 24.5)], colls=("furniture",))
    C.clear([(CX - 9.0, CY - 9.0, 21.5, CX + 9.0, CY + 9.0, 26.0)], colls=("lights", "furniture"))
    b0 = V["form"]["b0"]; K.firebox_y(acc, CX, CY, FS.FB["zf"], FS.FB["w"], FS.FB["d"], FS.FB["h"], {1: CY + b0, -1: CY - b0}, FS.FB["door"], dz=FS.FB["dz"], spill=26, glow=5, nlogs=4)
    B3.pit(acc, up); B3.landing(acc)
    o = FS.build(VID); print("FORMS", round(time.time() - t0, 1), "s")
    q = build_A(o) if V["concept"] == "A" else build_B(o)
    for i in range(8 if V["concept"] == "A" else 4):                       # uplights recessed in the landing's stone collar: up the trunk and across the canopy
        a_ = radians(22.5 + 45 * i if V["concept"] == "A" else 45 + 90 * i); tr = 5.2 if V["concept"] == "A" else .4
        L = C.spot(f"up{i}", (CX + 2.6 * cos(a_), CY + 2.6 * sin(a_), 14.25), (CX + tr * cos(a_), CY + tr * sin(a_), 24.0), 30 if V["concept"] == "A" else 20, 34 if V["concept"] == "A" else 22, .6); L.visible_camera = False
    C.spot("hearth_n", (CX, CY + 9.0, 23.7), (CX, CY + 1.0, 0.0), 150, 22); C.spot("hearth_s", (CX, CY - 9.0, 23.7), (CX, CY - 1.0, 0.0), 150, 22)
    C.spot("ring_w", (CX - 7.0, CY, 23.7), (CX - 7.0, CY, -1.0), 120, 50); C.spot("ring_e", (CX + 7.0, CY, 23.7), (CX + 7.0, CY, -1.0), 120, 50)
    objs = acc.build(bevel={up: .035, up + "_dk": .02, "ashlar": .008, "black_honed": .004})
    for ob in objs:
        if ob.name.split(".", 1)[1] in (up, up + "_dk"): ob.modifiers["bev"].segments = 5
    B3.smooth_objs([ob for ob in objs if ob.name.split(".", 1)[1] in (up, up + "_dk", "ashlar", "pit_flags", "black_flamed", "black_honed", "drywall", "oak_x", "brushed_steel", "glass")])
    C.OUT.mkdir(parents=True, exist_ok=True); (C.OUT / f"{NAME}.json").write_text(json.dumps(dict(id=VID, name=NAME, **q), indent=1)); print("VOL", json.dumps(q))
    C.setup(); sa = radians(-68); ex, ey = CX + 6.7 * cos(sa), CY + 6.7 * sin(sa); hero = radians(-43)
    C.render(NAME, "entry", (56.0, 47.0, 5.5), (56.0, 10.0, 5.5), 18, .12, .55)
    C.render(NAME, "seated", (ex, ey, 2.0), (CX, CY, 4.6), 16, .0, .45, level=False)
    C.render(NAME, "upstairs", (CX + 4.9 * cos(hero), CY + 4.9 * sin(hero), 19.4), (CX, CY, 19.4), 11, .08, .55)
    C.render(NAME, "ceiling", (CX + 4.4, CY - 3.4, 15.0), (CX - .5, CY + .4, 24.0), 12, .0, .55, level=False)
    if V["concept"] == "A": C.render(NAME, "detail", (CX + 6.2, CY - 3.6, 4.0), (CX + 1.2, CY - .4, 4.6), 30, .0, .5, level=False)
    else: C.render(NAME, "detail", (CX + 3.5, CY - 2.7, 19.0), (CX + .5, CY - .4, 17.6), 30, .0, .55, level=False)
    if C.arg("--view", "all") in ("all", "night"): night(); C.render(NAME, "night", (56.0, 47.0, 5.5), (56.0, 10.0, 5.5), 18, .12, float(C.arg("--nexp", NIGHT_EXP)))


if __name__ == "__main__":
    main()
