"""Lightmaps for the real-time house: two Cycles bakes (lamps, uniform sky) per atlas plus house.glb with a second UV channel.

  blender -b <copy of rockhouse.blend> -P blender/bake_light.py -- --quality draft|final [--stage prep,bake,post,check] [--work DIR]
  blender -b out/house_v3/rockhouse_v3.blend -P blender/bake_light.py -- --house DIR/out/house_v3 --quality draft|final        v3 (concepts/v3_house/game.py makes the blend)

prep   same meshes as export_viewer.py (its functions are reused), finds faces nobody can see, unwraps and packs UV1, exports the .glb to --work
bake   Cycles: validity (texels buried in other solids), lamps, sky; raw float images go to --work as .npy
post   copies the .glb to --out, discards buried texels, caps the buried-share correction, OpenImageDenoise lightmap filter, dilation, 3D refit on CURVED materials, half-float EXR, atlases.json, ready.json
check  rasterises UV1 and counts overlapping texels
glb    (on request) writes house_lm.glb again from the blend with the light layout of the bake in --work, after a change to materials only: stops if a face or point moved
score  (on request) a few hundred faces of every atlas baked by themselves with fine texels, against the finished maps, and with --old DIR against older ones: after any change to post
Values are irradiance / pi (scene-linear Rec.709): outgoing diffuse radiance = albedo * value."""
import argparse
import ctypes
import hashlib
import json
import math
import os
import shutil
import sys
import time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent; F = .3048
ap = argparse.ArgumentParser(); ap.add_argument("--quality", default="draft"); ap.add_argument("--stage", default="prep,bake,post,check"); ap.add_argument("--work", default=None); ap.add_argument("--out", default=None); ap.add_argument("--only", default=""); ap.add_argument("--old", default="", help="score: the folder with the maps to compare with"); ap.add_argument("--house", default="", help="v3: the folder with model.json and textures/; its lightmaps/ is the default --out")
ap.add_argument("--spp", type=float, default=1, help="multiplies all sample counts"); ap.add_argument("--shots", default=""); ap.add_argument("--size", type=int, default=960)
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []); HOUSE = Path(A.house).resolve() if A.house else None; A.out = A.out or str((HOUSE or ROOT / "out") / "lightmaps"); A.work = A.work or (str(HOUSE / "lightmaps" / "work") if HOUSE else "/tmp/bake_light"); MODEL = (HOUSE or ROOT / "out") / "model.json"; WORK = Path(A.work); OUT = Path(A.out); WORK.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
DRAFT = A.quality == "draft"; SRC = bpy.data.filepath
PAD = 4                                                                     # texels kept free on every side of an island (8 between islands)
# atlas: (resolution, finest texel in metres the packer may use)
ATLAS = {"interior": (4096, .020), "interior_stone": (4096, .020), "furniture": (4096, .010), "exterior": (4096, .022), "exterior_roof": (4096, .022)}      # stone seen through the windows wants 2.5 to 3 cm (one 2048 exterior atlas gave 10 cm)
SPP = {k: max(1, int(v * A.spp)) for k, v in (dict(valid=64, lamps=64, sky=64) if DRAFT else dict(valid=512, lamps=2048, sky=2048)).items()}
EXTERIOR = ("H_granite_", "H_site_", "H_areaway_", "H_entry_steps", "H_sandstone_planks", "H_sandstone_ribs"); ROOF = ("H_granite_roof_", "H_granite_ridge", "H_granite_gable_", "H_sandstone_planks"); GLASS = ("H_glass", "H_glass_big"); STONE = ("H_sandstone_ashlar", "H_sandstone_joints", "H_sandstone_walls", "H_well_linings", "H_heater_column", "H_heater_cleanout", "H_heater_core", "H_heater_rec_shell", "H_heater_yoke",
         "H_heater_pit", "H_heater_hearth", "H_heater_toe", "H_heater_oculus", "H_heater_basin", "H_heater_ring", "H_heater_round_", "H_heater_table_")     # with the bare sandstone: the heater's soapstone and its stone (2026-12-19), the round room under the pit (2026-12-20)
ENVELOPE = ("H_cavity_insulation", "H_roof_insulation", "H_granite_ties", "H_granite_struts", "H_roof_keys")   # concept A (2026-12-18): all outside the warm sandstone, so exterior; the scene does not export them (inside the walls and roof), this only places them if it ever does. The deep window reveals are sandstone_ashlar: interior stone
def glassy(n): return n in GLASS or HOUSE is not None and n.startswith("H_glass") or n.startswith("H_") and n.endswith("_glass")      # windows, and the glass guards (bannister_glass, <stair>_glass): see-through, no atlas
# relative texel size inside an atlas (1 = the atlas texel)
SOFT = ("H_spiral_stair_", "H_service_stair_", "H_bannister_metal", "H_heater_")    # stairs and guard hardware: round rods, rings and bevelled fins unwrap like furniture (one island per side), not one per face; the heater's rings and arcs too
GRIDDED = ("H_heater_column",)                                              # one island from its UV0 (export_viewer.grid_uv), not 120,000 faces of a fluted, twisted surface each an island
CURVED = ("white_ceramic",)                                                 # smooth curved parts whose light is refitted in 3D across island borders (post)
REL = {"H_joists_basement": 2, "H_steel_beams_basement": 2, "H_sandstone_walls": 1.5, "H_granite_sills": .6, "H_entry_steps": .6, "H_floor_basement_unfinished": 1.5}


# v3 (--house): its object names (concepts/v3_house/game.py)
V3_ROOF = ("H_granite_roof", "H_granite_chimney"); V3_EXTERIOR = ("H_granite_out", "H_granite_frame", "H_granite_recess", "H_granite_sills", "H_frames_out", "H_lake_door_out", "H_paving", "H_joint_core_S", "H_joint_core_N", "H_joint_core_W0", "H_joint_core_W5")
V3_STONE = ("H_sandstone_", "H_granite_in", "H_joint_core_W", "H_stair_fins", "H_heater_column")
if not HOUSE: ATLAS["furniture_basement"] = ATLAS["furniture"]              # v2: the bottles of the glass wine walls are half of all its furniture's faces; in one atlas with the rest they would coarsen the light on everything (2026-12-26)
if HOUSE: ROOF, EXTERIOR, STONE, ENVELOPE, REL = V3_ROOF, V3_EXTERIOR, V3_STONE, (), {}


def atlas_of(n): return None if glassy(n) else "furniture_basement" if n.startswith("F_B_") and not HOUSE else "furniture" if n.startswith("F_") else "exterior_roof" if n.startswith(ROOF) else "exterior" if n.startswith(EXTERIOR + ENVELOPE) else "interior_stone" if n.startswith(STONE) else "interior"     # outside stone in two atlases of about equal area: walls, piers and ribs; roof, gables and planks. Inside, the bare sandstone (blocks, joints, well linings) has its own


def log(*a): print(f"[{time.strftime('%H:%M:%S')}]", *a, flush=True)


# ------------------------------------------------------------------ geometry
def viewer_module():
    """export_viewer.py without its final main() call."""
    p = ROOT / "blender" / "export_viewer.py"; src = p.read_text().rstrip(); assert src.endswith("main()"); ns = {"__file__": str(p), "__name__": "export_viewer"}; exec(compile(src[:-len("main()")], str(p), "exec"), ns)
    if HOUSE: ns["TEX"] = HOUSE / "textures"
    return ns


def open_doors():
    if HOUSE: return                                                                        # v3's two outer doors are modelled open
    for nm, s in (("door_front_L", -1), ("door_front_R", 1)):                               # same hinges as export_viewer.py: the outer edge of each leaf
        o = bpy.data.objects[nm]; co = np.array([v.co for v in o.data.vertices]); c = Vector((co[:, 0].min() if s < 0 else co[:, 0].max(), (co[:, 1].min() + co[:, 1].max()) / 2, 0))
        o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(s * math.radians(88), 4, "Z") @ Matrix.Translation(-c)
    bpy.context.view_layer.update()


def build_objects():
    """The 53 H_ and 9 F_ objects of house.glb, and for every face the original Blender material (for bounce light)."""
    import types
    ev = viewer_module(); C = bpy.data.collections; open_doors(); orig = {}; house, rooms = [], {}; dg = bpy.context.evaluated_depsgraph_get()
    ev["bpy"] = types.SimpleNamespace(data=bpy.data, ops=bpy.ops, context=types.SimpleNamespace(evaluated_depsgraph_get=lambda: dg, scene=bpy.context.scene, view_layer=bpy.context.view_layer))       # one evaluation for all objects: minutes -> seconds
    def proc(o):
        t = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); k = np.zeros(len(t.polygons), int); t.polygons.foreach_get("material_index", k)
        names = [m.name for m in t.materials] or ["black"]; me = ev["process"](o); assert len(me.polygons) == len(k); return me, [names[min(i, len(names) - 1)] for i in k]
    for o in list(C["house"].objects): me, m = proc(o); house.append(ev["join"]("H_" + o.name, [me])); orig["H_" + o.name] = m
    for o in list(C["furniture"].objects) + [o for o in C["lights"].objects if o.type in ("MESH", "CURVE")]:
        me, m = proc(o)
        if not len(me.polygons): continue
        co = np.array([v.co for v in me.vertices]) / F; x, z = co[:, 0].mean(), co[:, 2].min(); lv = "B" if z < -1.95 else "3" if z > 25.96 else "2" if z > 11.96 else "1"; rooms.setdefault(f"F_{lv}_{'W' if x < 37 else 'H' if x < 75 else 'E'}", []).append((me, m))
    for k, ms in sorted(rooms.items()): house.append(ev["join"](k, [a for a, _ in ms])); orig[k] = [q for _, b in ms for q in b]
    for o in house: assert len(o.data.polygons) == len(orig[o.name]), o.name
    return house, orig


def arrays(o):
    """Vertices, loop vertex index, loop start and total per face, normals, smooth flags, sharp edges (vertex pairs, lower number first)."""
    me = o.data; nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons); v = np.empty(nv * 3, "f4"); me.vertices.foreach_get("co", v); lv = np.empty(nl, "i4"); me.loops.foreach_get("vertex_index", lv); s = np.empty(nf, "i4"); me.polygons.foreach_get("loop_start", s); t = np.empty(nf, "i4"); me.polygons.foreach_get("loop_total", t); n = np.empty(nf * 3, "f4"); me.polygons.foreach_get("normal", n); sm = np.empty(nf, bool); me.polygons.foreach_get("use_smooth", sm); e = np.empty(len(me.edges) * 2, "i4"); me.edges.foreach_get("vertices", e); sh = np.empty(len(me.edges), bool); me.edges.foreach_get("use_edge_sharp", sh)
    return dict(v=v.reshape(-1, 3).astype("f8"), lv=lv, s=s, t=t, n=n.reshape(-1, 3).astype("f8"), smooth=sm, sharp=np.sort(e.reshape(-1, 2)[sh], 1).astype("i8"))


def merged(name, parts, uvs, mats=None, slots=None):
    """One mesh out of many array dicts. uvs: per part loop UVs; mats: per part face material index."""
    nv = np.cumsum([0] + [len(p["v"]) for p in parts]); nl = np.cumsum([0] + [len(p["lv"]) for p in parts]); me = bpy.data.meshes.new(name); V = np.concatenate([p["v"] for p in parts]); L = np.concatenate([p["lv"] + nv[i] for i, p in enumerate(parts)]); S = np.concatenate([p["s"] + nl[i] for i, p in enumerate(parts)]); T = np.concatenate([p["t"] for p in parts])
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype("f4").ravel()); me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L.astype("i4")); me.polygons.add(len(S)); me.polygons.foreach_set("loop_start", S.astype("i4"))
    for m in slots or []: me.materials.append(m)
    if mats is not None: me.polygons.foreach_set("material_index", np.concatenate(mats).astype("i4"))
    me.polygons.foreach_set("use_smooth", np.concatenate([p["smooth"] for p in parts])); me.update(calc_edges=True); assert not me.validate(), "mesh needed repair"
    e = np.empty(len(me.edges) * 2, "i4"); me.edges.foreach_get("vertices", e); e = np.sort(e.reshape(-1, 2), 1).astype("i8"); h = np.concatenate([p["sharp"] + nv[i] for i, p in enumerate(parts)]); me.edges.foreach_set("use_edge_sharp", np.isin(e[:, 0] * len(V) + e[:, 1], h[:, 0] * len(V) + h[:, 1])); me.update()       # without them the light is that of a rounded edge: a tub's rim, the joints of a round column (its long faces are then lit with tilted normals over their whole height)
    u = me.uv_layers.new(name="UVLM"); u.data.foreach_set("uv", np.concatenate(uvs).astype("f4").ravel()); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


