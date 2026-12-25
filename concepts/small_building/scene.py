"""Pictures with v3's Blender tools (concepts/v3_house/scene.py: its materials, sun, sky and v2's lot and plants), in summer. Never opens a window.
  blender -b -P concepts/small_building/scene.py -- build NAME                     out/small_building/NAME.blend, from NAME.npz (export.py)
  blender -b out/small_building/NAME.blend -P concepts/small_building/scene.py -- shoot NAME SIZE% SAMPLES      out/small_building/NAME_outside.png and NAME_inside.png"""
import json, math, os, sys
from pathlib import Path
import bpy
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "out/small_building"; A = sys.argv[sys.argv.index("--") + 1:]
os.environ.setdefault("RH_MAIN", "/games/Projects/RockHouse"); os.environ.pop("RH_FRONT", None); sys.dont_write_bytecode = True
_p = ROOT / "concepts/v3_house/scene.py"; _s = _p.read_text(); _s = _s[:_s.index('\nif A and A[0] == "build"')]
_s = _s.replace("i_1=.78)", "i_1=0.)")                                    # v3 calms the grain of what stands inside its house; here every face of the walls is out or bare
V = {"__file__": str(_p), "__name__": "v3scene"}; exec(compile(_s, str(_p), "exec"), V)
F, X0 = V["F"], V["X0"]; NAME = A[1]; I = json.loads((OUT / f"{NAME}.json").read_text())


def house(b):
    K = {}; Z = np.load(OUT / f"{NAME}.npz")
    for k in Z.files: n, m, q = k.split("|"); K.setdefault(n, {"mat": m})[q] = Z[k]
    for n, q in K.items():
        o = b["mesh"](n, q["v"], q["f"], q["mat"]); w = .02 if n in ("stones_out", "stones_sawn") else .035 if n == "stones_roof" else .03 if n == "chimney" else .012 if n.startswith(("frames", "flags", "floor_boards", "lining", "roof_")) else 0
        if w: e = o.modifiers.new("b", "BEVEL"); e.width = (w if not n.startswith(("lining", "roof_", "floor_boards")) else .006) * F; e.segments = 2; e.limit_method = "ANGLE"; e.angle_limit = math.radians(28); e.use_clamp_overlap = True


def furnish(b, I_):
    bx, light = b["bx"], b["light"]
    for n, col, glow, e in (("stove_glass", (.006, .006, .007, 1), (0, 0, 0, 1), 0), ("ember_low", (.05, .01, .004, 1), (1, .26, .04, 1), 2.2), ("ember_dim", (.03, .008, .004, 1), (.8, .1, .02, 1), .9)):
        g = b["N"](n); P = g.b.inputs; P["Base Color"].default_value = col; P["Roughness"].default_value = .06 if n == "stove_glass" else .9; P["Emission Color"].default_value = glow; P["Emission Strength"].default_value = e
    for q in I["furniture"]:
        n, x0, y0, z0, x1, y1, z1, m = q
        if n == "chair":
            bx(n, m, x0, y0, z1 - .15, x1, y1, z1, .02); [bx("chair_leg", "brushed_steel", x, y, 0, x + .1, y + .1, z1 - .15, 0) for x in (x0 + .08, x1 - .18) for y in (y0 + .08, y1 - .18)]; continue
        bx(n, m, x0, y0, z0, x1, y1, z1, 0 if n in ("counter_base", "bath_wall", "loft", "loft_bar") else .04 if n in ("mattress", "pillow", "sofa", "sofa_back") else .015)
        if n == "mattress": bx("throw", "throw", x0 - .03, y0 - .03, z1 - .12, x1 + .03, y0 + (y1 - y0) * .4, z1 + .06, .04)
        if n == "stove":                                                  # dark glass, a low bed of embers behind it
            bx("fire_glass", "stove_glass", x1 - .02, y0 + .35, z0 + .65, x1 + .01, y1 - .35, z1 - .45, 0); r = np.random.default_rng(7)
            for k in range(46): v = y0 + .42 + (y1 - y0 - .84) * r.random(); w = z0 + .68 + .2 * r.random() ** 2; a = r.uniform(.02, .05); bx("ember", "ember_low" if r.random() < .6 else "ember_dim", x1 + .01, v - a, w - a * .6, x1 + .016, v + a, w + a * .6, .004)
            light(x1 + .2, (y0 + y1) / 2, z0 + .9, .5, .9, 1.5, (1, .45, .15))
    x0, y0, x1, y1 = I["lined"]; warm = (1, .90, .78)
    if NAME.startswith("A"): light(.8, 3.0, 7.8, 2.5, 2.5, 30, (1, .97, .93))                # the sky's light that the path tracer finds only weakly from inside the open room
    if NAME == "B":
        bx("rug", "wool", -2.0, 4.6, 0, 1.6, 7.4, .03, 0); bx("book", "book2", x0 + .8, y1 - 1.2, 2.45, x0 + 1.6, y1 - .6, 2.62, .01); b["cyl"]("bowl", "white_ceramic", x0 + 4.2, y1 - 1.0, 2.45, 2.75, .25, .4, n=32)
        light((x0 + x1) / 2, I["D"] / 2, I["head"] - .4, 1.5, 1.5, 14, warm)
    if NAME == "C":
        bx("rug", "wool", x1 - 7.0, y0 + 2.0, 0, x1 - 2.6, y0 + 6.8, .04, 0); b["cyl"]("bowl", "white_ceramic", x1 - 5.0, y0 + 4.3, 1.4, 1.7, .25, .45, n=32)
        light(x1 - 4.0, 13.5, 6.9, 1.5, 1.5, 12, warm); light(-2.0, 6.0, 12.5, 2.0, 2.0, 25, warm); light(-4.0, 14.5, 6.6, 1.0, 1.0, 6, warm)


