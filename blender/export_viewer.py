"""blender -b out/rockhouse.blend -P blender/export_viewer.py
Writes portable files for Unreal and any glTF viewer: out/viewer/{house,site,spruce0..3}.glb, layout.json, and out/rockhouse.glb (house + furniture)."""
import json
import math
import sys
from pathlib import Path
import bpy
import bmesh
import numpy as np

ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / "out"; V = OUT / "viewer"; V.mkdir(parents=True, exist_ok=True); TEX = OUT / "textures"; F = .3048
TILE = {"soapstone": (2, 2), "granite": (1, 1), "granite_roof": (1, 1), "sandstone": (2.2, 1.2), "ashlar": (1, 1), "oak_floor": (4.2, 1.44), "oak": (1.6, .8), "wood": (1.6, .8), "oak_door": (1.6, .8), "lumber": (1.6, .8), "logs": (.6, .6), "embers": (.6, .6), "flags": (1.82, 1.22), "counter": (.8, .8), "ground": (9, 9), "weave": (.25, .25)}
ROUGH = {"soapstone": .4, "granite": .5, "granite_roof": .55, "granite_smooth": .35, "sandstone": .85, "ashlar": .85, "mortar": .95, "oak_floor": .35, "oak": .42, "wood": .38, "oak_door": .42, "lumber": .7, "logs": .85, "embers": .9, "flags": .32, "flags_out": .6, "counter": .14, "ground": .95}
GLOW = {"onyx": ((1.0, .66, .32), 2.5), "arcade_screen": ((.12, .35, 1.0), 1.5), "marquee": ((1.0, .35, .08), 2.0), "fridge_glow": ((.85, .92, 1.0), 2.0), "coin_lit": ((1.0, .18, .05), 3.0), "popcorn_sign": ((1.0, .78, .3), 2.0)}   # emissive colour, strength
FABRIC = {"fabric", "fabric_dk", "fabric_grey", "fabric_blue", "linen", "linen_green", "rug", "rug_grey", "carpet"}
new = {}
# name: [x, y, floor z, yaw] in feet, yaw anticlockwise from east; the same places as RHVisitor::Places()
SPAWNS = {"Front door": [56, 64, -1.5, 270], "Entry": [56, 44, 0, 270], "Great hall": [56, 25, 0, 270], "Gallery": [56, 25, 14, 270], "Bedroom suite": [97, 8, 14, 65],
          "Attic rec room": [62, 44, 28, 225], "Wine cellar": [27, 33, -14, 90], "Theater": [33, 3, -14, 180], "Kitchen": [94, 22, 0, 320], "South porch": [56, -22, -1.5, 90]}


def srgb(c): return tuple(12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055 for x in c)


def material(name, img=None, color=None, rough=.5, metal=0.0, alpha=1.0, emit=None, es=0.0):
    if name in new: return new[name]
    m = bpy.data.materials.new("V_" + name); m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Alpha"].default_value = alpha
    if img:
        i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(str(TEX / f"{img}.jpg"), check_existing=True)
        if color:                                                        # tint: exported as baseColorFactor
            x = t.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; x.inputs[7].default_value = (*color, 1); t.links.new(i.outputs[0], x.inputs[6]); t.links.new(x.outputs[2], b.inputs["Base Color"])
        else: t.links.new(i.outputs[0], b.inputs["Base Color"])
    elif color: b.inputs["Base Color"].default_value = (*color, 1)
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    new[name] = m; return m


HONED = ("heater_toe_plinths", "heater_oculus_ring")                          # black granite honed, not polished: the counter's stone with a satin finish (Unreal MinRough)