# ------------------------------------------------------------------ Cycles
def gpu():
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    s = bpy.context.scene; s.render.engine = "CYCLES"; c = s.cycles; c.device = "GPU"; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 10; c.diffuse_bounces = 8; c.glossy_bounces = 4; c.transmission_bounces = 4; c.transparent_max_bounces = 24; c.sample_clamp_direct = 0; c.sample_clamp_indirect = 10; c.caustics_reflective = c.caustics_refractive = False; c.use_light_tree = True; c.use_auto_tile = True; c.tile_size = 2048; s.render.use_persistent_data = False


def world(up, down=None):
    """Uniform world: radiance `up` above the horizon, `down` (default black) below."""
    w = bpy.data.worlds.new("bake"); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputWorld"); b = t.nodes.new("ShaderNodeBackground"); t.links.new(b.outputs[0], o.inputs[0]); b.inputs[0].default_value = (1, 1, 1, 1)
    if down is not None and down == up: b.inputs[1].default_value = up; return
    g = t.nodes.new("ShaderNodeNewGeometry"); s = t.nodes.new("ShaderNodeSeparateXYZ"); m = t.nodes.new("ShaderNodeMath"); m.operation = "LESS_THAN"; m.inputs[1].default_value = 0; k = t.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = up
    t.links.new(g.outputs["Incoming"], s.inputs[0]); t.links.new(s.outputs[2], m.inputs[0]); t.links.new(m.outputs[0], k.inputs[0]); t.links.new(k.outputs[0], b.inputs[1])     # Incoming points back to the viewer, so z < 0 is the upper hemisphere


def simple(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(build(t), o.inputs[0]); return m


def white_first(t, rest):
    """White diffuse where the bake starts (so every surface, metals too, records irradiance / pi); `rest` for all later hits."""
    lp = t.nodes.new("ShaderNodeLightPath"); w = t.nodes.new("ShaderNodeBsdfDiffuse"); w.inputs[0].default_value = (1, 1, 1, 1); x = t.nodes.new("ShaderNodeMixShader"); t.links.new(lp.outputs["Is Camera Ray"], x.inputs[0])
    if rest: t.links.new(rest, x.inputs[1])
    t.links.new(w.outputs[0], x.inputs[2]); return x.outputs[0]


def ray_test(name, *fns):
    """Emits fn(node_tree, light_path) to later rays (one function per colour channel): the bake then averages fn over the cosine-weighted hemisphere."""
    def b(t):
        lp = t.nodes.new("ShaderNodeLightPath"); e = t.nodes.new("ShaderNodeEmission"); c = t.nodes.new("ShaderNodeCombineColor"); t.links.new(c.outputs[0], e.inputs[0])
        for i, fn in enumerate(fns): t.links.new(fn(t, lp), c.inputs[i])
        return white_first(t, e.outputs[0])
    m = simple(name, b); m.cycles.emission_sampling = "NONE"; return m


def mnode(t, op, a, b):
    m = t.nodes.new("ShaderNodeMath"); m.operation = op
    for i, q in enumerate((a, b)):
        if hasattr(q, "node"): t.links.new(q, m.inputs[i])
        else: m.inputs[i].default_value = q
    return m.outputs[0]


def bake(o, size, spp, seed=0):
    """Diffuse light (direct + indirect, no colour) of object o through its active UV layer."""
    img = bpy.data.images.new("target", size, size, float_buffer=True, alpha=False); img.colorspace_settings.name = "Non-Color"
    for m in {m for m in o.data.materials if m}: n = m.node_tree.nodes.get("BAKE") or m.node_tree.nodes.new("ShaderNodeTexImage"); n.name = "BAKE"; n.image = img; m.node_tree.nodes.active = n; [setattr(q, "select", q == n) for q in m.node_tree.nodes]
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; s = bpy.context.scene; s.cycles.samples = spp; s.cycles.seed = seed; t0 = time.time()
    for k in range(6):
        try: bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0, use_clear=True, target="IMAGE_TEXTURES"); break
        except RuntimeError as e:
            log("bake failed, retry in 60 s:", e)
            if k == 5: raise
            time.sleep(60)
    a = np.empty(size * size * 4, "f4"); img.pixels.foreach_get(a); bpy.data.images.remove(img); log(f"  baked {o.name} {size}px {spp} spp in {time.time() - t0:.1f} s"); return a.reshape(size, size, 4)[..., :3].copy()


# ------------------------------------------------------------------ which faces can be seen
def eyes(objs):
    """Viewer positions in every room (3 heights per storey) and around the house, minus those inside a solid."""
    from mathutils.bvhtree import BVHTree
    M = json.load(open(MODEL)); L, D = M["p"]["plan"]["length"], M["p"]["plan"]["depth"]; lv = M["p"]["levels"]
    if HOUSE: return eyes_v3(objs, L, D, lv)
    rng = np.random.default_rng(3); P = []
    for z0, hs in ((lv["basement"], (1.2, 4, 6.5, 10.5)), (lv["main"], (1.2, 4, 6.5, 11)), (lv["second"], (1.2, 4, 6.5, 11)), (lv["attic"], (1.2, 4, 6.5, 10, 14, 20, 28))):
        for x in np.arange(1.5, L - .5, 2.5):
            for y in np.arange(1.5, D - 1, 2.5):
                for h in hs: P.append((x + rng.uniform(-.8, .8), y + rng.uniform(-.7, .7), z0 + h + rng.uniform(-.4, .4)))
    ys, yn = -20, D + 13                                                                                                  # outside the piers and eaves
    for z in (0, 5, 14, 30, 60, 110):
        for d in (4, 14, 40, 100):
            for x in np.linspace(-3.5 - d, L + 3.5 + d, 22): P += [(x, ys - d, z), (x, yn + d, z)]
            for y in np.linspace(ys - d, yn + d, 16): P += [(-6 - d, y, z), (L + 6 + d, y, z)]
    for x in np.arange(40, 73, 3): P += [(x, y, z) for y in (-15, -11, -7) for z in (2, 5, 12)]                       # porch
    hx0, hx1 = M["hall_x"][0] - 1, M["hall_x"][1] + 1
    P = [Vector(p) * F for p in P if not (hx0 < p[0] < hx1 and 0 < p[1] < D and lv["hall_ceiling"] - .5 < p[2] < lv["attic"])]      # the void between the hall ceiling and the attic floor
    return outside_solids(objs, P)


def eyes_v3(objs, L, D, lv):
    """v3: every room on three floors, all round the house, and before its two doors."""
    rng = np.random.default_rng(3); P = []
    for z0, hs in ((lv["main"], (1.2, 4, 6.5, 10)), (lv["second"], (1.2, 4, 6.5, 8)), (lv["attic"], (1.2, 4, 6.5, 10, 14))):
        for x in np.arange(1.5, L - .5, 2.2):
            for y in np.arange(1.5, D - 1, 2.2):
                for h in hs: P.append((x + rng.uniform(-.7, .7), y + rng.uniform(-.6, .6), z0 + h + rng.uniform(-.3, .3)))
    for z in (0, 5, 14, 30, 60):
        for d in (4, 14, 40, 100):
            for x in np.linspace(-d, L + d, 18): P += [(x, -d - 2, z), (x, D + d + 2, z)]
            for y in np.linspace(-d, D + d, 12): P += [(-d - 2, y, z), (L + d + 2, y, z)]
    for x in np.arange(16, 46, 2.5): P += [(x, D + q, z) for q in (1.5, 4, 8) for z in (0, 3, 6)]
    return outside_solids(objs, [Vector(p) * F for p in P])


def outside_solids(objs, P):
    """The viewer positions that are not inside a solid."""
    from mathutils.bvhtree import BVHTree
    V, Q = [], []
    for o in objs:
        if not glassy(o.name): a = arrays(o); k = len(V); V += a["v"].tolist(); Q += [(a["lv"][s:s + t] + k).tolist() for s, t in zip(a["s"], a["t"])]
    T = BVHTree.FromPolygons(V, Q); dirs = [Vector(d).normalized() for d in ((1, .13, .07), (-1, .11, .05), (.09, 1, .06), (.07, -1, -.08), (.05, .07, 1), (.06, .04, -1))]; keep = []
    for p in P:
        back = 0
        for d in dirs: _, n, _, _ = T.ray_cast(p, d); back += n is not None and n.dot(d) > 0
        if back < 2: keep.append(p)
    log("viewer positions", len(P), "->", len(keep)); return keep


def clear_faces(o):
    """Per face: glass? The doors of the kitchen's glass cabinets, the wine walls and the popcorn cabinet are part of a furniture mesh: taken for solid, they hid all that stands
    behind them, and it stayed black in the game (2026-12-26)."""
    if glassy(o.name): return np.ones(len(o.data.polygons), int)
    k = np.zeros(len(o.data.polygons), "i4"); o.data.polygons.foreach_get("material_index", k); g = np.array([bool(m) and m.name.startswith("V_glass") for m in o.data.materials] or [False]); return g[np.minimum(k, len(g) - 1)].astype(int)