def lot(b, season, I_):
    """v2's ground, lake and plants, with lawn where its big house stood; a flag path to the lake side."""
    v2 = V["v2"]; g = v2("landscape/preview.py", "\na = [q for q in"); lmesh, D2, PL, MJ, SE = (g[k] for k in ("mesh", "OUT", "PL", "MJ", "SE")); base = bpy.data.objects.new("lot", None); b["col"]("site").objects.link(base); base.location = (-X0 * F, 0, 0); DN = I["D"]; hw = I["W"] / 2
    def put(me, loc=(0, 0, 0), yaw=0., s=1.):
        o = bpy.data.objects.new(me.name, me); o.location = loc; o.rotation_euler = (0, 0, yaw); o.scale = (s,) * 3; o.parent = base; b["col"]("site").objects.link(o); return o
    sm = lambda s: dict(terrain=lambda: g["ground_mat"](season), water=lambda: g["water_mat"](season), setts=lambda: g["stone_mat"]("setts", season), stone=lambda: g["stone_mat"]("drystone", season), granite=lambda: g["stone_mat"]("bedrock", season), flagstone=lambda: g["stone_mat"]("flagstone", season))[s]()
    for f in ("terrain_near", "terrain_far", "lake"): put(lmesh(D2 / f"{f}.glb", (lambda _: g["ground_mat"](season, True)) if f == "terrain_far" else sm))
    b["MAT"]["meadow"] = g["ground_mat"](season)
    X_, Y_ = np.linspace(-73.5, 73.5, 148), np.linspace(-28.5, 75.5, 105); edge = lambda x, y: min(x + 73.5, 73.5 - x, y + 28.5, 75.5 - y)
    dist = lambda x, y: math.hypot(max(-hw - x, 0, x - hw), max(-y, 0, y - DN))
    rise = lambda x, y: (lambda t, u: (-.12 * (1 - u) + -.9 * u) * 1.0 if True else 0)(0, min(1, dist(x, y) / 14.))
    Zg = lambda x, y: rise(x, y) if edge(x, y) > 9 else -1.6 - .8 * (edge(x, y) <= .01) if edge(x, y) < 1 else -1.6 + (rise(x, y) + 1.6) * (edge(x, y) / 9.)
    W_ = [(x, y, Zg(x, y)) for y in Y_ for x in X_]; n = len(X_); T = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(len(Y_) - 1) for i in range(n - 1) if not (-hw < X_[i] + .5 < hw and 0 < Y_[j] + .5 < DN)]
    o = b["mesh"]("lawn", W_, T, "meadow", "site"); me = o.data; uv = me.uv_layers.new(name="UVMap"); co = (np.asarray(W_)[:, :2] + (X0, 0)) * F / 4 + (0, 1); ix = np.array([l.vertex_index for l in me.loops]); uv.data.foreach_set("uv", co[ix].astype("f4").ravel()); [setattr(p, "use_smooth", True) for p in me.polygons]
    rng = np.random.default_rng(5)
    for k in range(11):                                                   # flags from the front toward the lake
        y = -.8 - 2.2 * k; z = Zg(0, y - 1) + .12; b["bx"]("flag", "flags_out", -2.4 + rng.uniform(-.15, .15), y - 2.05, z - .4, 2.4 + rng.uniform(-.15, .15), y, z, .04, c="site")
    cnt = 0
    def plant(k, x, y, z, yaw, s, d):
        nonlocal cnt; J = MJ["meshes"][k]; sp = J.get("species")
        if sp is None: q = f"{k}_{0 if d < 90 else 1}_{season}"; me = bpy.data.meshes.get(q) or lmesh(D2 / f"{k}_LOD{0 if d < 90 else 1}.glb", lambda s_: g["stone_mat"](J["slots"][s_], season, 1., k), q)
        else: tree = "impostor" in J["slots"]; l = (0 if d < 150 else 1 if d < 260 else 2) if tree or k.startswith("sapling") else (0 if d < 110 else 1); me = g["plant"](k, sp, l, season, None, 0.)
        put(me, (x * F, y * F, z * F), math.radians(yaw), s); cnt += 1
    for key, L in PL.items():
        far = key.startswith("far_"); k = key[4:] if far else key; sp = MJ["meshes"][k].get("species"); tree = "impostor" in MJ["meshes"][k]["slots"]
        for x, y, z, yaw, s in L:
            u, v = x - X0, y; d = math.hypot(u, v)
            if abs(u) < 74 and -29 < v < 76: continue
            if tree and v < 0 and abs(u) < 45 + .25 * -v and v > -175: continue          # the view to the lake
            if d > 210 and not tree and sp is not None: continue
            if far or (tree and d > 420):
                ev = SE[sp]["evergreen"]; rows = 2 if ev else 4; row = 0; q = f"{k}_imp_{row}"; put(bpy.data.meshes.get(q) or lmesh(D2 / f"{k}_LOD3.glb", lambda _: g["imp_mat"](sp, row, rows), q), (x * F, y * F, z * F), math.radians(yaw), s); cnt += 1; continue
            plant(k, x, y, z, yaw, s, d)
    for x, y in rng.uniform((-70, -27), (70, 72), (6500, 2)):                    # rough grass and flowers, clear of the walls and the flags
        if dist(x, y) < 1.3 or (abs(x) < 3.2 and -26 < y < 0): continue
        plant(str(rng.choice(["lawn_A", "lawn_B", "grass_A", "grass_B", "daisy_A"], p=[.37, .37, .11, .11, .04])), x + X0, y, Zg(x, y) - .06, rng.uniform(0, 360), rng.uniform(.5, .9) * (.6 if dist(x, y) < 6 else 1), 40)
    for x, y in ((-hw - 4.2, 1.5), (hw + 4.4, 2.5), (-hw - 4.6, 6), (hw + 4.2, DN - 3), (-hw - 4.4, DN - 1), (hw + 3.5, 8), (-hw - 6, -2), (hw + 7, -1), (-hw - 8, 10), (hw + 9, DN + 3), (-hw - 3, DN + 4), (hw - 2, DN + 4), (-4, DN + 6)):
        plant(str(rng.choice(["juniper_A", "juniper_B", "blueberry_A", "sweetfern_A", "bracken_A"])), x + X0, y, Zg(x, y) - .1, rng.uniform(0, 360), rng.uniform(.6, 1.0), 40)
    for x, y, k in ((-34, 30, 0), (38, 46, 1), (-52, 52, 2), (30, 66, 3), (-20, 64, 4), (58, 14, 5), (-60, 6, 6), (8, 72, 7), (50, 62, 8), (-42, 68, 9)):     # a few trees near, behind and beside
        trees = [q for q in PL if not q.startswith("far_") and "impostor" in MJ["meshes"][q]["slots"]]; plant(trees[k % len(trees)], x + X0, y, Zg(x, y) - .3, 37 * k, .8, 100)
    print("plants", cnt)