def convert(old, honed=False):
    """Blender material -> (new materials, tile, grain axis)."""
    n = old.name; ax = None
    if n == "counter" and honed: return [material("counter_honed", "counter", rough=.45)], TILE["counter"], None
    if n[:-2] in ("oak", "oak_window", "wood", "pine") and n[-2] == "_": ax = n[-1]; n = "lumber" if n[:-2] == "pine" else n[:-2]
    if n == "oak_window": return [material(n, "oak", (.88, .94, 1.0), rough=ROUGH["oak"])], TILE["oak"], ax      # v2's windows: the oak, in the light floor's tone
    b = next((x for x in old.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
    if n == "granite_sorted": return [material(f"granite_roof_{k}", "granite_a", rough=ROUGH["granite_roof"]) for k in "abcd"], TILE["granite_roof"], None      # v2's roof: the walls' granite, its stones' tones come with them (tone_colour)
    if n == "granite_even": return [material(f"granite_{k}", "granite_a", (f, f, f), rough=ROUGH["granite"]) for k, f in zip("abcd", (1, .975, .95, .985))], TILE["granite"], None      # v2: one granite, four shades of it, under the names the game and the light bake know
    if n == "granite_smooth_even": return [material("granite_smooth", "granite_a", rough=.35)], TILE["granite"], None      # v2's sills and steps: the same granite
    if n in ("granite", "granite_roof"): return [material(f"{n}_{k}", f"{n}_{k}", rough=ROUGH[n]) for k in "abcd"], TILE[n], None
    if n in ("granite_smooth", "detail"): return [material(n, "granite_d", rough=.35)], TILE["granite"], None
    if n == "flags_out": return [material(n, "flags", (.62, .62, .62), rough=.6)], TILE["flags"], None
    if n == "honed_black": return [material(n, "counter", (.22, .22, .24), rough=.3)], TILE["counter"], None               # honed black granite: the counter granite, darkened
    if n == "granite_tread": return [material(n, "granite_d", (.6, .6, .62), rough=.62)], TILE["granite"], None          # dark flamed fins: the light granite, tinted
    if n in TILE: return [material(n, n, rough=ROUGH[n])], TILE[n], ax or ("z" if n == "oak_door" else None)
    if n.startswith("glass_"): return [material(n, None, (.92, .94, .94) if n == "glass_frost" else (.75, .86, .84), .35 if n == "glass_frost" else .03, 0, .55 if n == "glass_frost" else .16)], (1, 1), None      # v3: the switchable panes (bathroom, beside the door) and the one that is always frosted
    if n == "glass": return [material(n, None, (.75, .86, .84), .03, 0, .16)], (1, 1), None
    if n == "screen": return [material(n, None, (0, 0, 0), 1, emit=(.5, .6, .7), es=1.0)], None, None
    if n == "needles": return [material(n, None, (.022, .055, .02), .85)], (1, 1), None
    c = tuple(b.inputs["Base Color"].default_value)[:3]; r, me = b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value; es = b.inputs["Emission Strength"].default_value; ec = tuple(b.inputs["Emission Color"].default_value)[:3]
    if n in FABRIC: return [material(n, "weave", c, .95)], TILE["weave"], None
    if n in ("lamp", "downlight", "flame", "fire"): return [material(n, None, (0, 0, 0), 1, emit=ec, es=6)], (1, 1), None
    gk = next((g_ for g_ in GLOW if n == g_ or n.startswith(g_ + "_")), None)                                       # arcade_screen_0..3, marquee_0..3: the base glow, their own colour
    if gk: cc = c if n != gk else GLOW[gk][0]; return [material(n, None, cc, .3, emit=cc, es=GLOW[gk][1])], (1, 1), None          # the basement bar's onyx, the arcade, the fridges
    return [material(n, None, c, r, me)], (1, 1), None


GRID = dict(k=2, tv=2.0)          # the heater column's UVs: k texture tiles round it (whole, so no seam), one tile every tv metres up the stone


def grid_uv(me, uv, nt):
    """A mesh made of rows of nt vertices round an axis (the heater column, rockhouse.heater.Column): u = GRID k tiles round, exactly periodic;
    v = arc length up the stone / tv, so the flare and the collar are not stretched. Box projection would switch axis across every flute."""
    co = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", co); P = co.reshape(-1, nt, 3).astype("f8")
    s = np.repeat(np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))], nt)     # one v a row (the mean arc length): a column's own length drifts over the joints and flutes and would fold the rows
    lv = np.empty(len(me.loops), "i4"); me.loops.foreach_get("vertex_index", lv); st = np.empty(len(me.polygons), "i4"); me.polygons.foreach_get("loop_start", st); tt = np.empty(len(me.polygons), "i4"); me.polygons.foreach_get("loop_total", tt)
    j = (lv % nt).astype("f8"); f = np.repeat(np.arange(len(st)), tt); lo, hi = np.full(len(st), 1e9), np.full(len(st), -1e9); np.minimum.at(lo, f, j); np.maximum.at(hi, f, j)
    j = np.where((hi - lo > nt / 2)[f] & (j < nt / 2), j + nt, j)                 # a face across the seam: its first-column corners go round once more
    uv.data.foreach_set("uv", np.stack([j / nt * GRID["k"], s[lv] / GRID["tv"]], 1).astype("f4").ravel())