def visibility(objs, arr):
    """Per face: can any viewer position see it, and is it more than the inside of a thin crack?"""
    n = sum(len(arr[o.name]["s"]) for o in objs); B = 6; side = math.ceil(math.sqrt(n)); size = math.ceil(side * B / 64) * 64; per = size // B; log(f"visibility: {n} faces, {size}px");      # as big as needed: rounded up to a power of 2 it was 16384 px and took over 40 GB (2026-12-22)
    uvs = []; k = 0
    for o in objs:
        a = arr[o.name]; uv = np.zeros((len(a["lv"]), 2)); nf = len(a["s"]); i = np.arange(k, k + nf); org = np.stack([i % per, i // per], 1) * B + 1; w = B - 2
        for t, corners in ((3, ((0, 0), (1, 0), (0, 1))), (4, ((0, 0), (1, 0), (1, 1), (0, 1)))):
            f = np.flatnonzero(a["t"] == t)
            for j, c in enumerate(corners): uv[a["s"][f] + j] = org[f] + np.array(c) * (w + .1 * (t == 3))
        for f in np.flatnonzero(a["t"] > 4): q = np.arange(a["t"][f]) * 2 * np.pi / a["t"][f]; uv[a["s"][f]:a["s"][f] + a["t"][f]] = org[f] + (np.stack([np.cos(q), np.sin(q)], 1) * .5 + .5) * w
        uvs.append(uv); k += nf
    sc = bpy.context.scene; wm = simple("vis_white", lambda t: white_first(t, None)); gm = simple("vis_glass", lambda t: t.nodes.new("ShaderNodeBsdfTransparent").outputs[0]); far = ray_test("vis_far", lambda t, lp: mnode(t, "GREATER_THAN", lp.outputs["Ray Length"], .10))
    idx = [clear_faces(o) for o in objs]; m = merged("vis", [arr[o.name] for o in objs], [u / size for u in uvs], idx, [wm, gm]); col = bpy.data.collections.new("eyes"); sc.collection.children.link(col)
    for p in eyes(objs): d = bpy.data.lights.new("eye", "POINT"); d.energy = 100; d.shadow_soft_size = 0; q = bpy.data.objects.new("eye", d); q.location = p; col.objects.link(q)
    world(0, 0); sc.cycles.max_bounces = 0; see = bake(m, size, 128 if DRAFT else 1024).max(2)
    bpy.data.batch_remove(list(col.objects)); bpy.data.batch_remove([d for d in bpy.data.lights if d.name.startswith("eye")])
    m.data.materials[0] = far; world(1, 1); sc.cycles.max_bounces = 1; far_ = bake(m, size, 64)[..., 0]; cov = coverage(size, np.concatenate(uvs) / size, np.concatenate([arr[o.name]["s"] + q for o, q in zip(objs, np.cumsum([0] + [len(arr[o.name]["lv"]) for o in objs]))]), np.concatenate([arr[o.name]["t"] for o in objs])) > 0; bpy.data.objects.remove(m); gpu()
    blk = lambda a: a[:per * B, :per * B].reshape(per, B, per, B).transpose(0, 2, 1, 3).reshape(-1, B * B)[:n]
    S_, D_, K_ = blk(see), blk(far_), blk(cov); ext = np.concatenate([np.full(len(arr[o.name]["s"]), (atlas_of(o.name) or "").startswith("exterior")) for o in objs]); mean, top = (D_ * K_).sum(1) / np.maximum(K_.sum(1), 1), (D_ * K_).max(1); vis = (S_.max(1) > 0) & np.where(ext, (mean > .06) | (top > .5), top > .02)            # the walls of a 1 cm joint see almost nothing further than 10 cm away
    out = {}; k = back = 0; seen = S_.max(1) > 0
    for o in objs:
        a = arr[o.name]; nf = len(a["s"]); v = out[o.name] = vis[k:k + nf]; lost = np.flatnonzero(seen[k:k + nf] & ~v) if atlas_of(o.name) == "interior_stone" else []; k += nf; edge = {}
        def rim(f): q = a["lv"][a["s"][f]:a["s"][f] + a["t"][f]].tolist(); return [(min(x, y), max(x, y)) for x, y in zip(q, q[1:] + q[:1])]
        for f in lost:                                                          # bare stone indoors: a big face behind the stones, only its joint lines in sight, looks no further than the wall of a crack. Whether it passed was luck; in v2's great hall 15 % of the joint lines came out black (2026-12-25). It stays if it touches a face that stays, in the same plane
            for e in rim(f): edge.setdefault(e, []).append(f)
        todo = [f for f in np.flatnonzero(v) if any(e in edge for e in rim(f))] if edge else []
        while todo:
            f = todo.pop()
            for g in {g for e in rim(f) for g in edge.get(e, ())}:
                if not v[g] and a["n"][f] @ a["n"][g] > .9998: v[g] = True; back += 1; todo.append(g)
    log("faces kept because they lie in one plane with a face in sight:", back); return out


# ------------------------------------------------------------------ unwrap
class UF:
    def __init__(s, n): s.p = list(range(n))
    def f(s, a):
        p = s.p
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    def u(s, a, b): a, b = s.f(a), s.f(b); s.p[max(a, b)] = min(a, b)


def basis(n):
    """Axes in a plane: horizontal and up for walls and slopes, x and y for floors."""
    if abs(n[2]) > .999: return np.array([1., 0, 0]), np.array([0, 1., 0])
    u = np.array([-n[1], n[0], 0]); u /= np.linalg.norm(u); u = u if abs(u.max()) >= abs(u.min()) else -u; v = np.cross(n, u); return u, v if v[2] > 0 else -v


def charts(a, vis, soft, gap):
    """Islands of one object: (faces, u axis, v axis, (u0, v0, u1, v1)). soft: bevels and round parts stay attached to the side they face most."""
    F_ = np.flatnonzero(vis); n = a["n"]; uf = UF(len(a["s"])); edge = {}; lv, s, t, V = a["lv"], a["s"], a["t"], a["v"]; dom = np.abs(n).argmax(1) * 2 + (n[np.arange(len(n)), np.abs(n).argmax(1)] > 0)
    for f in F_:
        L = lv[s[f]:s[f] + t[f]].tolist()
        for i, x in enumerate(L):
            y = L[i - 1]; k = (x, y) if x < y else (y, x); g = edge.get(k)
            if g is None: edge[k] = f
            elif (dom[f] == dom[g]) if soft else (n[f] @ n[g] > .9998): uf.u(f, g)
    comp = {}; hid = {}
    for f in F_: comp.setdefault(uf.f(f), []).append(f)
    for f in np.flatnonzero(~vis):
        L = lv[s[f]:s[f] + t[f]].tolist()
        for i, x in enumerate(L): y = L[i - 1]; hid.setdefault((x, y) if x < y else (y, x), []).append(f)
    used = set()
    C = []; planes = {}
    def box(fs, u, v): q = V[np.concatenate([lv[s[f]:s[f] + t[f]] for f in fs])]; pu, pv = q @ u, q @ v; return np.array([pu.min(), pv.min(), pu.max(), pv.max()])
    for fs in comp.values():
        nn = n[fs]; flat = (nn @ nn[0]).min() > .9998
        if flat:
            u, v = basis(nn[0]); B = box(fs, u, v); todo = list(fs)                # unseen faces of the same plane that fit inside the island's rectangle cost nothing: take them along
            while todo and hid:
                f = todo.pop(); L = lv[s[f]:s[f] + t[f]].tolist()
                for i, x in enumerate(L):
                    y = L[i - 1]
                    for g in hid.get((x, y) if x < y else (y, x), ()):
                        if g in used or n[g] @ nn[0] < .9998: continue
                        b = box([g], u, v)
                        if (b[:2] >= B[:2] - 1e-4).all() and (b[2:] <= B[2:] + 1e-4).all(): used.add(g); fs.append(g); todo.append(g)
            d = V[lv[s[fs[0]]]] @ nn[0]; planes.setdefault(tuple(np.round(nn[0], 2) + 0.), []).append((d, fs, u, v, box(fs, u, v)))
        else: ax = dom[fs[0]] // 2; e = np.eye(3); u, v = [e[i] for i in range(3) if i != ax]; C.append((fs, u, v, box(fs, u, v)))
    for L in planes.values():                                                   # neighbours in one plane (stone blocks, book spines) share an island
        L.sort(key=lambda q: q[0]); i = 0
        while i < len(L):
            j = i + 1
            while j < len(L) and L[j][0] - L[j - 1][0] < .002: j += 1
            G = L[i:j]; i = j; u, v = G[0][2], G[0][3]; B = np.array([box(g[1], u, v) for g in G]) if len(G) > 1 else np.array([G[0][4]]); U = UF(len(G)); mem = {k: [k] for k in range(len(G))}
            if 1 < len(G) < 6000:
                for p in range(len(G)):
                    near = np.flatnonzero((B[:, 0] <= B[p, 2] + gap) & (B[:, 2] >= B[p, 0] - gap) & (B[:, 1] <= B[p, 3] + gap) & (B[:, 3] >= B[p, 1] - gap))
                    for q in near[near > p]:
                        x, y = U.f(p), U.f(int(q))
                        if x == y: continue
                        X, Y = B[mem[x]], B[mem[y]]; w = np.minimum(X[:, None, 2:], Y[None, :, 2:]) - np.maximum(X[:, None, :2], Y[None, :, :2])
                        if (w.min(2) > 1e-4).any(): continue                     # would overlap
                        hull = np.r_[np.minimum(X[:, :2].min(0), Y[:, :2].min(0)), np.maximum(X[:, 2:].max(0), Y[:, 2:].max(0))]; ar = lambda Z: np.prod(Z[:, 2:] - Z[:, :2] + 2 * gap, 1).sum()
                        if np.prod(hull[2:] - hull[:2]) > 2.2 * (ar(X) + ar(Y)): continue       # would waste space
                        r = min(x, y); U.u(x, y); mem[r] = mem[x] + mem[y] if r == x else mem[y] + mem[x]
            for k in {U.f(k) for k in range(len(G))}: m = mem[k]; b = B[m]; C.append(([f for q in m for f in G[q][1]], u, v, np.r_[b[:, :2].min(0), b[:, 2:].max(0)]))
    return C


def grid_chart(o, a, vis):
    """The heater column as one island: angle x radius round the axis by its height along the stone, from UV0 (export_viewer.grid_uv). Per-loop
    coordinates in metres stand in for the u, v axes (u None). The seam is stitched like any smooth seam (post)."""
    sys.path.insert(0, str(ROOT)); from rockhouse import heater as HT
    C = json.load(open(MODEL))["heater"]["c"] if HOUSE else HT.C
    G = viewer_module()["GRID"]; q = np.empty(len(o.data.loops) * 2, "f4"); o.data.uv_layers["UVMap"].data.foreach_get("uv", q); q = q.reshape(-1, 2).astype("f8")
    P = a["v"][a["lv"]]; r = np.hypot(P[:, 0] - C[0] * F, P[:, 1] - C[1] * F); row, k = np.unique(q[:, 1], return_inverse=True); rm = np.bincount(k, r) / np.bincount(k)
    Q = np.stack([(q[:, 0] / G["k"] - .5) * 2 * math.pi * rm[k], q[:, 1] * G["tv"]], 1)       # each row at its mean radius: u always grows along a row (a vertex's own radius folds the flutes and corners), centred
    fs = [int(f) for f in np.flatnonzero(vis)]; li = np.concatenate([np.arange(a["s"][f], a["s"][f] + a["t"][f]) for f in fs]); b = np.r_[Q[li].min(0), Q[li].max(0)]
    s0 = a["s"][fs]; e1, e2 = Q[s0 + 1] - Q[s0], Q[s0 + 2] - Q[s0]; cr = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    if (cr <= 0).any() and (cr >= 0).any(): log("  ", o.name, "has no grid UV0 (rebuild rockhouse.blend with build_scene.py): one island per side instead"); return charts(a, vis, True, .012)
    return [(fs, None, Q, b)]


def pack(sizes, W):
    """Skyline packing of (w, h) boxes in a square of side W. Returns positions or None."""
    H = np.zeros(W, int); pos = np.zeros((len(sizes), 2), int)
    for i in sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0])):
        w, h = sizes[i]
        if w > W: return None
        m = H; k = 1
        while 2 * k <= w: m = np.maximum(m[:-k], m[k:]); k *= 2
        if w > k: m = np.maximum(m[:len(m) - (w - k)], m[w - k:])
        x = int(m.argmin()); y = int(m[x])
        if y + h > W: return None
        H[x:x + w] = y + h; pos[i] = x, y
    return pos


def unwrap(objs, arr, vis):
    """UV1 for every object. Hidden faces collapse to one point in a small patch at the corner of their atlas."""
    info = {}; uv1 = {o.name: np.zeros((len(arr[o.name]["lv"]), 2)) for o in objs}; patch = 16
    for at, (res, fine) in ATLAS.items():
        L = []
        for o in objs:
            if atlas_of(o.name) == at: L += [(o.name, REL.get(o.name, 1), *c) for c in (grid_chart(o, arr[o.name], vis[o.name]) if o.name in GRIDDED else charts(arr[o.name], vis[o.name], at.startswith("furniture") or o.name.startswith(SOFT), .03 if at.startswith("exterior") else .012))]
        for attempt in range(5):
            dim = np.array([c[5][2:] - c[5][:2] for c in L]); rel = np.array([c[1] for c in L])[:, None]
            def layout(ts): n = np.maximum(1, np.ceil(dim / (ts * rel) - 1e-6)).astype(int); rot = n[:, 1] > n[:, 0]; w = np.where(rot[:, None], n[:, ::-1], n); p = pack([(patch, patch)] + [tuple(q) for q in (w + 1 + 2 * PAD).tolist()], res); return n, rot, p
            lo, hi = fine, fine; r = layout(hi)
            while r[2] is None: lo = hi; hi *= 1.25; r = layout(hi)
            while hi / lo > 1.01:
                mid = math.sqrt(lo * hi); q = layout(mid)
                if q[2] is None: lo = mid
                else: hi = mid; r = q
            n, rot, pos = r; area = 0; placed = {o.name: np.zeros(len(arr[o.name]["s"]), bool) for o in objs}
            for (nm, _, fs, u, v, b), k, ro, p in zip(L, n, rot, pos[1:]):
                a = arr[nm]; li = np.concatenate([np.arange(a["s"][f], a["s"][f] + a["t"][f]) for f in fs]); P = a["v"][a["lv"][li]]; d = np.maximum(b[2:] - b[:2], 1e-9); q = ((v[li] if u is None else np.stack([P @ u, P @ v], 1)) - b[:2]) / d * (k + .04) + .48       # island edges fall on texel centres (+ 2 % of a texel)
                uv1[nm][li] = (q[:, ::-1] if ro else q) / res + (p + PAD) / res; area += np.prod(k + 1); placed[nm][fs] = True
            nl = np.cumsum([0] + [len(arr[o.name]["lv"]) for o in objs]); sel = [placed[o.name] for o in objs]; twice = coverage(res, np.concatenate([uv1[o.name] for o in objs]).astype("f4").astype("f8"), np.concatenate([arr[o.name]["s"][m] + q for o, m, q in zip(objs, sel, nl)]), np.concatenate([arr[o.name]["t"][m] for o, m in zip(objs, sel)])) > 1
            if not twice.any(): break
            M = []                                                              # an island folds over itself: cut it into single faces
            for c, k, ro, q in zip(L, n, rot, pos[1:]):
                w, h = (k[::-1] if ro else k) + 1; x, y = q + PAD
                if not twice[y - 1:y + h + 1, x - 1:x + w + 1].any(): M.append(c); continue
                a = arr[c[0]]; log("  cut", c[0], "island of", len(c[2]), "faces")
                for f in c[2]: u, v = basis(a["n"][f]); V = a["v"][a["lv"][a["s"][f]:a["s"][f] + a["t"][f]]]; b = np.r_[(V @ u).min(), (V @ v).min(), (V @ u).max(), (V @ v).max()]; M.append((c[0], c[1], [f], u, v, b))
            L = M
        assert not twice.any(), "islands overlap"
        for o in objs:
            if atlas_of(o.name) == at: a = arr[o.name]; h = np.repeat(~placed[o.name], a["t"]); uv1[o.name][h] = (pos[0] + patch / 2) / res
        used = int((pos[:, 1] + np.r_[patch, np.where(rot, n[:, 0], n[:, 1]) + 1 + 2 * PAD]).max()); info[at] = dict(resolution=res, texel_m=round(hi, 5), islands=len(L), used_rows=used, island_texels=int(area), hidden_patch=[int(pos[0][0]), int(pos[0][1]), patch]); log("atlas", at, info[at])
    return uv1, info


