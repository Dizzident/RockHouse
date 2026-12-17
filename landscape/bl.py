"""Shared Blender helpers: GLB -> mesh (numpy, no importer), season-aware materials, sky. Imported by impostors.py and preview.py."""
import bpy, json, math, sys
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent; OUT = HERE.parent / "out/landscape"; T = OUT / "textures"; sys.path.insert(0, str(HERE))
from glb import read
SE = json.load(open(OUT / "seasons.json")); lin = lambda c: tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def mesh(path, mats, name=None):
    """mats: function slot -> material. Returns one mesh datablock in z-up metres."""
    V, N, U, C, F, MI, ms, n = [], [], [], [], [], [], [], 0
    for nd, ps in read(path).items():
        for s, (v, nm, uv, c, f) in ps.items():
            m = mats(s)
            if m is None: continue
            if m not in ms: ms.append(m)
            q = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1); V.append(q(v)); N.append(q(nm)); U.append(np.c_[uv[:, 0], 1 - uv[:, 1]]); C.append(c); F.append(f.astype(int) + n); MI.append(np.full(len(f), ms.index(m))); n += len(v)
    if not V: return bpy.data.meshes.new(name or Path(path).stem)          # nothing visible this season
    V, N, U, C, F, MI = map(np.concatenate, (V, N, U, C, F, MI)); me = bpy.data.meshes.new(name or Path(path).stem); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype("f4").ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(len(F)) * 3); me.polygons.foreach_set("material_index", MI)
    [me.materials.append(m) for m in ms]; me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.uv_layers.new(name="UVMap").data.foreach_set("uv", U[F.ravel()].astype("f4").ravel()); me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", C.astype("f4").ravel()); me.normals_split_custom_set_from_vertices(N); return me


class NT:
    def front(s, nrm): g = s.n("NewGeometry"); v = s.n("VectorMath", operation="SCALE"); s.l(nrm or g.outputs["Normal"], v.inputs[0]); s.l(s.math("MULTIPLY_ADD", g.outputs["Backfacing"], -2., 1.), v.inputs["Scale"]); return v.outputs[0]        # authored normal on both faces of a card
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n("OutputMaterial")
    def n(s, k, **kw): x = s.t.nodes.new("ShaderNode" + k); [setattr(x, a, b) for a, b in kw.items()]; return x
    def l(s, a, b): s.t.links.new(a, b)
    def img(s, path, data=False, uv=None, box=False):
        x = s.n("TexImage"); x.image = bpy.data.images.load(str(path), check_existing=True); x.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        if uv: s.l(uv, x.inputs[0])
        return x
    def mix(s, a, b, f, mode="MIX"):
        x = s.n("Mix", data_type="RGBA", blend_type=mode)
        for i, v in ((0, f), (6, a), (7, b)): s.l(v, x.inputs[i]) if hasattr(v, "is_output") else setattr(x.inputs[i], "default_value", v if i == 0 else (*v, 1)[:4])
        return x.outputs[2]
    def math(s, op, a, b=0., c=0.):
        x = s.n("Math", operation=op)
        for i, v in enumerate((a, b, c)): s.l(v, x.inputs[i]) if hasattr(v, "is_output") else setattr(x.inputs[i], "default_value", v)
        return x.outputs[0]
    def ramp(s, f, lo, hi, a=0., b=1.): x = s.n("MapRange", clamp=True); [s.l(v, x.inputs[i]) if hasattr(v, "is_output") else setattr(x.inputs[i], "default_value", v) for i, v in enumerate((f, lo, hi, a, b))]; return x.outputs[0]
    def attr(s): a = s.n("Attribute"); a.attribute_name = "Col"; x = s.n("SeparateColor"); s.l(a.outputs["Color"], x.inputs[0]); return x.outputs


def variant(sp, season, k=0): v = SE[sp]["autumn"].get("variants"); return (None if not v or season != "autumn" else list(v)[k % len(v)])