def islands(me):
    """Connected-component id per face (one per stone block)."""
    p = list(range(len(me.vertices)))
    def find(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b: p[a] = b
    return [find(q.vertices[0]) for q in me.polygons]


DRY = ("granite_piers", "granite_wall", "granite_gable", "granite_areaway", "granite_roof", "granite_ridge"); GAP = .25 * .0254      # m: the dry joint between two granite blocks


def open_joints(me, isl):
    """The skin is laid dry, but its stones are modelled touching, so a pier read as one painted slab (2026-12-22). Each stone (mesh island) is drawn
    GAP smaller about its own centre: the joints open by that and show as the dark lines they are. The model, the drawings and the calculations keep the full stones."""
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); own = np.zeros(len(co), int)
    for p in me.polygons: own[list(p.vertices)] = isl[p.index]
    o = np.argsort(own, kind="stable"); at = np.flatnonzero(np.r_[True, np.diff(own[o]) > 0]); n = np.diff(np.r_[at, len(o)]); lo, hi = (np.repeat(f.reduceat(co[o], at), n, 0) for f in (np.minimum, np.maximum))
    size = np.maximum(hi - lo, 4 * GAP); co[o] = (lo + hi) / 2 + (co[o] - (lo + hi) / 2) * (1 - GAP / size); me.vertices.foreach_set("co", co.ravel()); me.update()


DG = None          # the house worked out once for all objects (main): asked for anew it is worked out again for each of 5,000, 0.2 s a time (2026-12-24)


def process(o):
    """World-space box UVs in metres, new materials, per-block granite shade."""
    dg = DG or bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
    keep_uv = any(m and m.name in ("screen", "fire") for m in me.materials)              # the flame cards keep their flipbook cells
    if not keep_uv:
        while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    olds = list(me.materials) or [bpy.data.materials["black"]]; conv = [convert(m, o.name.startswith(HONED)) for m in olds]; slots = []; base = []
    for ms, *_ in conv: base.append(len(slots)); slots += ms
    each = [m.name == "ashlar" or o.name == "floor_boards" for m in olds]  # exposed sandstone: every stone its own piece of the photo (Unreal P_ashlar, 3 m tile); v4's floor boards too, or the grain runs on through the next board
    uv = me.uv_layers.active if keep_uv else me.uv_layers.new(name="UVMap"); isl = islands(me) if any(len(c[0]) > 1 for c in conv) or any(each) else None; rng = np.random.default_rng(5); shade = {}
    own = np.zeros(len(me.polygons), "i4"); me.polygons.foreach_get("material_index", own)      # read first: clear() sets every face to 0 (the theater's partition lost its dark grey and the attic baths their joints, 2026-12-26)
    me.materials.clear(); [me.materials.append(m) for m in slots]
    for p in me.polygons:
        k = min(int(own[p.index]), len(conv) - 1); ms, tile, ax = conv[k]
        p.material_index = base[k] + (shade.setdefault(isl[p.index], int(rng.choice(4, p=[.38, .24, .14, .24]))) if len(ms) > 1 else 0)
        if tile is None or keep_uv: continue
        n = [abs(c) for c in p.normal]; d = n.index(max(n)); a, b = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[d]
        if ax: g = "xyz".index(ax); a, b = (g, a if b == g else b) if g in (a, b) else (a, b)
        off = ((isl[p.index] * .377) % 1,) * 2 if len(ms) > 1 else ((isl[p.index] * .377) % 1 * 3, (isl[p.index] * .619) % 1 * 3) if each[k] else (0, 0)
        for li in p.loop_indices: c = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (c[a] / tile[0] + off[0], c[b] / tile[1] + off[1])
    if "rj_tone" in me.attributes: tone_colour(me)
    if o.name.startswith(DRY): open_joints(me, isl)
    if "grid_nt" in o and not keep_uv: grid_uv(me, uv, int(o["grid_nt"]))
    return me