def prep():
    t0 = time.time(); objs, orig = build_objects(); log("objects", len(objs), f"{time.time() - t0:.0f} s"); arr = {o.name: arrays(o) for o in objs}; keep = {o.name for o in objs}; lamps = [o.name for o in bpy.data.collections["lights"].objects if o.type == "LIGHT" and (o.data.type == "AREA" or o.name.startswith("globe_light"))]
    vl = bpy.context.view_layer.layer_collection.children
    for c in vl: c.exclude = True
    vl["lights"].exclude = False
    for o in bpy.data.collections["lights"].objects: o.hide_render = True
    for o in objs: o.hide_render = True
    gpu(); vis = visibility(objs, arr)
    for o in objs: ar = np.empty(len(o.data.polygons), "f4"); o.data.polygons.foreach_get("area", ar); print(f"   {o.name:32s} faces {len(ar):6d} seen {int(vis[o.name].sum()):6d}  area {ar.sum():8.1f} m2 seen {ar[vis[o.name]].sum():8.1f}")
    uv1, info = unwrap(objs, arr, vis)
    for o in objs: l = o.data.uv_layers.new(name="UVLM", do_init=False); l.data.foreach_set("uv", uv1[o.name].astype("f4").ravel()); o.data.uv_layers.active_index = 0; o.data.uv_layers[0].active_render = True; o.hide_render = False
    viewer_module()["export"](WORK / f"house_lm_{A.quality}.glb", objs)        # post copies it next to the images it belongs to
    # bake scene: one mesh per atlas with the original materials, glass, ground, porch, lamps
    slots = sorted({m for o in objs for m in orig[o.name]}); ix = {m: i for i, m in enumerate(slots)}
    for at in [*ATLAS, None]:
        g = [o for o in objs if atlas_of(o.name) == at]; b = merged("BAKE_" + (at or "glass"), [arr[o.name] for o in g], [uv1[o.name] for o in g], [np.array([ix[m] for m in orig[o.name]]) for o in g], [bpy.data.materials[m] for m in slots])
        used = np.unique(np.concatenate([[ix[m] for m in orig[o.name]] for o in g]))
        mi = np.empty(len(b.data.polygons), "i4"); b.data.polygons.foreach_get("material_index", mi); b.data.materials.clear(); [b.data.materials.append(bpy.data.materials[slots[i]]) for i in used]; b.data.polygons.foreach_set("material_index", np.searchsorted(used, mi).astype("i4"))
    porch = bpy.data.objects["porch"]; p = porch.copy(); p.data = porch.data.copy(); p.name = "BAKE_porch"; bpy.context.scene.collection.objects.link(p)
    R = 1500; hx, hy = ((-16, 87), (-27, 57)) if HOUSE else ((-2.5, 114.5), (-2.5, 38.5)); X, Y = (-R, *hx, R), (-R, *hy, R); V = [(x * F, y * F, (-1.53 if HOUSE else -1.5) * F) for y in Y for x in X]; me = bpy.data.meshes.new("ground20"); me.from_pydata(V, [], [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(3) for i in range(3) if (i, j) != (1, 1)]); gm = simple("ground20", lambda t: t.nodes.new("ShaderNodeBsdfDiffuse").outputs[0]); next(n for n in gm.node_tree.nodes if n.type == "BSDF_DIFFUSE").inputs[0].default_value = (.2, .2, .2, 1); me.materials.append(gm); bpy.context.scene.collection.objects.link(bpy.data.objects.new("BAKE_ground", me))
    for o in objs: bpy.data.objects.remove(o)
    for n in lamps: bpy.data.objects[n].hide_render = False
    json.dump(dict(source=dict(blend=SRC, sha1=hashlib.sha1(Path(SRC).read_bytes()).hexdigest(), modified=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(SRC)))), atlases=info, objects={k: atlas_of(k) for k in uv1}, lamps=len(lamps)), open(WORK / f"prep_{A.quality}.json", "w")); bpy.ops.wm.save_as_mainfile(filepath=str(WORK / f"bake_{A.quality}.blend")); log(f"prep done in {time.time() - t0:.0f} s")


def again():
    """--stage glb: the .glb of prep once more with the UVLM of the bake scene; for a change of material names or slots, which needs no new light."""
    objs, _ = build_objects(); arr = {o.name: arrays(o) for o in objs}; scene = str(WORK / f"bake_{A.quality}.blend")
    with bpy.data.libraries.load(scene) as (src, dst): dst.objects = [n for n in src.objects if n in {"BAKE_" + a for a in (*ATLAS, "glass")}]
    B = {o.name.split(".")[0]: o.data for o in dst.objects}
    for at in [*ATLAS, None]:
        g = [o for o in objs if atlas_of(o.name) == at]; me = B["BAKE_" + (at or "glass")]; v = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", v); lv = np.empty(len(me.loops), "i4"); me.loops.foreach_get("vertex_index", lv); uv = np.empty(len(me.loops) * 2, "f4"); me.uv_layers["UVLM"].data.foreach_get("uv", uv); v, uv = v.reshape(-1, 3)[lv], uv.reshape(-1, 2); k = 0
        now = np.concatenate([arr[o.name]["v"][arr[o.name]["lv"]] for o in g]); assert len(now) == len(v) and np.abs(now - v).max() < 1e-4, f"{at}: the geometry is not the baked one, bake again"
        for o in g: n = len(arr[o.name]["lv"]); l = o.data.uv_layers.new(name="UVLM", do_init=False); l.data.foreach_set("uv", uv[k:k + n].ravel()); k += n; o.data.uv_layers.active_index = 0; o.data.uv_layers[0].active_render = True
        log("same geometry", at, len(g), "objects")
    f = WORK / f"house_lm_{A.quality}.glb"; viewer_module()["export"](f, objs); OUT.mkdir(parents=True, exist_ok=True); shutil.copy2(f, OUT / "house_lm.glb"); r = OUT / "ready.json"
    if r.exists(): J = json.load(open(r)); J["bytes"]["house_lm.glb"] = f.stat().st_size; json.dump(J, open(r, "w"), indent=1)


# ------------------------------------------------------------------ bake
def whiten(mats):
    """Real colours for bounces, white where the bake (or a camera ray) starts."""
    for m in mats:
        t = m.node_tree; o = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output); s = o.inputs[0].links[0].from_socket; t.links.new(white_first(t, s), o.inputs[0])


def lamps_on(k):
    """Area lights, the attic pendants' point lights, the heater's spot uplights and emissive fixtures times k; the theater screen, stove flames and the heater's fire, embers, logs and light always off."""
    for n in ("lamp", "downlight", "screen", "flame", "fire", "embers", "logs"):
        m = bpy.data.materials.get(n)
        if m: b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]; m["es"] = m.get("es", b.default_value); b.default_value = m["es"] * k if n in ("lamp", "downlight") else 0
    for o in bpy.data.collections["lights"].objects:
        if o.type == "LIGHT" and (o.data.type in ("AREA", "SPOT") or o.name.startswith("globe_light")): o["e"] = o.get("e", o.data.energy); o.data.energy = o["e"] * k; o.hide_render = k == 0
        if o.name.startswith("heater_fire_light"): o.hide_render = True                                     # the fire's light is live in Unreal


def do_bake():
    bpy.ops.wm.open_mainfile(filepath=str(WORK / f"bake_{A.quality}.blend")); gpu(); sc = bpy.context.scene; info = json.load(open(WORK / f"prep_{A.quality}.json")); B = {a: bpy.data.objects["BAKE_" + a] for a in ATLAS}; mats = {m for o in B.values() for m in o.data.materials}; T = json.load(open(WORK / f"times_{A.quality}.json")) if (WORK / f"times_{A.quality}.json").exists() else {}; only = [x for x in A.only.split(",") if x]
    whiten(mats)
    def run(kind):
        for a, o in B.items():
            if only and f"{kind}_{a}" not in only: continue
            t0 = time.time(); x = bake(o, info["atlases"][a]["resolution"], SPP[kind], seed=7); np.save(WORK / f"{A.quality}_{kind}_{a}.npy", x.astype("f4")); T[f"{kind}_{a}"] = round(time.time() - t0, 1); json.dump(T, open(WORK / f"times_{A.quality}.json", "w")); p = x[x.max(2) > 0]; log(kind, a, "mean", p.mean(0) if len(p) else 0, "max", x.max())
    lamps_on(1); world(0, 0); run("lamps")
    lamps_on(0); world(1); run("sky")
    # validity: share of rays that start inside another solid (first hit is a back face, or a touching face)
    bad = ray_test("valid", lambda t, lp: mnode(t, "MAXIMUM", t.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], mnode(t, "LESS_THAN", lp.outputs["Ray Length"], .0015)), lambda t, lp: mnode(t, "LESS_THAN", lp.outputs["Ray Length"], .022))      # second channel: something within 22 mm
    for o in B.values(): o.data.materials.clear(); o.data.materials.append(bad); o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), "i4"))
    world(0, 0); sc.cycles.max_bounces = 1; run("valid")


# ------------------------------------------------------------------ post
def coverage(size, uv, starts, totals, who=None):
    """How many islands cover each texel centre (who: takes the number of a face that does). A face with a corner that turns inwards (a boolean makes them) is counted by its edges to the right, with the same rule on edges: taken as convex, half of v3's
    one-piece ceiling was "not covered", filled from the coarse pyramid, and black in the game (2026-12-25)."""
    cnt = np.zeros((size, size), "u1"); P = uv * size - .5
    for k, (s, t) in enumerate(zip(starts.tolist(), totals.tolist())):
        q = P[s:s + t]; lo = np.ceil(q.min(0)).astype(int); hi = np.floor(q.max(0)).astype(int)
        if (hi < lo).any(): continue
        xs = np.arange(lo[0], hi[0] + 1)[None, :]; ys = np.arange(lo[1], hi[1] + 1)[:, None]; r = np.roll(q, -1, 0); ar = ((q[:, 0] * r[:, 1] - r[:, 0] * q[:, 1]).sum())
        if abs(ar) < 1e-9: continue
        sg = 1 if ar > 0 else -1; ins = np.ones((ys.size, xs.size), bool); d = r - q; n = np.roll(d, -1, 0)
        if t > 3 and (sg * (d[:, 0] * n[:, 1] - d[:, 1] * n[:, 0]) < -1e-6 * np.linalg.norm(d, axis=1) * np.linalg.norm(n, axis=1)).any():
            ins[:] = False
            for (x0, y0), (x1, y1) in zip(q, r):
                if y0 != y1: ins ^= (ys > min(y0, y1)) & (ys <= max(y0, y1)) & (xs <= x0 + (ys - y0) * (x1 - x0) / (y1 - y0))
            cnt[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] += ins
            if who is not None: who[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1][ins] = k
            continue
        for (x0, y0), (x1, y1) in zip(q, r): e = sg * ((x1 - x0) * (ys - y0) - (y1 - y0) * (xs - x0)); ins &= (e > 0) | ((e == 0) & ((sg * (y1 - y0) > 0) | ((y1 == y0) & (sg * (x1 - x0) < 0))))        # top-left rule
        cnt[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] += ins
        if who is not None: who[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1][ins] = k
    return cnt


