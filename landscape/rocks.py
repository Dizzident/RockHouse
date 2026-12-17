"""blender -b -P rocks.py   CC0 photogrammetry boulders (and a log, a stump) -> decimated LODs, regraded to Shield granite. Slot `rock` (log, stump: `bark`)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from bl import *
from glb import Mesh, write
import bmesh
# name: (asset, object index or None for all, size of longest side m, texture resolution, mean sRGB, hue kept)
R = dict(boulder_A=("namaqualand_boulder_06", None, 2.4, (136, 126, 118), .30), boulder_B=("namaqualand_boulder_03", None, 1.9, (142, 134, 126), .25), boulder_C=("namaqualand_boulder_05", None, 1.5, (146, 138, 130), .3), boulder_D=("namaqualand_boulders_01", 1, 1.1, (134, 128, 122), .3),
         boulder_E=("rock_moss_set_01", 0, 1.3, None, 1), boulder_F=("rock_moss_set_01", 3, 1.0, None, 1), boulder_G=("rock_moss_set_02", 0, .9, None, 1), boulder_H=("rock_moss_set_02", 2, .7, None, 1), log_A=("dead_tree_trunk", None, 5.5, None, 1), stump_A=("tree_stump_01", None, 1.1, None, 1))
info = {}; S = OUT / "_src"; done = {}
L = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); G = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)


def px(p, data=False): im = bpy.data.images.load(str(p)); im.colorspace_settings.name = "Non-Color"; a = np.empty(im.size[0] * im.size[1] * 4, "f4"); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)
def save(a, p):
    im = bpy.data.images.new("o", a.shape[1], a.shape[0], alpha=False); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([a[..., :3], np.ones(a.shape[:2])]).astype("f4").ravel()); im.filepath_raw = str(p); im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)


for nm, (a, idx, size, mean, keep) in R.items():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(S / a / f"{a}.gltf")); ms = sorted([o for o in bpy.data.objects if o.type == "MESH"], key=lambda o: o.name); print(nm, [(o.name, len(o.data.polygons)) for o in ms])
    use = ms if idx is None else [ms[idx % len(ms)]]; bpy.ops.object.select_all(action="DESELECT")
    for o in use: o.select_set(True)
    bpy.context.view_layer.objects.active = use[0]
    if len(use) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True) if not o.parent else None; me = o.data; me.transform(o.matrix_world) if o.parent else None
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); sc = size / np.ptp(co, axis=0).max(); c = (co.min(0) + co.max(0)) / 2; c[2] = co[:, 2].min(); me.vertices.foreach_set("co", ((co - c) * sc).ravel()); me.update(); o.matrix_world.identity(); o.parent = None
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free(); tris = []; n0 = sum(len(p.vertices) - 2 for p in me.polygons)
    for l, tgt in enumerate((4000, 1000, 250)):
        d = o.modifiers.new("d", "DECIMATE"); d.ratio = min(1, tgt / n0); d.use_collapse_triangulate = True; m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.remove(d); m.calc_loop_triangles(); F = np.array([t.loops for t in m.loop_triangles]); LV = np.array([x.vertex_index for x in m.loops]); V = np.array([v.co for v in m.vertices]); fn = np.cross(V[LV[F[:, 1]]] - V[LV[F[:, 0]]], V[LV[F[:, 2]]] - V[LV[F[:, 0]]]); vn = np.zeros_like(V); [np.add.at(vn, LV[F[:, k]], fn) for k in range(3)]; vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12); uv = np.array([x.uv for x in m.uv_layers.active.data]); H = V[:, 2].max()
        P, N, U = V[LV], vn[LV], np.c_[uv[:, 0], 1 - uv[:, 1]]; key = np.c_[LV, np.round(U * 8192)]; _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); P, N, U = P[first], N[first], U[first]; col = np.c_[np.clip((N[:, 2] - .35) / .5, 0, 1), np.zeros(len(P)), np.clip(.45 + .55 * P[:, 2] / (H * .4) + .1 * N[:, 2], .35, 1), np.ones(len(P))]; tris.append(write(OUT / f"{nm}_LOD{l}.glb", {nm: Mesh().add("rock" if nm[0] == "b" else "bark", P, N, U, col, inv[F])}, 1.))
    tx = nm if mean else a
    if tx not in done:
        done[tx] = 1; fs = {k: next(f for f in (S / a).rglob("*.jpg") if k in f.name) for k in ("diff", "nor_gl")}; fs["arm"] = next(f for f in (S / a).rglob("*.jpg") if "arm" in f.name or "rough" in f.name); d = px(fs["diff"])[..., :3]
        if mean: g = L(d); lum = (g @ np.array([.2126, .7152, .0722], "f4"))[..., None]; t = L(np.array(mean) / 255.); mk = lum > .004; gm = g[mk[..., 0]].mean(0); lm = lum[mk].mean(); d = G(np.clip(keep * g / gm * t + (1 - keep) * t * (lum / lm) ** .9, 0, 1))
        elif nm[0] == "b": g = L(d); lum = (g @ np.array([.2126, .7152, .0722], "f4"))[..., None]; w = np.clip((g[..., 0:1] - g[..., 1:2]) / np.maximum(lum, .01) * 2.5 + .25, 0, .85); d = G(np.clip((1 - w) * g + w * lum * np.array([1.06, 1., .93]), 0, 1) * 1.1)          # brown rock to grey granite, moss stays green
        save(d, OUT / f"textures/T_{tx}_albedo.png"); save(px(fs["nor_gl"])[..., :3], OUT / f"textures/T_{tx}_normal.png"); r = px(fs["arm"])[..., 1:2]; save(np.repeat(r, 3, 2), OUT / f"textures/T_{tx}_rough.png")
    info[nm] = dict(texture=tx, size_m=size, height_m=round(float(H), 2), tris=tris); print("ROCK", nm, info[nm])
json.dump(info, open(OUT / "_build/rocks.json", "w"), indent=1)