def tone_colour(me):
    """The sorted roofs of v2 and v4: rj_tone (roof_rejects.py) as a vertex colour that reaches the .glb, rgb = tone / 1.5 and alpha 0 to tell it from the white of everything else."""
    t = np.empty(len(me.vertices) * 3, "f4"); me.attributes["rj_tone"].data.foreach_get("vector", t); c = np.c_[t.reshape(-1, 3) / 1.5, np.zeros(len(me.vertices))].astype("f4")
    me.color_attributes.new("tone", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
    for p in me.polygons: p.material_index = 0                               # one granite (V_granite_roof_a) for every stone: the tone is what tells them apart


def join(name, meshes):
    bm = bmesh.new(); mats = []
    for me in meshes:
        idx = [mats.index(m) if m in mats else (mats.append(m) or len(mats) - 1) for m in me.materials]
        for p in me.polygons: p.material_index = idx[p.material_index]
        bm.from_mesh(me)
    out = bpy.data.meshes.new(name); bm.to_mesh(out); bm.free(); [out.materials.append(m) for m in mats]; o = bpy.data.objects.new(name, out); bpy.context.scene.collection.objects.link(o); return o


def export(path, objs):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    tone = [o.data for o in objs if o.type == "MESH" and "tone" in o.data.color_attributes]
    for me in tone: me.color_attributes.active_color = me.color_attributes["tone"]; me.color_attributes.render_color_index = me.color_attributes.active_color_index          # join() leaves neither set, and COLOR_0 would be white
    bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_apply=False, export_yup=True, export_image_format="JPEG", export_cameras=False, export_lights=False, **(dict(export_vertex_color="ACTIVE") if tone else {}))


def main():
    C = bpy.data.collections; house, rooms = [], {}; from mathutils import Matrix, Vector
    for nm, s in (("door_front_L", -1), ("door_front_R", 1)):                               # front doors stand open in the viewer, swung in about their outer edges
        o = bpy.data.objects.get(nm)
        if o is None: continue
        co = np.array([v.co for v in o.data.vertices]); c = Vector((co[:, 0].min() if s < 0 else co[:, 0].max(), (co[:, 1].min() + co[:, 1].max()) / 2, 0)); o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(s * math.radians(88), 4, "Z") @ Matrix.Translation(-c)
    bpy.context.view_layer.update(); global DG; DG = bpy.context.evaluated_depsgraph_get()
    for o in list(C["house"].objects): house.append(join("H_" + o.name, [process(o)]))
    dots = [o for o in C["lights"].objects if o.type in ("MESH", "CURVE")]
    for o in list(C["furniture"].objects) + dots:
        m = process(o)
        if not len(m.polygons): continue
        co = np.array([v.co for v in m.vertices]) / F; x, z = co[:, 0].mean(), co[:, 2].min(); lv = "B" if z < -1.95 else "3" if z > 25.96 else "2" if z > 11.96 else "1"; rooms.setdefault(f"F_{lv}_{'W' if x < 37 else 'H' if x < 75 else 'E'}", []).append(m)     # same groups as bake_light.py
    fur = [join(k, ms) for k, ms in sorted(rooms.items())]; site, trees, protos = [], [], {}
    boulders = []
    for o in list(C["site"].objects):
        if o.name.startswith("tree"): trees.append([int(o.data.name[-1]), *[round(x / F, 2) for x in o.location], round(o.scale.x, 3), round(o.scale.z, 3), round(o.rotation_euler.z, 3)]); protos.setdefault(int(o.data.name[-1]), o.data)
        elif o.name.startswith("Ico"): boulders.append(process(o))
        else: site.append(join("S_" + o.name, [process(o)]))
    site.append(join("S_boulders", boulders)); export(V / "house.glb", house + fur); export(V / "site.glb", site); export(OUT / "rockhouse.glb", house + fur)
    for k, me in protos.items(): o = bpy.data.objects.new(f"T_spruce{k}", me.copy()); bpy.context.scene.collection.objects.link(o); o.data.materials.clear(); o.data.materials.append(material("needles", None, (.022, .055, .02), .85)); export(V / f"spruce{k}.glb", [o])
    L = [dict(p=[round(x / F, 2) for x in o.location], w=round(o.get("watts", o.data.energy), 1), size=round(o.data.size, 2)) for o in C["lights"].objects if o.type == "LIGHT" and o.data.type == "AREA" and not o.name.startswith("globe_light")]
    sun = bpy.data.objects["sun"]; d = sun.matrix_world.to_3x3() @ Vector((0, 0, -1))
    json.dump(dict(units="feet, x east, y north, z up", trees=trees, lights=L, sun_dir=list(d), spawns=SPAWNS), open(V / "layout.json", "w"))
    tri = lambda os: sum(len(p.vertices) - 2 for o in os for p in o.data.polygons); print("VIEWER house objects", len(house), "furniture", len(fur), "tris", tri(house + fur), "site tris", tri(site), "trees", len(trees), "lights", len(L), "draw slots", sum(len(o.data.materials) for o in house + fur))


main()