def dilate(a, ok, steps, within=None):
    """Grow valid texels into invalid ones (mean of valid neighbours), then fill the rest from a coarse pyramid. within: grow only inside this mask, no pyramid, and return the new valid mask too."""
    a = np.where(ok[..., None], a, 0).astype("f4"); ok = ok.copy()
    for _ in range(steps):
        s = np.zeros_like(a); w = np.zeros(ok.shape, "f4"); src = a * ok[..., None]
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx or dy: k = 1. if not dx or not dy else .5; s += k * np.roll(src, (dy, dx), (0, 1)); w += k * np.roll(ok, (dy, dx), (0, 1))
        new = ~ok & (w > 0) & (True if within is None else within); a[new] = s[new] / w[new][:, None]; ok |= new
        if not new.any(): break
    if within is not None: return a.astype("f4"), ok
    if not ok.all():
        pyr = [(a * ok[..., None], ok.astype("f4"))]
        while pyr[-1][1].shape[0] > 1: c, w = pyr[-1]; n = c.shape[0] // 2; pyr.append((c.reshape(n, 2, n, 2, 3).sum((1, 3)), w.reshape(n, 2, n, 2).sum((1, 3))))
        cur = pyr[-1][0] / np.maximum(pyr[-1][1], 1e-9)[..., None]
        for c, w in pyr[-2::-1]: up = cur.repeat(2, 0).repeat(2, 1); m = np.minimum(w, 1)[..., None]; cur = np.where(w[..., None] > 0, c / np.maximum(w, 1e-9)[..., None], up)
        a = np.where(ok[..., None], a, cur)
    return a.astype("f4")


def reflect(a, ok, reach=10):
    """Fill the surroundings of the islands with their mirror image: same noise as inside, so the denoiser works right up to the edge (smeared edge texels would pass as detail)."""
    out = np.where(ok[..., None], a, 0).astype("f4"); have = ok.copy(); grown = ok.copy()
    for k in range(1, reach + 1):
        g = grown.copy()
        for ax in (0, 1):
            for d in (1, -1): g |= np.roll(grown, d, ax)
        ring = g & ~grown; grown = g; m = 2 * k - 1
        for q in (m, max(1, m // 2), 1):
            for d in ((q, 0), (-q, 0), (0, q), (0, -q), (q, q), (q, -q), (-q, q), (-q, -q)): t = ring & ~have & np.roll(ok, d, (0, 1)); out[t] = np.roll(a, d, (0, 1))[t]; have |= t
    return dilate(out, have, 4)


class OIDN:
    """OpenImageDenoise 2.x, filter for lightmaps, on the CPU (leaves the GPU to others)."""
    def __init__(s):
        s.l = L = ctypes.CDLL("libOpenImageDenoise.so.2"); P = ctypes.c_void_p; S = ctypes.c_size_t
        for f, r, a in (("oidnNewDevice", P, [ctypes.c_int]), ("oidnCommitDevice", None, [P]), ("oidnNewFilter", P, [P, ctypes.c_char_p]), ("oidnSetSharedFilterImage", None, [P, ctypes.c_char_p, P, ctypes.c_int, S, S, S, S, S]), ("oidnSetFilterBool", None, [P, ctypes.c_char_p, ctypes.c_bool]), ("oidnCommitFilter", None, [P]), ("oidnExecuteFilter", None, [P]), ("oidnGetDeviceError", ctypes.c_int, [P, ctypes.POINTER(ctypes.c_char_p)]), ("oidnReleaseFilter", None, [P])): q = getattr(L, f); q.restype = r; q.argtypes = a
        s.d = L.oidnNewDevice(1); L.oidnCommitDevice(s.d)
    def __call__(s, a):
        a = np.ascontiguousarray(a, "f4"); out = np.empty_like(a); h, w = a.shape[:2]; f = s.l.oidnNewFilter(s.d, b"RTLightmap")
        for n, x in ((b"color", a), (b"output", out)): s.l.oidnSetSharedFilterImage(f, n, x.ctypes.data, 3, w, h, 0, 0, 0)
        s.l.oidnSetFilterBool(f, b"directional", False); s.l.oidnCommitFilter(f); s.l.oidnExecuteFilter(f); e = ctypes.c_char_p(); c = s.l.oidnGetDeviceError(s.d, ctypes.byref(e)); s.l.oidnReleaseFilter(f)
        if c: raise RuntimeError(e.value)
        return out


def smooth_seams(o, a, size):
    """Sample points along edges that are shaded smoothly (not the sharp ones) but cut in UV1: matching texel positions on both sides."""
    uv = uv_of(o) * size; nf = len(a["s"]); face = np.repeat(np.arange(nf), a["t"]); i = np.arange(len(a["lv"])); last = a["s"] + a["t"] - 1; nx = i + 1; nx[last] = a["s"]; v0, v1 = a["lv"][i], a["lv"][nx]; sw = v0 > v1; key = np.where(sw, v1, v0).astype("i8") * len(a["v"]) + np.where(sw, v0, v1); A_ = np.where(sw[:, None], uv[nx], uv[i]); B_ = np.where(sw[:, None], uv[i], uv[nx])
    k = np.argsort(key, kind="stable"); e = np.flatnonzero(key[k[1:]] == key[k[:-1]]); p, q = k[e], k[e + 1]; L = lambda z: np.linalg.norm(B_[z] - A_[z], axis=1); gap = np.maximum(np.abs(A_[p] - A_[q]).max(1), np.abs(B_[p] - B_[q]).max(1)); m = a["smooth"][face[p]] & a["smooth"][face[q]] & ~np.isin(key[p], a["sharp"][:, 0] * len(a["v"]) + a["sharp"][:, 1]) & (gap > .01) & (L(p) > 1e-3) & (L(q) > 1e-3); p, q = p[m], q[m]
    n = np.ceil(np.maximum(L(p), L(q)) * 2).astype(int) + 1; r = np.repeat(np.arange(len(p)), n); t = ((np.arange(len(r)) - np.repeat(np.cumsum(n) - n, n)) / np.repeat(np.maximum(n - 1, 1), n))[:, None]; f = lambda z: A_[z][r] * (1 - t) + B_[z][r] * t - .5; return f(p), f(q)


def stitch(img, seams, rounds=6):
    """Pull both sides of a smooth seam to their common mean, fading out over two texels."""
    P, Q = seams; h = img.shape[0]
    if not len(P): return img
    def fetch(p): i = np.floor(p).astype(int); f = p - i; return sum(img[np.clip(i[:, 1] + dy, 0, h - 1), np.clip(i[:, 0] + dx, 0, h - 1)] * ((f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]))[:, None] for dx in (0, 1) for dy in (0, 1))
    for _ in range(rounds):
        d = (fetch(Q) - fetch(P)) / 2; D = np.zeros(img.shape, "f4"); W = np.zeros(img.shape[:2], "f4"); M = np.zeros_like(W)
        for p, e in ((P, d), (Q, -d)):
            c = np.round(p).astype(int)
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    j = c + (dx, dy); w = np.maximum(0, 1 - np.linalg.norm(j - p, axis=1) / 2.5).astype("f4"); ix = (np.clip(j[:, 1], 0, h - 1), np.clip(j[:, 0], 0, h - 1)); np.add.at(D, ix, e * w[:, None]); np.add.at(W, ix, w); np.maximum.at(M, ix, w)
        img = img + D / np.maximum(W, 1e-6)[..., None] * M[..., None]
    return np.maximum(img, 0).astype("f4")


def solids(a):
    """Connected part number for every vertex."""
    lab = np.arange(len(a["v"])); last = a["s"] + a["t"] - 1; nx = np.arange(len(a["lv"])) + 1; nx[last] = a["s"]; p, q = a["lv"], a["lv"][nx]
    while True:
        m = np.minimum(lab[p], lab[q]); new = lab.copy(); np.minimum.at(new, p, m); np.minimum.at(new, q, m); new = new[new]
        if (new == lab).all(): return lab
        lab = new


def surface_points(o, a, res, names, cov):
    """Faces of these materials in UV1 as points. First the texels on or next to an island (nearest point of the island; `on`: centre is covered), then look-up points: 2 x 2 per texel, edges and corners. Each: texel position, world position, smooth normal, solid."""
    me = o.data; ids = [i for i, m in enumerate(me.materials) if m and m.name in names]
    if not ids: return None
    me.calc_loop_triangles(); nt = len(me.loop_triangles); lt = np.empty(nt * 3, "i4"); me.loop_triangles.foreach_get("loops", lt); lt = lt.reshape(-1, 3); fi = np.empty(nt, "i4"); me.loop_triangles.foreach_get("polygon_index", fi); mi = np.empty(len(me.polygons), "i4"); me.polygons.foreach_get("material_index", mi)
    cn = np.empty(len(me.loops) * 3, "f4"); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3).astype("f8"); uv = uv_of(o) * res - .5; T = lt[np.isin(mi[fi], ids)]; P = uv[T]; e, g = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; T = T[np.abs(e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]) > 1e-4]           # hidden faces have no area in UV1
    R = 1.6; tex, look = [], []; sol = solids(a)
    def bary(q, p): e1, e2 = p[1] - p[0], p[2] - p[0]; D = e1[0] * e2[1] - e1[1] * e2[0]; r = q - p[0]; u = (r[:, 0] * e2[1] - r[:, 1] * e2[0]) / D; v = (e1[0] * r[:, 1] - e1[1] * r[:, 0]) / D; return np.stack([1 - u - v, u, v], 1)
    for n, t in enumerate(T):
        p = uv[t]; lo, hi = p.min(0), p.max(0); V = a["v"][a["lv"][t]]; N_ = cn[t]; c = np.full(1, sol[a["lv"][t[0]]]); grid = lambda x, y: np.stack([z.ravel() for z in np.meshgrid(x, y)], 1)
        l, h = np.maximum(np.ceil(lo - R), 0), np.minimum(np.floor(hi + R), res - 1); q = grid(np.arange(l[0], h[0] + 1), np.arange(l[1], h[1] + 1)); b = bary(q, p); d = np.zeros(len(q)); out = (b < 0).any(1)
        if out.any():                                                               # nearest point on the three edges
            qo = q[out]; bd = np.full(len(qo), 1e9); bb = np.zeros((len(qo), 3))
            for i, j in ((0, 1), (1, 2), (2, 0)): e = p[j] - p[i]; s = np.clip(((qo - p[i]) @ e) / max(e @ e, 1e-12), 0, 1); dd = np.linalg.norm(qo - p[i] - s[:, None] * e, axis=1); m = dd < bd; bd[m] = dd[m]; w = np.zeros((len(qo), 3)); w[:, i] = 1 - s; w[:, j] = s; bb[m] = w[m]
            b[out] = bb; d[out] = bd
        m = d <= R; tex.append((q[m], b[m] @ V, b[m] @ N_, c.repeat(m.sum()), d[m]))
        q = grid(np.arange(np.floor(lo[0] * 2) / 2 + .25, hi[0], .5), np.arange(np.floor(lo[1] * 2) / 2 + .25, hi[1], .5)); b = bary(q, p); b = b[(b > 0).all(1)]; w = np.ones(len(b)); E = []
        for i, j in ((0, 1), (1, 2), (2, 0)): k = int(np.linalg.norm(p[j] - p[i]) * 2) + 1; s = np.arange(k) / k; z = np.zeros((k, 3)); z[:, i] = 1 - s; z[:, j] = s; E.append(z)
        b = np.concatenate([b, *E]); w = np.r_[w, np.full(len(b) - len(w), .5)]; look.append((b @ p, b @ V, b @ N_, c.repeat(len(b)), w))
    tex, look = ([np.concatenate(z) for z in zip(*x)] for x in (tex, look)); ix = (tex[0][:, 1] * res + tex[0][:, 0]).astype("i8"); k = np.lexsort((tex[4], ix)); k = k[np.r_[True, ix[k[1:]] != ix[k[:-1]]]]; ix = ix[k]; tex = [z[k] for z in tex]; on = tex[4] < 1e-6; keep = on | (cov.ravel()[ix] == 0)
    for x in (tex, look): x[2] /= np.maximum(np.linalg.norm(x[2], axis=1), 1e-9)[:, None]
    return dict(idx=ix[keep], on=on[keep], tex=[z[keep] for z in tex], look=look, n=len(T))


