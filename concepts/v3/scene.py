"""v3 study: pictures of the house under a hill, on v2's lot, with v2's materials, furniture helpers and landscape. Never opens a window.
  blender -b -P concepts/v3/scene.py -- build [summer|autumn|snow]                    out/v3/v3_SEASON.blend, from out/v3/scene.npz (export.py)
  blender -b out/v3/v3_summer.blend -P concepts/v3/scene.py -- [size%] [samples] NAME ...      out/v3/pics/NAME_SEASON.png
Lengths in feet, x east from the middle of the hall, y north from the lake glass. RH_MAIN: the checkout that holds out/landscape and out/textures_photo."""
import json, math, os, random, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[2]; MAIN = Path(os.environ.get("RH_MAIN", ROOT.parent / "RockHouse")); D = ROOT / "out/v3"; F = .3048; X0 = 56.                      # x of the middle of the house on v2's lot
A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
# name: eye, target, lens mm, exposure, sun (height, bearing it comes from: 180 = south) or None for the scene's own
SHOTS = dict(lake=((-46, -84, 4.6), (4, 0, 8.5), 24, .35, (40, 222)), aerial=((-70, -190, 98), (2, 14, 2), 30, .2, (42, 235)), entrance=((30, 124, 4.6), (-3, 54, 8.4), 28, .75, (34, 300)), front=((0, -92, 6), (0, 0, 9.5), 26, .35, (44, 205)),
             great=((13.6, 23.2, 5.6), (-5.5, 3.5, 6.6), 17, .7, None), hearth=((-8.5, 2.2, 5.4), (2.6, 26, 7.4), 17, 1.0, None), kitchen=((21.4, 2.4, 5.6), (41, 12.6, 5.2), 17, .8, None), dining=((47.5, 14.6, 5.6), (27, 3.5, 4.6), 17, 0.8, None),
             primary=((-22.4, 12.4, 5.6), (-41, 4.2, 5.0), 17, 0.8, None), bedroom=((-33.0, 40.4, 5.4), (-22.5, 49.6, 4.4), 16, 1.1, None), foyer=((3.6, 50.2, 5.5), (-1.2, 26, 7.6), 17, 1.1, None), loft=((-5.6, 38.4, 14.8), (2.5, 10, 11.0), 17, 1.0, None), gallery=((-15.6, 29.1, 5.4), (16, 29, 5.6), 18, 1.1, None))


def v2(path, stop, extra=()):
    """The names of one of v2's Blender scripts, without running its last part."""
    s = (MAIN / path).read_text(); k = s.rindex(stop); g = {"__file__": str(MAIN / path), "__name__": "v2"}; exec(compile(s[:k], path, "exec"), g); return g