def shoot(size, spp):
    S = V["v2"]("blender/stills.py", '\nif __name__ == "__main__"'); sc = bpy.context.scene; S["gpu"](); S["look"](sc); sc.render.resolution_percentage = size; sc.cycles.samples = spp
    W, D, top = I["W"], I["D"], I["top"]; big = NAME == "C"; x0, y0, x1, y1 = I["inner"] if NAME.startswith("A") else I["lined"]
    k = top / 17.85
    outside = ((-27 * k, -34 * k, 7.5), (0.8, D * .45, top * .47), 36, .3, (38, 232))
    inside = dict(A=((3.4, 1.35, 5.6), (-1.6, y1, 7.0), 13.5, 1.7, (30, 205)),
                  B=((x1 - .5, y0 + .25, 5.4), (x0 + 2.0, y1 - 2.0, 3.8), 14.5, 1.4, (34, 225)), C=((x0 + 1.6, y0 + .25, 5.6), (x1 - 4.0, y1 - 3.0, 5.6), 14.5, 1.35, (34, 225)))[NAME]
    for n, (e, t, l, ex, sun) in (("outside", outside), ("inside", inside)):
        S["aim"](sc.camera, e, t, l); V["sun"](sc, *sun); sc.view_settings.exposure = ex; sc.render.filepath = str(OUT / f"{NAME}_{n}.png"); bpy.ops.render.render(write_still=True); print("shot", NAME, n)


if A[0] == "build":
    V.update(D=OUT, house=house, furnish=furnish, lot=lot)
    # v3's build() reads scene.json from D and saves D / v3_season.blend: give it ours
    (OUT / "scene.json").write_text(json.dumps(I)); V["build"]("summer"); os.replace(OUT / "v3_summer.blend", OUT / f"{NAME}.blend")
else: shoot(int(A[2]), int(A[3]))