def pairs(p, q, r):
    """All index pairs (i, j) with |p[i] - q[j]| < r, through a grid of cells of size r: chunks of i, with (position in chunk, j)."""
    o = np.minimum(p.min(0), q.min(0)) - r; cp, cq = (np.floor((x - o) / r).astype("i8") + 1 for x in (p, q)); n = np.maximum(cp.max(0), cq.max(0)) + 2; key = lambda c: (c[:, 0] * n[1] + c[:, 1]) * n[2] + c[:, 2]; sq = np.argsort(key(cq), kind="stable"); kq = key(cq)[sq]; sp = np.argsort(key(cp), kind="stable")
    for s in range(0, len(p), 20000):
        I = sp[s:s + 20000]; A_, B_ = [], []
        for d in np.ndindex(3, 3, 3): k = key(cp[I] + np.array(d) - 1); l, h = np.searchsorted(kq, k, "left"), np.searchsorted(kq, k, "right"); c = h - l; t = np.repeat(np.arange(len(I)), c); j = sq[np.repeat(l - np.r_[0, np.cumsum(c)[:-1]], c) + np.arange(c.sum())]; m = ((p[I[t]] - q[j]) ** 2).sum(1) < r * r; A_.append(t[m]); B_.append(j[m])
        yield I, np.concatenate(A_), np.concatenate(B_)


def light_at(pts, S, h=.016, spread=.35, ridge=.05):
    """Light at surface points from texel samples S (position, normal, solid, weight, value) of the same solid: weighted plane fit over position and normal, kept within the range of the samples. NaN without samples."""
    pos, nor, sol = pts; sp, sn, ss, sw, sv = S; new = np.full((len(pos), 3), np.nan)
    for I, t, j in pairs(pos, sp, 2.8 * h):
        m = sol[I[t]] == ss[j]; t, j = t[m], j[m]; dp = sp[j] - pos[I[t]]; dn_ = sn[j] - nor[I[t]]; w = sw[j] * np.exp(-(dp ** 2).sum(1) / (2 * h * h) - (dn_ ** 2).sum(1) / (2 * spread * spread)); n = len(I); W = np.bincount(t, w, n); have = W > 1e-3; W = np.maximum(W, 1e-9)[:, None]; sm = lambda x: np.bincount(t, x, n)
        mean = np.stack([sm(w * sv[j, c]) for c in range(3)], 1) / W; X = np.concatenate([dp / h, dn_ / spread], 1); mx = np.stack([sm(w * X[:, c]) for c in range(6)], 1) / W; X -= mx[t]; Y = sv[j] - mean[t]; M = np.empty((n, 6, 6)); V = np.empty((n, 6, 3))
        for c in range(6):
            for e in range(c, 6): M[:, c, e] = M[:, e, c] = sm(w * X[:, c] * X[:, e])
            for e in range(3): V[:, c, e] = sm(w * X[:, c] * Y[:, e])
        M[:, range(6), range(6)] += ridge * np.maximum(W, 1e-3); fit = mean - np.einsum("nc,nce->ne", mx, np.linalg.solve(M, V)); lo = np.full((n, 3), 1e9); hi = np.zeros((n, 3)); near = w > .05
        for c in range(3): np.minimum.at(lo[:, c], t[near], sv[j[near], c]); np.maximum.at(hi[:, c], t[near], sv[j[near], c])
        new[I[have]] = np.where(hi >= lo, np.clip(fit, lo, hi), mean)[have]
    return new


def smooth_3d(img, raw, f, sp, hold=.05, rounds=40, h=.022, **kw):
    """Light on curved glossy parts, fitted in 3D over all islands of a solid instead of per island (from the raw bake, not the denoised one: the denoiser works per island and its errors are what shows). Then the texels are solved (least squares, conjugate gradients) so that the bilinear look-up on the surface gives that light, also across jagged island edges."""
    res = img.shape[0]; ix, on = sp["idx"], sp["on"]; q, p, n, s, _ = sp["tex"]; fr = f.ravel()[ix]; u = on & (fr < .5); S = (p[u], n[u], s[u], 1 - fr[u], raw.reshape(-1, 3)[ix[u]].astype("f8")); x0 = light_at((p, n, s), S, h, **kw); g = light_at(sp["look"][1:4], S, h, **kw); old = img.reshape(-1, 3)[ix]; x0 = np.where(np.isnan(x0), old, x0)
    at = np.full(res * res, -1, "i4"); at[ix] = np.arange(len(ix)); c = sp["look"][0]; w = sp["look"][4]; b = np.floor(c).astype("i8"); fr = c - b; J = []; B_ = []
    for dy in (0, 1):
        for dx in (0, 1): B_.append((fr[:, 0] if dx else 1 - fr[:, 0]) * (fr[:, 1] if dy else 1 - fr[:, 1])); J.append(at[np.clip(b[:, 1] + dy, 0, res - 1) * res + np.clip(b[:, 0] + dx, 0, res - 1)])
    J, B_ = np.stack(J, 1), np.stack(B_, 1); good = ((J >= 0) | (B_ < 1e-6)).all(1) & ~np.isnan(g[:, 0]); J, B_, g, w = np.maximum(J[good], 0), B_[good], g[good], w[good]; out = x0.copy(); N_ = len(ix)
    for ch in range(3):
        fwd = lambda x: (x[J] * B_).sum(1); adj = lambda r: np.bincount(J.ravel(), (B_ * (w * r)[:, None]).ravel(), N_); x = x0[:, ch].copy(); r = adj(g[:, ch] - fwd(x)); d = r.copy(); rr = r @ r
        for _ in range(rounds):
            Ad = adj(fwd(d)) + hold * d; al = rr / max(d @ Ad, 1e-30); x += al * d; r -= al * Ad; r2 = r @ r
            if r2 < 1e-12 * max(rr, 1e-30): break
            d = r + r2 / rr * d; rr = r2
        out[:, ch] = x
    new = img.copy(); new.reshape(-1, 3)[ix] = np.maximum(out, x0 * .5); return new.astype("f4")


