"""blender -b -P impostors.py -- [species ...]   Render each tree's LOD0 from two sides in every season into one atlas per species, and write <tree>_LOD3.glb (2 crossed quads).
Columns: (variant, view) pairs. Rows from the top: broadleaf summer, autumn, winter bare, snow; evergreen summer, snow."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from bl import *
from glb import Mesh, write
INFO = json.load(open(OUT / "_build/trees.json")); args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; B = OUT / "_build"; lay = {}


def normal_mat(src):
    """Same cut-out as src, emitting the view-space normal."""
    m = src.copy(); t = m.node_tree; e = next(n for n in t.nodes if n.type == "EMISSION"); N = t.nodes.new; ge = N("ShaderNodeNewGeometry"); sx = N("ShaderNodeSeparateXYZ"); t.links.new(ge.outputs["Normal"], sx.inputs[0]); cx = N("ShaderNodeCombineXYZ"); ng = N("ShaderNodeMath"); ng.operation = "ABSOLUTE"; t.links.new(sx.outputs[1], ng.inputs[0])
    for a, b in ((sx.outputs[0], 0), (sx.outputs[2], 1), (ng.outputs[0], 2)): t.links.new(a, cx.inputs[b])
    v = N("ShaderNodeVectorMath"); v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = (.5,) * 3; v.inputs[2].default_value = (.5,) * 3; t.links.new(cx.outputs[0], v.inputs[0]); t.links.new(v.outputs[0], e.inputs[0]); return m


for sp in args or ["whitepine", "hemlock", "whitespruce", "sugarmaple", "redmaple", "paperbirch", "redoak"]:
    bpy.ops.wm.read_factory_settings(use_empty=True); ks = [k for k in INFO if INFO[k]["species"] == sp and not k.startswith("sapling")]; ev = SE[sp]["evergreen"]; rows = ["summer", "snow"] if ev else ["summer", "autumn", "winter", "snow"]; nc = 2 * len(ks); RW, RH = 2048, 512 * len(rows); cw = RW / nc / 512; W, H = RW / 512, len(rows); objs = []
    for i, k in enumerate(ks):
        me0 = plant(k, sp, 0, "summer", None, 0., True); co = np.empty(len(me0.vertices) * 3); me0.vertices.foreach_get("co", co); co = co.reshape(-1, 3); co = co[co[:, 2] > -.3]; rad = np.abs(co[:, :2]).max() * 1.02; top = co[:, 2].max() * 1.01; bot = -.3; s = min(.965 / (top - bot), cw * .965 / (2 * rad))
        for v in (0, 1):
            xc = (2 * i + v + .5) * cw
            for r, season in enumerate(rows): o = obj(plant(k, sp, 0, season, variant(sp, season, i), .18 if season == "autumn" else 0., True), (xc, 0, (len(rows) - 1 - r) + .0175 - bot * s), v * math.pi / 2, s); objs.append(o)
        u = [((2 * i + v + .5) * cw - rad * s) / W for v in (0, 1)] + [((2 * i + v + .5) * cw + rad * s) / W for v in (0, 1)]; v1, v0 = (1 - .0175) / len(rows), (1 - .0175 - (top - bot) * s) / len(rows); M = Mesh()
        for v in (0, 1): a = np.array([[-rad, 0, bot], [rad, 0, bot], [rad, 0, top], [-rad, 0, top]]); P = a if v == 0 else np.c_[a[:, 1], -a[:, 0], a[:, 2]]; n = P * [1, 1, 0] / rad * .7 + np.array([0, 0, .8]); M.add("impostor", P, n, [[u[v], v1], [u[v + 2], v1], [u[v + 2], v0], [u[v], v0]], np.array([[.5, 0, .8, 1], [.5, 0, .8, 1], [.5, .8, 1, 1], [.5, .8, 1, 1]]), [[0, 1, 2], [0, 2, 3]])
        write(OUT / f"{k}_LOD3.glb", {k: M}, 1.); lay[k] = dict(species=sp, half_width_m=round(float(rad), 2), top_m=round(float(top), 2))
    sc = bpy.context.scene; cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = max(W, H); cam.data.clip_end = 100; cam.location = (W / 2, -20, H / 2); cam.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; sc.cycles.device = "GPU"; sc.cycles.samples = 64; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 64; sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = RW, RH; sc.view_settings.view_transform = "Raw"; s_ = sc.render.image_settings; s_.file_format = "OPEN_EXR"; s_.color_mode = "RGBA"; s_.color_depth = "16"; nm = {}
    for ps in ("color", "normal"):
        if ps == "normal":
            for o in objs:
                for j, m in enumerate(o.data.materials):
                    if m.name not in nm: nm[m.name] = normal_mat(m); nm[nm[m.name].name] = nm[m.name]
                    o.data.materials[j] = nm[m.name]
        f = str(B / f"imp_{sp}_{ps}.exr"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f); a = np.empty(RW * RH * 4, "f4"); im.pixels.foreach_get(a); np.save(f[:-4] + ".npy", a.reshape(RH, RW, 4)[::-1].astype("f2")); Path(f).unlink()
    print("IMP", sp, ks, rows)
