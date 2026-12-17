"""blender -b -P preview.py -- [view[:season] ...]   Assembled scene renders into out/landscape/preview/. Views: aerial, drive, gate, window, approach, lake, forest, path, side."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from bl import *
F = .3048; MJ = json.load(open(OUT / "materials.json")); PL = json.load(open(OUT / "placement.json")); FAST = "--fast" in sys.argv
#           eye ft, target ft, lens, grass radius ft
VIEWS = dict(aerial=((-330, -560, 250), (70, 60, -10), 24, 330), drive=((268, 392, None, 5.6), (200, 262, 3), 24, 200), gate=((334, 478, None, 5.6), (296, 420, 4), 24, 160), window=((56, 5, 5.6), (56, -400, -6), 22, 330), approach=((66, 238, None, 5.6), (55, 40, 14), 22, 220), lake=((100, -322, None, 5.6), (40, 0, 22), 22, 250), forest=((150, 300, None, 5.6), (236, 330, 6), 24, 150), path=((54, -62, None, 5.6), (50, -300, -14), 24, 250), side=((-96, -88, None, 5.6), (60, 0, 12), 22, 250))

SUN = dict(approach=(26, 292), drive=(46, 170), gate=(48, 60), forest=(50, 200), aerial=(42, 250), window=(38, 235)); EXP = dict(drive=1.5, forest=1.6, gate=1.6, approach=1.0, aerial=.5, window=.8)


def ground_mat(season, far=False):
    nm = f"ground_{season}_{far}"
    if nm in bpy.data.materials: return bpy.data.materials[nm]
    M = NT(nm); R, G, B = M.attr()[:3]; uv = M.n("UVMap"); G_ = MJ["ground"]
    def tex(n, k="albedo"):
        mp = M.n("Mapping"); s = G_[n]["terrain_uv_scale"]; mp.inputs["Scale"].default_value = (s, s, s); M.l(uv.outputs[0], mp.inputs[0]); a = M.img(OUT / G_[n][k], k == "normal", mp.outputs[0]).outputs[0]
        if k == "normal": return a
        no = M.n("TexNoise"); no.inputs["Scale"].default_value = .12; tc = M.n("TexCoord"); M.l(tc.outputs["Object"], no.inputs["Vector"]); v = M.ramp(no.outputs[0], .3, .7, .72, 1.2); return M.mix(a, M.mix((0, 0, 0), (2, 2, 2), M.math("MULTIPLY", v, .5)), 1., "MULTIPLY")
    seq = [("meadow", None), ("leaf_litter" if season == "autumn" else "forest_floor", G), ("gravel", B), ("bedrock", R)]; c = n = None
    for nm, w in seq:
        a, b = tex(nm), tex(nm, "normal")
        if nm == "meadow" and season in ("autumn", "winter", "snow"): a = M.mix(a, (1.35, 1.0, .62), 1., "MULTIPLY")
        c, n = (a, b) if c is None else (M.mix(c, a, w), M.mix(n, b, w))
    if far: c = M.mix(c, (.030, .052, .018) if season != "snow" else (.30, .33, .34), M.math("MULTIPLY", M.math("SUBTRACT", 1., R), .85))
    if season == "snow": ge = M.n("NewGeometry"); sx = M.n("SeparateXYZ"); M.l(ge.outputs["Normal"], sx.inputs[0]); no = M.n("TexNoise"); no.inputs["Scale"].default_value = .9; tc = M.n("TexCoord"); M.l(tc.outputs["Object"], no.inputs["Vector"]); f = M.math("SUBTRACT", M.ramp(sx.outputs[2], .55, .9), M.math("MULTIPLY", R, M.ramp(no.outputs[0], .45, .6, 0, .8))); c = M.mix(c, tex("snow"), f); n = M.mix(n, tex("snow", "normal"), f)
    p = M.n("BsdfPrincipled"); M.l(c, p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .9; nm = M.n("NormalMap"); M.l(n, nm.inputs[1]); M.l(nm.outputs[0], p.inputs["Normal"]); M.l(p.outputs[0], M.out.inputs[0]); return M.m


def stone_mat(g, season, scale=None, key=None):
    """Plain textured stone; g = ground entry or mesh slot dict."""
    k = f"stone_{key or g}_{season}"
    if k in bpy.data.materials: return bpy.data.materials[k]
    d = MJ["ground"][g] if isinstance(g, str) else g; s = scale or d.get("metre_uv_scale", 1.); M = NT(k); uv = M.n("UVMap"); mp = M.n("Mapping"); mp.inputs["Scale"].default_value = (s, s, s); M.l(uv.outputs[0], mp.inputs[0]); c = M.img(OUT / d["albedo"], False, mp.outputs[0]).outputs[0]; R, _, B = M.attr()[:3]
    if key is None: v = M.ramp(R, 0, 1, .78, 1.18); c = M.mix(c, M.mix((0, 0, 0), (2, 2, 2), M.math("MULTIPLY", v, .5)), 1., "MULTIPLY")
    c = M.mix(c, M.mix((0, 0, 0), (1, 1, 1), M.ramp(B, 0, 1, .35, 1)), 1., "MULTIPLY")
    if season == "snow": ge = M.n("NewGeometry"); sx = M.n("SeparateXYZ"); M.l(ge.outputs["Normal"], sx.inputs[0]); c = M.mix(c, (.84, .87, .92), M.ramp(sx.outputs[2], .55, .85))
    p = M.n("BsdfPrincipled"); M.l(c, p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .8; nm = M.n("NormalMap"); M.l(M.img(OUT / d["normal"], True, mp.outputs[0]).outputs[0], nm.inputs[1]); M.l(nm.outputs[0], p.inputs["Normal"]); M.l(p.outputs[0], M.out.inputs[0]); return M.m


def imp_mat(sp, row, rows):
    k = f"imp_{sp}_{row}"
    if k in bpy.data.materials: return bpy.data.materials[k]
    M = NT(k); uv = M.n("UVMap"); mp = M.n("Mapping"); mp.inputs["Location"].default_value = (0, -row / rows, 0); M.l(uv.outputs[0], mp.inputs[0]); im = M.img(OUT / f"textures/T_{sp}_impostor.png", False, mp.outputs[0]); d = M.n("BsdfDiffuse"); M.l(M.front(None), d.inputs["Normal"]); oi = M.n("ObjectInfo"); v = M.ramp(oi.outputs["Random"], 0, 1, .8, 1.15); M.l(M.mix(im.outputs[0], M.mix((0, 0, 0), (2, 2, 2), M.math("MULTIPLY", v, .5)), 1., "MULTIPLY"), d.inputs[0]); z = M.n("MixShader"); M.l(M.math("GREATER_THAN", im.outputs[1], .35), z.inputs[0]); M.l(M.n("BsdfTransparent").outputs[0], z.inputs[1]); M.l(d.outputs[0], z.inputs[2]); M.l(z.outputs[0], M.out.inputs[0]); return M.m


def water_mat(season):
    M = NT("water"); p = M.n("BsdfPrincipled"); no = M.n("TexNoise"); no.inputs["Scale"].default_value = .5; no.inputs["Detail"].default_value = 6; tc = M.n("TexCoord"); M.l(tc.outputs["Object"], no.inputs["Vector"]); b = M.n("Bump"); b.inputs["Strength"].default_value = .10; b.inputs["Distance"].default_value = .25; M.l(no.outputs[0], b.inputs["Height"])
    if season == "snow": p.inputs["Base Color"].default_value = (.78, .82, .88, 1); p.inputs["Roughness"].default_value = .8
    else: p.inputs["Base Color"].default_value = (.012, .022, .026, 1); p.inputs["Roughness"].default_value = .04; p.inputs["IOR"].default_value = 1.33; M.l(b.outputs[0], p.inputs["Normal"])
    M.l(p.outputs[0], M.out.inputs[0]); return M.m


def ground_z(x, y): from world import height; return float(height(np.array([x * 1.]), np.array([y * 1.]))[0])


def scene(view, season):
    bpy.ops.wm.read_factory_settings(use_empty=True); eye, tgt, lens, gr = VIEWS[view]; import numpy; E = list(eye)
    if eye[2] is None: E = [eye[0], eye[1], TZ(eye[0], eye[1]) + eye[3]]
    W, H = (1600, 900); sc = setup(W, H, 40 if FAST else 96, SUN.get(view, (40, 222)) if season != "snow" else (22, 225), 4.2, .24); sc.view_settings.exposure = EXP.get(view, .7) - (.7 if season == "snow" else 0); sc.cycles.use_denoising = True
    slots = lambda s: dict(terrain=lambda: ground_mat(season), water=lambda: water_mat(season), setts=lambda: stone_mat("setts", season), stone=lambda: stone_mat("drystone", season), granite=lambda: stone_mat("bedrock", season), flagstone=lambda: stone_mat("flagstone", season))[s]()
    for f in ("terrain_near", "terrain_far", "lake", "driveway", "walls", "path"): obj(mesh(OUT / f"{f}.glb", (lambda _: ground_mat(season, True)) if f == "terrain_far" else slots))
    pre = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(OUT.parent / "viewer/house.glb")); st = stone_mat("flagstone", season); [bpy.data.objects.remove(o) for o in set(bpy.data.objects) - pre if o.name.startswith("F_") and view != "window"]
    for lo, hi in (((-16, -27, -2.1), (128, 60, -1.52)), ((49, 60, -2.1), (63, 156, -1.53)), ((39.5, -17.5, -1.8), (72.5, -3.5, -.6))): bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + b) / 2 * F for a, b in zip(lo, hi)]); o = bpy.context.object; o.scale = [(b - a) * F for a, b in zip(lo, hi)]; m = bpy.data.materials.get("apron") or bpy.data.materials.new("apron"); m.use_nodes = True; next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.32, .31, .30, 1) if season != "snow" else (.8, .83, .88, 1); o.data.materials.append(m)
    rng = np.random.default_rng(3); cnt = {}; e = np.array(E[:2]); fw = np.array([tgt[0] - E[0], tgt[1] - E[1]]); fw = fw / np.linalg.norm(fw)
    for key, L in PL.items():
        k = key[4:] if key.startswith("far_") else key; I = MJ["meshes"][k]; sp = I.get("species"); small = "impostor" not in I["slots"]; rock = sp is None
        for x, y, z, yaw, s in L:
            v = np.array([x, y]) - e; d = np.hypot(*v); size = max(I.get("radius_m", 1), 1) * 3.3 * s
            if d > gr and small and not rock and not key.startswith("sapling"): continue
            if d > 60 + size and v @ fw < d * .45 and (d > 260 or small): continue
            if rng.random() < .0: continue
            if key.startswith("far_") or (not small and d > 330): ev = SE[sp]["evergreen"]; rows = 2 if ev else 4; row = dict(spring=0, summer=0, autumn=0, winter=0, snow=1)[season] if ev else dict(spring=0, summer=0, autumn=1, winter=2, snow=3)[season]; q = f"{k}_imp_{row}"; me = bpy.data.meshes.get(q) or mesh(OUT / f"{k}_LOD3.glb", lambda _: imp_mat(sp, row, rows), q)
            elif rock: l = 0 if d < 60 else 1; q = f"{k}_{l}_{season}"; me = bpy.data.meshes.get(q) or mesh(OUT / f"{k}_LOD{l}.glb", lambda s_: stone_mat(I["slots"][s_], season, 1., k), q)
            else:
                if (d < 1.5 + size * .25) and not small: continue
                l = (0 if d < 160 else 1 if d < 260 else 2) if not small or key.startswith("sapling") else (0 if d < 90 else 1); var = None
                if season == "autumn" and not SE[SE[sp].get("same_as", sp)]["evergreen"]: vs = SE[SE[sp].get("same_as", sp)]["autumn"]["variants"]; var = str(rng.choice(list(vs), p=np.array([q["share"] for q in vs.values()]) / sum(q["share"] for q in vs.values())))
                me = plant(k, sp, l, season, var, .12 if season == "autumn" and sp not in ("grass", "wildflowers", "woodfern", "bracken") else 0.)
            obj(me, (x * F, y * F, z * F), math.radians(yaw), s); cnt[key[:4]] = cnt.get(key[:4], 0) + 1
    camera([c * F for c in E], [c * F for c in tgt], lens); sc.render.filepath = str(OUT / f"preview/view_{view}_{season}.jpg"); print("VIEW", view, season, "eye", [round(c, 1) for c in E], "objects", sum(cnt.values())); bpy.ops.render.render(write_still=True)


_P = None
def TZ(x, y):
    """Terrain height under the eye (nearest mesh vertex; no scipy in Blender)."""
    global _P
    if _P is None: _P = np.concatenate([v for ps in read(OUT / "terrain_near.glb").values() for (v, *_r) in ps.values()]) / F
    i = np.argmin((_P[:, 0] - x) ** 2 + (-_P[:, 2] - y) ** 2); return float(_P[i, 1])


a = [q for q in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if not q.startswith("--")]
for q in a or ["window:summer", "approach:summer", "drive:summer", "aerial:summer"]: v, _, s = q.partition(":"); scene(v, s or "summer")