def beside(o, a, res, who, lone, open_, r=.06, h=.025):
    """For texels with no open one beside them on their own face: the open texels within 6 cm on whatever face. Gives their flat indices and, in chunks, (position in them, open texel, weight)."""
    uv = uv_of(o) * res - .5; i0 = a["s"]; j = np.zeros(len(i0), "i4") + 1; k = j + 1; many = np.flatnonzero(a["t"] > 3)
    for n in many.tolist(): q = uv[i0[n]:i0[n] + a["t"][n]] - uv[i0[n]]; j[n] = (q ** 2).sum(1).argmax(); k[n] = np.abs(q[j[n], 0] * q[:, 1] - q[j[n], 1] * q[:, 0]).argmax()      # the two corners that span the most
    U = np.stack([uv[i0 + j] - uv[i0], uv[i0 + k] - uv[i0]], 1); V = a["v"][a["lv"]]; W = np.stack([V[i0 + j] - V[i0], V[i0 + k] - V[i0]], 1); d = U[:, 0, 0] * U[:, 1, 1] - U[:, 0, 1] * U[:, 1, 0]; flat = np.abs(d) < 1e-9; d = np.where(flat, 1, d)[:, None, None]
    M = np.stack([np.stack([U[:, 1, 1], -U[:, 0, 1]], 1), np.stack([-U[:, 1, 0], U[:, 0, 0]], 1)], 1) / d @ W                                                                          # texels -> metres, face by face
    def place(ix): n = who.ravel()[ix]; p = np.stack([ix % res, ix // res], 1) - uv[i0[n]]; return (V[i0[n]] + np.einsum("nc,nce->ne", p, M[n])).astype("f4")
    lone, near = (np.flatnonzero(m & (who >= 0)) for m in (lone, open_)); p, q = place(lone), place(near); lo = p.min(0) - 2 * r; dim = np.ceil((p.max(0) - lo) / r).astype("i8") + 3
    c = np.floor((p - lo) / r).astype("i8"); full = np.zeros(int(dim.prod()), bool); key = lambda c: (c[:, 0] * dim[1] + c[:, 1]) * dim[2] + c[:, 2]
    for e in np.ndindex(3, 3, 3): full[key(c + np.array(e) - 1)] = True
    c = np.floor((q - lo) / r).astype("i8"); m = ((c >= 0) & (c < dim)).all(1); near, q, c = near[m], q[m], c[m]; m = full[key(c)]; near, q = near[m], q[m]
    return lone, [(I[t], near[j], np.exp(-((p[I[t]] - q[j]) ** 2).sum(1) / (2 * h * h)).astype("f4")) for I, t, j in pairs(p, q, r)] if len(near) and len(lone) else []


def open_mean(raw, open_):
    """Mean of the open texels among the 8 neighbours (0 where none)."""
    s = np.zeros_like(raw); w = np.zeros(raw.shape[:2], "f4"); v = raw * open_[..., None]
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy: s += np.roll(v, (dy, dx), (0, 1)); w += np.roll(open_, (dy, dx), (0, 1))
    return s / np.maximum(w, 1)[..., None], w


def save_exr(path, a):
    """a: rows bottom-up (Blender order). Written as RGB half float, ZIP."""
    import OpenImageIO as oi
    h, w = a.shape[:2]; s = oi.ImageSpec(w, h, 3, "half"); s.attribute("compression", "zip"); s.attribute("oiio:ColorSpace", "Linear"); tmp = path.with_suffix(".tmp.exr"); o = oi.ImageOutput.create(str(tmp)); assert o.open(str(tmp), s), o.geterror(); assert o.write_image(np.ascontiguousarray(a[::-1], "f4")), o.geterror(); o.close(); os.replace(tmp, path)


def uv_of(o, layer="UVLM"): a = np.empty(len(o.data.loops) * 2, "f4"); o.data.uv_layers[layer].data.foreach_get("uv", a); return a.reshape(-1, 2).astype("f8")


def post():
    bpy.ops.wm.open_mainfile(filepath=str(WORK / f"bake_{A.quality}.blend")); info = json.load(open(WORK / f"prep_{A.quality}.json")); dn = OIDN(); files = ["house_lm.glb"]; (OUT / "ready.json").unlink(missing_ok=True); glb = WORK / f"house_lm_{A.quality}.glb"; shutil.copy(glb, OUT / "house_lm.tmp.glb"); os.replace(OUT / "house_lm.tmp.glb", OUT / "house_lm.glb")
    for at, I in info["atlases"].items():
        o = bpy.data.objects["BAKE_" + at]; a = arrays(o); res = I["resolution"]; who = np.full((res, res), -1, "i4"); cov = coverage(res, uv_of(o), a["s"], a["t"], who); I["overlapping_texels"] = int((cov > 1).sum()); I["covered_texels"] = int((cov > 0).sum()); f, near = np.moveaxis(np.load(WORK / f"{A.quality}_valid_{at}.npy")[..., :2], 2, 0); light = {k: np.nan_to_num(np.load(WORK / f"{A.quality}_{k}_{at}.npy"), nan=0, posinf=0, neginf=0) for k in ("lamps", "sky")}
        edge = (cov == 0) & (f < .15) & (near < .35) & ((light["lamps"].max(2) > 0) | (light["sky"].max(2) > 0)); I["edge_texels"] = int(edge.sum()); inside = (cov > 0) | edge         # Blender also bakes texels that only touch a face, their centre just outside it. In the open they hold light of their own, on a strip two texels wide the only good light there is (a base board's front edge, 2026-12-25); the others are left out: part-buried ones, scaled up, were brighter than the soft shadow along a wall, and one in a crack made its neighbours count as covered
        buried = inside & ((f > .75) | (near > .9)); ok = inside & ~buried; loose = inside & (f <= .75)
        if not at.startswith("exterior"):                                       # texels half behind a cabinet or panel: take the open side's value
            g = buried.copy()
            for d in ((0, 1), (0, -1), (1, 0), (-1, 0)): g |= np.roll(buried, d, (0, 1))
            ok &= ~(g & (near > .35))
        I["buried_texels"] = int((f[inside] > .75).sum()); I["files"] = {}
        lone, close = None, []
        if not at.startswith("exterior"):                                       # strips that run along a wall with their middle inside it (4 in base boards, casings): no open texel anywhere on them, black in the game over their whole length (2026-12-25)
            alone = inside & (f > .3) & (f < .985) & (near < .75) & (open_mean(f[..., None], inside & (f < .15))[1] == 0); lone, close = beside(o, a, res, who, alone, inside & (f < .05)); log("strips in", at, len(lone), "texels")
        x, y, p = I["hidden_patch"]; seams = smooth_seams(o, a, res); sp = surface_points(o, a, res, CURVED, cov); I["curved_texels"] = 0 if sp is None else len(sp["idx"])
        for kind in ("lamps", "sky"):
            raw = light[kind]; top = raw[inside & (f < .05)].max(); nb, nw = open_mean(raw, inside & (f < .02)); cor = raw / np.maximum(1 - f, .2)[..., None]; n2, w2 = open_mean(raw, inside & (f < .15)); dim = raw.mean(2) < .35 * (1 - f) * n2.mean(2)
            side = np.zeros((0 if lone is None else len(lone), 4), "f8")
            for t, j, w in close: v = raw.reshape(-1, 3)[j]; side += np.stack([np.bincount(t, w * z, len(side)) for z in (*v.T, np.ones(len(j)))], 1)
            raw = np.minimum(np.where(((f > .02) & (nw > 0))[..., None], np.minimum(cor, np.maximum(raw, nb)), cor), top)          # part-buried texels scaled up, but never brighter than their open neighbours (a texel on a concave corner is not buried) or the brightest open texel
            black = inside & (f > .25) & (w2 > 0) & dim if not at.startswith("exterior") else np.zeros_like(inside)         # a strip one texel wide that runs into a wall (a baseboard's top): the inner texel stays black at 70 % buried and is filled at 76 %, dark dashes. Far darker than its open share explains: buried too. A contact shadow is not that dark
            lost = np.zeros_like(inside)
            if len(side): n_ = side[:, 3] > .5; side = side[n_, :3] / side[n_, 3:]; ix = lone[n_]; n_ = raw.reshape(-1, 3)[ix].mean(1) < .35 * side.mean(1); ix, side = ix[n_], side[n_]; lost.ravel()[ix] = True; black |= lost
            r, k = dilate(raw, ok & ~black, 3, inside); r, k = dilate(np.where(k[..., None], r, raw), k | (loose & ~black), 12, inside)         # covered texels next to open ones take the open value; deep crevices keep their own; never from another island
            if lost.any(): n_ = ~k.ravel()[ix]; r.reshape(-1, 3)[ix[n_]] = side[n_]; k.ravel()[ix[n_]] = True; r, k = dilate(r, k, 12, inside); log(kind, at, int(n_.sum()), "strip texels take the light beside them")      # and what the strip's own light does not reach
            d = stitch(dilate(np.maximum(dn(reflect(r, k)), 0), k, 12), seams)
            if sp is not None: d = smooth_3d(d, raw, f, sp); log("smoothed", kind, at, len(sp["idx"]), "texels")
            d[y:y + p, x:x + p] = .06 * np.median(d[k], 0); q = d[k].max(1); nm = f"lm_{kind}_{at}.exr"; save_exr(OUT / nm, d); files.append(nm)
            I["files"][kind] = nm; I[f"{kind}_max"] = round(float(q.max()), 4); I[f"{kind}_p99"] = round(float(np.percentile(q, 99)), 4); I[f"{kind}_median"] = round(float(np.median(q)), 4); log(nm, "max", q.max(), "p99", np.percentile(q, 99), "overlap", I["overlapping_texels"])
    from collections import Counter
    json.dump(dict(quality=A.quality, source=info["source"], units="irradiance / pi, linear Rec.709; diffuse radiance = albedo * value", scale=dict(lamps=1.0, sky=1.0), uv_channel=1, samples=SPP, padding_texels=PAD, texel_m={k: round(info["atlases"][v]["texel_m"] * REL.get(k, 1), 4) for k, v in info["objects"].items() if v}, objects=info["objects"], atlases=info["atlases"], bake_seconds=json.load(open(WORK / f"times_{A.quality}.json"))), open(OUT / "atlases.json", "w"), indent=1)
    json.dump(dict(quality=A.quality, source=info["source"], files=files + ["atlases.json"], bytes={f: (OUT / f).stat().st_size for f in files}, time=time.strftime("%Y-%m-%d %H:%M:%S")), open(OUT / "ready.json", "w"), indent=1); log("ready", Counter(info["objects"].values()))


def check():
    """Independent of the bake: read house_lm.glb back and rasterise TEXCOORD_1 per atlas."""
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(OUT / "house_lm.glb")); J = json.load(open(OUT / "atlases.json")); tot = {}
    ms = {o.name: o for o in bpy.data.objects if o.type == "MESH"}; assert set(ms) == set(J["objects"]), set(ms) ^ set(J["objects"])
    for at, I in J["atlases"].items():
        r = I["resolution"]; c = np.zeros((r, r), "u2"); lo, hi = 9, -9
        for n, o in ms.items():
            if J["objects"][n] != at: continue
            a = arrays(o); uv = uv_of(o, o.data.uv_layers[1].name); c += coverage(r, uv, a["s"], a["t"]); lo, hi = min(lo, uv.min()), max(hi, uv.max())
        log(f"check {at}: covered {int((c > 0).sum())} overlapping {int((c > 1).sum())} uv range {lo:.5f}..{hi:.5f}")


# ------------------------------------------------------------------ score: is the finished light right?
def score():
    """Some hundred faces of every atlas baked by themselves with fine texels, against the light the game shows there (bilinear look-up in the finished map): mean error, and the share of the area off by over a quarter.
    Thin faces, and thin ones partly in a wall, are counted apart: a black strip two texels wide does not show in the mean of a map. With --old DIR also the faces that changed most against the maps there, for both. About 40 s an atlas."""
    import bmesh
    import OpenImageIO as oi
    R = 4096; rep = {}; read = lambda d, k, at: oi.ImageBuf(str(Path(d) / f"lm_{k}_{at}.exr")).get_pixels(oi.FLOAT)[::-1, :, :3].mean(2)
    for at in [q for q in ATLAS if not A.only or q in A.only.split(",")]:
        rng = np.random.default_rng(1); bpy.ops.wm.open_mainfile(filepath=str(WORK / f"bake_{A.quality}.blend")); gpu(); o = bpy.data.objects["BAKE_" + at]; me = o.data; a = arrays(o); s, t, V, lv = a["s"], a["t"], a["v"], a["lv"]; res = ATLAS[at][0]; uv = uv_of(o) * res
        maps = {n: {k: read(d, k, at) for k in ("lamps", "sky")} for n, d in (("old", A.old), ("new", OUT)) if d}; lo, hi = np.minimum.reduceat(uv, s), np.maximum.reduceat(uv, s); w, h = (hi - lo).min(1), (hi - lo).max(1); wall = np.load(WORK / f"{A.quality}_valid_{at}.npy", mmap_mode="r")
        thin = rng.permutation(np.flatnonzero((t <= 4) & (w > .3) & (w < 2.6) & (h > 12)))[:6000]; b = np.c_[np.floor(lo), np.ceil(hi) + 1].astype(int)[thin]; m = np.array([wall[max(y, 0):v, max(x, 0):u, 0].max(initial=0) > .3 for x, y, u, v in b], bool); wide = rng.permutation(np.flatnonzero((t <= 4) & (w > 6) & (h < 60)))
        pick = [(f, "partly in a wall") for f in thin[m][:450]] + [(f, "thin") for f in thin[~m][:250]] + [(f, "wide") for f in wide[:160]]
        if A.old:                                                               # texels that changed by over a quarter, by face
            who = np.full((res, res), -1, "i4"); coverage(res, uv / res, s, t, who); c = np.zeros(len(s))
            for k, least in (("lamps", .05), ("sky", .006)): p, q = maps["old"][k], maps["new"][k]; c += np.bincount(who[(who >= 0) & (np.abs(q - p) > np.maximum(.25 * np.maximum(p, q), least))], minlength=len(s))
            j = np.flatnonzero((c > 2) & (t <= 4)); pick = [(f, "changed most") for f in rng.choice(j, min(400, len(j)), False, c[j] / c[j].sum())] + pick if len(j) else pick
        x = y = 2; row = 0; X, F_, U, M, rec, seen = [], [], [], [], [], set()
        for f, kind in pick:                                                    # each face laid flat on its longest side
            P = V[lv[s[f]:s[f] + t[f]]]; e = np.roll(P, -1, 0) - P; i = np.linalg.norm(e, axis=1).argmax(); u = e[i] / np.linalg.norm(e[i]); p2 = np.c_[P @ u, P @ np.cross(a["n"][f], u)]; p2 -= p2.min(0); d = np.maximum(p2.max(0), 1e-6); n = np.maximum(2, np.ceil(d / ((.02, .003) if w[f] < 3 else (.0067, .0067)))).astype(int)
            if f in seen or n[0] + 4 > R or n[1] > 400 or n[0] * n[1] > 40000: continue
            if x + n[0] + 4 > R: x, y, row = 2, y + row + 3, 0
            if y + n[1] + 4 > R: break
            k = len(X); X += P.tolist(); F_.append(tuple(range(k, k + len(P)))); U += (p2 / d * n + (x, y)).tolist(); M.append(me.polygons[f].material_index); rec.append((kind, x, y, n, d, p2, np.linalg.lstsq(np.c_[p2, np.ones(len(P))], uv[s[f]:s[f] + t[f]], rcond=None)[0])); seen.add(f); x += n[0] + 3; row = max(row, n[1])
        whiten({m for q in ATLAS for m in bpy.data.objects["BAKE_" + q].data.materials}); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[int(f)] for f in seen], context="FACES_ONLY"); bm.to_mesh(me); bm.free()
        q = bpy.data.meshes.new("score"); q.from_pydata(X, [], F_); [q.materials.append(m) for m in me.materials]; q.polygons.foreach_set("material_index", np.array(M, "i4")); q.uv_layers.new(name="UVLM").data.foreach_set("uv", (np.array(U) / R).astype("f4").ravel()); b = bpy.data.objects.new("SCORE", q); bpy.context.scene.collection.objects.link(b)
        lamps_on(1); world(0, 0); T = dict(lamps=bake(b, R, 512, seed=11).mean(2)); lamps_on(0); world(1); T["sky"] = bake(b, R, 512, seed=11).mean(2)
        bad = ray_test("valid", lambda t, lp: mnode(t, "MAXIMUM", t.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], mnode(t, "LESS_THAN", lp.outputs["Ray Length"], .0015)), lambda t, lp: mnode(t, "LESS_THAN", lp.outputs["Ray Length"], .022))
        for z in [bpy.data.objects["BAKE_" + q] for q in ATLAS] + [b]: z.data.materials.clear(); z.data.materials.append(bad); z.data.polygons.foreach_set("material_index", np.zeros(len(z.data.polygons), "i4"))
        world(0, 0); bpy.context.scene.cycles.max_bounces = 1; hid = bake(b, R, 64, seed=3); free = (hid[..., 0] < .02) & (hid[..., 1] < .85); L = {}      # not inside a solid, not in a crack nobody can look into
        for kind, x, y, n, d, p2, to in rec:
            i, j = np.meshgrid(np.arange(n[0]), np.arange(n[1])); p = np.c_[(i.ravel() + .5) / n[0], (j.ravel() + .5) / n[1]] * d; e = np.roll(p2, -1, 0) - p2; sg = np.sign((p2[:, 0] * np.roll(p2[:, 1], -1) - np.roll(p2[:, 0], -1) * p2[:, 1]).sum()); ok = free[y:y + n[1], x:x + n[0]].ravel() & np.all([sg * (v[0] * (p[:, 1] - z[1]) - v[1] * (p[:, 0] - z[0])) > 0 for z, v in zip(p2, e)], 0)
            uvp = np.c_[p, np.ones(len(p))] @ to - .5; c = np.floor(uvp).astype(int); r = uvp - c; look = lambda I: sum(I[np.clip(c[:, 1] + v, 0, res - 1), np.clip(c[:, 0] + u, 0, res - 1)] * (r[:, 0] if u else 1 - r[:, 0]) * (r[:, 1] if v else 1 - r[:, 1]) for u in (0, 1) for v in (0, 1)); cell = (p[:, 0] / .10).astype(int) * 1000 + (p[:, 1] / (.03 if kind == "changed most" else .10)).astype(int)      # in pieces of 10 cm: evens out the noise
            for k in T:
                true = T[k][y:y + n[1], x:x + n[0]].ravel(); g = {m: look(maps[m][k]) for m in maps}
                for z in np.unique(cell[ok & (true > 0)]):
                    m = ok & (true > 0) & (cell == z)
                    if m.sum() > 4: L.setdefault((k, kind), []).append((m.sum() * d[0] * d[1] / (n[0] * n[1]), true[m].mean(), *[v[m].mean() for v in g.values()]))
        for (k, kind), v in sorted(L.items()):
            v = np.array(v); S = v[:, 0] / v[:, 0].sum(); e = np.abs(v[:, 2:] - v[:, 1:2]) / np.maximum(v[:, 1:2], .05 if k == "lamps" else .01); r = {m: dict(mean_error=round(float((S * e[:, i]).sum()), 3), off=round(float(S[e[:, i] > .25].sum()), 3)) for i, m in enumerate(maps)}; rep[f"{at} {k} {kind}"] = dict(m2=round(float(v[:, 0].sum()), 2), **r)
            log(f"score {at:15s} {k:5s} {kind:16s} {v[:, 0].sum():6.2f} m2 ", "   ".join(f"{m}: mean error {100 * q['mean_error']:5.1f} %, off by over a quarter {100 * q['off']:5.1f} %" for m, q in r.items()))
    p = WORK / f"score_{A.quality}.json"; rep = {**(json.load(open(p)) if p.exists() else {}), **rep}; json.dump(rep, open(p, "w"), indent=1)