# ------------------------------------------------------------ materials
def photo(b, name, file, tile, tint=None, rough=1., bump=.3, gain=1., dist=.004, warm=(1, 1, 1), noise=None, sat=1., tool=0.):
    """A photo of the stone or wood, box mapped, every block its own piece of it (a little lighter or darker by `tint`)."""
    g = b["N"](name); p = MAIN / "out/textures_photo" / (file + ".jpg"); geo = g.n("ShaderNodeNewGeometry"); tc = g.n("ShaderNodeTexCoord"); mp = g.n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3 if not isinstance(tile, tuple) else tuple(1 / t for t in tile); g.l(tc.outputs["Object"], mp.inputs["Vector"])
    vm = g.n("ShaderNodeVectorMath", operation="MULTIPLY"); vm.inputs[1].default_value = (7.31, 3.17, 5.73); g.l(geo.outputs["Random Per Island"], vm.inputs[0]); g.l(vm.outputs[0], mp.inputs["Location"])
    def img(f, nc=False):
        t = g.n("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(f), check_existing=True); t.projection = "BOX"; t.projection_blend = .2; g.l(mp.outputs["Vector"], t.inputs["Vector"])
        if nc: t.image.colorspace_settings.name = "Non-Color"
        return t.outputs["Color"]
    c = img(p); hs = g.n("ShaderNodeHueSaturation", i_Saturation=sat); g.l(c, hs.inputs["Color"]); c = hs.outputs[0]; r = g.n("ShaderNodeMath", operation="MULTIPLY", i_1=rough, use_clamp=True); g.l(img(p.with_name(file + "_r.jpg"), True), r.inputs[0]); g.l(r.outputs[0], g.b.inputs["Roughness"]); h = c
    if tint: c = g.mix(c, g.ramp(geo.outputs["Random Per Island"], tint), 1., "MULTIPLY")
    if gain != 1. or warm != (1, 1, 1): c = g.mix(c, tuple(gain * w for w in warm), 1., "MULTIPLY")
    if noise:                                                            # natural, split faces
        n1 = g.n("ShaderNodeTexNoise", i_Scale=noise, i_Detail=9., i_Roughness=.62); g.l(tc.outputs["Object"], n1.inputs["Vector"]); g.bump(n1.outputs["Fac"], 1., dist)
    elif tool:                                                           # sawn, then brushed: a fine grain over the photo
        n1 = g.n("ShaderNodeTexNoise", i_Scale=55., i_Detail=6., i_Roughness=.7); g.l(tc.outputs["Object"], n1.inputs["Vector"]); n2 = g.n("ShaderNodeTexNoise", i_Scale=4., i_Detail=7.); g.l(tc.outputs["Object"], n2.inputs["Vector"]); ad = g.n("ShaderNodeMath", operation="ADD"); g.l(n1.outputs["Fac"], ad.inputs[0]); g.l(n2.outputs["Fac"], ad.inputs[1]); g.bump(ad.outputs[0], tool, .006); c = g.mix(c, g.ramp(n2.outputs["Fac"], [(.3, (.84, .83, .81)), (.7, (1.05, 1.05, 1.05))]), 1., "MULTIPLY")
    elif bump: g.bump(h, bump, dist)
    g.l(c, g.b.inputs["Base Color"]); return g


def materials(b):
    b["mats"](); GR = [(0, (.92, .88, .86)), (.18, (1.12, 1.05, 1.0)), (.36, (.78, .78, .80)), (.55, (1.18, 1.02, .94)), (.75, (.98, .95, .94)), (1, (.86, .84, .85))]; T = lambda a, z, w=0: [(0, (a, a, a - w)), (.3, ((a + z) / 2 + .02,) * 3), (.55, (z, z, z - w)), (.8, ((a + z) / 2 - .03,) * 3), (1, (z - .04, z - .03, z - .05))]
    photo(b, "sandstone_v3", "P_ashlar", 2.6, [(0, (.78, .77, .75)), (.2, (.95, .94, .92)), (.4, (.86, .84, .80)), (.6, (1.02, 1.01, .99)), (.8, (.90, .86, .80)), (1, (.98, .98, .98))], 1.05, 0, warm=(1.0, .985, .96), gain=1.03, sat=.62, tool=.35); photo(b, "granite_v3", "P_granite_a", 1.9, GR, 1.1, .2, warm=(1.05, 1.0, .96), gain=1.15)
    photo(b, "granite_rough", "P_granite_a", 1.9, GR, 1.3, 0, warm=(1.05, 1.0, .95), gain=1.02, noise=7., dist=.02)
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
    N("wool").set((.62, .59, .54), .95); N("wool_dark").set((.20, .235, .25), .95); N("sofa_v3").set((.58, .54, .48), .95); N("chair_v3").set((.40, .36, .305), .95); N("bed_linen").set((.82, .80, .76), .9); N("throw").set((.27, .33, .34), .95); N("steel_dark").set((.18, .185, .19), .4, .9); N("paper").set((.75, .73, .69), .8)


# ------------------------------------------------------------ the house
STONE = {"stones_warm": ("sandstone_v3", .02), "stones_porch": ("granite_v3", .02), "pinning_S": ("granite_rough", 0), "pinning_N": ("granite_rough", 0), "stones_front": ("granite_rough", 0), "stones_head": ("granite_rough", 0)}


def house(b):
    Z = np.load(D / "scene.npz"); K = {}
    for k in Z.files: n, m, q = k.split("|"); K.setdefault(n, {"mat": m})[q] = Z[k]
    for n, q in K.items():
        if n == "hill": continue
        mt, bev = STONE.get(n, (q["mat"], .015 if q["mat"].startswith("oak") else 0)); o = b["mesh"](n, q["v"], q["f"], mt)
        if bev: e = o.modifiers.new("b", "BEVEL"); e.width = bev * F; e.segments = 2; e.limit_method = "ANGLE"; e.angle_limit = math.radians(28); e.use_clamp_overlap = True
    return K["hill"]


def furnish(b, I):
    bx, cyl, tube, light, many, sofa, chair, stool, lamp, mesh, prism, MAT, col = (b[k] for k in ("bx", "cyl", "tube", "light", "many", "sofa", "chair", "stool", "lamp", "mesh", "prism_obj", "MAT", "col")); R = {n: r["box"] for n, r in I["rooms"].items()}; warm = (1, .90, .78); rnd = random.Random(3); L = I["L"]
    # doors: a leaf closed in each partition opening, its casing
    for a, c, k, x, y, ax, w in I["doors"]:
        if k != "leaf": continue
        h, t = 6.95, .07; q = w / 2 - .06; (bx("door", "oak_door", x - q, y - t, .04, x + q, y + t, h, .01) if ax == "x" else bx("door", "oak_door", x - t, y - q, .04, x + t, y + q, h, .01))
        for s in (-1, 1):
            u = s * (w / 2 + .1); (bx("casing", "oak_z", x + u - .14, y - .27, 0, x + u + .14, y + .27, h + .28, .01) if ax == "x" else bx("casing", "oak_z", x - .27, y + u - .14, 0, x + .27, y + u + .14, h + .28, .01))
            kx = q - .25; (bx("lever", "brushed_steel", x + kx - .35, y + s * .14 - .03, 3.15, x + kx, y + s * .14 + .03, 3.22, .01) if ax == "x" else bx("lever", "brushed_steel", x + s * .14 - .03, y + kx - .35, 3.15, x + s * .14 + .03, y + kx, 3.22, .01))
        (bx("casing", "oak_x", x - w / 2 - .24, y - .27, h, x + w / 2 + .24, y + .27, h + .28, .01) if ax == "x" else bx("casing", "oak_y", x - .27, y - w / 2 - .24, h, x + .27, y + w / 2 + .24, h + .28, .01))
    # the low strip behind oak doors, bedrooms and kitchen
    for sg in (-1, 1):
        e = I["o"]
        for a, z in ((R["Primary bedroom" if sg < 0 else "Kitchen and dining"][1], R["Primary bedroom" if sg < 0 else "Kitchen and dining"][3]), (R["Bedroom W2"][1], R["Bedroom W2"][3])):
            n = max(1, round((z - a - .1) / 1.95)); w = (z - a - .1) / n
            for k in range(n): y = a + .05 + k * w; x0, x1 = sorted((sg * e, sg * (e + .08))); bx("strip", "oak_z", x0, y + .015, .3, x1, y + w - .015, 6.55, .01); xx = sorted((sg * (e - .06), sg * e)); bx("pull", "brushed_steel", xx[0], y + (w - .2 if k % 2 == 0 else .14), 3.0, xx[1], y + (w - .14 if k % 2 == 0 else .2), 3.9, .01)
            x0, x1 = sorted((sg * (e + .1), sg * (e + .16))); bx("strip_toe", "steel_dark", x0, a, 0, x1, z, 6.6, 0)
    # light lines on the springings, washing the vaults
    def line(x, y0, y1, s, z=8.75, pw=3.2): bx("light_rail", "brushed_steel", *sorted((x, x + s * .22))[:1], y0, z - .12, sorted((x, x + s * .22))[1], y1, z, .01, c="lights"); light(x + s * .13, (y0 + y1) / 2, z + .04, .12, y1 - y0, pw * (y1 - y0), warm, (math.pi, 0, 0))
    m, a = I["m"], I["a"]
    for x, s in ((-m, 1), (m, -1)): line(x, .6, 31.2, s)
    line(m * -1, 32.4, 39., 1, pw=2); line(-a, .6, R["Primary bedroom"][3] - .1, -1); line(a, .6, R["Kitchen and dining"][3] - .1, 1); line(-a, R["Bedroom W1"][1] + .1, L - .6, -1, pw=3); line(a, R["Bedroom E1"][1] + .1, L - .6, 1, pw=3)
    # great room: long sofa on the west wall, two chairs, books and a reading corner on the east wall
    bx("rug", "wool", -13.2, 4.2, 0, -2.6, 18.4, .05, 0); sofa(-m + .15, 6.2, -m + 3.35, 16.4, 0, "W", "sofa_v3", 4); bx("ctable", "oak_x", -10.6, 8.8, .95, -7.4, 13.8, 1.2, .03); many("cleg", "steel_dark", [(x, y, 0, x + .12, y + .12, .95) for x in (-10.4, -7.7) for y in (9.0, 13.5)]); [bx("book", mt, -9.6 + .03 * k, 10.2, 1.2 + .11 * k, -8.6, 11.6, 1.3 + .11 * k, .01) for k, mt in enumerate(("book2", "paper", "book3"))]
    cyl("bowl", "white_ceramic", -9.0, 12.8, 1.2, 1.45, .3, .5, n=32); [sofa(-5.6, y, -2.9, y + 2.8, 0, "E", "chair_v3", 1) for y in (6.9, 12.6)]
    bx("rug", "wool", 2.4, 5.6, 0, 11.4, 13.6, .05, 0); [sofa(x, 7.2, x + 2.8, 9.9, 0, "S", "chair_v3", 1) for x in (3.2, 7.9)]; bx("stable", "oak_x", 6.3, 8.0, 1.5, 7.6, 9.3, 1.62, .02); cyl("stem", "steel_dark", 6.95, 8.65, 0, 1.5, .06); [bx("book", mt, 6.6, 8.3, 1.62 + .1 * k, 7.3, 9.0, 1.71 + .1 * k, .01) for k, mt in enumerate(("book3", "paper"))]
    bx("stable", "oak_x", -m + .3, 4.4, 1.55, -m + 1.9, 5.9, 1.7, .02); cyl("stem", "steel_dark", -m + 1.1, 5.15, 0, 1.55, .06); lamp(-m + 1.1, 5.15, 1.7); bx("stable", "oak_x", -m + .3, 16.7, 1.55, -m + 1.9, 18.2, 1.7, .02); cyl("stem", "steel_dark", -m + 1.1, 17.45, 0, 1.55, .06); lamp(-m + 1.1, 17.45, 1.7)
    def books(x0, x1, y0, y1, z0, z1, side, bays=3):
        """Oak shelves on a wall facing `side` (1: east, -1: west)."""
        t = .08; w = (y1 - y0) / bays; bk = x0 if side > 0 else x1 - .05; bx("shelf_back", "oak_z", bk, y0, z0, bk + .05, y1, z1, 0); B = [(x0, y0 + k * w - t / 2, z0, x1, y0 + k * w + t / 2, z1) for k in range(bays + 1)]; many("shelf_side", "oak_z", B); n = max(2, round((z1 - z0) / 1.15)); H = [z0 + .12 + k * (z1 - z0 - .2) / n for k in range(n + 1)]; many("shelf", "oak_y", [(x0, y0, z, x1, y1, z + t) for z in H]); S = {}
        for k in range(bays):
            for z, zt in zip(H, H[1:]):
                y = y0 + k * w + .1
                while y < y0 + (k + 1) * w - .3:
                    if rnd.random() < .16: y += rnd.uniform(.3, .9); continue
                    d = rnd.uniform(.07, .17); h = rnd.uniform(.62, .86) * (zt - z - t); dp = rnd.uniform(.55, .72); q = (x0 + .06, x0 + .06 + dp) if side > 0 else (x1 - .06 - dp, x1 - .06); S.setdefault(rnd.choice(("book1", "book2", "book3", "paper", "linen", "fabric", "throw", "paper")), []).append((q[0], y, z + t, q[1], y + d, z + t + h)); y += d + .006
        for mt, q in S.items(): many("books", mt, q)
    books(m - 1.15, m - .05, 19.0, 26.3, 0, 7.4, -1); sofa(9.6, 19.4, 12.4, 22.2, 0, "N", "chair_v3", 1) if False else None; sofa(m - 5.6, 21.6, m - 2.9, 24.4, 0, "E", "chair_v3", 1) if False else None
    bx("console", "oak_y", m - 1.5, 9.2, 2.35, m - .05, 13.3, 2.55, .02); many("console_leg", "oak_z", [(x, y, 0, x + .16, y + .16, 2.35) for x in (m - 1.45, m - .25) for y in (9.3, 13.05)]); cyl("vase", "white_ceramic", m - .8, 10.2, 2.55, 3.5, .22, .3, n=28); lamp(m - .8, 12.4, 2.55); bx("bench", "oak_y", m - 3.4, .9, 1.25, m - 1.8, 4.1, 1.45, .03) if False else None
    # the heater: a two-sided fire in soapstone, on the line from the front door to the lake; its flue goes up through the crown
    x0, y0, x1, y1 = I["heater"]["box"]; h = I["heater"]["h"]; fz0, fz1, fw = 1.55, 3.75, 1.45; bx("hearth", "honed_black", x0 - .5, y0 - 1.4, 0, x1 + .5, y1 + 1.4, .09, .01)
    for q in ((x0, y0, .09, x1, y1, fz0), (x0, y0, fz1, x1, y1, h), (x0, y0, fz0, -fw, y1, fz1), (fw, y0, fz0, x1, y1, fz1)): bx("heater", "soapstone", *q, .02)
    many("heater_joint", "honed_black", [(x0 - .003, y0 - .003, z, x1 + .003, y1 + .003, z + .018) for z in (.9, 4.9, 6.1)]); bx("heater_cap", "soapstone", x0 - .12, y0 - .12, h, x1 + .12, y1 + .12, h + .22, .03); fl = I["heater"]["flue"]; yc = (y0 + y1) / 2; bx("flue", "soapstone", -fl, yc - fl, h + .22, fl, yc + fl, 17.5, .04); many("flue_joint", "honed_black", [(-fl - .003, yc - fl - .003, z, fl + .003, yc + fl + .003, z + .016) for z in np.arange(9.6, 17.4, 2.0)])
    many("fire_floor", "firebrick", [(-fw, y0 + .3, fz0, fw, y1 - .3, fz0 + .05)]); [cyl("log", "logs", yc + dy, fz0 + .22 + dz, -.95 + sh, .95 + sh, .13, axis="x", n=14) for dy, dz, sh in ((-.32, 0, 0), (.3, 0, .08), (0, .24, -.05))]; bx("embers", "embers", -1.1, yc - .55, fz0 + .05, 1.1, yc + .55, fz0 + .12, 0)
    d = bpy.data.lights.new("fire", "AREA"); d.shape = "RECTANGLE"; d.size, d.size_y = 1.9 * F, .9 * F; d.energy = 26; d.color = (1, .47, .17); o = bpy.data.objects.new("fire", d); o.location = (0, yc * F, (fz0 + .5) * F); o.rotation_euler = (math.pi, 0, 0); col("lights").objects.link(o)
    for y in (y0 + .02, y1 - .06): bx("fire_glass", "glass", -fw, y, fz0, fw, y + .02, fz1, 0); many("fire_frame", "steel_dark", [(-fw - .06, y - .03, fz0 - .06, fw + .06, y + .05, fz0), (-fw - .06, y - .03, fz1, fw + .06, y + .05, fz1 + .06), (-fw - .06, y - .03, fz0, -fw, y + .05, fz1), (fw, y - .03, fz0, fw + .06, y + .05, fz1)])
    flames(b, yc, fz0 + .1, fw)
    # kitchen and dining
    k = R["Kitchen and dining"]; yb = k[3]; ct = yb - 2.1
    def unit(x0, x1, z0=.33, z1=2.85, y0=None, n=None, mat="oak_z", tall=False):
        y0 = ct if y0 is None else y0; n = n or max(1, round((x1 - x0) / 2.)); w = (x1 - x0) / n; bx("carcass", mat, x0, y0 + .08, z0, x1, yb - .02, z1, 0)
        for i in range(n):
            u, v = x0 + i * w + .015, x0 + (i + 1) * w - .015
            if tall: bx("front", mat, u, y0, z0 + .02, v, y0 + .08, z1 - .02, .01); bx("pull", "brushed_steel", v - .16, y0 - .07, 3.0, v - .11, y0, 4.6, .01)
            else: bx("front", mat, u, y0, z0 + .02, v, y0 + .08, 2.05, .01); bx("front", mat, u, y0, 2.08, v, y0 + .08, z1 - .02, .01); bx("pull", "brushed_steel", (u + v) / 2 - .3, y0 - .07, 2.55, (u + v) / 2 + .3, y0, 2.59, .01)
    unit(28.9, 32.6, .33, 7.6, tall=True, n=2); bx("fridge", "stainless", 32.65, ct - .02, .2, 36.0, yb - .05, 7.0, .03); bx("fridge_gap", "black", 34.3, ct - .03, .25, 34.33, ct - .01, 6.95, 0); [bx("fhandle", "brushed_steel", x, ct - .2, 2.6, x + .08, ct - .12, 5.4, .02) for x in (34.05, 34.5)]; bx("over_fridge", "oak_z", 32.65, ct + .02, 7.0, 36.0, yb - .02, 7.6, .01)
    unit(36.05, 39.9); unit(43.0, 48.9); bx("range", "stainless", 39.95, ct - .06, .3, 42.95, yb - .05, 2.95, .02); bx("oven", "black", 40.25, ct - .09, .8, 42.65, ct - .05, 2.0, .02); tube([(40.3, ct - .2, 2.2), (42.6, ct - .2, 2.2)], .035, "brushed_steel"); [cyl("knob", "brushed_steel", 40.3 + .46 * i, 2.62, ct - .16, ct - .05, .07, axis="y", n=14) for i in range(6)]; bx("range_top", "black", 40.0, ct + .05, 2.95, 42.9, yb - .1, 3.02, .01)
    for x0, x1 in ((36.05, 39.95), (42.95, 48.9)): bx("counter", "counter", x0, ct - .08, 2.85, x1, yb - .02, 3.0, .01)
    bx("splash", "counter", 36.05, yb - .06, 3.0, 48.9, yb - .01, 4.7, 0); many("oak_shelf", "oak_x", [(36.05, yb - 1.0, 4.95, 39.6, yb - .01, 5.07), (36.05, yb - 1.0, 6.2, 39.6, yb - .01, 6.32), (43.3, yb - 1.0, 4.95, 48.2, yb - .01, 5.07)]); [cyl("dish", "white_ceramic", 36.5 + .55 * i, yb - .55, z, z + .32, .17, .22, n=18) for i in range(6) for z in (5.07, 6.32)]; [cyl("dish", "white_ceramic", 43.7 + .6 * i, yb - .55, 5.07, 5.4, .16, .21, n=18) for i in range(7)]
    bx("hood", "plaster", 39.85, yb - 1.9, 5.6, 43.05, yb - .01, 6.5, .04); bx("hood", "plaster", 40.4, yb - 1.5, 6.5, 42.5, yb - .01, 12.6, .04); bx("hood_lip", "oak_x", 39.8, yb - 1.95, 5.45, 43.1, yb - .01, 5.62, .02); light(41.45, yb - 1.0, 5.4, 2.4, .5, 7, warm); light(37.9, yb - .5, 4.9, 3.4, .1, 6, warm); light(45.8, yb - .5, 4.9, 4.6, .1, 7, warm)
    ix0, ix1, iy0, iy1 = 35.4, 46.4, 7.9, 11.8; bx("island", "oak_z", ix0 + .1, iy0 + 1.1, .3, ix1 - .1, iy1 - .1, 2.83, .01); bx("island_toe", "black", ix0 + .3, iy0 + 1.3, 0, ix1 - .3, iy1 - .3, .3, 0); bx("island_top", "counter", ix0, iy0, 2.83, ix1, iy1, 3.0, .015); [bx("island_end", "oak_z", x, iy0 + .05, 0, x + .16, iy1 - .05, 2.83, .01) for x in (ix0 + .02, ix1 - .18)]
    [bx("ifront", "oak_z", ix0 + .3 + i * 2.07 + .015, iy1 - .1, .32, ix0 + .3 + (i + 1) * 2.07 - .015, iy1 - .03, 2.8, .01) for i in range(5)]; bx("sink", "black", 42.0, 9.4, 2.99, 44.4, 10.9, 3.005, 0); cyl("tap", "brushed_steel", 43.2, 11.2, 3.0, 4.3, .045); tube([(43.2, 11.2, 4.3), (43.2, 11.0, 4.5), (43.2, 10.6, 4.5), (43.2, 10.45, 4.25)], .04, "brushed_steel")
    [stool(37.3 + 2.15 * i, 7.5, 0, "S", 2.2, "chair_v3") for i in range(4)]; cyl("bowl", "white_ceramic", 38.5, 10.2, 3.0, 3.35, .35, .65, n=36); [cyl("apple", "food", 38.5 + u, 10.2 + v, 3.25, 3.5, .14, .1) for u, v in ((0, 0), (.27, .1), (-.24, .14), (.03, -.28))]
    tx0, tx1, ty0, ty1 = 25.6, 29.2, 3.2, 12.4; bx("dtable", "oak_y", tx0, ty0, 2.28, tx1, ty1, 2.48, .03); many("dleg", "oak_z", [(x, y, 0, x + .3, y + .3, 2.28) for x in (tx0 + .25, tx1 - .55) for y in (ty0 + .6, ty1 - .9)]); [chair(x, y, f, "chair_v3") for y in (4.4, 6.7, 8.95, 11.2) for x, f in ((tx0 - .55, "E"), (tx1 + .55, "W"))]; cyl("vase", "white_ceramic", 27.4, 7.8, 2.48, 3.3, .17, .26, n=28)
    def pend(x, y, low, r=.62):
        t = I["zc"][2] + math.sqrt(I["R"] ** 2 - (abs(x) - I["xc"][2]) ** 2); cyl("cord", "black", x, y, low + .5, t, .012, n=6, c="lights"); cyl("shade", "linen", x, y, low, low + .5, r, r * .72, n=36, c="lights"); cyl("bulb", "lamp", x, y, low + .06, low + .2, r * .45, n=20, c="lights"); light(x, y, low - .02, r * 1.5, r * 1.5, 11, warm)
    [pend(27.4, y, 6.0) for y in (4.9, 7.8, 10.7)]; [pend(x, 9.7, 6.4, .48) for x in (37.6, 40.9, 44.2)]
    # window seats under the glass of the wings
    for sg, U in ((1, ((21.9, 29.9), (34.1, 46.4))), (-1, ((21.9, 29.9), (34.1, 46.4)))):
        for u0, u1 in U: x0, x1 = sorted((sg * u0, sg * u1)); bx("seat", "oak_x", x0, .02, 1.38, x1, 1.75, 1.52, .02); bx("seat_front", "oak_z", x0 + .05, 1.55, .05, x1 - .05, 1.65, 1.38, 0); bx("cushion", "wool", x0 + .06, .1, 1.52, x1 - .06, 1.68, 1.8, .07, seg=3)
    # bedrooms
    def bed(x, y, w, l, side, cover="bed_linen", z=1.05):
        """Head against `side`; x, y: middle of the headboard."""
        dx, dy = {"N": (0, -1), "S": (0, 1), "E": (-1, 0), "W": (1, 0)}[side]; px, py = abs(dy), abs(dx)
        def q(nm, mt, s0, s1, u0, u1, z0, z1, bev=.03): xs = sorted((x + dx * s0 + px * u0, x + dx * s1 + px * u1)); ys = sorted((y + dy * s0 + py * u0, y + dy * s1 + py * u1)); bx(nm, mt, xs[0], ys[0], z0, xs[1], ys[1], z1, bev, seg=3)
        h = w / 2; q("headboard", "oak_z", 0, .22, -h - .15, h + .15, 0, 3.5); q("bedframe", "oak_x" if dx else "oak_y", .2, l + .15, -h - .1, h + .1, .45, .85); q("mattress", "bed_linen", .24, l, -h, h, .85, 1.7, .14); q("cover", cover, l * .36, l + .05, -h - .06, h + .06, 1.1, 1.84, .12); q("throw", "throw", l * .72, l + .08, -h - .08, h + .08, 1.05, 1.89, .1); [q("pillow", "linen", .35, 1.9, u0, u0 + h * .86, 1.7, 2.25, .2) for u0 in (-h * .95, h * .09)]
    p = R["Primary bedroom"]; bed(-33.3, p[3] - .02, 6.4, 6.9, "N"); [(bx("night", "oak_x", x, p[3] - 1.45, .4, x + 1.45, p[3] - .05, 1.75, .02), lamp(x + .72, p[3] - .75, 1.75)) for x in (-38.0, -30.05)]; bx("rug", "wool", -39.5, 2.6, 0, -27.0, 11.6, .05, 0); sofa(-47.2, 5.4, -44.5, 8.2, 0, "W", "chair_v3", 1); bx("stable", "oak_x", -46.4, 3.6, 1.5, -45.2, 4.8, 1.65, .02); cyl("stem", "steel_dark", -45.8, 4.2, 0, 1.5, .05); lamp(-45.8, 4.2, 1.65)
    for sg in (-1, 1):
        q = R["Bedroom W1" if sg < 0 else "Bedroom E1"]; y = 45.4; e = "E" if sg < 0 else "W"; bed(sg * (a + .02), y, 5.2, 6.8, e); [(bx("night", "oak_x", *sorted((sg * (a + .05), sg * (a + 1.35)))[:1], v, .4, sorted((sg * (a + .05), sg * (a + 1.35)))[1], v + 1.3, 1.7, .02), lamp(sg * (a + .7), v + .65, 1.7)) for v in (y - 4.05, y + 2.75)]; bx("rug", "wool", *sorted((sg * (a + 2.5), sg * (a + 10)))[:1], 41.2, 0, sorted((sg * (a + 2.5), sg * (a + 10)))[1], 49.4, .05, 0)
        bx("desk", "oak_x", *sorted((sg * 31.4, sg * 34.1))[:1], 46.6, 2.3, sorted((sg * 31.4, sg * 34.1))[1], 50.6, 2.45, .02); many("desk_leg", "oak_z", [(sg * 32 - .08, v, 0, sg * 32 + .08, v + .16, 2.3) for v in (46.8, 50.2)]); chair(sg * 30.7, 48.6, "W" if sg < 0 else "E", "chair_v3")
    # foyer: spiral stair of oak round a brushed post, bench, rug
    q_ = I["stair"]; (cx, cy), r, zt, n = q_["c"], q_["r"], q_["z"], q_["n"]; cyl("newel", "brushed_steel", cx, cy, 0, zt + 3.6, .16, n=32); A0, dA = math.radians(q_["start"]), math.radians(q_["turn"]); rail, inner = [], []
    for i in range(1, n):
        a0 = A0 + (i - 1) * dA; z = zt * i / n; P = [(cx + .12 * math.cos(a0), cy + .12 * math.sin(a0))] + [(cx + r * math.cos(a0 + u * dA * 1.08), cy + r * math.sin(a0 + u * dA * 1.08)) for u in np.linspace(0, 1, 7)]; prism("tread", "oak_x", P, z - .17, z, .015)
        for w in (.25, .75): u = a0 + dA * w; zr = zt * (i - .5 + w) / n; X, Y = cx + (r - .1) * math.cos(u), cy + (r - .1) * math.sin(u); tube([(X, Y, z - .1), (X, Y, zr + 3.5)], .02, "brushed_steel"); rail.append((X, Y, zr + 3.5)); inner.append((cx + .37 * math.cos(u), cy + .37 * math.sin(u), zr + 3.0))
        a_ = a0 + dA / 2; tube([(cx, cy, zt * i / n + 2.98), (cx + .37 * math.cos(a_), cy + .37 * math.sin(a_), zt * i / n + 2.98)], .015, "brushed_steel")
    tube(rail, .06, "brushed_steel"); tube(inner, .06, "brushed_steel"); e = I["rooms"]["Library loft"]["box"][3]; prism("landing", "oak_y", [(cx, e - .02), (cx + 2.75, e - .02), (cx + 2.75, cy - .9), *[(cx + (r - .02) * math.cos(u), cy + (r - .02) * math.sin(u)) for u in np.radians([-19, -30, -10])[:0]], (cx + .1, cy - .1)], zt - .25, zt, .01)
    tube([(cx + 2.7, cy - .95, zt), (cx + 2.7, cy - .95, zt + 3.5)], .03, "brushed_steel"); tube([(cx + .1, cy - .1, zt + 3.5), (cx + 2.7, cy - .95, zt + 3.5)], .05, "brushed_steel"); tube([(cx + 2.7, cy - .95, zt + 3.5), (cx + 2.7, e + .22, zt + 3.5)], .05, "brushed_steel"); bx("guard", "glass", cx + 2.68, e + .2, zt + .1, cx + 2.72, cy - .98, zt + 3.4, 0)
    bx("rug", "wool_dark", 1.0, 34.0, 0, 5.2, 48.2, .05, 0); bx("bench", "oak_y", 4.75, 33.0, 1.3, 6.15, 38.4, 1.5, .03); many("bench_leg", "oak_z", [(x, y, 0, x + .2, y + .2, 1.3) for x in (4.85, 5.85) for y in (33.2, 38.0)])
    # the loft: books both sides, two chairs to the lake, a glass guard
    q = R["Library loft"]; z = 9.2; books(q[0] + .04, q[0] + 1.05, q[1] + .6, q[3] - .2, z, z + 6.3, 1, 6); books(q[2] - 1.05, q[2] - .04, q[1] + .6, q[3] - .2, z, z + 6.3, -1, 6); bx("rug", "wool", -5.4, 25.6, z, 5.4, 34.0, z + .04, 0); sofa(-4.4, 28.4, -1.7, 31.2, z, "N", "chair_v3", 1); sofa(1.7, 28.4, 4.4, 31.2, z, "N", "chair_v3", 1); bx("stable", "oak_x", -.75, 29.2, z + 1.5, .75, 30.7, z + 1.62, .02); cyl("stem", "steel_dark", 0, 29.95, z, z + 1.5, .06); lamp(0, 29.95, z + 1.62)
    x0, y0, x1, y1 = q; bx("guard", "glass", x0 + .05, y0 + .06, z + .1, x1 - .05, y0 + .1, z + 3.4, 0); bx("guard_shoe", "brushed_steel", x0 + .02, y0 + .02, z - .02, x1 - .02, y0 + .14, z + .22, .005); bx("guard_rail", "brushed_steel", x0 + .02, y0 + .03, z + 3.4, x1 - .02, y0 + .13, z + 3.5, .01); f = R["Foyer"][2]
    bx("guard", "glass", cx + 2.75, y1 + .2, z + .1, f, y1 + .24, z + 3.4, 0); bx("guard_rail", "brushed_steel", cx + 2.7, y1 + .17, z + 3.4, f, y1 + .27, z + 3.5, .01); light(0, 32, z + 6.9, .3, 12, 60, warm, (math.pi, 0, 0)); bx("loft_fascia", "oak_x", x0 - .1, y0 - .03, 8.1, x1 + .1, y0 + .05, 9.2, .01)
    for y in (27.6, 33.8): light(0, y, 8.05, 9, .3, 16, warm)
    light(0, 46, 14.5, 3, 3, 55, warm); light(-28.5, 29.0, 8.4, 14, .3, 26, warm); light(28.5, 29.0, 8.4, 14, .3, 26, warm); [light(x, y, 9.5, .6, .6, 14, warm) for x, y in ((-22.3, 21), (22.3, 22))]
    # the office behind its window, seen from outside
    o_ = R["Office"]; bx("desk", "oak_x", o_[0] + .3, 48.0, 2.3, o_[0] + 5.6, 50.4, 2.45, .02); light((o_[0] + o_[2]) / 2, 45, 9., 2, 2, 30, warm); light(11.7, 45, 9., 2, 2, 30, warm)
    # a picture on the gallery's walls
    for x0, x1, c0, c1 in ((-15.4, -10.4, "throw", "paper"), (10.6, 15.6, "book3", "paper")): bx("pic", "oak_x", x0, 31.42, 3.6, x1, 31.52, 7.0, .02) if False else None


def flames(b, yc, z, w):
    """Three standing cards of the fire's flipbook."""
    p = MAIN / "out/textures/fire.png"
    if not p.exists(): return
    for k, (dy, x0, x1) in enumerate(((-.22, -1.1, .75), (.22, -.7, 1.15), (0, -1.0, 1.0))):
        V = [(x0, yc + dy, z), (x1, yc + dy, z), (x1, yc + dy, z + 1.75), (x0, yc + dy, z + 1.75)]; o = b["mesh"]("flame", V, [[0, 1, 2, 3]], "fire"); c, r = [(1, 2), (3, 1), (5, 3)][k]; uv = o.data.uv_layers.new(name="UVMap"); n = 8 if True else 1; U = [((c + a) / n, (r + e) / n) for a, e in ((0, 0), (1, 0), (1, 1), (0, 1))]; [setattr(uv.data[i], "uv", U[i]) for i in range(4)]


# ------------------------------------------------------------ the lot
def lot(b, hill, season, I):
    g = v2("landscape/preview.py", "\na = [q for q in"); obj, lmesh, OUT, PL, MJ, SE = (g[k] for k in ("obj", "mesh", "OUT", "PL", "MJ", "SE")); base = bpy.data.objects.new("lot", None); b["col"]("site").objects.link(base); base.location = (-X0 * F, 0, 0)
    def put(me, loc=(0, 0, 0), yaw=0., s=1.):
        o = bpy.data.objects.new(me.name, me); o.location = loc; o.rotation_euler = (0, 0, yaw); o.scale = (s,) * 3; o.parent = base; b["col"]("site").objects.link(o); return o
    sm = lambda s: dict(terrain=lambda: g["ground_mat"](season), water=lambda: g["water_mat"](season), setts=lambda: g["stone_mat"]("setts", season), stone=lambda: g["stone_mat"]("drystone", season), granite=lambda: g["stone_mat"]("bedrock", season), flagstone=lambda: g["stone_mat"]("flagstone", season))[s]()
    for f in ("terrain_near", "terrain_far", "lake", "driveway", "path"): put(lmesh(OUT / f"{f}.glb", (lambda _: g["ground_mat"](season, True)) if f == "terrain_far" else sm))
    MAT = b["MAT"]; MAT["meadow"] = g["ground_mat"](season)
    def ground(name, V, T):
        """A piece of ground in the house's feet, with the terrain's texture scale."""
        o = b["mesh"](name, V, T, "meadow", "site"); me = o.data; uv = me.uv_layers.new(name="UVMap"); co = (np.asarray(V)[:, :2] + (X0, 0)) * F / 4 + (0, 1); ix = np.array([l.vertex_index for l in me.loops]); uv.data.foreach_set("uv", co[ix].astype("f4").ravel()); [setattr(p, "use_smooth", True) for p in me.polygons]; return o
    V = hill["v"].astype(float).copy(); V[:, 2] -= np.maximum(0, np.abs(V[:, 0]) - 90) * .35; ground("hill", V, hill["f"]); xe = 73.
    # what lay under v2's house: lawn between the stone terraces and the old ground, falling away from the doors
    yS, yN = -I["brk"] - I["porch"][0], I["L"] + I["brk"] + I["porch"][1]; ter = [(-42.5, yS - 15.5, 42.5, yS + 5.3, -.12), (-9, yN - 5.3, 17, yN + 10, -.12), (-54, yS, 54, yS + 5.3, -.12), (-54, yN - 5.3, 54, yN + 1.2, -.12)]
    X, Y = np.unique(np.r_[np.linspace(-73.5, 73.5, 100)]), np.linspace(-28.5, 75.5, 80); dist = lambda x, y: min(math.hypot(max(q[0] - x, 0, x - q[2]), max(q[1] - y, 0, y - q[3])) for q in ter); edge = lambda x, y: min(x + 73.5, 73.5 - x, y + 28.5, 75.5 - y)
    V = [(x, y, -1.78 + 1.6 * (lambda t: t * t * (3 - 2 * t))(max(0, min(1, edge(x, y) / 9.))) * max(0, 1 - dist(x, y) / 26.)) for y in Y for x in X]; n = len(X); ground("lawn", V, [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(len(Y) - 1) for i in range(n - 1)])
    for q in ter: b["bx"]("terrace", "flags_out", q[0], q[1], -.75, q[2], q[3], -.06, .02, c="site")
    b["bx"]("walk", "flags_out", -5, yN + 9.5, -1.9, 5, 76, -.9, 0, c="site") if False else None; o = b["mesh"]("walk", [(-5, yN + 9.8, -.10), (5, yN + 9.8, -.10), (7, 170, -1.5), (-7, 170, -1.5), (-6, 76, -1.45), (6, 76, -1.45)], [[0, 1, 5, 4], [4, 5, 2, 3]], "flags_out", "site")
    # plants: v2's, less those where the hill is; the near ones detailed
    rng = np.random.default_rng(5); hx, cnt = 97., 0; eye = np.array([-30., -60.]); small = lambda k: "impostor" not in MJ["meshes"][k]["slots"]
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
            u, v = x - X0, y; d = math.hypot(max(abs(u) - 45, 0), max(-v, 0, v - 57)); r = 9 if tree or k.startswith("sapling") else 1.
            if abs(u) < hx + r and -10 - r < v < 62 + r or (abs(u) < 74 and -29 < v < 76): continue
            if tree and v < 0 and abs(u) < 60 + .25 * -v and v > -175: continue                                  # the view to the lake
            if d > 210 and not tree and sp is not None: continue
            if far or (tree and d > 420):
                ev = SE[sp]["evergreen"]; rows = 2 if ev else 4; row = dict(summer=0, autumn=0, snow=1)[season] if ev else dict(summer=0, autumn=1, snow=3)[season]; q = f"{k}_imp_{row}"; put(bpy.data.meshes.get(q) or lmesh(OUT / f"{k}_LOD3.glb", lambda _: g["imp_mat"](sp, row, rows), q), (x * F, y * F, z * F), math.radians(yaw), s); cnt += 1; continue
            plant(k, x, y, z, yaw, s, d)
    HX, HY = np.unique(hill["v"][:, 0].round(4)), np.unique(hill["v"][:, 1].round(4)); HZ = hill["v"][:, 2].reshape(len(HY), len(HX))
    def hz(x, y): i = int(np.clip(np.searchsorted(HX, x) - 1, 0, len(HX) - 2)); j = int(np.clip(np.searchsorted(HY, y) - 1, 0, len(HY) - 2)); u, v = (x - HX[i]) / (HX[i + 1] - HX[i]), (y - HY[j]) / (HY[j + 1] - HY[j]); return (HZ[j, i] * (1 - u) + HZ[j, i + 1] * u) * (1 - v) + (HZ[j + 1, i] * (1 - u) + HZ[j + 1, i + 1] * u) * v
    mix = [("grass_A", 26), ("grass_B", 34), ("grass_C", 20), ("lawn_A", 30), ("lawn_B", 30), ("aster_A", 3), ("goldenrod_A", 2), ("daisy_A", 5), ("susan_A", 4), ("sweetfern_A", 3), ("blueberry_A", 5), ("blueberry_B", 5)]; nm = [q[0] for q in mix]; pw = np.array([q[1] for q in mix], float); pw /= pw.sum()
    for _ in range(5200):
        x, y = rng.uniform(-90, 90), rng.uniform(HY[0] + .3, HY[-1] - .3); k = str(rng.choice(nm, p=pw)); plant(k, x + X0, y, hz(x, y) - .05, rng.uniform(0, 360), rng.uniform(.6, 1.05), 40 + y)
    for y0, sg in ((HY[0] + .9, 1), (HY[-1] - .9, -1)):                    # juniper along the edges of the roof, a fence in it
        for x in np.arange(-46, 46.1, 2.7): xx, yy = x + rng.uniform(-.5, .5), y0 + sg * rng.uniform(0, 1.0); plant(str(rng.choice(["juniper_A", "juniper_B"])), xx + X0, yy, hz(xx, yy) - .1, rng.uniform(0, 360), rng.uniform(.62, .9), 40)
        P = [(x, y0 + sg * .3) for x in np.arange(-52, 52.1, 6.5)]; b["many"]("fence", "steel_dark", [(x - .04, y - .04, hz(x, y) - .3, x + .04, y + .04, hz(x, y) + 3.4) for x, y in P], c="site"); [b["tube"]([(x, y, hz(x, y) + h_) for x, y in P], .018, "steel_dark", c="site") for h_ in (.6, 1.3, 2.0, 2.7, 3.4)]
    for x, y in rng.uniform((-105, -60), (105, 108), (7600, 2)):                           # rougher grass at the foot of the hill, thinning out into the lawn
        inn = abs(x) < 73 and -28 < y < 75; o_ = max(abs(x) - 60, -18 - y, y - 66, 0)
        if dist(x, y) < .8 or (yS - .3 < y < yN + .3) or (abs(x) < 7 and y > yN) or rng.random() < o_ / 40.: continue
        z = -1.78 + (1.6 * (lambda t: t * t * (3 - 2 * t))(max(0, min(1, edge(x, y) / 9.))) * max(0, 1 - dist(x, y) / 26.) if inn else .05); plant(str(rng.choice(["lawn_A", "lawn_B", "grass_A", "grass_B", "daisy_A"], p=[.36, .36, .12, .12, .04])), x + X0, y, z - .04, rng.uniform(0, 360), rng.uniform(.55, .95), 40)
    print("plants and stones on the lot", cnt)


def sun(sc, h, az):
    o = bpy.data.objects.get("sun"); o.rotation_euler = (math.radians(90 - h), 0, math.radians(180 - az)); sk = next(n for n in sc.world.node_tree.nodes if n.type == "TEX_SKY")
    if hasattr(sk, "sun_elevation"): sk.sun_elevation = math.radians(h); sk.sun_rotation = math.radians(az)


def build(season):
    b = v2("blender/build_scene.py", "\nmain()"); sc = bpy.context.scene; materials(b); I = json.loads((D / "scene.json").read_text()); hill = house(b); furnish(b, I); lot(b, hill, season, I)
    g = v2("landscape/bl.py", "\ndef setup"); w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = next(n for n in t.nodes if n.type == "BACKGROUND"); sk = t.nodes.new("ShaderNodeTexSky"); ty = [e.identifier for e in sk.bl_rna.properties["sky_type"].enum_items]; sk.sky_type = next(x for x in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "PREETHAM") if x in ty)
    if hasattr(sk, "sun_disc"): sk.sun_disc = False
    hs = t.nodes.new("ShaderNodeHueSaturation"); lp = t.nodes.new("ShaderNodeLightPath"); mr = t.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = .4; mr.inputs[4].default_value = .85; t.links.new(lp.outputs["Is Camera Ray"], mr.inputs[0]); t.links.new(mr.outputs[0], hs.inputs["Saturation"]); t.links.new(sk.outputs[0], hs.inputs["Color"]); t.links.new(hs.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .24
    d = bpy.data.lights.new("sun", "SUN"); d.energy = 4.2; d.angle = math.radians(.6); d.color = (1, .92, .81); o = bpy.data.objects.new("sun", d); b["col"]("lights").objects.link(o); sun(sc, 42, 222)
    cd = bpy.data.cameras.new("cam"); cd.clip_start, cd.clip_end = .05, 5000; cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam; sc["season"] = season
    sc.render.engine = "CYCLES"; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.view_settings.view_transform = "AgX"; c = sc.cycles; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = "OPTIX"; c.max_bounces = 9; c.diffuse_bounces = 5; c.glossy_bounces = 3; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 5; c.caustics_reflective = c.caustics_refractive = False; sc.render.use_persistent_data = True
    print("objects", len(bpy.data.objects), "meshes", len(bpy.data.meshes)); bpy.ops.wm.save_as_mainfile(filepath=str(D / f"v3_{season}.blend"), compress=True)


def shoot(size, spp, names):
    S = v2("blender/stills.py", '\nif __name__ == "__main__"'); sc = bpy.context.scene; S["gpu"](); S["look"](sc); sc.render.resolution_percentage = size; sc.cycles.samples = spp; P = D / "pics"; P.mkdir(exist_ok=True); se = sc.get("season", "summer")
    for n in names or SHOTS:
        e, t, l, x, s = SHOTS[n]; S["aim"](sc.camera, e, t, l); sun(sc, *(s or (38, 215))); sc.view_settings.exposure = x - (.5 if se == "snow" and s else 0); sc.render.filepath = str(P / f"{n}_{se}{'' if size == 100 else '_small'}.png"); bpy.ops.render.render(write_still=True); print("shot", n)


if A and A[0] == "build": build(A[1] if len(A) > 1 else "summer")
elif A: shoot(int(A[0]), int(A[1]), A[2:])