def leaf_mat(sp, season, var=None, fallen=0., emit=False, kind=None):
    """season: summer, autumn, winter, snow. emit: unlit albedo x AO (for impostors)."""
    base = SE[sp].get("same_as", sp); s = SE[base]; ev = s["evergreen"]; sd = "winter" if season == "snow" else season
    if not ev and sd == "winter" and s["winter"].get("hidden") and not s["winter"].get("winter_keep"): return None
    key = f"{base}_{season}_{var}_{fallen}_{emit}"
    if key in bpy.data.materials: return bpy.data.materials[key]
    M = NT(key); k = "needle" if ev else "leaf"; im = M.img(T / f"T_{base}_{k}.png"); R, G, B = M.attr()[:3]
    if not ev and sd == "autumn":
        tt = s["autumn"]["variants"][var or list(s["autumn"]["variants"])[0]]["tints"] if (var or "") in s["autumn"]["variants"] or not var else list(s["autumn"]["variants"].values())[0]["tints"]; cr = M.n("ValToRGB"); cr.color_ramp.elements.new(.5); mx = max(max(q) for q in tt)
        for e, c in zip(cr.color_ramp.elements, tt): e.color = (*[x / mx for x in c], 1)
        M.l(R, cr.inputs[0]); tint = M.mix(cr.outputs[0], (mx,) * 3, 1., "MULTIPLY")
    elif not ev and sd == "winter" and s["winter"].get("winter_keep"): q = s["autumn"]["variants"]["brown"]["tints"][1]; tint = M.mix(tuple(q), (1, 1, 1), 0.)
    else: tint = M.mix(tuple(s[sd]["tint"]), (1, 1, 1), 0.)
    c = M.mix(im.outputs[0], tint, 1., "MULTIPLY"); v = M.ramp(R, 0, 1, .82, 1.16); c = M.mix(c, M.mix((0, 0, 0), (2, 2, 2), M.math("MULTIPLY", v, .5)), 1., "MULTIPLY"); ao = M.mix((0, 0, 0), (1, 1, 1), M.ramp(B, 0, 1, .12, 1.)); ge = M.n("NewGeometry"); sx = M.n("SeparateXYZ"); M.l(ge.outputs["Normal"], sx.inputs[0])
    if season == "snow":
        no = M.n("TexNoise"); no.inputs["Scale"].default_value = 2.4; tc = M.n("TexCoord"); M.l(tc.outputs["Object"], no.inputs["Vector"]); sn = M.ramp(M.math("ADD", M.math("MULTIPLY", B, .75), M.math("MULTIPLY", no.outputs[0], .9)), .78, 1.12); lu = M.n("RGBToBW"); M.l(im.outputs[0], lu.inputs[0]); c = M.mix(c, (.80, .84, .90), M.math("MULTIPLY", sn, .8))
    keep = M.math("GREATER_THAN", R, 1 - s["winter"].get("winter_keep", 0) if (sd == "winter" and not ev and s["winter"].get("hidden")) else fallen - 1e-4); al = M.math("MULTIPLY", M.math("GREATER_THAN", im.outputs[1], .35), keep)
    if emit: e = M.n("Emission"); M.l(M.mix(c, ao, 1., "MULTIPLY"), e.inputs[0]); sh = e.outputs[0]
    else:
        nm = M.n("NormalMap"); nm.inputs[0].default_value = .7; M.l(M.img(T / f"T_{base}_{k}_normal.png", True).outputs[0], nm.inputs[1]); c2 = M.mix(c, M.mix((0, 0, 0), (1, 1, 1), M.ramp(B, 0, 1, .35, 1.)), 1., "MULTIPLY"); p = M.n("BsdfPrincipled"); M.l(c2, p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .55; p.inputs["Specular IOR Level"].default_value = .25; M.l(M.front(nm.outputs[0]), p.inputs["Normal"]); tr = M.n("BsdfTranslucent"); M.l(M.front(nm.outputs[0]), tr.inputs["Normal"]); M.l(M.mix(c2, (1.15, 1.2, .7), 1., "MULTIPLY"), tr.inputs[0]); a = M.n("MixShader"); a.inputs[0].default_value = .18 if ev else .34; M.l(p.outputs[0], a.inputs[1]); M.l(tr.outputs[0], a.inputs[2]); sh = a.outputs[0]
    z = M.n("MixShader"); M.l(al, z.inputs[0]); M.l(M.n("BsdfTransparent").outputs[0], z.inputs[1]); M.l(sh, z.inputs[2]); M.l(z.outputs[0], M.out.inputs[0]); return M.m


def bark_mat(sp, season="summer", emit=False):
    base = SE.get(sp, {}).get("same_as", sp); base = base if (T / f"T_{base}_bark.png").exists() else "shrub"; key = f"bark_{base}_{season == 'snow'}_{emit}"
    if key in bpy.data.materials: return bpy.data.materials[key]
    M = NT(key); im = M.img(T / f"T_{base}_bark.png"); B = M.attr()[2]; c = im.outputs[0]
    if season == "snow": ge = M.n("NewGeometry"); sx = M.n("SeparateXYZ"); M.l(ge.outputs["Normal"], sx.inputs[0]); c = M.mix(c, (.82, .85, .90), M.ramp(sx.outputs[2], .35, .75))
    if emit: e = M.n("Emission"); M.l(M.mix(c, M.mix((0, 0, 0), (1, 1, 1), M.ramp(B, 0, 1, .2, 1.)), 1., "MULTIPLY"), e.inputs[0]); M.l(e.outputs[0], M.out.inputs[0])
    else: p = M.n("BsdfPrincipled"); M.l(M.mix(c, M.mix((0, 0, 0), (1, 1, 1), M.ramp(B, 0, 1, .4, 1.)), 1., "MULTIPLY"), p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .85; nm = M.n("NormalMap"); M.l(M.img(T / f"T_{base}_bark_normal.png", True).outputs[0], nm.inputs[1]); M.l(nm.outputs[0], p.inputs["Normal"]); M.l(p.outputs[0], M.out.inputs[0])
    return M.m


def plant(key, sp, lod, season, var=None, fallen=0., emit=False):
    """Object data for one plant in one season, cached."""
    nm = f"{key}_{lod}_{season}_{var}_{fallen}_{emit}"
    if nm in bpy.data.meshes: return bpy.data.meshes[nm]
    return mesh(OUT / f"{key}_LOD{lod}.glb", lambda s: bark_mat(sp, season, emit) if s == "bark" else leaf_mat(sp, season, var, fallen, emit), nm)


def obj(me, loc=(0, 0, 0), yaw=0., s=1.): o = bpy.data.objects.new(me.name, me); o.location = loc; o.rotation_euler = (0, 0, yaw); o.scale = (s,) * 3; bpy.context.scene.collection.objects.link(o); return o


def setup(w, h, spp=48, sun=(38, 215), strength=3.4, sky=.22, cpu=False):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; sc.cycles.device = "CPU" if cpu else "GPU"; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 200; sc.cycles.max_bounces = 5; sc.view_settings.view_transform = "AgX"; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 90
    W = bpy.data.worlds.new("w"); sc.world = W; W.use_nodes = True; t = W.node_tree; bg = next(n for n in t.nodes if n.type == "BACKGROUND"); sk = t.nodes.new("ShaderNodeTexSky"); ty = [e.identifier for e in sk.bl_rna.properties["sky_type"].enum_items]; sk.sky_type = next(x for x in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING") if x in ty); sk.sun_disc = False; sk.sun_elevation = math.radians(sun[0]); sk.sun_rotation = math.radians(sun[1]); t.links.new(sk.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = sky
    L = bpy.data.lights.new("sun", "SUN"); L.energy = strength; L.angle = .012; L.color = (1, .94, .85); o = bpy.data.objects.new("sun", L); o.rotation_euler = (math.radians(90 - sun[0]), 0, math.radians(180 - sun[1])); sc.collection.objects.link(o); return sc


def camera(eye, target, lens=28):
    from mathutils import Vector
    c = bpy.data.cameras.new("cam"); c.lens = lens; c.clip_end = 5000; c.clip_start = .05; o = bpy.data.objects.new("cam", c); o.location = eye; o.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o; return o