# ------------------------------------------------------------------ preview: lightmapped copy against a direct render
SKY, LAMP = 3.0, 1.0                                                        # sky radiance and lamp factor of the comparison
MORE = {"stair": ((50, 4.5, 5.6), (40.5, 20, 6.5), 18, 1.2), "bedroom_w": ((15.5, 21.5, 19.6), (4, 8, 16.2), 17, 1.5), "dining": ((78.5, 22, 5.4), (85, 9, 2.2), 18, 1.3), "lobby": ((54, 3, -8.5), (44, 20, -10), 17, 1.5), "porch_up": ((56, -13, 3.8), (72, 0, 10), 18, .3), "bath": ((4.6, 34.4, 19.6), (2, 26, 15), 17, 1.5), "sofa_floor": ((58, 6.5, 4.5), (50, 11, .3), 24, 1.2), "wall_close": ((4, -30, 5), (15, -4, 5), 24, .3), "toilet": ((4.2, 34.4, 16.6), (1.6, 32.3, 15.1), 30, 1.5), "bath_rim": ((4.7, 32.6, 17.2), (2.4, 29.8, 15.5), 28, 1.5), "basin": ((7.2, 29.2, 18.6), (6.6, 26.2, 16.8), 30, 1.5),
        "toilet_b": ((18.6, 28.2, 19.3), (26, 28.6, 15.6), 22, 1.5)}
DEFAULT = ("great_hall", "great_hall_up", "kitchen", "bedroom", "bedroom_w", "stair", "balcony", "theater", "exterior_south", "exterior_north")


def shots():
    sys.path.insert(0, str(ROOT / "blender")); import stills; S = {**stills.SHOTS, **MORE}; return [(n, *S[n]) for n in (A.shots.split(",") if A.shots else DEFAULT)], stills.aim


def setup(spp, denoise):
    s = bpy.context.scene; gpu(); s.cycles.samples = spp; s.cycles.use_denoising = denoise
    if denoise: s.cycles.denoiser = "OPENIMAGEDENOISE"
    r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = A.size, A.size * 9 // 16, 100
    if not s.camera: cd = bpy.data.cameras.new("cam"); cd.clip_start = .05; cd.clip_end = 4000; s.camera = bpy.data.objects.new("cam", cd); s.collection.objects.link(s.camera)
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "None"; return s


def shoot(s, tag, exr):
    S, aim = shots(); d = WORK / "shots"; d.mkdir(exist_ok=True); f = s.render.image_settings; f.file_format = "OPEN_EXR" if exr else "PNG"; f.color_mode = "RGB"; f.color_depth = "32" if exr else "8"
    for n, e, t, l, x in S:
        if "direct" in tag and (d / f"{n}_{tag}.{'exr' if exr else 'png'}").exists(): continue        # reference already rendered: delete the folder to redo
        aim(s.camera, e, t, l); s.view_settings.exposure = x - 1.0; s.render.filepath = str(d / f"{n}_{tag}.{'exr' if exr else 'png'}"); bpy.ops.render.render(write_still=True); log("shot", n, tag)


def preview():
    bpy.ops.wm.open_mainfile(filepath=SRC); blend = str(WORK / f"bake_{A.quality}.blend")
    # direct render of the original scene (own materials, gloss and all): sun off, uniform sky, flat ground, doors open
    open_doors(); col = bpy.data.collections; [setattr(o, "hide_render", True) for o in col["site"].objects if o.name != "porch"]; bpy.data.objects["sun"].hide_render = True; lamps_on(LAMP); world(SKY)
    with bpy.data.libraries.load(blend) as (a, b): b.objects = ["BAKE_ground"]
    bpy.context.scene.collection.objects.link(b.objects[0]); shoot(setup(400, True), "direct", False)
    # the same light on white surfaces, for numbers
    bpy.ops.wm.open_mainfile(filepath=blend); whiten({m for at in ATLAS for m in bpy.data.objects["BAKE_" + at].data.materials if m.name != "glass"}); lamps_on(LAMP); world(SKY); shoot(setup(400, False), "light_direct", True)
    # lightmapped copy in an empty scene
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(OUT / "house_lm.glb")); J = json.load(open(OUT / "atlases.json")); T = {}; W = []
    for at, I in J["atlases"].items(): T[at] = [bpy.data.images.load(str(OUT / I["files"][k])) for k in ("lamps", "sky")]; [setattr(i.colorspace_settings, "name", "Non-Color") for i in T[at]]
    done = {}
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        at = J["objects"][o.name]; uvn = o.data.uv_layers[1].name
        for sl in o.material_slots:
            k = (sl.material.name, at, uvn)
            if k not in done:
                m = sl.material.copy(); done[k] = m; t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
                if at is None: g = t.nodes.new("ShaderNodeBsdfTransparent"); g.inputs[0].default_value = (.93, .96, .95, 1); t.links.new(g.outputs[0], out.inputs[0]); sl.material = m; continue
                uv = t.nodes.new("ShaderNodeUVMap"); uv.uv_map = uvn; em = []
                for img, f in zip(T[at], (LAMP, SKY)): i = t.nodes.new("ShaderNodeTexImage"); i.image = img; t.links.new(uv.outputs[0], i.inputs[0]); v = t.nodes.new("ShaderNodeVectorMath"); v.operation = "SCALE"; v.inputs[3].default_value = f; t.links.new(i.outputs[0], v.inputs[0]); em.append(v.outputs[0])
                ad = t.nodes.new("ShaderNodeVectorMath"); ad.operation = "ADD"; t.links.new(em[0], ad.inputs[0]); t.links.new(em[1], ad.inputs[1]); mu = t.nodes.new("ShaderNodeVectorMath"); mu.operation = "MULTIPLY"; t.links.new(ad.outputs[0], mu.inputs[0]); c = b.inputs["Base Color"]
                if c.links: t.links.new(c.links[0].from_socket, mu.inputs[1])
                else: mu.inputs[1].default_value = tuple(c.default_value)[:3]
                e = t.nodes.new("ShaderNodeEmission"); t.links.new(mu.outputs[0], e.inputs[0]); fin = e.outputs[0]
                if b.inputs["Emission Strength"].default_value > 0: e2 = t.nodes.new("ShaderNodeEmission"); e2.inputs[0].default_value = b.inputs["Emission Color"].default_value; e2.inputs[1].default_value = b.inputs["Emission Strength"].default_value * (0 if "screen" in m.name else 1); s2 = t.nodes.new("ShaderNodeAddShader"); t.links.new(fin, s2.inputs[0]); t.links.new(e2.outputs[0], s2.inputs[1]); fin = s2.outputs[0]
                t.links.new(fin, out.inputs[0]); W.append((m, mu, c.links[0].from_socket if c.links else None, fin, e.outputs[0], out))
            sl.material = done[k]
    with bpy.data.libraries.load(blend) as (a, b): b.objects = ["BAKE_ground", "BAKE_porch"]
    for o in b.objects: o.data.materials.clear(); o.data.materials.append(simple("flat", lambda t: t.nodes.new("ShaderNodeEmission").outputs[0])); n = o.data.materials[0].node_tree.nodes; next(q for q in n if q.type == "EMISSION").inputs[0].default_value = (.2 * SKY * .9,) * 3 + (1,); bpy.context.scene.collection.objects.link(o)
    world(SKY); s = setup(32, False); s.cycles.max_bounces = 0; s.cycles.transparent_max_bounces = 24; shoot(s, "lightmap", False)
    for m, mu, sock, fin, e, out in W:
        for l in list(mu.inputs[1].links): m.node_tree.links.remove(l)
        mu.inputs[1].default_value = (1, 1, 1); m.node_tree.links.new(e, out.inputs[0])
    shoot(s, "light_lightmap", True); compare()


def compare():
    """Side-by-side PNGs (left direct, right lightmap) and relative error of the light alone."""
    import OpenImageIO as oi
    from PIL import Image
    d = WORK / "shots"; pv = OUT / "preview"; pv.mkdir(exist_ok=True); rep = {}
    for n, *_ in shots()[0]:
        a, b = (Image.open(d / f"{n}_{k}.png").convert("RGB") for k in ("direct", "lightmap")); w = Image.new("RGB", (a.width * 2 + 8, a.height), "white"); w.paste(a, (0, 0)); w.paste(b, (a.width + 8, 0)); w.save(pv / f"{n}.jpg", quality=92)
        x, y = (oi.ImageBuf(str(d / f"{n}_{k}.exr")).get_pixels(oi.FLOAT)[..., :3] for k in ("light_direct", "light_lightmap")); k = 6; h, ww = x.shape[0] // k * k, x.shape[1] // k * k; q = lambda z: z[:h, :ww].reshape(h // k, k, ww // k, k, 3).mean((1, 3)).mean(-1); g = q(np.abs(y.mean(-1, keepdims=True) - .18 * SKY).repeat(3, 2) < 1e-4) > 0; x, y = q(x), q(y); ok = (x > .02) & (x < SKY * .98) & ~g;        # not the flat ground plane of this preview
        r = (y[ok] / x[ok]); rep[n] = dict(mean_ratio=round(float(y[ok].mean() / x[ok].mean()), 3), median_ratio=round(float(np.median(r)), 3), p05=round(float(np.percentile(r, 5)), 3), p95=round(float(np.percentile(r, 95)), 3)) if ok.any() else None; log("compare", n, rep[n])
        z = np.log2(np.where(ok, y / np.maximum(x, 1e-6), 1)).clip(-1, 1); im = np.stack([1 - np.maximum(-z, 0), 1 - np.abs(z), 1 - np.maximum(z, 0)], -1); Image.fromarray((im * 255).astype("u1")).resize((a.width, a.height), 0).save(d / f"{n}_err.png")
    json.dump(dict(sky=SKY, lamps=LAMP, quality=A.quality, note="light on white surfaces, lightmap / direct path tracing, 6 px blocks", shots=rep), open(pv / f"compare_{A.quality}.json", "w"), indent=1)


for st in A.stage.split(","): log("==", st); {"prep": prep, "bake": do_bake, "post": post, "check": check, "score": score, "preview": preview, "compare": compare, "glb": again}[st]()
